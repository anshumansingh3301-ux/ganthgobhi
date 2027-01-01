from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field, model_validator
from sqlalchemy import delete, select, update

from . import schema as t
from .auth import DB, Input, User, me
from .config import V1

router = APIRouter(prefix=V1, tags=["Activity"])


class Action(Input):
    video_id: str = Field(pattern=r"^V[0-9]{4}$")
    event_id: str = Field(default_factory=t.key, pattern=r"^[A-Za-z0-9_.-]{1,80}$")
    seconds: float = Field(0, ge=0, strict=True)
    position: int | None = Field(None, ge=1, le=10000)


class Event(Action):
    kind: Literal[
        "watch",
        "progress",
        "play",
        "pause",
        "resume",
        "completion",
        "skip",
        "like",
        "unlike",
        "dislike",
        "share",
        "save",
        "not_interested",
        "follow",
        "unfollow",
        "impression",
        "click",
        "hide",
        "unhide",
        "replay",
    ]

    @model_validator(mode="after")
    def valid(self):
        if self.kind == "impression" and self.position is None:
            raise ValueError("Position required")
        if self.seconds and self.kind not in (
            "watch",
            "progress",
            "skip",
            "completion",
            "pause",
        ):
            raise ValueError("Unexpected seconds")
        return self


class Batch(Input):
    events: list[Event] = Field(min_length=1, max_length=100)


class Preferences(Input):
    categories: list[str] = Field(max_length=10)


class Close(Input):
    session_id: str = Field(max_length=96)


def own(table, uid):
    return select(table).where(table.c.uid == uid)


def rows(db, q):
    return [dict(x) for x in db.execute(q).mappings()]


def active(db, uid):
    return db.scalar(
        select(t.sessions.c.id)
        .where(t.sessions.c.uid == uid, t.sessions.c.ended.is_(None))
        .order_by(t.sessions.c.created.desc())
    )


def lock(db, uid):
    if not db.execute(
        update(t.users).where(t.users.c.id == uid).values(rev=t.users.c.rev)
    ).rowcount:
        raise HTTPException(401, "Missing account")


def bump(db, uid):
    return db.scalar(
        update(t.users)
        .where(t.users.c.id == uid)
        .values(rev=t.users.c.rev + 1)
        .returning(t.users.c.rev)
    )


def add(db, uid, sid, kind, client, data, video=None):
    db.execute(
        t.events.insert().values(
            uid=uid,
            sid=sid,
            kind=kind,
            client_id=client,
            video_id=video,
            seq=bump(db, uid),
            data=data,
        )
    )


def start(db, uid):
    sid = active(db, uid)
    if not sid:
        sid = t.key()
        db.execute(t.sessions.insert().values(id=sid, uid=uid))
        add(db, uid, sid, "session_start", "session:" + sid, {})
    return sid


@router.post("/sessions/start")
def begin(db=DB, u=User) -> dict:
    lock(db, u.id)
    return {"session_id": start(db, u.id)}


@router.get("/sessions/current")
def session(db=DB, u=User) -> dict:
    return {"session_id": active(db, u.id)}


@router.post("/sessions/end")
def end(body: Close, db=DB, u=User) -> dict:
    lock(db, u.id)
    if active(db, u.id) != body.session_id:
        raise HTTPException(404, "No matching active session")
    db.execute(
        update(t.sessions)
        .where(t.sessions.c.id == body.session_id)
        .values(ended=t.now())
    )
    add(db, u.id, body.session_id, "session_end", "end:" + body.session_id, {})
    return {"ended": True}


