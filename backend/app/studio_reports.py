import base64
import csv
import io

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from .studio_import import check


def safe_csv(rows):
    s = io.StringIO()
    csv.writer(s, quoting=csv.QUOTE_ALL).writerows(
        [
            [
                "'" + v
                if isinstance(v, str)
                and v.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
                else v
                for v in r
            ]
            for r in rows
        ]
    )
    return s.getvalue().encode("utf-8-sig")


names = [
    "Weekly channel",
    "Monthly performance",
    "Video comparison",
    "Instagram Reels",
    "Content strategy",
    "Experiment",
]


def report(name, p, data, window, ext):
    check(name in names and ext in ["csv", "pdf"], "Unknown report")
    d = data["summary"]
    rows = sorted(data["videos"], key=lambda r: -r.get("views", -1))
    if name == names[4]:
        rows = [dict(title=g["label"], **g) for g in data["panels"]["category"]]
    if name == names[-1]:
        rows = data["experiments"]
    check(rows, "No matching records for report")
    meta = [
        name + " report",
        ("DEMO DATA / synthetic" if p["demo"] else "Creator data")
        + "    /    "
        + p["name"]
        + "    /    "
        + p["platform"],
        window,
        "Source: " + ", ".join(sorted(set(b["source"] for b in data["batches"]))),
        "CTR = clicks per 100 impressions. Watch = seconds watched. Views = platform-reported views.",
        "Missing values are unavailable. Observational records cannot establish cause.",
        "Reach sums can repeat people. Averages use reported views or impressions as weights.",
    ]
    if ext == "csv":
        keys = list(dict.fromkeys(k for r in rows for k in r))
        return safe_csv(
            [[s] for s in meta]
            + [list(d), list(d.values()), keys]
            + [[r.get(k) for k in keys] for r in rows]
        )
    s = io.BytesIO()
    c = Canvas(s, pagesize=(612, 792))
    c.setTitle("GanthGobhi · "+name)
    c.setAuthor("GanthGobhi")

    def label(x, y, msg, size=10, color="#29263C", bold=False, width=525):
        c.setFillColor(HexColor(color))
        font = "Helvetica-Bold" if bold else "Helvetica"
        c.setFont(font, size)
        text = " ".join(str(msg).split())
        while c.stringWidth(text, font, size) > width:
            text = text[:-4] + "..."
        c.drawString(x, y, text)

    c.setFillColor(HexColor("#151820"))
    c.rect(0, 604, 612, 188, fill=1, stroke=0)
    label(40, 750, "GanthGobhi    /    CREATOR STUDIO", 10, "#A3E635", True)
    label(40, 704, meta[0], 25, "#ffffff", True)
    label(40, 667, meta[1], 13, "#C9BDFF", True)
    label(40, 635, window, 11, "#ffffff")
    for i, k in enumerate(["items", "views", "watchHours", "shares"]):
        label(40 + i * 135, 565, k.upper(), 9, "#6550BB", True)
        label(40 + i * 135, 539, f"{d[k]:,.1f}" if k in d else "N/A", 17, bold=True)
    lab = (
        "sample"
        if name == names[-1]
        else next(
            (
                k
                for k in [
                    "views",
                    "watch",
                    "likes",
                    "shares",
                    "impressions",
                    "reachSum",
                    "items",
                ]
                if any(k in r for r in rows)
            ),
            "views",
        )
    )
    rows = sorted(rows, key=lambda r: -float(r.get(lab) or 0))
    label(
        40,
        493,
        "Top records by " + lab + "    /    " + str(len(rows)) + " records",
        14,
        bold=True,
    )
    peak = max(float(r.get(lab) or 0) for r in rows) or 1
    for i, r in enumerate(rows[:9]):
        y = 459 - i * 29
        v = r.get(lab)
        label(
            40, y, r.get("title") or r.get("hypothesis") or r.get("id"), 10, width=224
        )
        c.setFillColor(HexColor("#7654E0"))
        c.roundRect(275, y - 2, 205 * float(v or 0) / peak, 11, 2, fill=1, stroke=0)
        label(496, y, str(v or 0) if v != None else "N/A", 10, bold=True, width=75)
    detail = (
        (
            rows[0].get("conclusion")
            or rows[0].get("results")
            or "No conclusion recorded"
        )
        if name == names[-1]
        else (
            data["insights"][0]["observation"] + " / " + data["insights"][0]["test"]
            if data["insights"]
            else "Collect matched-age observations before interpreting differences."
        )
    )
    label(40, 185, detail, 11, "#6550BB", True)
    for i, text in enumerate(meta[3:]):
        label(40, 139 - i * 20, text, 10)
    label(40, 30, "LOCAL ANALYSIS      /      " + p["timezone"], 9, "#6550BB", True)
    c.save()
    return s.getvalue()


def file(raw):
    return dict(encoded=base64.b64encode(raw).decode())
