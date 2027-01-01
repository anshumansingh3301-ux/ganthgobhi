import json
import platform
import time
from typing import Literal

import psutil
from fastapi import APIRouter, HTTPException, Request
from pydantic import Field
from sqlalchemy import delete
from threadpoolctl import threadpool_limits

from src.evaluation.controls6 import read

from .activity import own, rows
from .auth import DB, Admin, Input, User
from .config import MODES, V1
from .media_schema import presets

router = APIRouter(prefix=V1, tags=["Research"])


class Experiment(Input):
    model: str = "custom"
    weights: list[float] = Field(min_length=6, max_length=6)
    pool: Literal[50, 100, 200, 500] = 200
    diversity: float = Field(0, ge=0, le=1)
    exploration: float = Field(0, ge=0, le=1)
    freshness: float = Field(0, ge=0, le=1)
    session: float = Field(0, ge=0, le=1)


@router.get("/lab/presets")
def saved(db=DB, u=User) -> list[dict]:
    return rows(db, own(presets, u.id).order_by(presets.c.created.desc()))


@router.post("/lab/presets")
def save(body: Experiment, db=DB, u=User) -> dict:
    if len(saved(db, u)) >= 30:
        raise HTTPException(409, "Remove an old preset first")
    db.execute(presets.insert().values(uid=u.id, data=body.model_dump()))
    return {"saved": True}


@router.delete("/lab/presets/{pid}")
def remove(pid: str, db=DB, u=User) -> dict:
    db.execute(delete(presets).where(presets.c.id == pid, presets.c.uid == u.id))
    return {"deleted": True}


@router.post("/lab/rank")
def run(body: Experiment, request: Request, db=DB, u=User) -> dict:
    if (
        body.model not in (*MODES, "custom", "user", "item", "als")
        or min(body.weights) < 0
        or max(body.weights) > 100
        or not sum(body.weights)
    ):
        raise HTTPException(
            422, "Use a supported model and at least one nonzero weight"
        )
    m = request.app.state.ml
    with m.slot(), threadpool_limits(1):
        state, recent = m.profile(db, u.id)
        m.load()

        def rank(mode, config):
            start = time.perf_counter()
            items = m.rank(state, recent, mode, config)[:10]
            ms = 1000 * (time.perf_counter() - start)
            pairs = [
                a["category"] != b["category"]
                for i, a in enumerate(items)
                for b in items[:i]
            ]
            return dict(
                items=items,
                latency=ms,
                diversity=sum(pairs) / len(pairs) if pairs else None,
                model=mode,
            )

        return {
            "current": rank(m.default, None),
            "experiment": rank(body.model, body),
            "settings": body.model_dump(),
        }


@router.post("/lab/scenario")
def scenario(request: Request, name: str, u=User) -> dict:
    from src.evaluation.lab6 import timeline

    if name == "Cold start":
        return {"rows": read("cold").to_dict("records")}
    if name in ("Discovery vs relevance", "Model comparison"):
        return {
            "rows": read("evaluation").to_dict("records"),
            "comparison": read("ab").to_dict("records"),
        }
    with request.app.state.ml.slot(), threadpool_limits(1):
        df = timeline(include_titles=True)
        return {"rows": json.loads(df[df.scenario == name].to_json(orient="records"))}


@router.get("/admin/hardware")
def hardware(u=Admin) -> dict:
    return {
        "platform": platform.system(),
        "cores": psutil.cpu_count(),
        "memory_gb": round(psutil.virtual_memory().total / 2**30, 1),
        "available_gb": round(psutil.virtual_memory().available / 2**30, 1),
    }
