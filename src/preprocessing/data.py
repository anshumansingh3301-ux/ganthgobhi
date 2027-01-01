import pandas as pd
from src.behaviour.observations import engagement
from src.utils.generate import DATA

ROOT = DATA.parents[1]


def prepare(v, e):
    v = v.drop_duplicates().copy().reset_index(drop=True)
    e = e.drop_duplicates().copy()
    for col in ["title", "tags", "description"]:
        v[col] = v[col].fillna("")
    v["category"] = v.category.fillna("Unknown")
    v["upload_date"] = pd.to_datetime(v.upload_date, errors="raise")
    e["timestamp"] = pd.to_datetime(e.timestamp, errors="raise")
    flags = ["liked", "disliked", "shared", "skipped"]
    e[flags] = e[flags].fillna(0)
    if (v.isna().any().any() or e.isna().any().any() or not v.video_id.is_unique
            or not e.video_id.isin(v.video_id).all() or (v.duration_seconds <= 0).any()
            or not e[flags].isin([0, 1]).all().all() or (e.liked + e.disliked > 1).any()
            or e.duplicated(["user_id", "video_id", "timestamp"]).any()):
        raise ValueError("Missing data, invalid IDs, flags or conflicting records")
    lookup = v.set_index("video_id")
    duration = e.video_id.map(lookup.duration_seconds)
    if ((e.timestamp < e.video_id.map(lookup.upload_date)).any()
            or not e.watch_duration.between(0, duration).all()
            or not e.watch_percentage.between(0, 100).all()
            or ((100*e.watch_duration/duration - e.watch_percentage).abs() > .00501).any()):
        raise ValueError("Invalid event time or viewing duration")
    v["text"] = (v.title + " " + v.description + " " + v.category + " " + v.tags
                 ).str.lower().str.replace(r"[^\w]+", " ", regex=True).str.strip()
    e["category"] = e.video_id.map(lookup.category)
    e["weight"] = engagement(e.watch_percentage,e.liked,e.shared,e.skipped,e.disliked)
    return v, e.sort_values("timestamp").reset_index(drop=True)


def load():
    return prepare(*(pd.read_csv(DATA/f"synthetic_{s}.csv") for s in ["videos", "interactions"]))
