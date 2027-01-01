"""Creator Studio uses only temporary databases and synthetic fixtures."""

import base64
import io
from pathlib import Path

import pytest
from fastapi import HTTPException
from openpyxl import Workbook

from backend.app.config import V1
from backend.app.studio_import import number
from backend.app.studio_stats import interval, metrics, scenario
from backend.tests.test_phase8 import session, site as site

base = V1 + "/studio"


@pytest.fixture()
def studio(site):
    h = session(site)

    def send(path="", data=None, status=200, method="POST", headers=None):
        r = site.request(method, base + path, json=data, headers=headers or h)
        assert r.status_code == status, r.text[:300]
        return r.json()

    def profile(name="YouTube"):
        return "/" + send("", dict(name="Synthetic", platform=name))["ids"][0]

    return send, profile


def payload(raw, ext="csv", **kw):
    return dict(
        encoded=base64.b64encode(
            raw.encode() if isinstance(raw, str) else raw
        ).decode(),
        ext=ext,
        commit=True,
        **kw,
    )


@pytest.mark.parametrize("platform,views", [("YouTube", 480), ("Instagram", 450)])
def test_export_import_rollback(studio, platform, views):
    send, new = studio
    pid = new(platform)
    data = payload(Path("frontend/public/" + platform + ".csv").read_bytes())
    r = send(pid + "/import", data)
    d = send(pid + "/dashboard", {})
    assert d["summary"]["views"] == views and d["daily"]
    if platform == "YouTube":
        assert d["summary"]["ctr"] == 6.8 and d["summary"]["watchHours"] == 7
        assert d["summary"]["avg"] == 52.5
    else:
        assert d["summary"]["reachSum"] == 340 and "reach" not in d["summary"]
    send(pid + "/import", data, 422)
    send(pid + "/batches/" + r["batch"], method="DELETE")
    assert not send(pid + "/dashboard", {})["videos"]


def test_xlsx(studio):
    send, new = studio
    pid = new()
    book = Workbook()
    s = book.active
    s.append(["Content", "CTR", "Views"])
    s.append(["x", 0.05, 5])
    s["B2"].number_format = "0.0%"
    f = io.BytesIO()
    book.save(f)
    assert (
        send(pid + "/import", payload(f.getvalue(), "xlsx"))["preview"][0]["ctr"] == 5
    )
    s["B2"] = "=1+1"
    f = io.BytesIO()
    book.save(f)
    send(pid + "/import", payload(f.getvalue(), "xlsx"), 422)


def test_windows_and_missing(studio):
    send, new = studio
    pid = new()
    raw = "id,views,likes\na,10,\nTotal,10,5"
    send(pid + "/import", payload(raw, start="2025-02-01", end="2025-02-15"))
    send(pid + "/import", payload(raw, start="2025-02-15", end="2025-02-17"), 422)
    d = send(pid + "/dashboard", {})
    assert (
        d["summary"]["views"] == 10
        and "likes" not in d["summary"]
        and d["totals"][0]["likes"] == 5
    )
    send(pid + "/dashboard", dict(start="2025-02-01", end="2025-02-02"), 422)


@pytest.mark.parametrize("row", ["x,-1", "x,nan", "x,inf", "x,2.5", ",4", "x,22,13"])
def test_invalid(studio, row):
    send, new = studio
    pid = new()
    send(pid + "/import", payload("id,views\nok,1\n" + row), 422)
    assert not send(pid + "/dashboard", {})["batches"]


def test_reach():
    for row in [
        dict(
            id="r",
            format="Reel",
            views=60,
            likes=1,
            comments=1,
            shares=1,
            saves=1,
            reach=0,
        ),
        dict(id="r", format="Reel", views=60, likes=1, comments=1, shares=1, saves=1),
    ]:
        assert "engagement" not in metrics([row])


def test_rates():
    assert (
        metrics(
            [dict(id="a", ctr=6, impressions=100), dict(id="b", ctr=2, impressions=300)]
        )["ctr"]
        == 3
    )
    assert number("avg", "1:02:01") == 3721 and number("ctr", "4.2%") == 4.2
    assert scenario(dict(impressions=10000, ctr=5, minutes=3, conversion=2)) == dict(
        clicks=500, watchHours=25, subscribers=10
    )
    assert interval(5.0, 10.0) == [23.66, 76.34]
    with pytest.raises(HTTPException):
        interval(4.0, 2.0)


def test_isolation(studio, site):
    send, new = studio
    pid = new()
    h = session(site)
    for action in ["dashboard", "ideas", "export", "import", "report", "oauth"]:
        send(pid + "/" + action, {}, 404, headers=h)
    send(pid, method="DELETE", headers=h, status=404)
    send(pid, method="DELETE")
    send(pid + "/dashboard", {}, 404)


def test_retention_and_traffic(studio):
    send, new = studio
    pid = new()
    send(
        pid + "/import",
        payload("id,second,retention\na,0,100%\na,00:12,65%\na,00:16,105%"),
    )
    send(pid + "/annotations", dict(id="a", second=12, note="Review"))
    send(pid + "/import", payload("id,source,views\na,Home,10"))
    d = send(pid + "/dashboard", {})
    assert (
        len(d["retention"]) == 3
        and d["annotations"][0]["note"] == "Review"
        and len(d["traffic"]) == 1
        and not d["videos"]
    )


