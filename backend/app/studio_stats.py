from collections import defaultdict
from datetime import date, timedelta
from statistics import median

from .studio_import import check


def divide(a, b):
    return a / b if a is not None and b else None


def complete(rows, k):
    return sum(r[k] for r in rows) if rows and all(k in r for r in rows) else None


def metrics(rows):
    d = {
        k: complete(rows, k)
        for k in "views impressions clicks watch shares likes comments saves gained lost net follows unfollows plays".split()
    }
    d["items"] = len({r["id"] for r in rows})
    for k in ("ctr", "avg", "apv", "completion"):
        w = "impressions" if k == "ctr" else "views"
        if len(rows) == 1:
            d[k] = rows[0].get(k)
        elif d[w] and all(k in r for r in rows):
            d[k] = sum(r[k] * r[w] for r in rows) / d[w]
    if d["watch"] is not None:
        d["watchHours"] = d["watch"] / 3600
    if d["gained"] != None and d["lost"] != None:
        d["net"] = d["gained"] - d["lost"]
    if d["follows"] != None and d["unfollows"] != None:
        d["followerChange"] = d["follows"] - d["unfollows"]
    reach = complete(rows, "reach")
    if reach != None:
        d["reachSum"] = reach
        if len(rows) == 1:
            d["reach"] = reach
    for k in ["shares", "saves"]:
        if reach and d[k] != None:
            d[k + "PerReach"] = 100 * d[k] / reach
    if d["views"] and d["gained"] != None:
        d["conversion"] = 100 * d["gained"] / d["views"]
    if any(r.get("format") == "Reel" for r in rows) and not reach:
        return {k: round(v, 4) for k, v in d.items() if v is not None}
    eng = ["likes", "shares", "comments"] + (["saves"] if reach else [])
    if rows and all(d[k] != None for k in eng) and (reach or d["views"]):
        d["engagement"] = 100 * sum(d[k] for k in eng) / (reach or d["views"])
    return {k: round(v, 4) for k, v in d.items() if v != None}


