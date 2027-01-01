import base64
import hashlib
import io
import json
from datetime import date, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Request
from PIL import Image
from sqlalchemy import delete, select, update

from . import schema as t
from . import studio_oauth as oauth
from .auth import DB, User
from .config import V1
from .creator_schema import (
    batches,
    calendar,
    channels,
    facts,
    profiles,
    records,
)
from .studio_import import check, demo, overlaps, parse
from .studio_reports import file, names, report, safe_csv
from .studio_stats import analyze, interval, metrics, scenario, topics

router = APIRouter(prefix=V1 + "/studio", tags=["Creator Studio"])


def own(db, u, pid):
    p = db.scalar(
        select(profiles.c.data).where(profiles.c.uid == u.id, profiles.c.id == pid)
    )
    if not p:
        raise HTTPException(404, "Profile unavailable")
    return p


def listrows(db, table, pid):
    return [
        dict(r.data, key=r.id, created=r.created.isoformat())
        for r in db.execute(
            select(table).where(table.c.pid == pid).order_by(table.c.created.desc())
        )
    ]


def lock(db, pid):
    db.execute(
        update(profiles).where(profiles.c.id == pid).values(data=profiles.c.data)
    )


def save(db, pid, rows, source, extra=None):
    lock(db, pid)
    previous = list(db.scalars(select(batches.c.data).where(batches.c.pid == pid)))
    check(
        all(
            (x["source"] == "Synthetic template") == (source == "Synthetic template")
            for x in previous
        ),
        "Use an empty profile for templates. Never mix sample and private data.",
    )
    check(not overlaps(db, pid, rows), "Duplicate or overlapping reporting window")
    bid = t.key()
    meta = dict(source=source, count=len(rows), **(extra or {}))
    db.execute(
        batches.insert().values(
            pid=pid,
            id=bid,
            digest=hashlib.sha256(
                json.dumps(rows, sort_keys=True).encode()
            ).hexdigest(),
            data=meta,
        )
    )
    for k, table in facts.items():
        sub = [
            r
            for r in rows
            if r["kind"] == k
            or (k in ("content", "categories") and r["kind"] in ("snapshots", "daily"))
        ]
        if k in ("content", "categories"):
            sub = list({r["id"]: r for r in sub}.values())
        if sub:
            db.execute(
                table.insert(),
                [
                    dict(
                        pid=pid,
                        item=r["id"],
                        batch=bid,
                        start=r["start"],
                        end=r["end"],
                        data=r
                        if k != "categories"
                        else {"category": r.get("category")},
                    )
                    for r in sub
                ],
            )
    return dict(batch=bid)


@router.get("")
def index(u=User, db=DB):
    return dict(
        profiles=[
            dict(r.data, key=r.id)
            for r in db.execute(
                select(profiles)
                .where(profiles.c.uid == u.id)
                .order_by(profiles.c.created)
            )
        ],
        configured=oauth.configured(),
        reports=names,
    )


@router.post("")
def create(body: dict, u=User, db=DB):
    options = [
        "Gaming Channel",
        "College Vlogging Channel",
        "Technology Channel",
        "Instagram Reels Account",
    ]
    existing = index(u, db)["profiles"]
    check(len(existing) < 40, "Profile limit reached")
    if body.get("demo"):
        options = [
            (i, name, "Instagram" if i == 3 else "YouTube")
            for i, name in enumerate(options)
            if not any(p["demo"] and p["name"] == name for p in existing)
        ]
    else:
        options = [(None, body.get("name", "").strip(), body.get("platform"))]
    ids = []
    for i, name, platform in options:
        check(
            1 <= len(name) <= 80 and platform in ["Instagram", "YouTube"],
            "Choose a name and platform",
        )
        zone = body.get("timezone") or "Asia/Kolkata"
        try:
            ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            raise HTTPException(422, "Use an IANA timezone")
        pid = t.key()
        ids.append(pid)
        db.execute(
            profiles.insert().values(
                id=pid,
                uid=u.id,
                data=dict(name=name, platform=platform, timezone=zone, demo=i != None),
            )
        )
        db.execute(
            channels.insert().values(pid=pid, data=dict(name=name, platform=platform))
        )
        if i != None:
            save(db, pid, demo(i), "Synthetic demo")
    return dict(ids=ids)


@router.delete("/{pid}")
def remove(pid: str, u=User, db=DB):
    own(db, u, pid)
    db.execute(delete(profiles).where(profiles.c.id == pid))
    return dict(done=True)


