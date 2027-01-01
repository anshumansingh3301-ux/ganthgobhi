"""Single-worker inference. Shared matrices, request-local histories and bounded caches."""

import csv
import json
import time
from collections import OrderedDict
from contextlib import contextmanager
from copy import copy
from threading import RLock

import numpy as np
from fastapi import HTTPException
from sqlalchemy import select
from threadpoolctl import threadpool_limits

from src.behaviour.features import Accumulator
from src.behaviour.observations import live_history, observations
from src.behaviour.ranker import PREVIOUS, Settings, selected
from src.evaluation.phase6 import CFG, MODEL, START, Model, Snapshot, inputs

from . import schema as t
from .activity import active, own
from .catalogue import Catalogue, PrivateIndex
from .config import ROOT


def remember(cache, k, v, n):
    cache[k] = v
    cache.move_to_end(k)
    while len(cache) > n:
        cache.popitem(last=False)


class Serving:
    def __init__(self):
        self.guard = RLock()
        self.language_lock = RLock()
        self.snapshot = None
        self.model = None
        self.default = "optimized"
        self.jobs = "idle"
        self.cache = OrderedDict()
        self.profiles = OrderedDict()
        self.hits = 0
        self.query_vectors = OrderedDict()
        self.policy = selected()
        self.pool = json.loads(CFG.read_text())["pool"]
        with (ROOT / "data/synthetic/synthetic_videos.csv").open(
            encoding="utf-8-sig"
        ) as f:
            self.catalog = Catalogue(
                "simulator",
                tuple(
                    dict(r, duration=int(r["duration_seconds"]), playable=False)
                    for r in csv.DictReader(f)
                ),
            ).metadata()
        self.private_index = PrivateIndex()

    @contextmanager
    def slot(self):
        if not self.guard.acquire(timeout=40):
            raise HTTPException(503, "Inference busy")
        try:
            yield
        finally:
            self.guard.release()

    def load(self):
        if self.snapshot is None:
            with threadpool_limits(1):
                self.snapshot = Snapshot(*inputs(), START)
        return self.snapshot

    def invalidate(self, uid):
        with self.slot():
            self.profiles.pop(uid, None)
            for k in list(self.cache):
                if k[0] == uid:
                    self.cache.pop(k)

    def profile(self, db, uid):
        with self.slot():
            prefs = db.scalar(select(t.prefs.c.data).where(t.prefs.c.uid == uid))
            if prefs is None:
                raise HTTPException(401, "Missing account")
            last, acc = self.profiles.get(uid, (0, Accumulator(self.catalog)))
            acc.prefs = prefs["categories"]
            for row in db.execute(
                own(t.events, uid).where(t.events.c.seq > last).order_by(t.events.c.seq)
            ):
                stamp = (
                    row.created
                    if row.created.tzinfo
                    else row.created.replace(tzinfo=t.timezone.utc)
                ).timestamp()
                if stamp < acc.last:
                    raise HTTPException(409, "Events out of order")
                acc.add(
                    dict(
                        kind=row.kind,
                        vid=row.video_id,
                        sid=row.sid,
                        ts=stamp,
                        **row.data,
                    )
                )
                last = row.seq
            if len(acc.times) < 128 and len(acc.states) + len(acc.exposures) < 10000:
                remember(self.profiles, uid, (last, acc), 64)
            else:
                self.profiles.pop(uid, None)
            return acc.value(time.time(), active(db, uid), self.policy), observations(
                acc
            )

    def search(self, q, n, similar=False, multilingual=False):
        with self.slot():
            s = self.load()
        with self.language_lock:
            if multilingual:
                from src.recommendation.embeddings import Encoder, vectors

                if not hasattr(self, "multi"):
                    self.multi = Encoder("multi")
                if not hasattr(self, "mx"):
                    self.mx = vectors(s.v, "multi", "full", self.multi)[0]
                frame = s.r.f.sem.table(self.mx @ self.multi.encode([q])[0], n)
            elif similar:
                if q not in s.ids:
                    raise HTTPException(404, "Unknown video")
                frame = s.r.f.sem.get_semantically_similar_videos(q, n)
            else:
                from hashlib import sha256

                from src.recommendation.embeddings import Encoder

                sem = s.r.f.sem
                # Only a query digest and vector over the shared synthetic catalogue.
                key = sha256(q.encode()).digest()
                cached = self.query_vectors.get(key)
                if cached and time.monotonic() - cached[0] < 30:
                    vector = cached[1]
                else:
                    sem.encoder = sem.encoder or Encoder(sem.key)
                    vector = sem.encoder.encode([q])[0]
                    remember(self.query_vectors, key, (time.monotonic(), vector), 32)
                frame = sem.table(sem.x @ vector, n)
            return frame.assign(playable=False).to_dict("records")

    def feed(self, db, u, mode):
        with self.slot():
            k = (u.id, u.rev, mode + "-v1", self.pool)
            if k in self.cache and time.monotonic() - self.cache[k][0] < 60:
                self.hits += 1
                return self.cache[k][1]
            state, recent = self.profile(db, u.id)
            with threadpool_limits(1):
                result = self.rank(state, recent, mode)
            remember(self.cache, k, (time.monotonic(), result), 128)
            return result

    def rank(self, state, recent, mode, config=None):
        s = copy(self.load())
        r = s.r
        signals = r.signals(state)
        dynamic = r.score(state, signals, "session" if mode == "session" else "dynamic")
        valid = np.flatnonzero(np.isfinite(dynamic))
        if not len(valid):
            return []

        def order(v):
            return valid[np.argsort(-v[valid], kind="stable")]

        def item(j, score, why, parts=None):
            return {
                "video_id": s.ids[j],
                "title": s.v.title.iat[j],
                "category": r.cat[j],
                "creator_id": r.creator[j],
                "duration": int(s.duration[j]),
                "playable": False,
                "ranking_score": float(score),
                "reason": why,
                "contributions": parts or {},
            }

        keys = ["semantic", "text", "item", "user", "als", "popular"]
        raw = np.column_stack([signals.get(k, np.zeros(len(s.ids))) for k in keys])
        # Fold declared category preferences into the cold popularity channel.
        if state["dynamic"]:
            raw[:, 5] += 0.18 * np.array([state["dynamic"].get(c, 0) for c in r.cat])
        ranks = np.zeros_like(raw, dtype=int)
        for i, col in enumerate(raw.T):
            top = order(col)
            top = top[col[top] > 0][:500]
            ranks[top, i] = np.arange(1, len(top) + 1)
        if mode in ("custom", "user", "item", "als"):
            from src.recommendation.neural_fusion import Six

            weights = np.array(config.weights, dtype=float)
            if mode != "custom":
                weights = np.eye(6)[{"user": 3, "item": 2, "als": 4}[mode]]
            if not (ranks[valid][:, weights > 0] > 0).any():
                weights = np.array([0, 0, 0, 0, 0, 1.0])
            cfg = Six(
                weights=tuple(weights),
                pool=config.pool,
                penalty=config.diversity,
                explore=config.exploration,
            )
            session = np.array([state["session"].get(c, 0) for c in r.cat])
            raw[:, 5] = (1 - config.freshness) * raw[
                :, 5
            ] + config.freshness * r.h.newness
            raw[:, 5] += config.session * session
            top = order(raw[:, 5])[: config.pool]
            ranks[:, 5] = 0
            ranks[top, 5] = np.arange(1, len(top) + 1)
            entries = r.f.rank(
                (valid, ranks[valid], raw[valid], len(state["video"])), cfg, True
            )
            return [
                item(
                    s.ids.get_loc(a["video_id"]),
                    a["score"],
                    "Strongest signal: "
                    + max(a["contributions"], key=a["contributions"].get),
                    dict(a["contributions"], rerank=a["adjustment"]),
                )
                for a in entries
            ]
        if mode in ("optimized", "rrf", "semantic"):
            idx = valid[(ranks[valid] > 0).any(axis=1)]
            if not len(idx):
                return []
            n = len(state["video"])
            if mode == "semantic":
                entries = r.f.rank((idx, ranks[idx], raw[idx], n), r.six, True)
            else:
                entries = r.h.fuse(
                    (idx, ranks[idx, 1:], raw[idx, 1:], n),
                    Settings(**PREVIOUS[mode]),
                    50,
                    True,
                )
            return [
                item(
                    s.ids.get_loc(a["video_id"]),
                    a["score"],
                    "Strongest weighted signal: "
                    + max(a["contributions"], key=a["contributions"].get),
                    a["contributions"],
                )
                for a in entries
            ]
        if mode in ("content", "collaborative", "behaviour", "trending", "session"):
            score = {
                "content": raw[:, 1],
                "collaborative": raw[:, 2:5].sum(1),
                "behaviour": dynamic,
                "session": dynamic,
                "trending": signals["popular"] + 0.08 * r.h.newness,
            }[mode]
            why = {
                "content": "TF-IDF similarity",
                "collaborative": "Item, user and ALS signals",
                "behaviour": "Dynamic profile and popularity",
                "session": "Session profile and popularity",
                "trending": "Historical popularity and freshness",
            }[mode]
            if score[valid].max() <= 0:
                score = raw[:, 5]
                why = "Popularity and preference fallback"
            return [item(j, score[j], why) for j in order(score)[:50]]
        s.hist = {"NEW": live_history(s.ids, recent, time.time())}
        from itertools import zip_longest

        from src.recommendation.hybrid import reciprocal

        rr = Settings(**PREVIOUS["rrf"])
        fusion = reciprocal(
            np.where(ranks[:, 1:] <= rr.pool, ranks[:, 1:], 0)
        ) @ np.array(rr.w)
        sources = [order(dynamic), order(fusion)] + [
            order(c) for c in raw.T if c[valid].max() > 0
        ]
        idx = np.array(
            list(
                dict.fromkeys(
                    j for group in zip_longest(*sources) for j in group if j is not None
                )
            )[: self.pool]
        )
        x = s.features("NEW", (idx, raw[idx], fusion[idx], {}))
        if self.model is None:
            self.model = Model.load(MODEL)
        pred = self.model.score(x)
        ids, w, *_ = s.history("NEW")
        choice, final = s.adjusted(idx, pred, mode, s.cat[ids[w > 0]])
        out = []
        for j, score in zip(choice, final):
            parts = self.model.explain(x, j)
            parts["rerank"] = float(score - pred[j])
            out.append(
                item(
                    idx[j],
                    score,
                    "Largest absolute feature: "
                    + max(
                        (k for k in parts if k != "intercept"),
                        key=lambda key: abs(parts[key]),
                    ),
                    parts,
                )
            )
        return out
