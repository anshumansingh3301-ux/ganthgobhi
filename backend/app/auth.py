import hashlib
import secrets
import threading
import time
from collections import OrderedDict
from datetime import timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from . import schema as t
from .config import V1

router = APIRouter(prefix=V1, tags=["Accounts"])
hasher = PasswordHash.recommended()
dummy = hasher.hash(secrets.token_urlsafe(32))
hash_slots = threading.BoundedSemaphore(2)
bearer = HTTPBearer(auto_error=False)


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Login(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)


class Registration(Login):
    name: str = Field(min_length=1, max_length=64)


class Change(Input):
    current: SecretStr = Field(max_length=128)
    new: SecretStr = Field(min_length=12, max_length=128)


class Remove(Input):
    password: SecretStr = Field(max_length=128)
    confirmation: str


class Rotate(Input):
    refresh_token: SecretStr = Field(min_length=40, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class Profile(BaseModel):
    id: str
    name: str
    role: str
    email: str


class Name(Input):
    name: str = Field(min_length=1, max_length=64)


class Limiter:
    def __init__(self):
        self.counts = OrderedDict()
        self.lock = threading.Lock()

    def check(self, key, max_count):
        with self.lock:
            minute = int(time.monotonic() / 60)
            stamp, n = self.counts.pop(key, (minute, 0))
            n = n + 1 if minute == stamp else 1
            self.counts[key] = minute, n
            if len(self.counts) > 4096:
                self.counts.popitem(last=False)
            if n > max_count:
                raise HTTPException(429, "Rate limit reached")


def limited(request: Request):
    a = request.app.state
    a.limiter.check(("auth", request.client.host), a.cfg.login_rate)


def transaction(request: Request):
    with request.app.state.engine.begin() as db:
        yield db


DB = Depends(transaction, scope="function")


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def issue(cfg, uid, sid, secret):
    n = t.now()
    claims = dict(
        iss=cfg.issuer,
        aud=cfg.audience,
        sub=uid,
        sid=sid,
        iat=n,
        exp=n + timedelta(minutes=cfg.minutes),
        jti=t.key(),
    )
    token = jwt.encode(claims, cfg.signing_key.get_secret_value(), algorithm="HS256")
    return TokenPair(
        access_token=token, refresh_token=secret, expires_in=cfg.minutes * 60
    )


def expired_demo(u, cfg):
    return u.demo and (
        not cfg.demo
        or u.created.replace(tzinfo=t.timezone.utc) < t.now() - timedelta(hours=24)
    )


def identify(db, cfg, raw):
    try:
        c = jwt.decode(
            raw,
            cfg.signing_key.get_secret_value(),
            algorithms=["HS256"],
            issuer=cfg.issuer,
            audience=cfg.audience,
            options={"require": ["exp", "iss", "aud", "sub", "iat", "sid", "jti"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired access token")
    u = (
        db.execute(
            select(t.users, t.tokens.c.id.label("auth_id"))
            .join(t.tokens, t.tokens.c.uid == t.users.c.id)
            .where(
                t.users.c.id == c["sub"],
                t.tokens.c.id == c["sid"],
                t.tokens.c.expires > t.now(),
                t.users.c.role != "locked",
            )
        )
        .mappings()
        .first()
    )
    if not u or expired_demo(u, cfg):
        raise HTTPException(401, "Session revoked")
    return u


def current(request: Request, db=DB, credentials=Depends(bearer)):
    if not credentials:
        raise HTTPException(401, "Bearer token required")
    return identify(db, request.app.state.cfg, credentials.credentials)


User = Depends(current)


def admin(u=User):
    if u.role != "admin":
        raise HTTPException(403, "Administrator required")
    return u


Admin = Depends(admin)


def create(db, body, demo=False, role="user", categories=()):
    uid = t.key()
    with hash_slots:
        hashed = hasher.hash(body.password.get_secret_value())
    db.execute(
        t.users.insert().values(
            id=uid,
            email=str(body.email).lower(),
            password_hash=hashed,
            demo=demo,
            role=role,
        )
    )
    db.execute(t.profiles.insert().values(uid=uid, name=body.name))
    db.execute(t.prefs.insert().values(uid=uid, data={"categories": list(categories)}))
    db.execute(t.assign.insert().values(uid=uid, experiment="local", arm="default"))
    return uid


@router.post("/auth/register", status_code=201, dependencies=[Depends(limited)])
def register(body: Registration, request: Request, db=DB) -> dict[str, str]:
    try:
        return {"id": create(db, body, demo=request.app.state.cfg.demo)}
    except IntegrityError:
        raise HTTPException(409, "Account unavailable")


def verify(raw, hashed):
    with hash_slots:
        if not hasher.verify(raw.get_secret_value(), hashed):
            raise HTTPException(401, "Invalid credentials")


@router.post("/auth/login", dependencies=[Depends(limited)])
def login(body: Login, request: Request, db=DB) -> TokenPair:
    cfg = request.app.state.cfg
    u = db.execute(
        select(t.users)
        .where(t.users.c.email == str(body.email).lower())
        .with_for_update()
    ).first()
    verify(body.password, u.password_hash if u and u.role != "locked" else dummy)
    if not u or expired_demo(u, cfg):
        raise HTTPException(401, "Invalid credentials")
    sid = t.key()
    raw = secrets.token_urlsafe(48)
    db.execute(
        t.tokens.insert().values(
            uid=u.id, id=sid, digest=digest(raw), expires=t.now() + timedelta(days=7)
        )
    )
    return issue(cfg, u.id, sid, raw)


@router.post("/auth/refresh", dependencies=[Depends(limited)])
def refresh(body: Rotate, request: Request, db=DB) -> TokenPair:
    raw = secrets.token_urlsafe(48)
    row = db.execute(
        update(t.tokens)
        .where(
            t.tokens.c.digest == digest(body.refresh_token.get_secret_value()),
            t.tokens.c.expires > t.now(),
        )
        .values(digest=digest(raw))
        .returning(t.tokens.c.uid, t.tokens.c.id)
    ).first()
    if not row:
        raise HTTPException(401, "Expired or rotated refresh token")
    cfg = request.app.state.cfg
    if expired_demo(
        db.execute(select(t.users).where(t.users.c.id == row.uid)).one(), cfg
    ):
        raise HTTPException(401, "Demo disabled")
    return issue(cfg, row.uid, row.id, raw)


@router.post("/auth/logout")
def logout(db=DB, u=User) -> dict:
    db.execute(delete(t.tokens).where(t.tokens.c.id == u.auth_id))
    return {"revoked": True}


@router.post("/auth/change-password", dependencies=[Depends(limited)])
def change(body: Change, db=DB, u=User) -> dict:
    verify(body.current, u.password_hash)
    with hash_slots:
        hashed = hasher.hash(body.new.get_secret_value())
    db.execute(update(t.users).where(t.users.c.id == u.id).values(password_hash=hashed))
    db.execute(delete(t.tokens).where(t.tokens.c.uid == u.id))
    return {"all_sessions_revoked": True}


@router.get("/auth/me")
@router.get("/users/me")
def me(db=DB, u=User) -> Profile:
    return Profile(
        id=u.id,
        name=db.scalar(select(t.profiles.c.name).where(t.profiles.c.uid == u.id)),
        role=u.role,
        email=u.email,
    )


@router.patch("/users/me")
def rename(body: Name, db=DB, u=User) -> Profile:
    db.execute(
        update(t.profiles).where(t.profiles.c.uid == u.id).values(name=body.name)
    )
    return me(db, u)


@router.delete("/users/me", dependencies=[Depends(limited)])
def remove(body: Remove, request: Request, db=DB, u=User) -> dict:
    if body.confirmation != "DELETE " + u.id:
        raise HTTPException(400, "Confirm DELETE followed by your account ID")
    verify(body.password, u.password_hash)
    from .media import media, paths

    request.state.cleanup = [
        p
        for mid in db.scalars(select(media.c.id).where(media.c.uid == u.id))
        for p in paths(request, mid)
    ]
    db.execute(delete(t.users).where(t.users.c.id == u.id))
    request.app.state.ml.invalidate(u.id)
    return {"deleted": True}