def test_planning_experiments(studio):
    send, new = studio
    pid = new()
    idea = dict(title="=5+3", day="2025-05-09", status="Idea")
    r = send(pid + "/ideas", idea)
    send(pid + "/ideas", dict(idea, **r) | dict(status="Ready"))
    assert b"'=5+3" in base64.b64decode(send(pid + "/csv", {})["encoded"])
    send(
        pid + "/experiments",
        dict(
            hypothesis="New intro",
            metric="Retention",
            binary=True,
            controlN=20,
            controlWins=10,
            variantN=30,
            variantWins=20,
        ),
    )
    d = send(pid + "/dashboard", {})
    assert (
        d["ideas"][0]["status"] == "Ready" and d["experiments"][0]["controlCI"][0] < 50
    )
    send(pid + "/ideas/" + r["key"], method="DELETE")
    assert not send(pid + "/export", {})["ideas"]


def test_reports(studio):
    send, new = studio
    pid = new()
    send(pid + "/import", payload("id,views,date\na,1,2026-01-01\nb,2,2026-01-02"))
    for name in ["Weekly channel", "Video comparison", "Content strategy"]:
        for ext in ("pdf", "csv"):
            d = send(
                pid + "/report",
                dict(name=name, ext=ext, start="2026-01-01", end="2026-01-07"),
            )
            assert base64.b64decode(d["encoded"]).startswith(
                b"%PDF" if ext == "pdf" else b"\xef\xbb\xbf"
            )


def test_topic(studio):
    send, new = studio
    pid = new()
    send(
        pid + "/import",
        payload("id,title,views\na,College campus,12\nb,Campus vlog,9\nc,Study tips,5"),
    )
    r = send(pid + "/topics", {})
    assert r["base"] == 9 and sum(x["n"] for x in r["clusters"]) == 3


def test_demo_isolation(studio):
    send, new = studio
    ids = send("", dict(demo=True))["ids"]
    assert len(ids) == 4
    pid = "/" + ids[0]
    send(pid + "/import", payload("id,views\nx,1"), 422)
    assert len(send(pid + "/dashboard", {})["videos"]) == 100
    send(pid, method="DELETE")
    assert len(send("/" + ids[1] + "/dashboard", {})["videos"]) == 100


@pytest.mark.parametrize("platform", ["YouTube", "Instagram"])
def test_connector_simulated_transport(studio, monkeypatch, platform):
    from urllib.parse import parse_qs, urlsplit

    from cryptography.fernet import Fernet

    from backend.app import studio_oauth as auth

    send, new = studio
    pid = new(platform)
    for k in ["ID", "SECRET", "VERSION"]:
        monkeypatch.setenv("STUDIO_" + platform.upper() + "_" + k, "v1.0")
    monkeypatch.setenv("STUDIO_KEY", Fernet.generate_key().decode())

    def mock(url, *args, **kw):
        if "token" in url:
            return dict(access_token="fake-opaque-test-value")
        if url.endswith("/me"):
            return dict(id="acc", username="Sample")
        if url.endswith("/media"):
            return dict(
                data=[
                    dict(id="abc", media_product_type="REELS", timestamp="2025-01-01")
                ]
            )
        if url.endswith("/insights"):
            return dict(data=[dict(name="views", values=[dict(value=30)])])
        if url.endswith("/channels"):
            return dict(items=[dict(id="acc", snippet=dict(title="Sample"))])
        if url.endswith("/videos"):
            return dict(items=[dict(id="abc", snippet=dict(title="Example"))])
        return dict(rows=[["abc", 30, 10, 1, 2, 3]])

    monkeypatch.setattr(auth, "call", mock)
    action = pid + "/oauth"
    start = send(action, dict(op="begin"))
    nonce = parse_qs(urlsplit(start["url"]).query)["state"][0]
    send(action, dict(op="finish", code="abc", state="wrong"), 422)
    send(action, dict(op="finish", code="abc", state=nonce))
    send(action, dict(op="sync", account="acc", start="2025-01-01", end="2025-02-01"))
    assert send(pid + "/dashboard", {})["summary"]["views"] == 30
    assert "fake-opaque-test-value" not in str(send(pid + "/export", {}))
    send(action, dict(op="disconnect"))
    assert not send(pid + "/dashboard", {})["connection"]["connected"]


def test_template_separation(studio):
    send, new = studio
    pid = new()
    send(pid + "/import", payload(Path("frontend/public/YouTube.csv").read_bytes()))
    send(pid + "/import", payload("id,views\nother,9"), 422)


def test_variant(studio):
    from PIL import Image

    send, new = studio
    pid = new()
    image = io.BytesIO()
    Image.new("RGB", (24, 12)).save(image, "PNG")
    send(
        pid + "/variants",
        dict(
            title="A",
            image="data:image/png;base64,"
            + base64.b64encode(image.getvalue()).decode(),
            impressions=500,
            ctr=9,
        ),
    )
    assert send(pid + "/dashboard", {})["variants"][0]["image"].startswith(
        "data:image/jpeg;"
    )
    send(pid + "/variants", dict(title="B", ctr=200), 422)


def test_postgres_studio():
    import os

    from fastapi.testclient import TestClient

    from backend.app.main import Settings, factory

    if not os.getenv("RECMIND_TEST_PG"):
        pytest.skip("Disposable PostgreSQL required")
    with TestClient(
        factory(Settings(database_url=os.environ["RECMIND_TEST_PG"], login_rate=200)),
        headers={"X-RecMind": "web"},
    ) as c:
        h = session(c)
        pid = (
            c.post(base, json=dict(name="QA", platform="YouTube"), headers=h)
            .raise_for_status()
            .json()["ids"][0]
        )
        c.post(
            base + "/" + pid + "/import", json=payload("id,views\nx,1"), headers=h
        ).raise_for_status()
        c.delete(base + "/" + pid, headers=h).raise_for_status()

