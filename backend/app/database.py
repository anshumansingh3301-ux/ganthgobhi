import csv

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.engine import make_url

from . import schema as t
from .config import HOME, MODES, ROOT


def connect(url):
    u = make_url(url)
    if u.get_backend_name() == "postgresql":
        u = u.set(drivername="postgresql+psycopg")
    if u.get_backend_name() not in ("sqlite", "postgresql"):
        raise ValueError("Unsupported database")
    sqlite = u.get_backend_name() == "sqlite"
    if sqlite:
        HOME.mkdir(exist_ok=True, parents=True)
        if not u.database or u.database == ":memory:":
            raise ValueError("Use a dedicated file")
    engine = create_engine(
        u,
        pool_pre_ping=True,
        pool_size=12,
        max_overflow=4,
        hide_parameters=True,
        connect_args={"check_same_thread": False, "timeout": 15}
        if sqlite
        else {"connect_timeout": 5},
    )
    if sqlite:

        @event.listens_for(engine, "connect")
        def pragmas(db, _):
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA busy_timeout=15000")

    return engine


def migrate(engine, seed=True):
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "backend/migrations"))
    with engine.begin() as db:
        names = set(inspect(db).get_table_names())
        if names and not {"accounts", "alembic_version"} <= names:
            raise ValueError("Use a dedicated API database")
        cfg.attributes["connection"] = db
        command.upgrade(cfg, "head")
        if seed and not db.scalar(select(t.videos.c.id).limit(1)):
            with (ROOT / "data/synthetic/synthetic_videos.csv").open(
                encoding="utf-8-sig"
            ) as f:
                rows = list(csv.DictReader(f))
            db.execute(
                t.cats.insert(),
                [dict(id=k, name=k) for k in sorted({r["category"] for r in rows})],
            )
            db.execute(
                t.creators.insert(),
                [dict(id=k) for k in sorted({r["creator_id"] for r in rows})],
            )
            db.execute(
                t.videos.insert(),
                [
                    dict(
                        id=r["video_id"],
                        duration=int(r["duration_seconds"]),
                        **{
                            k: r[k]
                            for k in ("title", "description", "category", "creator_id")
                        },
                    )
                    for r in rows
                ],
            )
            db.execute(t.versions.insert(), [dict(id=k + "-v1", mode=k) for k in MODES])
        if seed:
            db.execute(select(t.users.c.id).limit(1))
