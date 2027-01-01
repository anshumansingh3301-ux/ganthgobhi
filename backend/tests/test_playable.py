"""RC2: use newly generated local clips, real encoders and disposable accounts."""

import json
import subprocess
from datetime import UTC
from urllib.parse import quote

import numpy as np
import pandas as pd
import pytest

from backend.app.config import V1
from backend.tests import test_phase8
from backend.tests.test_phase8 import session
from src.behaviour.features import Accumulator
from src.behaviour.observations import history_arrays, live_history, observations, rates

site = test_phase8.site


@pytest.mark.parametrize(
    "progress,skip,liked,shared,disliked",
    [
        (52, False, True, False, False),
        (91, False, False, True, False),
        (15, True, False, False, False),
        (99, False, False, False, True),
    ],
)
def test_feature_parity(progress, skip, liked, shared, disliked):
    acc = Accumulator({"a": ("Gaming", "creator", 200)})
    for kind in (
        ["play", "progress", "progress"]
        + ["like"] * 2 * liked
        + ["share"] * 2 * shared
        + ["skip"] * 2 * skip
        + ["dislike"] * 2 * disliked
    ):
        acc.add(
            {
                "sid": "s",
                "vid": "a",
                "ts": 12,
                "kind": kind,
                "seconds": progress * 2 if kind == "progress" else 0,
            }
        )
    offline = history_arrays(
        [0], [1], [progress], [liked], [shared], [skip], [disliked]
    )
    online = live_history(pd.Index(["a"]), observations(acc), 86412)
    for a, b in zip(offline, online):
        np.testing.assert_allclose(a, b)
    assert rates(*online[-2:]) == (float(progress >= 90), float(skip))


def test_feedback_is_not_a_zero_watch():
    acc = Accumulator({v: ("Gaming", "creator", 10) for v in "ab"})
    for i, (kind, v) in enumerate(
        [
            ("progress", "a"),
            ("like", "b"),
            ("like", "b"),
            ("click", "b"),
            ("seek", "b"),
            ("save", "b"),
        ]
    ):
        acc.add(
            {
                "sid": "s",
                "vid": v,
                "ts": i,
                "kind": kind,
                "seconds": 9 if v == "a" else 0,
            }
        )
    _, w, age, pct, skip = live_history(pd.Index(["a", "b"]), observations(acc), 100)
    assert np.isnan(pct[1]) and len(w) == 2 and age[1] == 99 / 86400
    assert rates(pct, skip) == (1.0, 0.0)