def groups(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[key(r)].append(r)
    return out


def age(r):
    if r.get("published") and r["start"]:
        return (
            (
                date.fromisoformat(r["start"]) - date.fromisoformat(r["published"][:10])
            ).days,
            (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days + 1,
        )


def insights(rows, hi):
    out = []

    def add(r, label, evidence, possible, test):
        out.append(
            dict(
                title=r.get("title", r["id"]),
                observation=label,
                evidence=evidence,
                possible=possible,
                test=test,
                limit="Sample chhota ho sakta hai. Kaaran confirm nahi hai."
                if hi
                else "Observational only. Audience mix may differ.",
            )
        )

    for cohort, rs in groups(rows, lambda r: (r["format"], age(r))).items():
        if not cohort[1] or len(rs) < 3:
            continue

        def compare(r, k):
            s = [a[k] for a in rs if k in a]
            if k not in r or len(s) < 3:
                return 0
            return r[k] - median(s)

        for r in rs:
            ctr, apv = compare(r, "ctr"), compare(r, "apv")
            base = f"{cohort[0]} · day {cohort[1][0]} · {len(rs)} observations"
            if ctr * apv < 0 and r.get("impressions") and r.get("views"):
                add(
                    r,
                    (
                        "CTR upar, retention neeche"
                        if hi
                        else "Higher CTR, lower retention"
                    )
                    if ctr > 0
                    else (
                        "CTR neeche, retention upar"
                        if hi
                        else "Lower CTR, higher retention"
                    ),
                    base
                    + f" · vs medians {ctr:+.2f} / {apv:+.2f} pp · {r['impressions']:g} impressions",
                    "Opening aur title alag ho sakte hain"
                    if hi
                    else "The opening may differ from the title promise",
                    "Pehle 10 seconds ka A/B test karein"
                    if hi
                    else "Test a different opening with the same title",
                )
        for k in ("shares", "gained"):
            ratios = [(r[k] / r["views"], r) for r in rs if k in r and r.get("views")]
            if len(ratios) >= 3:
                x, r = max(ratios, key=lambda a: a[0])
                m = median(v for v, _ in ratios)
                if x > m:
                    add(
                        r,
                        k + (" ka rate zyada" if hi else " rate above median"),
                        base + f" · {x:.2%} vs {m:.2%} · n={len(ratios)}",
                        "Topic useful ho sakta hai"
                        if hi
                        else "Topic may have practical value",
                        "Isi topic ka follow-up test karein"
                        if hi
                        else "Test one follow-up in the same format",
                    )
    for cat, rs in groups(
        rows, lambda r: (r.get("category"), r["format"], age(r))
    ).items():
        if not cat[0] or not cat[2] or len(rs) < 4:
            continue
        data = sorted(rs, key=lambda r: r["start"])
        half = len(data) // 2
        a, b = metrics(data[:half]), metrics(data[-half:])
        if "engagement" in a and b.get("engagement", 0) > a["engagement"]:
            add(
                data[-1],
                cat[0] + (" mein engagement badha" if hi else " engagement rose"),
                f"{half} + {half} · {a['engagement']}% → {b['engagement']}%",
                "Naya angle?" if hi else "Audience or topic mix may have changed",
                "Ek hi format dobara test karein"
                if hi
                else "Repeat the format with matched distribution",
            )
    for rs in groups(rows, lambda r: r["id"]).values():
        dated = sorted(
            (r for r in rs if r["start"] and "views" in r), key=lambda r: r["start"]
        )
        for a, b in zip(dated, dated[1:]):
            if (
                a["kind"] == b["kind"] == "daily"
                and date.fromisoformat(b["start"]) - date.fromisoformat(a["end"])
                == timedelta(days=1)
                and a["views"] > b["views"]
            ):
                add(
                    b,
                    "Views ghate" if hi else "Daily views declined",
                    f"{a['start']} {a['views']:g} → {b['start']} {b['views']:g}",
                    "Video purana ho raha hai" if hi else "Normal ageing is possible",
                    "Same age par compare karein"
                    if hi
                    else "Compare a follow-up at matched ages",
                )
    samples = {}
    for r in out:
        samples.setdefault(r["observation"], r)
    return (list(samples.values()) + [r for r in out if r not in samples.values()])[:30]


def analyze(rows, buckets, hi=False):
    videos = [
        dict(
            {
                k: v
                for k, v in rs[-1].items()
                if not isinstance(v, (float, int)) or k == "duration"
            },
            **metrics(rs),
            start=min(x["start"] for x in rs),
            end=max(x["end"] for x in rs),
        )
        for rs in groups(
            sorted(rows, key=lambda r: r["end"]), lambda r: r["id"]
        ).values()
    ]

    out = []
    for r in rows:
        if not r.get("published"):
            continue
        day = date.fromisoformat(r["published"][:10])
        v = r.get("duration")
        out.append(
            dict(
                r,
                weekday=day.strftime("%A"),
                hour=r["published"][11:13] or "Unknown",
                week="Weekend" if day.weekday() > 4 else "Weekday",
                bucket=(
                    "Unknown"
                    if v is None
                    else next(
                        (f"≤ {n}s" for n in buckets if v <= n), f"> {buckets[-1]}s"
                    )
                ),
                age=str(age(r) or "Unknown"),
            )
        )
    panels = {}
    for k in ("weekday", "hour", "week", "category", "format", "bucket", "age"):
        pool = out if k in ("weekday", "hour", "week", "age") else rows
        if k == "bucket":
            pool = [
                dict(
                    r,
                    bucket=next(
                        (f"≤ {n}s" for n in buckets if r["duration"] <= n),
                        f"> {buckets[-1]}s",
                    ),
                )
                for r in rows
                if "duration" in r
            ]
        panels[k] = [
            dict(
                label=name,
                n=len(rs),
                viewsPerItem=divide(complete(rs, "views"), len({q["id"] for q in rs})),
                **metrics(rs),
            )
            for name, rs in groups(
                pool,
                lambda r: (
                    (r["format"] + " · " if k != "format" else "")
                    + r.get(k, "Unclassified")
                ),
            ).items()
        ]
    return dict(
        summary=metrics(rows), videos=videos, panels=panels, insights=insights(rows, hi)
    )


def topics(rows, ml):
    import numpy as np
    from sklearn.cluster import AgglomerativeClustering

    from src.recommendation.embeddings import Encoder

    videos = [
        r
        for r in rows
        if "views" in r
        and any(r.get(k) for k in ("topic", "title", "category", "description", "tags"))
    ]
    check(len(videos) > 0, "Views needed for suggestions")
    group = max(groups(videos, lambda r: (r["format"], age(r))).values(), key=len)[:250]
    docs = [
        " ".join(
            str(r.get(k, ""))[:320]
            for k in ["topic", "category", "tags", "title", "description"]
        ).strip()
        for r in group
    ]
    check(all(docs), "Add titles or metadata to analyze topics")
    with ml.language_lock:
        if not hasattr(ml, "multi"):
            ml.multi = Encoder("multi")
        x = ml.multi.encode(docs)
    labels = (
        AgglomerativeClustering(
            n_clusters=None, distance_threshold=0.35, metric="cosine", linkage="average"
        ).fit_predict(x)
        if len(group) > 1
        else [0]
    )
    base = median(r["views"] for r in group)
    result = []
    for ids in groups(range(len(group)), lambda i: labels[i]).values():
        r = group[ids[0]]
        title = r.get("topic") or r.get("category") or r.get("title", docs[ids[0]])[:65]
        score = median(group[i]["views"] for i in ids)
        nearest = np.argsort(-(x @ x[ids[0]]))
        result.append(
            dict(
                topic=title,
                n=len(ids),
                median=score,
                related=[group[i].get("title", group[i]["id"]) for i in ids[:5]],
                similar=[
                    group[i].get("title", group[i]["id"])
                    for i in nearest
                    if i != ids[0]
                ][:3],
                suggestion=title
                + " • "
                + (
                    "Part 2: new questions"
                    if score > base
                    else "A beginner’s perspective"
                ),
                test="Compare two hooks at equal age",
                limit="Underexplored · insufficient evidence"
                if len(ids) < 3
                else "Historical association only",
            )
        )
    return dict(
        base=base,
        n=len(group),
        age=age(group[0]),
        format=group[0]["format"],
        diversity=round(1 - sum((r["n"] / len(group)) ** 2 for r in result), 3),
        clusters=sorted(result, key=lambda r: -r["median"]),
    )


def scenario(d):
    i, c, m, s = (float(d[k]) for k in ["impressions", "ctr", "minutes", "conversion"])
    check(
        0 <= i < 1e15 and 0 <= c <= 100 and 0 <= m <= 1440 and 0 <= s <= 100,
        "Invalid scenario",
    )
    return dict(
        clicks=i * c / 100,
        watchHours=i * c / 100 * m / 60,
        subscribers=i * c / 100 * s / 100,
    )


def interval(x, n):
    check(
        0 <= x <= n and n > 0 and n.is_integer() and x.is_integer(),
        "Check binary successes and trials",
    )
    p = x / n
    z = 1.96
    mid = p + z * z / (2 * n)
    a = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return [round(100 * (mid + v) / (1 + z * z / n), 2) for v in (-a, a)]
