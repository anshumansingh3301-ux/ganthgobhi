"""RC3 playback metrics, legacy payloads, scope, replay and ranking."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from urllib.parse import quote

import pytest

from backend.app.catalogue import feedback
from backend.app.config import ROOT, V1
from backend.tests import test_phase8
from src.behaviour.coverage import Coverage

site = test_phase8.site


def span(a, b, rate=1):
    return {
        "kind": "progress",
        "span": [a, b],
        "position": b,
        "seconds": (b - a) / rate,
        "rate": rate,
    }


def seek(a, b):
    return {"kind": "seek", "seek_from": a, "position": b, "seconds": 0, "rate": 1}


def result(events):
    c = Coverage()
    for e in events:
        c.add(e, 60)
    return c.result(60)


@pytest.mark.parametrize("rate", [0.5, 0.75, 1.0, 1.25, 1.5, 2.0])
def test_speed_parity(rate):
    events = [span(i, i + 10, rate) for i in range(0, 60, 10)]
    r = result(events)
    assert r["elapsed_seconds"] == pytest.approx(60 / rate)
    assert r["unique_seconds"] == r["content_seconds"] == 60
    assert r["completion_percentage"] == 100
    assert r["playback_speed"] == rate
    assert r["skipped_seconds"] == r["replay_count"] == 0
    rows = [
        SimpleNamespace(media_id="m", data=e, created=datetime.fromtimestamp(1, UTC))
        for e in events
    ]
    weights, penalty = feedback(({"video_id": "m", "duration": 60},), rows, 1)
    assert weights[0] == 1 and penalty[0] == -1.3


def test_overlap_and_replay():
    events = [span(0, 10), seek(10, 40), span(40, 60), seek(60, 0), span(0, 10, 2)]
    r = result(events)
    assert r["elapsed_seconds"] == 35 and r["content_seconds"] == 40
    assert r["completion_percentage"] == 50 and r["unique_seconds"] == 30
    assert r["skipped_seconds"] == 30 and r["replay_count"] == 1
    assert result(events + [span(10, 40)])["skipped_seconds"] == 0
    assert result([seek(0, 60), seek(60, 0)])["replay_count"] == 0
    assert (
        result([span(0, 60), {"kind": "ended", "rate": 1}, span(0, 10)])["replay_count"]
        == 1
    )


def test_speed_change_and_repeated_segment():
    events = [span(0, 10, 0.5), span(10, 30, 2), seek(30, 10), span(10, 30, 1)]
    r = result(events)
    assert r["elapsed_seconds"] == 50 and r["completion_percentage"] == 50
    assert r["unique_seconds"] == 30 and r["content_seconds"] == 50


def test_legacy_and_modern():
    old = {"kind": "pause", "position": 60, "seconds": 15}
    r = result([old])
    assert (
        r["estimated"] and r["completion_percentage"] == 25 and r["unique_seconds"] == 0
    )
    mixed = result([old, span(0, 30, 2)])
    assert mixed["elapsed_seconds"] == 30 and mixed["completion_percentage"] == 50


def test_payload_validation_and_retries(site):
    headers = test_phase8.session(site)
    url = V1 + "/media"
    meta = quote(json.dumps({"title": "Clock", "category": "Gaming"}))
    upload = (
        site.post(
            url + "/import",
            headers={**headers, "Content-Type": "video/mp4", "X-Video-Info": meta},
            content=(ROOT / "frontend/public/sample.mp4").read_bytes(),
        )
        .raise_for_status()
        .json()
    )
    mid = upload["video_id"]

    def post(body):
        return site.post(url + "/" + mid + "/event", headers=headers, json=body)

    metrics = url + "/" + mid + "/metrics"

    def read():
        return site.get(metrics, headers=headers).raise_for_status().json()

    old = {"kind": "pause", "seconds": 1, "position": 1, "event_id": "1" * 32}
    post(old).raise_for_status()
    assert post(old).json() == {"duplicate": True}
    assert read()["estimated"]
    event = dict(span(0, 5, 0.5), event_id="2" * 32)
    post(event).raise_for_status()
    assert post(event).json() == {"duplicate": True}
    assert post(dict(event, position=4)).status_code == 409
    for invalid in [
        span(5, 4),
        span(1, 20),
        dict(span(0, 5), seconds=0.1),
        dict(span(0, 5), rate=0),
        dict(span(0, 5), kind="seek"),
        dict(span(0, 5), kind="like"),
        dict(span(0, 5), rate=None),
        seek(50, 1),
    ]:
        assert post(invalid).status_code == 422
    r = read()
    assert r["unique_seconds"] == 5 and r["elapsed_seconds"] == 11
    assert site.get(metrics, headers=test_phase8.session(site)).status_code == 404
    site.delete(url + "/history", headers=headers).raise_for_status()
    assert read()["completion_percentage"] == 0
