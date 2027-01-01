"""Browser session adapter. Refresh is HttpOnly, writes require same-origin custom header."""

import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select

from . import auth
from . import schema as t
from .auth import DB, User
from .config import V1


def origin(request: Request):
    if (
        request.headers.get("x-recmind") != "web"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        raise HTTPException(403, "Use the local app")
    if (
        request.headers.get("origin")
        and request.headers["origin"] not in request.app.state.cfg.origins
    ):
        raise HTTPException(403, "Untrusted origin")


router = APIRouter(
    prefix=V1 + "/browser", dependencies=[Depends(origin)], tags=["Browser"]
)


def pair(response, p):
    response.set_cookie(
        "rm_refresh",
        p.refresh_token,
        path=V1 + "/browser",
        httponly=True,
        samesite="strict",
        max_age=604800,
    )
    response.set_cookie(
        "rm_stream",
        p.access_token,
        path=V1 + "/media",
        httponly=True,
        samesite="strict",
        max_age=p.expires_in,
    )
    return dict(access_token=p.access_token, expires_in=p.expires_in)


@router.post("/login", dependencies=[Depends(auth.limited)])
def login(body: auth.Login, request: Request, response: Response, db=DB) -> dict:
    return pair(response, auth.login(body, request, db))


@router.post("/demo", dependencies=[Depends(auth.limited)])
def trial(request: Request, response: Response, db=DB) -> dict:
    from backend.manage import profiles

    expired = select(t.assign.c.uid).where(
        t.assign.c.experiment == "browser-demo",
        t.assign.c.created < t.now() - timedelta(hours=2),
    )
    db.execute(delete(t.users).where(t.users.c.id.in_(expired)))
    cfg = request.app.state.cfg
    email = "demo-" + t.key() + "@example.com"
    body = auth.Registration(
        email=email, password=secrets.token_urlsafe(32), name="Demo Explorer"
    )
    # Ephemeral browser-only sessions have no reusable password.
    uid = auth.create(db, body, role="user", categories=profiles["mixed"])
    sid = t.key()
    raw = secrets.token_urlsafe(48)
    db.execute(
        t.tokens.insert().values(
            uid=uid,
            id=sid,
            digest=auth.digest(raw),
            expires=t.now() + timedelta(hours=2),
        )
    )
    db.execute(
        t.assign.insert().values(uid=uid, experiment="browser-demo", arm="temporary")
    )
    if cfg.showcase:
        from . import studio
        account=db.execute(select(t.users).where(t.users.c.id==uid)).one()
        studio.create({"demo":True},account,db)
    return pair(response, auth.issue(cfg, uid, sid, raw))


@router.post("/refresh")
def restore(request: Request, response: Response, db=DB) -> dict:
    raw = request.cookies.get("rm_refresh", "")
    if not 40 <= len(raw) <= 128:
        return {"signed_in": False}
    return pair(response, auth.refresh(auth.Rotate(refresh_token=raw), request, db))


@router.post("/logout")
def signout(request: Request, response: Response, db=DB) -> dict:
    row = db.execute(
        select(t.tokens).where(
            t.tokens.c.digest == auth.digest(request.cookies.get("rm_refresh", ""))
        )
    ).first()
    if row:
        if db.scalar(
            select(t.assign.c.id).where(
                t.assign.c.uid == row.uid, t.assign.c.experiment == "browser-demo"
            )
        ):
            db.execute(delete(t.users).where(t.users.c.id == row.uid))
            request.app.state.ml.invalidate(row.uid)
        else:
            db.execute(delete(t.tokens).where(t.tokens.c.id == row.id))
    response.delete_cookie("rm_refresh", path=V1 + "/browser")
    response.delete_cookie("rm_stream", path=V1 + "/media")
    return {"signed_out": True}


@router.get("/session")
def session(db=DB, u=User) -> dict:
    return dict(
        auth.me(db, u).model_dump(),
        trial=bool(
            db.scalar(
                select(t.assign.c.id).where(
                    t.assign.c.uid == u.id, t.assign.c.experiment == "browser-demo"
                )
            )
        ),
    )


@router.get("/library")
def library(db=DB, u=User) -> dict:
    from .activity import own, rows

    data = {
        table.name: rows(db, own(table, u.id).order_by(table.c.created.desc()))
        for table in (t.watch, t.votes, t.saved, t.follows, t.searches)
    }
    ids = {
        v["video_id"]
        for k in ("watch_history", "votes", "saved_videos")
        for v in data[k]
    }
    data["videos"] = (
        rows(db, select(t.videos).where(t.videos.c.id.in_(ids))) if ids else []
    )
    return data


@router.delete("/history")
def clear(request: Request, db=DB, u=User) -> dict:
    from .activity import bump

    bump(db, u.id)
    db.execute(
        delete(t.events).where(
            t.events.c.uid == u.id,
            t.events.c.kind.in_(
                [
                    "play",
                    "progress",
                    "completion",
                    "pause",
                    "resume",
                    "seek",
                    "skip",
                    "replay",
                ]
            ),
        )
    )
    db.execute(delete(t.watch).where(t.watch.c.uid == u.id))
    db.execute(delete(t.results).where(t.results.c.uid == u.id))
    request.app.state.ml.invalidate(u.id)
    return {"cleared": True}


@router.get("/channel/{cid}")
def channel(cid: str, db=DB, u=User) -> list[dict]:
    from .activity import rows

    return rows(
        db,
        select(t.videos)
        .where(t.videos.c.creator_id == cid)
        .order_by(t.videos.c.id)
        .limit(100),
    )