def apply(db, uid, items):
    lock(db, uid)
    accepted = []
    for item in items:
        v = item.video_id
        kind = "progress" if item.kind == "watch" else item.kind
        data = dict(seconds=item.seconds, position=item.position)
        old = db.execute(
            own(t.events, uid).where(t.events.c.client_id == item.event_id)
        ).first()
        if old:
            if (old.video_id, old.kind, old.data) != (v, kind, data):
                raise HTTPException(409, "Conflicting event ID")
            continue
        meta = db.execute(select(t.videos).where(t.videos.c.id == v)).first()
        if not meta:
            raise HTTPException(404, "Unknown video")
        if (
            item.seconds > meta.duration
            or kind == "completion"
            and item.seconds < 0.9 * meta.duration
        ):
            raise HTTPException(422, "Invalid watch duration")
        sid = start(db, uid)
        add(db, uid, sid, kind, item.event_id, data, v)
        base = dict(uid=uid, video_id=v)
        if kind in ("like", "unlike", "dislike"):
            db.execute(delete(t.votes).filter_by(**base))
            if kind != "unlike":
                db.execute(t.votes.insert().values(**base, kind=kind))
        if kind == "save":
            db.execute(delete(t.saved).filter_by(**base))
            db.execute(t.saved.insert().values(**base))
        if kind in ("follow", "unfollow"):
            link = dict(uid=uid, creator_id=meta.creator_id)
            db.execute(delete(t.follows).filter_by(**link))
            if kind == "follow":
                db.execute(t.follows.insert().values(**link))
        if kind == "impression":
            db.execute(
                t.impressions.insert().values(**base, sid=sid, position=item.position)
            )
        if kind in ("progress", "completion", "skip", "pause", "play", "replay"):
            match = dict(**base, sid=sid)
            prior = db.scalar(select(t.watch.c.seconds).filter_by(**match)) or 0
            db.execute(delete(t.watch).filter_by(**match))
            db.execute(
                t.watch.insert().values(**match, seconds=max(prior, item.seconds))
            )
        accepted.append(item.event_id)
    return {
        "accepted": accepted,
        "duplicates": len(items) - len(accepted),
        "session_id": active(db, uid),
    }


@router.post("/events")
def event(body: Event, db=DB, u=User) -> dict:
    return apply(db, u.id, [body])


@router.post("/events/batch")
def batch(body: Batch, db=DB, u=User) -> dict:
    return apply(db, u.id, body.events)


def action(kind):
    def submit(body: Action, db=DB, u=User) -> dict:
        try:
            item = Event(kind=kind.replace("-", "_"), **body.model_dump())
        except ValueError:
            raise HTTPException(422, "Invalid event fields")
        return apply(db, u.id, [item])

    router.add_api_route(
        "/interactions/" + kind, submit, methods=["POST"], name="record_" + kind
    )


for kind in "like dislike save share skip watch not-interested follow unfollow".split():
    action(kind)


@router.get("/users/me/preferences")
def preferences(db=DB, u=User) -> Preferences:
    return db.scalar(select(t.prefs.c.data).where(t.prefs.c.uid == u.id))


@router.put("/users/me/preferences")
def set_preferences(body: Preferences, db=DB, u=User) -> Preferences:
    if len(set(body.categories)) != len(body.categories) or set(body.categories) - set(
        db.scalars(select(t.cats.c.id))
    ):
        raise HTTPException(422, "Use unique catalogue categories")
    bump(db, u.id)
    db.execute(
        update(t.prefs).where(t.prefs.c.uid == u.id).values(data=body.model_dump())
    )
    return body


@router.get("/users/me/history")
def history(
    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db=DB, u=User
) -> list[dict]:
    return rows(
        db,
        own(t.events, u.id).order_by(t.events.c.seq.desc()).limit(limit).offset(offset),
    )


@router.get("/users/me/export")
def export(db=DB, u=User) -> dict:
    from .media_schema import tables

    return {
        **{table.name: rows(db, own(table, u.id)) for table in tables},
        "account": me(db, u),
        **{
            table.name: rows(db, own(table, u.id))
            for table in t.M.sorted_tables
            if "uid" in table.c and table is not t.tokens
        },
    }


@router.get("/analytics/me")
@router.get("/analytics/interests")
@router.get("/analytics/categories")
@router.get("/analytics/watch-time")
@router.get("/analytics/recommendation-quality")
@router.get("/users/me/interests")
def analytics(request: Request, db=DB, u=User) -> dict:
    state = request.app.state.ml.profile(db, u.id)[0]
    a = state["analytics"]
    path = request.url.path.split("/")[-1]
    if path == "watch-time":
        return {"seconds": a["watch_seconds"], "views": a["views"]}
    if path == "recommendation-quality":
        return {
            "logged_impressions": a["impressions"],
            "matched_clicks": a["clicks"],
            "ctr": a["ctr"] if a["impressions"] else None,
        }
    if path == "interests":
        return {k: state[k] for k in ("session", "short", "long", "dynamic", "shift")}
    if path == "categories":
        return state["dynamic"]
    return a
