import hashlib
import os
import secrets
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, update
from starlette.websockets import WebSocketDisconnect

from backend.app.database import migrate
from backend.app.main import V1, Settings, factory, t
from backend.migrate import transfer


@pytest.fixture(scope="module")
def api(tmp_path_factory):
    path = tmp_path_factory.mktemp("api") / "test.sqlite"
    app = factory(
        Settings(
            database_url="sqlite:///" + path.as_posix(), login_rate=1000, demo=False
        )
    )
    with TestClient(app) as c:
        yield c


def account(c):
    b = {
        "email": secrets.token_hex(8) + "@example.com",
        "password": secrets.token_urlsafe(22),
    }
    r = c.post(V1 + "/auth/register", json=dict(b, name="Test"))
    assert r.status_code == 201
    p = c.post(V1 + "/auth/login", json=b).json()
    return {"Authorization": "Bearer " + p["access_token"]}, p, b, r.json()["id"]


def test_openapi(api):
    assert len(api.get("/openapi.json").json()["paths"]) >= 60
    for path in ("/docs", "/redoc", V1 + "/health/live", V1 + "/health/ready"):
        assert api.get(path).status_code == 200


def test_register(api):
    h, p, b, uid = account(api)
    assert api.post(V1 + "/auth/register", json=dict(b, name="X")).status_code == 409
    assert (
        api.post(
            V1 + "/auth/register", json=dict(b, name="X", role="admin")
        ).status_code
        == 422
    )
    assert (
        api.post(
            V1 + "/auth/login", json=dict(b, password=secrets.token_hex(12))
        ).status_code
        == 401
    )
    with api.app.state.engine.connect() as db:
        assert db.scalar(
            select(t.users.c.password_hash).where(t.users.c.id == uid)
        ).startswith("$argon2id$")
        assert (
            db.scalar(select(t.tokens.c.digest).where(t.tokens.c.uid == uid))
            != p["refresh_token"]
        )


def test_rotation(api):
    h, p, b, uid = account(api)
    data = {"refresh_token": p["refresh_token"]}
    new = api.post(V1 + "/auth/refresh", json=data).json()
    assert new["refresh_token"] != p["refresh_token"]
    assert api.post(V1 + "/auth/refresh", json=data).status_code == 401
    assert api.post(V1 + "/auth/logout", headers=h).status_code == 200
    assert (
        api.get(
            V1 + "/users/me", headers={"Authorization": "Bearer " + new["access_token"]}
        ).status_code
        == 401
    )
    assert (
        api.post(
            V1 + "/auth/refresh", json={"refresh_token": new["refresh_token"]}
        ).status_code
        == 401
    )


@pytest.mark.parametrize(
    "field,value", [("exp", 1), ("iss", "other"), ("aud", "other")]
)
def test_claims(api, field, value):
    _, p, _, _ = account(api)
    cfg = api.app.state.cfg
    key = cfg.signing_key.get_secret_value()
    claims = jwt.decode(
        p["access_token"], key, algorithms=["HS256"], audience=cfg.audience
    )
    claims[field] = value
    tok = jwt.encode(claims, key, algorithm="HS256")
    assert (
        api.get(V1 + "/auth/me", headers={"Authorization": "Bearer " + tok}).status_code
        == 401
    )


def test_password(api):
    h, _, b, _ = account(api)
    assert (
        api.post(
            V1 + "/auth/change-password",
            json={"current": b["password"], "new": secrets.token_hex(16)},
            headers=h,
        ).status_code
        == 200
    )
    assert api.get(V1 + "/auth/me", headers=h).status_code == 401


def test_accounts(api):
    h, _, b, uid = account(api)
    assert (
        api.patch(V1 + "/users/me", headers=h, json={"name": "Rec"}).json()["name"]
        == "Rec"
    )
    assert (
        api.put(
            V1 + "/users/me/preferences", headers=h, json={"categories": ["Gaming"]}
        ).status_code
        == 200
    )
    assert api.get(V1 + "/users/me/interests", headers=h).json()["long"]["Gaming"] > 0
    exported = api.get(V1 + "/users/me/export", headers=h)
    assert (
        exported.status_code == 200
        and "digest" not in exported.text
        and "password_hash" not in exported.text
    )
    for confirm, code in [("no", 400), ("DELETE " + uid, 200)]:
        assert (
            api.request(
                "DELETE",
                V1 + "/users/me",
                headers=h,
                json={"password": b["password"], "confirmation": confirm},
            ).status_code
            == code
        )
    assert api.get(V1 + "/auth/me", headers=h).status_code == 401
    assert uid not in api.app.state.ml.profiles


def test_isolation(api):
    a, *_ = account(api)
    b, *_ = account(api)
    sid = api.post(V1 + "/sessions/start", headers=a).json()["session_id"]
    assert (
        api.post(V1 + "/sessions/end", headers=b, json={"session_id": sid}).status_code
        == 404
    )
    assert api.get(V1 + "/users/me/history", headers=b).json() == []
    assert api.get(V1 + "/admin/statistics", headers=b).status_code == 403
    assert api.post(V1 + "/admin/models/retrain", headers=b).status_code == 403
    assert api.get(V1 + "/users/me").status_code == 401


