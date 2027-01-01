"""Tests use temporary storage and original FFmpeg test patterns."""

import json, secrets, subprocess
from urllib.parse import quote
import pytest
from fastapi.testclient import TestClient
from backend.app.main import factory, Settings, V1


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("web")
    cfg = Settings(
        database_url="sqlite:///" + (d / "web.sqlite").as_posix(),
        media_dir=d / "files",
        login_rate=100,
    )
    with TestClient(factory(cfg), headers={"X-RecMind": "web"}) as c:
        yield c


def session(c):
    info = dict(
        email=secrets.token_hex(10) + "@example.com", password=secrets.token_urlsafe(20)
    )
    c.post(V1 + "/auth/register", json=dict(name="QA", **info)).raise_for_status()
    p = c.post(V1 + "/browser/login", json=info).raise_for_status()
    assert (
        "httponly" in p.headers["set-cookie"].lower()
        and "refresh_token" not in p.json()
    )
    return {"Authorization": "Bearer " + p.json()["access_token"]}


def test_csrf_and_expiry(site):
    h = session(site)
    assert (
        site.post(
            V1 + "/browser/refresh", headers={"origin": "https://example.com"}
        ).status_code
        == 403
    )
    assert (
        site.post(V1 + "/browser/refresh", headers={"X-RecMind": "wrong"}).status_code
        == 403
    )
    old = site.cookies["rm_refresh"]
    rotated = site.post(V1 + "/browser/refresh").raise_for_status()
    assert (
        site.cookies["rm_refresh"] != old
        and rotated.json()["access_token"] != h["Authorization"][7:]
    )
    site.post(V1 + "/browser/logout").raise_for_status()
    assert site.get(V1 + "/browser/session", headers=h).status_code == 401


def test_private_presets(site):
    h = session(site)
    payload = {"weights": [10, 10, 20, 10, 10, 40]}
    site.post(V1 + "/lab/presets", headers=h, json=payload).raise_for_status()
    assert len(site.get(V1 + "/lab/presets", headers=h).json()) == 1
    assert site.get(V1 + "/lab/presets", headers=session(site)).json() == []
    assert (
        site.post(V1 + "/lab/rank", headers=h, json={"weights": [0] * 6}).status_code
        == 422
    )


def test_demo_restriction(site):
    h = {
        "Authorization": "Bearer "
        + site.post(V1 + "/browser/demo").json()["access_token"]
    }
    assert (
        site.post(V1 + "/media/import", headers=h, content=b"invalid").status_code
        == 403
    )
    site.post(V1 + "/browser/logout").raise_for_status()
    assert site.get(V1 + "/browser/session", headers=h).status_code == 401


def test_reject_wrong_bytes(site):
    h = session(site)
    assert (
        site.post(V1 + "/media/import", headers=h, content=b"test").status_code == 415
    )
    meta = quote(json.dumps({"title": "Example", "category": "Gaming"}))
    assert (
        site.post(
            V1 + "/media/import",
            headers={**h, "Content-Type": "video/mp4", "X-Video-Info": meta},
            content=b"fake",
        ).status_code
        == 422
    )
    assert not list(site.app.state.media_dir.glob("*"))


@pytest.mark.parametrize("ext,encoder", [("mp4", "libx264"), ("webm", "libvpx-vp9")])
def test_media(site, tmp_path, ext, encoder):
    h = session(site)
    file = tmp_path / ("pattern." + ext)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:duration=3",
            "-c:v",
            encoder,
            str(file),
        ],
        check=True,
    )
    meta = quote(
        json.dumps({"title": "Test pattern", "category": "Science", "tags": "motion"})
    )
    res = (
        site.post(
            V1 + "/media/import",
            headers={**h, "Content-Type": "video/" + ext, "X-Video-Info": meta},
            content=file.read_bytes(),
        )
        .raise_for_status()
        .json()
    )
    path = V1 + "/media/" + res["video_id"]
    assert 2.9 < res["duration"] < 3.2
    assert site.get(path + "/poster").headers["content-type"] == "image/jpeg"
    r = site.get(path + "/file", headers={"Range": "bytes=10-99"})
    assert r.status_code == 206 and r.content == file.read_bytes()[10:100]
    assert (
        site.get(V1 + "/media/retrieve?q=motion", headers=h).json()[0]["ranking_score"]
        > 0
    )
    site.post(
        path + "/event",
        headers=h,
        json={"kind": "progress", "seconds": 1, "position": 1},
    ).raise_for_status()
    assert site.get(V1 + "/analytics/watch-time", headers=h).json()["seconds"] == 0
    assert len(site.get(V1 + "/media/history", headers=h).json()) == 1
    other = session(site)
    assert site.get(path + "/file").status_code == 404
    assert site.get(path + "/poster").status_code == 404
    assert site.delete(path, headers=other).status_code == 404
    site.delete(path, headers=h).raise_for_status()
    assert not list(site.app.state.media_dir.glob(res["video_id"] + "*"))


def test_clear_watch_only(site):
    h = session(site)
    for k in ["watch", "like"]:
        site.post(
            V1 + "/events",
            json={"kind": k, "video_id": "V0001", "seconds": 1 if k == "watch" else 0},
            headers=h,
        ).raise_for_status()
    site.delete(V1 + "/browser/history", headers=h).raise_for_status()
    d = site.get(V1 + "/browser/library", headers=h).json()
    assert not d["watch_history"] and len(d["votes"]) == 1
