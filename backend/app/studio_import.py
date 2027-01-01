"""Strict, bounded, local tabular imports. All dates are inclusive."""

import csv
import io
import math
import random
import re
import zipfile
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from defusedxml.ElementTree import fromstring
from fastapi import HTTPException
from openpyxl import load_workbook
from sqlalchemy import select

from .creator_schema import facts

common = dict(
    id="video id|media id|reel id|post id|reel identifier|video|content|permalink",
    title="video title|caption|post caption|reel caption",
    published="video publish time|publish time|publication date|date published|published at|video publication date",
    duration="duration sec|duration seconds|video duration|reel duration|duration s",
    format="content type|post type|media type",
    category="content category",
    description="video description",
    tags="hashtags",
    topic="topics",
    date="reporting date|day",
    start="start date",
    end="end date",
    views="video views",
    likes="reactions",
    comments="",
    shares="",
    watch="watch time seconds|watch time s",
    hours="watch time hours|watch time hrs",
    minutes="watch time minutes",
    avg="average view duration|average watch time|average watch time seconds|average watch time s",
    apv="average percentage viewed|avg percentage viewed",
    completion="completion rate",
    second="timestamp|elapsed seconds",
    retention="audience retention|retention percent",
)
yt = dict(
    impressions="",
    ctr="impressions click through rate|impressions ctr|click through rate",
    clicks="views from impressions",
    gained="subscribers gained",
    lost="subscribers lost",
    net="subscribers",
    source="traffic source",
)
ig = dict(
    reach="accounts reached",
    plays="",
    saves="saved",
    follows="new follows",
    unfollows="",
)
units = {
    "watch": "seconds",
    "duration": "seconds",
    "avg": "seconds",
    "second": "seconds",
    "hours": "hours",
    "minutes": "minutes",
    "ctr": "%",
    "apv": "%",
    "completion": "%",
    "retention": "%",
}


def fields(platform):
    return common | (yt if platform == "YouTube" else ig)


def norm(s):
    return " ".join(re.findall(r"\w+", s.lower().replace("_", " ")))


def check(ok, message):
    if not ok:
        raise HTTPException(422, message)


def clean(v):
    if v is None:
        return ""
    if isinstance(v, (time, datetime, date)):
        return v.isoformat()
    if isinstance(v, timedelta):
        return str(v.total_seconds())
    return str(v).strip()


def grid(raw, ext):
    check(0 < len(raw) <= 5 * 1024**2, "File limit 5 MiB")
    if ext == "xlsx":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            check(
                len(z.infolist()) < 400
                and sum(i.file_size for i in z.infolist()) < 24 * 1024**2,
                "Workbook expansion limit",
            )
            for name in z.namelist():
                check(
                    not name.lower().endswith((".bin", ".vba"))
                    and "externalLinks" not in name,
                    "Macros and external links disabled",
                )
                if name.endswith((".xml", ".rels")):
                    root = fromstring(z.read(name), forbid_dtd=True)
                    check(
                        not any(a.tag.endswith("}f") for a in root.iter()),
                        "Replace formulas with values",
                    )
        book = load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
        sheet = book.worksheets[0]
        check(
            (sheet.max_column or 999) <= 90 and (sheet.max_row or 99999) <= 5001,
            "Workbook dimensions exceed limit",
        )
        rows = []
        for row in sheet.iter_rows(max_col=sheet.max_column, max_row=sheet.max_row):
            rows.append(
                [
                    str(c.value * 100) + "%"
                    if isinstance(c.value, (float, int)) and "%" in c.number_format
                    else clean(c.value)
                    for c in row
                ]
            )
        book.close()
        while rows and rows[0] and not rows[0][-1]:
            for row in rows:
                row.pop()
    else:
        check(ext == "csv", "Choose CSV or XLSX")
        txt = raw.decode(
            "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        )
        check("\0" not in txt, "Unexpected encoding")
        first = txt.splitlines()[0]
        rows = []
        for row in csv.reader(
            io.StringIO(txt), delimiter=max(",;\t", key=first.count), strict=True
        ):
            check(len(row) <= 90 and len(rows) < 5001, "Limit 5000 rows and 90 columns")
            if any(row):
                rows.append(list(map(clean, row)))
    check(
        len(rows) > 1 and all(rows[0]) and len(set(rows[0])) == len(rows[0]),
        "Use unique column names and at least one row",
    )
    check(
        all(len(v) <= 4000 and "\0" not in v for r in rows for v in r),
        "Invalid cell or cell exceeds 4000 characters",
    )
    return rows


def dt(s, tz):
    try:
        v = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        for pattern in [
            "%b %d, %Y",
            "%B %d, %Y",
            "%m/%d/%Y",
            "%d-%m-%Y",
            "%m/%d/%Y %H:%M",
            "%d %b %Y",
        ]:
            try:
                v = datetime.strptime(s, pattern)
                break
            except ValueError:
                continue
        else:
            raise ValueError("Use ISO dates")
    if v.tzinfo:
        v = v.astimezone(ZoneInfo(tz))
    return v.replace(tzinfo=None).isoformat() if ":" in s else v.date().isoformat()


def number(k, s):
    if ":" in s and units.get(k) == "seconds":
        a = list(map(float, s.split(":")))
        check(
            2 <= len(a) <= 3 and all(0 <= x < 60 for x in a[1:]) and a[0] >= 0,
            "Invalid time",
        )
        n = sum(v * 60**i for i, v in enumerate(a[::-1]))
    else:
        check("%" not in s or units.get(k) == "%", "Unexpected percentage")
        s = s.rstrip("%").strip()
        if "," in s:
            check(re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s), "Use a decimal point")
        n = float(s.replace(",", ""))
    check(math.isfinite(n) and abs(n) < 1e15 and (k == "net" or n >= 0), "Out of range")
    if k in ("completion", "ctr"):
        check(n <= 100, "Percent exceeds 100")
    if k not in units:
        check(n.is_integer(), "Expected whole count")
    return n


