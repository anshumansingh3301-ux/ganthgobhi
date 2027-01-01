import json
from datetime import timedelta
from threading import Thread
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select

from src.evaluation.controls6 import read
from src.evaluation.lab6 import bandits
from src.evaluation.phase6 import compare

from . import schema as t
from .activity import bump, own, rows
from .auth import DB, Admin, Input, User
from .config import HOME, MODES, V1

router = APIRouter(prefix=V1)
Limit = Query(20, ge=1, le=100)
Offset = Query(0, ge=0, le=1000000)


def page(db, table, limit, offset):
    return rows(db, select(table).order_by(table.c.id).limit(limit).offset(offset))


def find(db, table, id):
    item = db.execute(select(table).where(table.c.id == id)).mappings().first()
    if not item:
        raise HTTPException(404, "Resource not found")
    return dict(item)


@router.get("/videos", tags=["Catalogue"])
def videos(limit: int = Limit, offset: int = Offset, db=DB) -> list[dict]:
    return [dict(r, playable=False) for r in page(db, t.videos, limit, offset)]


@router.get("/videos/{video_id}", tags=["Catalogue"])
def video(video_id: str, db=DB) -> dict:
    return dict(find(db, t.videos, video_id), playable=False)


@router.get("/videos/{video_id}/similar", tags=["Catalogue"])
def similar(video_id: str, request: Request, limit: int = Limit, u=User) -> list[dict]:
    return request.app.state.ml.search(video_id, limit, True)


@router.get("/categories", tags=["Catalogue"])
def categories(db=DB) -> list[dict]:
    return page(db, t.cats, 100, 0)


@router.get("/creators", tags=["Catalogue"])
def creators(limit: int = Limit, offset: int = Offset, db=DB) -> list[dict]:
    return page(db, t.creators, limit, offset)


@router.get("/creators/{creator_id}", tags=["Catalogue"])
def creator(creator_id: str, db=DB) -> dict:
    return find(db, t.creators, creator_id)


@router.get("/search", tags=["Search"])
@router.get("/search/semantic", tags=["Search"])
@router.get("/search/suggestions", tags=["Search"])
def search(
    request: Request,
    q: str = Query(min_length=1, max_length=160),
    multilingual: bool = False,
    limit: int = Limit,
    db=DB,
    u=User,
) -> list[dict]:
    q = q.strip()
    if not q:
        raise HTTPException(422, "Empty query")
    if request.url.path.endswith("/semantic"):
        records = request.app.state.ml.search(q, limit, multilingual=multilingual)
    else:
        table = t.videos
        stmt = (
            select(table.c.id, table.c.title, table.c.category)
            .where(
                table.c.title.icontains(q, autoescape=True)
                | table.c.category.icontains(q, autoescape=True)
            )
            .order_by(table.c.id)
            .limit(limit)
        )
        records = [dict(x, playable=False) for x in rows(db, stmt)]
    if not request.url.path.endswith("/suggestions"):
        db.execute(t.searches.insert().values(uid=u.id, query=q))
    return records


@router.get("/search/history", tags=["Search"])
def searches(limit: int = Limit, offset: int = Offset, db=DB, u=User) -> list[dict]:
    return rows(
        db,
        own(t.searches, u.id)
        .order_by(t.searches.c.created.desc())
        .limit(limit)
        .offset(offset),
    )


@router.delete("/search/history", tags=["Search"])
def clear(request: Request, db=DB, u=User) -> dict:
    bump(db, u.id)
    db.execute(delete(t.searches).where(t.searches.c.uid == u.id))
    request.app.state.ml.invalidate(u.id)
    return {"cleared": True}


class Item(BaseModel):
    video_id: str
    title: str
    creator_id: str
    category: str
    duration: int
    ranking_score: float
    reason: str
    playable: Literal[False]
    contributions: dict[str, float]


class Feed(BaseModel):
    request_id: str
    model: str
    version: str
    items: list[Item]
    next_cursor: str | None


def route(mode):
    def recommend(
        request: Request,
        model: str | None = Query(None, max_length=32),
        limit: int = Query(10, ge=1, le=50),
        cursor: str | None = Query(None, pattern=r"^[0-9a-f]{32}[.][0-9]{1,2}$"),
        db=DB,
        u=User,
    ) -> Feed:
        ml = request.app.state.ml
        name = mode or model or ml.default
        if name not in MODES or (mode and model and mode != model):
            raise HTTPException(422, "Unknown or conflicting model")
        version = name + "-v1"
        if cursor:
            rid, pos = cursor.split(".")
            offset = int(pos)
            row = db.execute(
                own(t.results, u.id).where(
                    t.results.c.id == rid,
                    t.results.c.version == version,
                    t.results.c.rev == u.rev,
                    t.results.c.created > t.now() - timedelta(minutes=10),
                )
            ).first()
            if not row:
                raise HTTPException(
                    409, "Feed expired or changed. Restart without cursor."
                )
            items = row.data["items"]
        else:
            offset = 0
            items = ml.feed(db, u, name)
            previous = db.execute(
                own(t.results, u.id)
                .where(
                    t.results.c.version == version,
                    t.results.c.rev == u.rev,
                    t.results.c.created > t.now() - timedelta(seconds=60),
                )
                .order_by(t.results.c.created.desc())
                .limit(1)
            ).first()
            if previous and previous.data["items"] == items:
                rid = previous.id
            else:
                rid = t.key()
                db.execute(
                    t.results.insert().values(
                        id=rid,
                        uid=u.id,
                        version=version,
                        rev=u.rev,
                        data={"items": items},
                    )
                )
                stale = (
                    select(t.results.c.id)
                    .where(t.results.c.uid == u.id)
                    .order_by(t.results.c.created.desc())
                    .offset(25)
                )
                db.execute(
                    delete(t.results).where(
                        t.results.c.uid == u.id, t.results.c.id.in_(stale)
                    )
                )
        end = offset + limit
        return Feed(
            request_id=request.state.rid,
            model=name,
            version=version,
            items=items[offset:end],
            next_cursor=f"{rid}.{end}" if end < len(items) else None,
        )

    return recommend