@router.post("/{pid}/import")
def upload(pid: str, body: dict, u=User, db=DB):
    p = own(db, u, pid)
    check(not p["demo"], "Create a private profile first")
    try:
        raw = base64.b64decode(body["encoded"], validate=True)
    except Exception:
        raise HTTPException(422, "Bad encoding")
    try:
        result, rows = parse(db, pid, p, raw, body)
    except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
        raise HTTPException(422, "Check header mappings and window")
    sample = "Example data" in result["headers"] and any(
        r[result["headers"].index("Example data")] == "Synthetic"
        for r in result["sample"]
        if len(r) == len(result["headers"])
    )
    result["synthetic"] = sample
    if body.get("commit"):
        check(not result["errors"], "Resolve preview errors first")
        result.update(
            save(
                db,
                pid,
                rows,
                "Synthetic template" if sample else body["ext"].upper(),
                dict(mapping=result["mapping"], units=result["units"]),
            )
        )
    return result


@router.delete("/{pid}/{kind}/{key}")
def drop(pid: str, kind: str, key: str, u=User, db=DB):
    own(db, u, pid)
    table = (records | {"batches": batches}).get(kind)
    check(table is not None, "Unknown resource")
    check(
        db.execute(delete(table).where(table.c.pid == pid, table.c.id == key)).rowcount,
        "Record unavailable",
    )
    return dict(done=True)


def rawrows(db, pid, view=None):
    return {
        k: list(db.scalars(select(tb.c.data).where(tb.c.pid == pid)))
        for k, tb in facts.items()
        if k not in ["content", "categories"] and (k!="retention" or view in (None,"retention"))
    }


def bundle(db, pid, p, b):
    view=b.get("view")
    f = rawrows(db, pid,view)
    f.setdefault("retention",[])
    rows = f.pop("daily") + f.pop("snapshots")
    fmt = b.get("format")
    if fmt:
        rows = [r for r in rows if r["format"] == fmt]
        f = {k: [r for r in vs if r["format"] == fmt] for k, vs in f.items()}
    daily = bool(rows) and all(r["kind"] == "daily" for r in rows)
    a, z = b.get("start"), b.get("end")
    growth = None
    if a or z:
        check(
            daily and a and z and a <= z,
            "Date filters need daily rows and valid bounds",
        )
        days = (date.fromisoformat(z) - date.fromisoformat(a)).days + 1
        prev = (date.fromisoformat(a) - timedelta(days=days)).isoformat()
        before = [r for r in rows if prev <= r["start"] < a]
        rows = [r for r in rows if a <= r["start"] <= z]
        f = {
            k: [r for r in vs if a <= r["start"] <= r["end"] <= z]
            for k, vs in f.items()
        }
        if len({r["start"] for r in before}) == len(
            {r["start"] for r in rows}
        ) == days and {r["format"] for r in before} == {r["format"] for r in rows}:
            x, y = metrics(before).get("views"), metrics(rows).get("views")
            if x and y != None:
                growth = round(100 * (y / x - 1), 2)
    if b.get("age") != "" and b.get("age") != None:
        check(daily, "Matched ages need daily metrics")
        rows = [
            r
            for r in rows
            if r.get("published")
            and (
                date.fromisoformat(r["start"]) - date.fromisoformat(r["published"][:10])
            ).days
            == int(b["age"])
        ]
        growth = None
    cuts = b.get("cuts", [30, 60, 180, 600])
    check(
        0 < len(cuts) <= 10 and sorted(set(cuts)) == cuts and min(cuts) > 0,
        "Use increasing positive duration bounds",
    )
    data = analyze(rows, cuts, b.get("hi"))
    if not rows and f["totals"] and len(f["totals"]) == 1:
        data["summary"] = metrics(f["totals"])
        data["summary"].pop("items", None)
    if len(f["totals"]) == 1 and "reach" in f["totals"][0]:
        data["summary"]["channelReach"] = f["totals"][0]["reach"]
    window = (
        (
            a + " to " + z
            if a
            else min(r["start"] for r in rows) + " to " + max(r["end"] for r in rows)
            if rows and all(r["start"] for r in rows)
            else "Unspecified period"
        )
        + " / "
        + (fmt or "All formats")
    )
    if b.get("age") not in ("", None):
        window += " / age " + str(b["age"]) + "d"
    return dict(
        **data,
        **f,
        daily=daily,
        growth=growth,
        window=window,
        batches=listrows(db, batches, pid),
        **{k: listrows(db, tb, pid) if view is None or view=={"ideas":"planner","annotations":"retention","variants":"performance"}.get(k,k) else [] for k,tb in records.items()},
        connection=oauth.status(db, pid),
    )


