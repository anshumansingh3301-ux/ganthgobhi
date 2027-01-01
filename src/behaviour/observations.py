"""Training and serving contract: one interaction, optional measured viewing."""

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np


def engagement(pct, liked, shared, skipped, disliked):
    """Shared signed training weight. Missing progress contributes no watch bonus."""
    positive = (
        np.nan_to_num(np.asarray(pct, float)) / 100
        + 0.5 * np.asarray(liked)
        + 0.4 * np.asarray(shared)
    )
    return np.where(disliked, -1.0, np.where(skipped, -0.25, positive))


def history_arrays(ids, days, pct, liked, shared, skipped, disliked):
    pct = np.asarray(pct, float)
    return (
        np.asarray(ids, int),
        engagement(pct, liked, shared, skipped, disliked),
        np.maximum(0.0, np.asarray(days, float)),
        pct,
        np.asarray(skipped, bool),
    )


def rates(pct, skipped) -> tuple[float, float]:
    viewed = np.isfinite(pct) | skipped.astype(bool)
    if not viewed.any():
        return 0.0, 0.0
    return float((pct[viewed] >= 90).mean()), float(skipped[viewed].mean())


@dataclass
class Observation:
    vid: str
    stamp: float
    pct: float = np.nan
    liked: bool = False
    shared: bool = False
    skipped: bool = False
    disliked: bool = False


def observations(acc) -> list[Observation]:
    """Fold cumulative counters per session. Current votes and shares count once."""
    rows = {}
    for (sid, vid), state in acc.states.items():
        if not (state["seconds"] or state["skipped"]):
            continue
        pct = min(100.0, 100 * state["seconds"] / acc.catalog[vid][2])
        rows[sid, vid] = Observation(vid, state["stamp"], pct, skipped=state["skipped"])
    for (_, kind), (event, _) in acc.signals.items():
        if kind not in ("like", "dislike", "share"):
            continue
        vid, stamp = event["vid"], event["ts"]
        row = rows.setdefault((event["sid"], vid), Observation(vid, stamp))
        row.stamp = max(row.stamp, stamp)
        setattr(row, kind + "d", True)
    return sorted(rows.values(), key=lambda r: r.stamp)


def live_history(index, rows: Iterable[Observation], now: float):
    data = list(rows)
    return history_arrays(
        [index.get_loc(r.vid) for r in data],
        [(now - r.stamp) / 86400 for r in data],
        *(
            [getattr(r, k) for r in data]
            for k in ("pct", "liked", "shared", "skipped", "disliked")
        ),
    )