def row_data(data, p, options):
    tz = p["timezone"]
    r = {}
    for k, v in data.items():
        if v.lower() in ("", "-", "—", "n/a", "null", "na", "--"):
            continue
        if k in ("date", "start", "end", "published"):
            r[k] = dt(v, tz) if k == "published" else dt(v, tz)[:10]
        elif k in (
            "title",
            "description",
            "id",
            "topic",
            "tags",
            "category",
            "source",
            "format",
        ):
            r[k] = v
        else:
            r[k] = number(k, v)
    check(
        len(set(r) & {"hours", "minutes", "watch"}) <= 1, "Choose one watch time unit"
    )
    for k, m in [("hours", 3600), ("minutes", 60)]:
        if k in r:
            r["watch"] = round(r.pop(k) * m, 4)
    a = r.pop("date", None)
    r["start"] = a or r.get("start") or options.get("start") or ""
    r["end"] = a or r.get("end") or options.get("end") or ""
    if r["start"] or r["end"]:
        check(
            date.fromisoformat(r["start"]) <= date.fromisoformat(r["end"]),
            "Invalid reporting window",
        )
    check(
        not r.get("published") or not r["end"] or r["published"][:10] <= r["end"],
        "Published after reporting period",
    )
    r["format"] = r.get(
        "format",
        options.get("format") or ("Reel" if p["platform"] == "Instagram" else "Video"),
    )
    fmt = norm(r["format"])
    if fmt in (
        "reel",
        "reels",
        "instagram reel",
        "instagram reels",
        "ig reel",
        "ig reels",
    ):
        r["format"] = "Reel"
    elif fmt in ("short", "shorts", "youtube shorts", "youtube short"):
        r["format"] = "Short"
    elif fmt in ("video", "videos", "long form", "long form video", "youtube video"):
        r["format"] = "Video"
    total = any(
        r.get(k, "").lower() in ("total", "totals", "grand total", "overall")
        for k in ("id", "title")
    ) or options.get("totals", False)
    if not total:
        check(r.get("id") != "(total)", "Reserved ID")
        check(
            r["format"]
            in (["Reel"] if p["platform"] == "Instagram" else ["Video", "Short"]),
            "Choose a supported format",
        )
        check(0 < len(r.get("id", "")) <= 150, "Map a stable ID or permalink")
        check(not r["id"].startswith(("=", "+", "@")), "Invalid identifier")
    else:
        r["id"] = "(total)"
    if "retention" in r or "second" in r:
        check(
            "second" in r
            and "retention" in r
            and not total
            and r["second"] <= r.get("duration", 1e8),
            "Map both timestamp and retention",
        )
        kind = "retention"
    else:
        check(
            any(isinstance(v, float) and k != "duration" for k, v in r.items()),
            "Map at least one metric",
        )
        kind = (
            "totals"
            if total
            else (
                "traffic"
                if r.get("source")
                else "daily"
                if r["start"] and r["start"] == r["end"]
                else "snapshots"
            )
        )
    if "clicks" in r and r.get("impressions") and "ctr" not in r:
        check(r["clicks"] <= r["impressions"], "Clicks exceed impressions")
        r["ctr"] = 100 * r["clicks"] / r["impressions"]
    return dict(r, kind=kind)