def record(db, pid, k, b):
    tb = records[k]
    key = b.pop("key", None)
    b.pop("created", None)
    check(
        all(
            isinstance(v, (str, int, float, bool))
            and (len(str(v)) <= 4000 or name == "image")
            for name, v in b.items()
        ),
        "Invalid fields",
    )
    check(
        all(
            isinstance(v, str)
            for name, v in b.items()
            if name
            in (
                "title",
                "hypothesis",
                "status",
                "category",
                "design",
                "platform",
                "note",
                "id",
            )
        ),
        "Text fields required",
    )
    check("image" not in b or k == "variants", "Unexpected attachment")
    if k == "experiments":
        check(b.get("hypothesis") and b.get("metric"), "Hypothesis and metric required")
        check(float(b.get("sample") or 0) >= 0, "Invalid sample")
        if b.get("binary"):
            for arm in ("control", "variant"):
                b[arm + "CI"] = interval(float(b[arm + "Wins"]), float(b[arm + "N"]))
    if k == "variants":
        check(b.get("title"), "Title required")
        for kpi in ["impressions", "clicks", "watch", "ctr"]:
            if b.get(kpi) not in (None, ""):
                check(
                    0 <= float(b[kpi]) <= (100 if kpi == "ctr" else 1e15),
                    "Invalid variant metric",
                )
        if b.get("image"):
            try:
                im = Image.open(
                    io.BytesIO(
                        base64.b64decode(b["image"].split(",")[1], validate=True)
                    ),
                    formats=["JPEG", "PNG", "WEBP"],
                )
                check(im.width * im.height <= 16000000, "Image too large")
                im.thumbnail((720, 405))
                out = io.BytesIO()
                im.convert("RGB").save(out, "JPEG", quality=84)
                b["image"] = "data:image/jpeg;base64," + file(out.getvalue())["encoded"]
            except Exception:
                raise HTTPException(422, "Invalid thumbnail")
    if k == "ideas":
        check(
            b.get("title")
            and b.get("status")
            in [
                "Idea",
                "Research",
                "Script",
                "Recording",
                "Editing",
                "Ready",
                "Published",
            ],
            "Check title and status",
        )
    if k == "annotations":
        check(
            b.get("id") and b.get("note") and float(b["second"]) >= 0,
            "Add a timestamp and note",
        )
    for field in ("day", "start", "end"):
        if b.get(field):
            date.fromisoformat(b[field])
    check(
        not b.get("start") or not b.get("end") or b["start"] <= b["end"],
        "End before start",
    )
    if key:
        check(
            db.execute(
                update(tb).where(tb.c.pid == pid, tb.c.id == key).values(data=b)
            ).rowcount,
            "Missing record",
        )
    else:
        key = t.key()
        db.execute(tb.insert().values(id=key, pid=pid, data=b))
    if k == "ideas":
        db.execute(
            delete(calendar).where(calendar.c.pid == pid, calendar.c.idea == key)
        )
        if b.get("day"):
            db.execute(calendar.insert().values(pid=pid, idea=key, day=b["day"]))
    return dict(key=key)


@router.post("/{pid}/{action}")
def run(pid: str, action: str, body: dict, request: Request, u=User, db=DB):
    p = own(db, u, pid)
    try:
        if action == "scenario":
            return scenario(body)
        if action in records and action != "reports":
            return record(db, pid, action, body)
        if action == "oauth":
            check(
                not p["demo"]
                and not db.scalar(
                    select(t.assign.c.id).where(
                        t.assign.c.uid == u.id, t.assign.c.experiment == "browser-demo"
                    )
                ),
                "Use a permanent private account",
            )
            return oauth.handle(db, pid, p, body, save)
        if action == "export":
            return dict(
                profile=p,
                **rawrows(db, pid),
                batches=listrows(db, batches, pid),
                **{k: listrows(db, tb, pid) for k, tb in records.items()},
            )
        if action == "csv":
            items = listrows(db, records["ideas"], pid)
            keys = list(dict.fromkeys(k for item in items for k in item))
            return file(safe_csv([keys] + [[r.get(k) for k in keys] for r in items]))
        data = bundle(db, pid, p, body if action=="dashboard" else dict(body,view="experiments" if action=="report" else "topics"))
        if action == "dashboard":
            return data
        if action == "topics":
            return topics(data["videos"], request.app.state.ml)
        if action == "report":
            name = body["name"]
            if name in names[:2]:
                check(
                    data["daily"]
                    and body.get("start")
                    and (
                        date.fromisoformat(body["end"])
                        - date.fromisoformat(body["start"])
                    ).days
                    == (6 if name == names[0] else 29),
                    "Select 7 or 30 days of daily data",
                )
            if name == names[3]:
                check(p["platform"] == "Instagram", "Choose Instagram")
            raw = report(
                name,
                dict(
                    p,
                    demo=p["demo"]
                    or any(
                        x["source"] == "Synthetic template" for x in data["batches"]
                    ),
                ),
                data,
                data["window"],
                body["ext"],
            )
            record(
                db,
                pid,
                "reports",
                dict(name=name, window=data["window"], ext=body["ext"]),
            )
            return file(raw)
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
        raise HTTPException(422, "Check values and required fields")
    raise HTTPException(404, "Unknown operation")