def test_permissions(api):
    h, _, _, uid = account(api)
    with api.app.state.engine.begin() as db:
        db.execute(update(t.users).where(t.users.c.id == uid).values(role="admin"))
    for model in ("rrf", "optimized"):
        assert (
            api.post(
                V1 + "/admin/models/activate", headers=h, json={"model": model}
            ).json()["active"]
            == model
        )
    assert api.get(V1 + "/admin/statistics", headers=h).json()["videos"] == 5000


def test_events(api):
    h, *_ = account(api)
    ev = dict(kind="watch", video_id="V0001", seconds=4, event_id="example")
    assert api.post(V1 + "/events", headers=h, json=ev).json()["accepted"] == [
        "example"
    ]
    assert api.post(V1 + "/events", headers=h, json=ev).json()["duplicates"] == 1
    assert (
        api.post(V1 + "/events", headers=h, json=dict(ev, seconds=3)).status_code == 409
    )
    batch = [
        dict(ev, event_id="two", seconds=8),
        dict(ev, event_id="three", video_id="V9999"),
    ]
    assert (
        api.post(V1 + "/events/batch", headers=h, json={"events": batch}).status_code
        == 404
    )
    assert api.get(V1 + "/analytics/watch-time", headers=h).json()["seconds"] == 4
    for action in "like dislike save share skip not-interested follow unfollow".split():
        assert (
            api.post(
                V1 + "/interactions/" + action, headers=h, json={"video_id": "V0001"}
            ).status_code
            == 200
        )
    assert len(api.get(V1 + "/users/me/history", headers=h).json()) == 10
    assert (
        api.get(V1 + "/analytics/recommendation-quality", headers=h).json()["ctr"]
        is None
    )


def test_search(api):
    h, *_ = account(api)
    for path in (
        "videos",
        "videos/V0001",
        "creators",
        "creators/C010",
        "categories",
        "search?q=Gaming",
        "search/suggestions?q=Gaming",
    ):
        assert api.get(V1 + "/" + path, headers=h).status_code == 200
    assert len(api.get(V1 + "/search/history", headers=h).json()) == 1
    assert api.delete(V1 + "/search/history", headers=h).status_code == 200
    assert api.get(V1 + "/search/history", headers=h).json() == []


def test_limits(api):
    r = api.post(V1 + "/auth/register", content=b"x" * 140000)
    assert r.status_code == 413 and r.headers["x-request-id"] == r.json()["request_id"]
    r = api.get(V1 + "/health", headers={"Origin": "https://example.org"})
    assert "access-control-allow-origin" not in r.headers
    h, *_ = account(api)
    assert (
        api.get(V1 + "/recommendations/feed?limit=1000", headers=h).status_code == 422
    )


def test_login_limit(tmp_path):
    with TestClient(
        factory(
            Settings(
                database_url="sqlite:///" + str(tmp_path / "rate.sqlite"), login_rate=1
            )
        )
    ) as c:
        c.post(V1 + "/auth/login", json={})
        assert c.post(V1 + "/auth/login", json={}).status_code == 429


def test_socket(api):
    a, p, *_ = account(api)
    b, *_ = account(api)
    with api.websocket_connect(V1 + "/ws") as ws:
        ws.send_json({"access_token": p["access_token"]})
        assert ws.receive_json()["revision"] == 0
        api.post(V1 + "/sessions/start", headers=b)
        sid = api.post(V1 + "/sessions/start", headers=a).json()["session_id"]
        msg = ws.receive_json()
        assert msg["session_id"] == sid and "training" not in msg
        api.post(V1 + "/auth/logout", headers=a)
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    with api.websocket_connect(V1 + "/ws") as ws:
        ws.send_json({"access_token": p["access_token"]})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


integration = pytest.mark.skipif(
    os.getenv("RECMIND_INTEGRATION") != "1", reason="requires local pretrained encoders"
)


@integration
def test_cold_pages(api):
    h, *_ = account(api)
    b, *_ = account(api)
    path = V1 + "/recommendations/feed?limit=3"
    r = api.get(path, headers=h).json()
    assert r["model"] == "optimized" and len(r["items"]) == 3
    path2 = path + "&cursor=" + r["next_cursor"]
    second = api.get(path2, headers=h).json()
    assert len({a["video_id"] for a in r["items"] + second["items"]}) == 6
    assert api.get(path2, headers=b).status_code == 409
    vid = r["items"][0]["video_id"]
    assert (
        api.get(V1 + "/recommendations/" + vid + "/explain", headers=b).status_code
        == 404
    )
    hits = api.app.state.ml.hits
    api.get(path, headers=h)
    assert api.app.state.ml.hits > hits
    api.post(V1 + "/interactions/dislike", headers=h, json={"video_id": vid})
    assert api.get(path2, headers=h).status_code == 409
    assert vid not in [x["video_id"] for x in api.get(path, headers=h).json()["items"]]


