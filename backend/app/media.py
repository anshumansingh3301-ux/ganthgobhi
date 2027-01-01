import json
import re
import subprocess as sp
from datetime import timedelta
from typing import Literal
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import Field, ValidationError
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy import delete, select, update

from src.behaviour.coverage import Coverage
from src.recommendation.embeddings import Encoder

from . import auth
from . import schema as t
from .activity import lock, own, rows
from .auth import DB, Input, User
from .catalogue import Catalogue, rank_private
from .config import HOME, V1
from .media_schema import history, media

router = APIRouter(prefix=V1 + "/media", tags=["Private video"])
LIMIT = 256 * 1024**2


class Meta(Input):
    title: str = Field(min_length=1, max_length=140)
    description: str = Field(default="", max_length=800)
    tags: str = Field(default="", max_length=180)
    creator_id: str = Field(default="You", max_length=80)
    category: str = Field(max_length=60)


class Playback(Input):
    kind: Literal[
        "skip",
        "progress",
        "ended",
        "play",
        "pause",
        "seek",
        "like",
        "dislike",
        "save",
        "hide",
        "share",
        "show",
    ]
    position: float = Field(0, ge=0)
    seconds: float = Field(0, ge=0, le=30)
    rate: float | None = Field(None, ge=0.0625, le=16)
    span: tuple[float, float] | None = None
    seek_from: float | None = Field(None, ge=0)
    event_id: str = Field(default_factory=t.key, pattern="^[a-f0-9-]{32,36}$")


def paths(request, mid):
    root = getattr(request.app.state, "media_dir", HOME / "media")
    if not re.fullmatch("[a-f0-9]{32}", mid):
        raise HTTPException(404, "Unknown media")
    return root / mid, root / (mid + ".jpg")


def inspect_video(path, poster, mime):
    with path.open("rb") as f:
        magic = f.read(12)
    fmt = "mov" if mime == "video/mp4" else "matroska"
    if (
        magic[4:8] != b"ftyp"
        if fmt == "mov"
        else not magic.startswith(bytes.fromhex("1a45dfa3"))
    ):
        raise HTTPException(422, "Container mismatch")
    args = ["-v", "error", "-protocol_whitelist", "file", "-f", fmt, "-i", str(path)]

    def run(exe, more):
        return sp.run(
            [exe, *args, *more],
            stdin=sp.DEVNULL,
            capture_output=True,
            timeout=35,
            check=True,
            creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
        ).stdout

    try:
        result = json.loads(
            run(
                "ffprobe",
                [
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height,codec_name:format=duration",
                    "-of",
                    "json",
                ],
            )
        )
        dur = float(result["format"]["duration"])
        video = result["streams"][0]
        if (
            not 0 < dur < 86400
            or video["width"] * video["height"] > 16777216
            or video["codec_name"]
            not in (["h264", "av1", "vp9"] if fmt == "mov" else ["vp8", "vp9", "av1"])
        ):
            raise ValueError()
        run(
            "ffmpeg",
            [
                "-ss",
                str(min(dur * 0.15, 2)),
                "-frames:v",
                "1",
                "-vf",
                "scale=640:-2",
                "-q:v",
                "3",
                str(poster),
            ],
        )
        if not poster.exists():
            raise ValueError()
        return dur
    except (sp.SubprocessError, ValueError, KeyError, IndexError, OSError):
        raise HTTPException(
            422, "Use a valid browser-compatible MP4 or WebM with a video track"
        )


