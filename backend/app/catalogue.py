"""Common catalogue contract. Private indexes never enter the simulator or disk."""

import logging
import time
from collections import Counter, OrderedDict, defaultdict
from dataclasses import dataclass
from datetime import UTC
from hashlib import sha256
from typing import Literal

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from src.behaviour.coverage import Coverage
from src.recommendation.embeddings import Encoder

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Catalogue:
    source: Literal["private", "simulator"]
    items: tuple[dict, ...]

    def __post_init__(self):
        self_ids = {v["video_id"] for v in self.items}
        if len(self_ids) != len(self.items) or any(
            v["playable"] != (self.source == "private") for v in self.items
        ):
            raise ValueError("Inconsistent catalogue")

    def metadata(self) -> dict:
        return {
            v["video_id"]: (v["category"], v["creator_id"], float(v["duration"]))
            for v in self.items
        }

    def documents(self) -> list[str]:
        return [
            " | ".join(
                str(v.get(k, ""))
                for k in ("title", "category", "creator_id", "tags", "description")
            )
            for v in self.items
        ]


class PrivateIndex:
    """Bounded per-worker cache keyed by owner and ordered metadata, never by votes."""

    def __init__(self):
        self.cache = OrderedDict()

    def matrices(self, ml, uid: str, catalogue: Catalogue):
        if catalogue.source != "private":
            raise ValueError("Private metadata required")
        docs = catalogue.documents()
        key = sha256(repr(list(zip(catalogue.metadata(), docs))).encode()).digest()
        with ml.language_lock:
            old = self.cache.get(uid)
            if old and old[0] == key:
                self.cache.move_to_end(uid)
                return old[1:]
            lexical = TfidfVectorizer(
                analyzer="char_wb", ngram_range=(2, 4), dtype=np.float32
            ).fit_transform(docs)
            try:
                if not hasattr(ml, "multi"):
                    ml.multi = Encoder("multi")
                dense = ml.multi.encode(docs)
            except (OSError, RuntimeError, ImportError, ValueError):
                log.warning("Private encoder unavailable. Using TF-IDF only.")
                return lexical, None
            self.cache[uid] = (key, lexical, dense)
            self.cache.move_to_end(uid)
            while len(self.cache) > 8:
                self.cache.popitem(last=False)
            return lexical, dense


def feedback(items: tuple[dict, ...], events, now: float):
    """Playback seconds are deltas from the player. Seeking alone is never viewing."""
    watched, skips = defaultdict(Coverage), Counter()
    durations = {v["video_id"]: v["duration"] for v in items}
    stamps = {}
    votes = {}
    for e in events:
        k = e.data["kind"]
        mid = e.media_id
        if mid not in durations:
            continue
        watched[mid].add(e.data, durations[mid])
        if k == "skip":
            skips[mid] += 1
        elif k not in ("like", "dislike", "save") and not e.data.get("seconds", 0):
            continue
        elif k in ("like", "dislike"):
            if votes.get(mid) == k:
                continue
            votes[mid] = k
        stamps[mid] = (
            e.created if e.created.tzinfo else e.created.replace(tzinfo=UTC)
        ).timestamp()
    weights, penalty = [], []
    for v in items:
        mid = v["video_id"]
        ratio = watched[mid].result(v["duration"])["completion_percentage"] / 100
        age = max(0.0, now - stamps.get(mid, now))
        value = ratio + 1.4 * (v.get("vote") == "like") + 0.6 * bool(v.get("saved"))
        value -= 2 * (v.get("vote") == "dislike") + min(1.5, 0.65 * skips[mid])
        weights.append(value * (0.18 + 0.82 * 2 ** (-age / 86400)))
        penalty.append(-1.3 * ratio - 0.8 * min(skips[mid], 3))
    return np.asarray(weights), np.asarray(penalty)


def rank_private(
    ml,
    uid: str,
    catalogue: Catalogue,
    events,
    prefs: list[str],
    diversity: float,
    limit: int,
    seed: str | None = None,
) -> list[dict]:
    items = catalogue.items
    if not items:
        return []
    ids = list(catalogue.metadata())
    lexical, dense = ml.private_index.matrices(ml, uid, catalogue)
    weights, repeat = feedback(items, events, time.time())
    if seed:
        weights = np.zeros(len(ids))
        weights[ids.index(seed)] = 1
    weights /= max(1.0, abs(weights).sum())

    def affinity(field):
        totals = Counter()
        for v, w in zip(items, weights):
            totals[v[field]] += w
        return np.array([totals[v[field]] if v[field] != "You" else 0.0 for v in items])

    parts = {
        "Selected categories": np.array(
            [0.36 * (v["category"] in prefs) for v in items]
        )
        if not seed
        else np.zeros(len(ids)),
        "Category affinity": 0.65 * affinity("category"),
        "Creator affinity": 0.32 * affinity("creator_id"),
        "TF-IDF": 0.55 * (lexical @ (lexical.T @ weights)),
        "Recent import": 0.08 / (1 + np.arange(len(ids)) * 0.2),
        "Viewing and skips": repeat if not seed else 0.15 * repeat,
    }
    if dense is not None:
        parts["Metadata similarity" if ml.multi.lite else "Semantic similarity"] = (
            0.55 * (dense @ (dense.T @ weights))
        )
    base = sum(parts.values())
    eligible = np.array(
        [
            v["video_id"] != seed and not v.get("hidden") and v.get("vote") != "dislike"
            for v in items
        ]
    )
    # Union of text, meaning, freshness and personalized candidates for large libraries.
    pool = set()
    for scores in [
        parts["TF-IDF"],
        parts.get("Semantic similarity", base),
        parts["Recent import"],
        base,
    ]:
        valid = np.flatnonzero(eligible)
        pool.update(
            valid[
                np.argsort(-scores[valid], kind="stable")[: max(100, limit * 3)]
            ].tolist()
        )
    result = []
    cats, creators = Counter(), Counter()
    while pool and len(result) < limit:

        def adjustment(i):
            v = items[i]
            return -diversity * (
                0.45 * cats[v["category"]]
                + (0.35 * creators[v["creator_id"]] if v["creator_id"] != "You" else 0)
            )

        j = max(pool, key=lambda i: (base[i] + adjustment(i), -i))
        pool.remove(j)
        v = items[j]
        values = {name: float(a[j]) for name, a in parts.items()}
        values["Diversity"] = float(adjustment(j))
        why = max(values, key=values.get)
        result.append(
            dict(
                v,
                ranking_score=sum(values.values()),
                contributions=values,
                reason=("Similar to this video · " if seed else "Private library · ")
                + why,
            )
        )
        cats[v["category"]] += 1
        creators[v["creator_id"]] += 1
    return result