@integration
def test_models(api):
    from backend.app.config import MODES

    h, *_ = account(api)
    api.post(V1 + "/interactions/like", headers=h, json={"video_id": "V0001"})
    api.post(V1 + "/events", headers=h, json={"kind": "hide", "video_id": "V0001"})
    for k in MODES:
        r = api.get(V1 + "/recommendations/feed?model=" + k, headers=h)
        assert r.status_code == 200, k
        items = r.json()["items"]
        assert items and all(
            a["creator_id"] != "C010" and not a["playable"] for a in items
        ), k
        if k == "learned":
            assert sum(items[0]["contributions"].values()) == pytest.approx(
                items[0]["ranking_score"]
            )
    assert api.get(V1 + "/search/semantic?q=gaming", headers=h).status_code == 200
    assert api.get(V1 + "/videos/V0001/similar", headers=h).status_code == 200


def test_research(api):
    h, *_ = account(api)
    for path in ("experiments", "models", "models/active", "models/performance"):
        assert api.get(V1 + "/" + path, headers=h).status_code == 200
    for path in ("compare", "simulate"):
        assert (
            api.post(V1 + "/experiments/" + path, json={}, headers=h).status_code == 200
        )


def test_migration(api):
    engine = api.app.state.engine
    migrate(engine)
    assert "alembic_version" in inspect(engine).get_table_names()
    path = Path(engine.url.database)
    old = hashlib.sha256(path.read_bytes()).digest()
    assert transfer(path)["counts"]["videos"] == 5000
    assert hashlib.sha256(path.read_bytes()).digest() == old


@pytest.mark.skipif(
    not os.getenv("RECMIND_TEST_PG") or not os.getenv("RECMIND_COPY_PG"),
    reason="requires two disposable PostgreSQL databases",
)
def test_postgres(api):
    url = os.environ["RECMIND_TEST_PG"]
    from backend.app.database import connect

    e = connect(url)
    try:
        assert not inspect(e).get_table_names()
    finally:
        e.dispose()
    with TestClient(factory(Settings(database_url=url, login_rate=100))) as c:
        test_events(c)
        test_rotation(c)
        test_cold_pages(c)
        test_accounts(c)
    path = Path(api.app.state.engine.url.database)
    report = transfer(path, os.environ["RECMIND_COPY_PG"])
    assert report["verified"] == transfer(path)["counts"]
    with pytest.raises(ValueError):
        transfer(path, os.environ["RECMIND_COPY_PG"])


def test_demo(tmp_path):
    from backend.manage import profiles, provision

    cfg = Settings(
        database_url="sqlite:///" + (tmp_path / "demo.sqlite").as_posix(), demo=True
    )
    with TestClient(factory(cfg)) as c:
        for profile, categories in profiles.items():
            b = dict(email=profile + "@example.com", password=secrets.token_urlsafe(24))
            provision(c.app.state.engine, profile, **b)
            pair = c.post(V1 + "/auth/login", json=b).json()
            h = {"Authorization": "Bearer " + pair["access_token"]}
            assert (
                c.get(V1 + "/users/me/preferences", headers=h).json()["categories"]
                == categories
            )


@pytest.mark.skipif(
    not os.getenv("RECMIND_ARCHIVE_PG"), reason="requires disposable PostgreSQL archive"
)
def test_legacy(tmp_path):
    from src.behaviour.store import Store
    from src.preprocessing.data import load

    path = tmp_path / "legacy.sqlite"
    store = Store(load()[0].head(5), path)
    try:
        uid = store.create()
        sid = store.start(uid)
        store.record(uid, sid, "like", "V0001")
        store.rebuild(uid)
    finally:
        store.engine.dispose()
    assert transfer(path, legacy=True)["counts"]["interaction_events"] == 2
    report = transfer(path, os.environ["RECMIND_ARCHIVE_PG"], legacy=True)
    assert report["verified"] == transfer(path, legacy=True)["counts"]


def test_training_notification(api, monkeypatch):
    from threading import Event

    from backend.app import routes

    h, p, _, uid = account(api)
    with api.app.state.engine.begin() as db:
        db.execute(update(t.users).where(t.users.c.id == uid).values(role="admin"))
    done = Event()

    def trained(m):
        m.jobs = "candidate_saved"
        done.set()

    monkeypatch.setattr(routes, "fit_candidate", trained)
    with api.websocket_connect(V1 + "/ws") as ws:
        ws.send_json({"access_token": p["access_token"]})
        assert ws.receive_json()["training"] == "idle"
        assert api.post(V1 + "/admin/models/retrain", headers=h).status_code == 202
        assert done.wait(2)
        assert ws.receive_json()["training"] == "candidate_saved"
    api.app.state.ml.jobs = "idle"


def test_history_invalidation(api):
    h, *_ = account(api)
    api.post(V1 + "/events", headers=h, json={"kind": "like", "video_id": "V0001"})
    assert api.get(V1 + "/users/me/interests", headers=h).json()["long"]["Gaming"] > 0
    api.post(V1 + "/events", headers=h, json={"kind": "dislike", "video_id": "V0001"})
    assert api.get(V1 + "/users/me/interests", headers=h).json()["long"]["Gaming"] < 0