@router.post("/import", status_code=201)
async def upload(request: Request, db=DB, u=User) -> dict:
    if db.scalar(
        select(t.assign.c.id).where(
            t.assign.c.uid == u.id, t.assign.c.experiment == "browser-demo"
        )
    ):
        raise HTTPException(403, "Create a personal account to import media")
    mime = request.headers.get("content-type")
    if mime not in ("video/mp4", "video/webm"):
        raise HTTPException(415, "MP4 or WebM required")
    try:
        meta = Meta.model_validate_json(
            unquote(request.headers.get("x-video-info", ""))
        )
    except ValidationError:
        raise HTTPException(422, "Invalid video metadata")
    if not db.scalar(select(t.cats.c.id).where(t.cats.c.id == meta.category)):
        raise HTTPException(422, "Choose a catalogue category")
    mid = t.key()
    path, poster = paths(request, mid)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok = False
    try:
        with path.open("xb") as f:
            async for block in request.stream():
                if f.tell() + len(block) > LIMIT:
                    raise HTTPException(413, "Maximum 256 MiB")
                await run_in_threadpool(f.write, block)
        duration = await run_in_threadpool(inspect_video, path, poster, mime)
        meta.creator_id = meta.creator_id.strip() or "You"
        data = dict(
            **meta.model_dump(),
            duration=duration,
            mime=mime,
            position=0,
            playable=True,
            video_id=mid,
        )
        db.execute(media.insert().values(id=mid, uid=u.id, data=data))
        ok = True
        return data
    finally:
        if not ok:
            path.unlink(missing_ok=True)
            poster.unlink(missing_ok=True)


def fetch(db, uid, mid):
    row = db.execute(own(media, uid).where(media.c.id == mid)).first()
    if not row:
        raise HTTPException(404, "Media unavailable")
    return row.data


@router.get("")
def listing(db=DB, u=User) -> list[dict]:
    return [
        a.data
        for a in db.execute(
            own(media, u.id).order_by(media.c.created.desc(), media.c.id)
        )
    ]


@router.get("/history")
def log(db=DB, u=User) -> list[dict]:
    return rows(db, own(history, u.id).order_by(history.c.created.desc()))


@router.delete("/history")
def forget(db=DB, u=User) -> dict:
    db.execute(delete(history).where(history.c.uid == u.id))
    for a in db.execute(own(media, u.id)):
        db.execute(
            update(media)
            .where(media.c.id == a.id)
            .values(data=dict(a.data, position=0))
        )
    return {"cleared": True}


@router.get("/{mid}/metrics")
def metrics(
    mid: str, days: int | None = Query(None, ge=1, le=3650), db=DB, u=User
) -> dict:
    duration = fetch(db, u.id, mid)["duration"]
    q = own(history, u.id).where(history.c.media_id == mid)
    if days is not None:
        q = q.where(history.c.created >= t.now() - timedelta(days=days))
    totals = Coverage()
    for row in db.execute(q.order_by(history.c.created, history.c.id)):
        totals.add(row.data, duration)
    return totals.result(duration)


@router.get("/recommendations")
def recommendations(
    request: Request,
    similar: str | None = Query(None, pattern="^[a-f0-9]{32}$"),
    diversity: float = Query(0.35, ge=0, le=1),
    limit: int = Query(50, ge=1, le=100),
    db=DB,
    u=User,
) -> list[dict]:
    """Rank authenticated, playable files only. No global user or item neighbours."""
    items = tuple(
        v
        for v in listing(db, u)
        if not v.get("hidden") and paths(request, v["video_id"])[0].is_file()
    )
    if similar and not any(v["video_id"] == similar for v in items):
        raise HTTPException(404, "Media unavailable")
    prefs = db.scalar(select(t.prefs.c.data).where(t.prefs.c.uid == u.id))
    events = db.execute(own(history, u.id).order_by(history.c.created, history.c.id))
    return rank_private(
        request.app.state.ml,
        u.id,
        Catalogue("private", items),
        events,
        prefs["categories"],
        diversity,
        limit,
        similar,
    )


