"""Frozen SQLAlchemy schema for Alembic revision 0001."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    Index,
    MetaData,
    Table,
    UniqueConstraint,
)
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as FK
from sqlalchemy import Integer as I
from sqlalchemy import String as S


def now():
    return datetime.now(timezone.utc)


def key():
    return uuid.uuid4().hex


def pk():
    return C("id", S(96), primary_key=True, default=key)


def ts():
    return C("created", DateTime(timezone=True), nullable=False, default=now)


def owner(unique=False):
    return C(
        "uid",
        FK("accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        unique=unique,
    )


def vid():
    return C("video_id", FK("videos.id"), nullable=False, index=True)


def ref():
    return C(
        "sid", FK("viewing_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )


def data():
    return C("data", JSON, nullable=False, default=dict)


M = MetaData()


def table(name, *fields):
    return Table(name, M, pk(), *fields, ts())


users = table(
    "accounts",
    C("email", S(320), nullable=False, unique=True),
    C("password_hash", S(512), nullable=False),
    C("role", S(16), default="user", nullable=False),
    C("demo", Boolean, default=False),
    C("rev", I, default=0, nullable=False),
    CheckConstraint("role IN ('user','admin','locked')"),
)
profiles = table("profiles", owner(True), C("name", S(64), nullable=False))
prefs = table("preferences", owner(True), data())
tokens = table(
    "refresh_sessions",
    owner(),
    C("digest", S(64), unique=True, nullable=False),
    C("expires", DateTime(timezone=True), nullable=False),
)
cats = table("categories", C("name", S(80), unique=True, nullable=False))
creators = table("creators")
videos = table(
    "videos",
    C("title", S(320)),
    C("category", FK("categories.id"), index=True),
    C("creator_id", FK("creators.id"), index=True),
    C("duration", I),
    C("description", S(2048)),
)
sessions = table("viewing_sessions", owner(), C("ended", DateTime(timezone=True)))
events = table(
    "events",
    owner(),
    ref(),
    C("video_id", FK("videos.id")),
    C("kind", S(32)),
    data(),
    C("seq", I, nullable=False),
    C("client_id", S(96), nullable=False),
    UniqueConstraint("uid", "client_id"),
    UniqueConstraint("uid", "seq"),
)
Index("event_timeline", events.c.uid, events.c.created, events.c.seq)
watch = table(
    "watch_history",
    owner(),
    ref(),
    vid(),
    C("seconds", Float),
    UniqueConstraint("uid", "sid", "video_id"),
)
searches = table("search_history", owner(), C("query", S(160)))
votes = table(
    "votes", owner(), vid(), C("kind", S(16)), UniqueConstraint("uid", "video_id")
)
saved = table("saved_videos", owner(), vid(), UniqueConstraint("uid", "video_id"))
follows = table(
    "creator_follows",
    owner(),
    C("creator_id", FK("creators.id")),
    UniqueConstraint("uid", "creator_id"),
)
impressions = table("impressions", owner(), vid(), ref(), C("position", I))
versions = table("model_versions", C("mode", S(32)), data())
results = table(
    "recommendation_results",
    owner(),
    C("version", FK("model_versions.id")),
    C("rev", I),
    data(),
)
assign = table(
    "experiment_assignments",
    owner(),
    C("experiment", S(64)),
    C("arm", S(32)),
    UniqueConstraint("uid", "experiment"),
)