for suffix, mode in {
    "feed": None,
    "trending": "trending",
    "discover": "discovery",
    "balanced": "balanced",
    "semantic": "semantic",
    "session": "session",
}.items():
    router.add_api_route(
        "/recommendations/" + suffix,
        route(mode),
        methods=["GET"],
        name="recommend_" + suffix,
        tags=["Recommendations"],
        description="Authenticated snapshot. Scores are uncalibrated. Follow next_cursor with identical model. Models: "
        + ", ".join(MODES),
    )


@router.get("/recommendations/{video_id}/explain", tags=["Recommendations"])
def explain(video_id: str, db=DB, u=User) -> dict:
    for row in db.execute(
        own(t.results, u.id)
        .where(t.results.c.rev == u.rev)
        .order_by(t.results.c.created.desc())
        .limit(25)
    ):
        for item in row.data["items"]:
            if item["video_id"] == video_id:
                return dict(item, version=row.version)
    raise HTTPException(404, "No matching recent ranking for this profile")


@router.get("/models", tags=["Research"])
def models(db=DB, u=User) -> list[dict]:
    return page(db, t.versions, 100, 0)


@router.get("/models/active", tags=["Research"])
def current_model(request: Request, u=User) -> dict:
    return {"model": request.app.state.ml.default, "scope": "process"}


@router.get("/models/performance", tags=["Research"])
def performance(u=User) -> dict:
    return {
        "benchmark": "phase6 synthetic quarter",
        "rows": read("evaluation").to_dict("records"),
    }


@router.get("/experiments", tags=["Research"])
def experiments(u=User) -> dict:
    return {"offline": read("ab").to_dict("records")}


class Experiment(Input):
    control: str = "optimized"
    seed: int = Field(603, ge=0, le=2147483647)


@router.post("/experiments/compare", tags=["Research"])
def comparison(body: Experiment, request: Request, u=User) -> list[dict]:
    with request.app.state.ml.slot():
        df = read("user_metrics")
        if body.control not in set(df.model):
            raise HTTPException(422, "Invalid control")
        return compare(df, body.control, seed=body.seed).to_dict("records")


@router.post("/experiments/simulate", tags=["Research"])
def simulate(body: Experiment, request: Request, u=User) -> list[dict]:
    with request.app.state.ml.slot():
        return bandits(3, body.seed).to_dict("records")


@router.get("/admin/statistics", tags=["Administration"])
def stats(db=DB, u=Admin) -> dict:
    return {
        a.name: db.scalar(select(func.count()).select_from(a))
        for a in (t.users, t.videos, t.events, t.sessions)
    }


@router.get("/admin/model-status", tags=["Administration"])
def status(request: Request, u=Admin) -> dict:
    m = request.app.state.ml
    return dict(
        training=m.jobs,
        active=m.default,
        loaded=m.snapshot is not None,
        cache_hits=m.hits,
    )


class Activation(Input):
    model: str


@router.post("/admin/models/activate", tags=["Administration"])
def activate(body: Activation, request: Request, u=Admin) -> dict:
    if body.model not in MODES:
        raise HTTPException(422, "Unknown model")
    m = request.app.state.ml
    with m.slot():
        m.default = body.model
        m.cache.clear()
    return {"active": body.model, "scope": "process only"}


def fit_candidate(m):
    from threadpoolctl import threadpool_limits

    from src.evaluation.phase6 import CFG, Model, inputs, training

    try:
        m.jobs = "training"
        cfg = json.loads(CFG.read_text())
        with threadpool_limits(1):
            x, y, groups, audit = training(
                *inputs(), cfg["labels"], cfg["unknown_per_query"]
            )
            model = Model().fit(x, y, groups, cfg["trees"], cfg["labels"])
        directory = HOME / "candidates" / t.key()
        directory.mkdir(parents=True)
        model.save(directory / "rank6")
        (directory / "audit.json").write_text(json.dumps(audit))
        m.jobs = "candidate_saved"
    except Exception:
        m.jobs = "failed"


@router.post("/admin/models/retrain", status_code=202, tags=["Administration"])
def retrain(request: Request, u=Admin) -> dict:
    m = request.app.state.ml
    with m.slot():
        if m.jobs in ("queued", "training"):
            raise HTTPException(409, "Training active")
        m.jobs = "queued"
        Thread(target=fit_candidate, args=(m,), daemon=False).start()
    return {"status": "queued", "scope": "synthetic candidate only"}