def test_personal_catalogue(site, tmp_path):
    h = session(site)
    url = V1 + "/media"

    def feed(**params):
        return (
            site.get(
                url + "/recommendations", headers=h, params={"diversity": 0, **params}
            )
            .raise_for_status()
            .json()
        )

    def ids(**params):
        return [a["video_id"] for a in feed(**params)]

    def prefer(*categories):
        site.put(
            V1 + "/users/me/preferences", headers=h, json={"categories": categories}
        ).raise_for_status()

    def event(mid, kind, **extra):
        return (
            site.post(
                url + "/" + mid + "/event", headers=h, json=dict(kind=kind, **extra)
            )
            .raise_for_status()
            .json()
        )

    def upload(title, cat, creator):
        path = tmp_path / (title + ".mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"testsrc2=size=320x180:rate=15:duration=3,hue=h={len(list(tmp_path.glob('*.mp4'))) * 48}",
                "-c:v",
                "libx264",
                str(path),
            ],
            check=True,
        )
        info = quote(
            json.dumps({"title": title, "category": cat, "creator_id": creator})
        )
        return (
            site.post(
                url + "/import",
                headers={**h, "Content-Type": "video/mp4", "X-Video-Info": info},
                content=path.read_bytes(),
            )
            .raise_for_status()
            .json()["video_id"]
        )

    assert ids() == []
    g = upload("Arcade racing", "Gaming", "Arcade")
    assert ids() == [g] and ids(similar=g) == []
    g2 = upload("Arcade racing two", "Gaming", "Arcade")
    t = upload("Python computing", "Technology", "Lab")
    t2 = upload("Python coding", "Technology", "Lab")
    assert ids() == [t2, t, g2, g]
    assert ids(similar=g)[0] == g2
    prefer("Gaming")
    assert ids()[:2] == [g2, g]
    assert ids(diversity=1)[1] in (t, t2)
    prefer("Technology")
    assert ids()[:2] == [t2, t]
    prefer("Technology", "Gaming")
    assert set(ids(diversity=1)[:2]) & {g, g2} and set(ids(diversity=1)[:2]) & {t, t2}
    prefer("Gaming")
    event(t, "pause", position=3, seconds=3, event_id="a" * 32)
    assert event(t, "pause", position=3, seconds=3, event_id="a" * 32) == {
        "duplicate": True
    }
    assert (
        site.post(
            url + "/" + t + "/event",
            headers=h,
            json={"kind": "like", "event_id": "a" * 32},
        ).status_code
        == 409
    )
    event(t, "like")
    assert ids()[0] == t2 and ids().index(t) > 0
    assert feed()[0]["contributions"]["Creator affinity"] > 0
    assert feed()[0]["contributions"]["TF-IDF"] > 0
    assert feed()[0]["reason"]
    event(t2, "skip")
    event(t2, "skip")
    assert ids()[-1] == t2
    event(t, "dislike")
    assert t not in ids()
    new = upload("Arcade league", "Gaming", "Arcade")
    assert new in ids() and len(ids()) == 4
    other = session(site)
    assert site.get(url + "/recommendations", headers=other).json() == []
    assert (
        site.get(url + "/recommendations?similar=" + g, headers=other).status_code
        == 404
    )
    assert site.get(url + "/history", headers=other).json() == []
    assert site.get(url + "/" + g + "/file").status_code == 404
    site.delete(url + "/" + new, headers=h).raise_for_status()
    assert new not in ids()


def test_recency_and_duplicate_feedback():
    from datetime import datetime
    from types import SimpleNamespace

    from backend.app.catalogue import feedback

    items = tuple({"video_id": v, "duration": 6, "vote": "like"} for v in "ab")

    def vote(v, t):
        return SimpleNamespace(
            data={"kind": "like"},
            media_id=v,
            created=datetime.fromtimestamp(t, UTC),
        )

    w, _ = feedback(items, [vote("a", 0), vote("b", 86400), vote("a", 86400)], 86400)
    assert w[0] < w[1]
    assert np.isclose(w[0], 1.4 * (0.18 + 0.82 / 2))


def test_private_cache_identity_and_metadata():
    from threading import RLock
    from types import SimpleNamespace
    from unittest.mock import Mock

    from backend.app.catalogue import Catalogue, PrivateIndex

    encoder = Mock()
    encoder.encode.return_value = np.ones((1, 2))
    ml = SimpleNamespace(language_lock=RLock(), multi=encoder)
    index = PrivateIndex()

    def matrix(owner, title):
        item = {
            "video_id": "a",
            "creator_id": "You",
            "category": "Travel",
            "duration": 3,
            "title": title,
            "playable": True,
        }
        return index.matrices(ml, owner, Catalogue("private", (item,)))

    matrix("u", "Old")
    matrix("u", "Old")
    assert encoder.encode.call_count == 1
    matrix("u", "New")
    matrix("v", "New")
    assert encoder.encode.call_count == 3
    encoder.encode.side_effect = OSError()
    lexical, dense = matrix("u", "Unavailable")
    assert dense is None and lexical.nnz > 0


def test_watch_and_feedback_timestamps():
    acc = Accumulator({"a": ("Gaming", "creator", 10)})
    for ts, kind, seconds in [
        (1, "play", 0),
        (2, "progress", 9),
        (3, "progress", 9),
        (4, "seek", 0),
        (5, "completion", 9),
    ]:
        acc.add({"sid": "s", "vid": "a", "ts": ts, "kind": kind, "seconds": seconds})
    (row,) = observations(acc)
    assert row.pct == 90 and row.stamp == 2 and not row.skipped