@router.get("/retrieve")
def retrieve(
    request: Request,
    q: str = Query(max_length=180, min_length=1),
    method: Literal["content", "semantic"] = "content",
    db=DB,
    u=User,
) -> list[dict]:
    items = [v for v in listing(db, u) if not v.get("hidden")]
    if not items:
        return []
    documents = [
        " ".join(v[k] for k in ["title", "category", "description", "tags"])
        for v in items
    ] + [q]
    if method == "semantic":
        m = request.app.state.ml
        with m.language_lock:
            if not hasattr(m, "multi"):
                m.multi = Encoder("multi")
            x = m.multi.encode(documents)
            score = x[:-1] @ x[-1]
    else:
        x = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit_transform(
            documents
        )
        score = (x[:-1] @ x[-1].T).toarray().ravel()
    return sorted(
        [
            dict(v, ranking_score=float(z), reason="Metadata " + method + " similarity")
            for v, z in zip(items, score)
            if z > 0
        ],
        key=lambda v: -v["ranking_score"],
    )[:30]


@router.get("/{mid}/file")
@router.get("/{mid}/poster")
def asset(mid: str, request: Request, db=DB):
    if request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(403, "Local player only")
    raw = request.cookies.get("rm_stream", "")
    u = auth.identify(db, request.app.state.cfg, raw)
    data = fetch(db, u.id, mid)
    jpg = request.url.path.endswith("/poster")
    target = paths(request, mid)[int(jpg)]
    if not target.is_file():
        raise HTTPException(404, "Missing asset")
    return FileResponse(
        target,
        media_type="image/jpeg" if jpg else data["mime"],
        headers={
            "Cache-Control": "private, no-store",
            "Cross-Origin-Resource-Policy": "same-origin",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/{mid}/event")
def record(mid: str, body: Playback, db=DB, u=User) -> dict:
    lock(db, u.id)
    data = fetch(db, u.id, mid)
    payload = body.model_dump(mode="json", exclude_none=True)
    existing = db.execute(select(history).where(history.c.id == body.event_id)).first()
    if existing:
        if existing.uid != u.id or existing.media_id != mid or existing.data != payload:
            raise HTTPException(409, "Conflicting playback event")
        return {"duplicate": True}
    duration = data["duration"]
    if body.rate is not None:
        if body.kind not in ("play", "pause", "progress", "seek", "ended", "skip") or (
            body.kind == "seek"
        ) != (body.seek_from is not None):
            raise HTTPException(422, "Invalid timeline event")
        if body.seek_from is not None and body.seek_from > duration + 0.05:
            raise HTTPException(422, "Invalid seek origin")
        if body.span:
            a, b = body.span
            if (
                body.kind not in ("progress", "pause", "ended")
                or not 0 <= a < duration
                or not a < b <= duration + 0.05
                or abs(b - body.position) > 0.05
                or not body.seconds
                or abs((b - a) / body.rate - body.seconds) > 0.35
            ):
                raise HTTPException(422, "Invalid content interval")
        elif body.seconds:
            raise HTTPException(422, "Missing content interval")
    elif body.span is not None or body.seek_from is not None:
        raise HTTPException(422, "Missing playback rate")
    elif body.seconds and (
        body.kind not in ("progress", "pause", "seek", "ended", "play")
        or body.seconds > data["duration"] + 0.5
    ):
        raise HTTPException(422, "Invalid viewing delta")
    if body.position > data["duration"] + 0.5:
        raise HTTPException(422, "Invalid position")
    k = body.kind
    if k in ("progress", "pause", "play", "seek", "ended"):
        data["position"] = body.position
    elif k in ("like", "dislike"):
        data["vote"] = k
    elif k == "save":
        data["saved"] = not data.get("saved")
    elif k in ("hide", "show"):
        data["hidden"] = k == "hide"
    db.execute(
        history.insert().values(id=body.event_id, uid=u.id, media_id=mid, data=payload)
    )
    db.execute(update(media).where(media.c.id == mid).values(data=data))
    return data


@router.delete("/{mid}")
def remove(mid: str, request: Request, db=DB, u=User) -> dict:
    fetch(db, u.id, mid)
    db.execute(delete(media).where(media.c.id == mid))
    ml = request.app.state.ml
    with ml.language_lock:
        ml.private_index.cache.pop(u.id, None)
    request.state.cleanup = paths(request, mid)
    return {"deleted": True}