def overlaps(db, pid, rows):
    seen = {}

    def key(r):
        return (
            "performance" if r["kind"] in ["daily", "snapshots"] else r["kind"],
            r["id"],
            r.get("source"),
            r.get("second"),
        )

    for k in ["daily", "snapshots", "traffic", "retention", "totals"]:
        t = facts[k]
        for r in db.scalars(select(t.c.data).where(t.c.pid == pid)):
            seen.setdefault(key(r), []).append(r)
    for r in rows:
        seen.setdefault(key(r), []).append(r)
    for group in seen.values():
        ordered = sorted(group, key=lambda r: r["start"])
        for a, b in zip(ordered, ordered[1:]):
            if not a["end"] or a["end"] >= b["start"]:
                return True
    return False


def parse(db, pid, p, raw, body):
    try:
        headers, *values = grid(raw, body["ext"])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            422, "Invalid file. Use a plain UTF-8 CSV or values-only XLSX."
        )
    schema = fields(p["platform"])
    aliases = {norm(v): k for k, a in schema.items() for v in [k, *a.split("|")] if v}
    mapping = {
        h: body.get("mapping", {}).get(h, aliases.get(norm(h), "")) for h in headers
    }
    keys = [k for k in mapping.values() if k]
    errors = []
    rows = []
    if len(set(keys)) != len(keys) or not set(keys) <= set(schema):
        errors.append("Map each field only once.")
    else:
        for i, row in enumerate(values, 2):
            if not any(row):
                continue
            try:
                check(len(row) == len(headers), "Column count mismatch")
                rows.append(
                    row_data(
                        {k: v for k, v in zip(mapping.values(), row) if k}, p, body
                    )
                )
            except (ValueError, HTTPException, OverflowError) as e:
                if len(errors) < 12:
                    errors.append(
                        f"Row {i}: "
                        + getattr(e, "detail", "Check dates, numbers and units")
                    )
    if not rows and not errors:
        errors.append("No usable rows")
    if rows and overlaps(db, pid, rows):
        errors.append(
            "Duplicate or overlapping window. Roll back the older batch or split the export."
        )
    return dict(
        headers=headers,
        fields=list(schema),
        units=units,
        mapping=mapping,
        sample=values[:3],
        preview=rows[:3],
        count=len(rows),
        errors=errors,
    ), rows


def demo(index):
    topics = [
        ["Horror Gaming", "Speedrun", "Survival", "Co-op"],
        ["College Vlogs", "Hostel", "Campus food", "Exam week"],
        ["Technology", "Phones", "AI tools", "Coding"],
        ["Travel", "Comedy", "Lifestyle", "Education"],
    ][index]
    rng = random.Random(93 + index)
    rows = []
    for i in range(100):
        kind = "Reel" if index == 3 else "Short" if i % 5 == 0 else "Video"
        day = date.today() - timedelta(days=100 - i)
        topic = topics[i % 4]
        n = rng.randint(12000, 90000)
        clicks = round(n * rng.uniform(0.025, 0.085))
        views = clicks + rng.randint(100, 900) * (1 if i % 4 else 4)
        duration = rng.randint(12, 59) if kind != "Video" else rng.randint(165, 950)
        ratio = rng.uniform(0.25, 0.88)
        a = dict(
            id=f"demo-{index}-{i}",
            title=f"{topic} / "
            + [
                "A first look",
                "Behind the scenes",
                "What I learned",
                "A small challenge",
                "My checklist",
            ][i // 4 % 5]
            + f" #{i + 1}",
            published=f"{day}T{10 + i % 11}:00:00",
            start=str(day),
            end=str(day),
            duration=duration,
            category=topic,
            topic=topic,
            format=kind,
        )
        b = dict(
            a,
            kind="daily",
            views=views,
            avg=ratio * duration,
            watch=views * ratio * duration,
            apv=ratio * 100,
            likes=views // 19,
            shares=views // rng.randint(28, 140),
            comments=views // 83,
        )
        if index == 3:
            b.update(
                reach=int(views * 0.81),
                plays=views,
                saves=views // 40,
                follows=views // 183,
            )
        else:
            b.update(
                impressions=n,
                clicks=clicks,
                ctr=100 * clicks / n,
                gained=views // rng.randint(90, 210),
                lost=views // 1200,
            )
        rows.append(b)
        for j in range(11):
            rows.append(
                dict(
                    a,
                    kind="retention",
                    second=round(duration * j / 10, 1),
                    retention=round(100 * (1 - j / 10) ** (1 / ratio - 1), 2),
                )
            )
    return rows
