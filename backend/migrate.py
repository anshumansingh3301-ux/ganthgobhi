"""Read-only SQLite source, dedicated empty PostgreSQL destination. Dry run is default."""

import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.pool import NullPool

from .app import schema as t
from .app.database import connect, migrate


def source_engine(path):
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    return create_engine(
        "sqlite://", creator=lambda: sqlite3.connect(uri, uri=True), poolclass=NullPool
    )


def transfer(path, url=None, legacy=False):
    src = source_engine(path)
    dest = None
    try:
        with src.connect() as db:
            db.exec_driver_sql("BEGIN")
            metadata = t.M
            if legacy:
                from src.behaviour.store import M as metadata
            if not set(metadata.tables) <= set(inspect(db).get_table_names()):
                raise ValueError(
                    "Expected a Phase 7 API database, not the Phase 5 terminal ledger"
                )
            tables = [
                table for table in metadata.sorted_tables if table is not t.tokens
            ]
            if not legacy:
                from .app.media_schema import tables as media_tables
                from .app.creator_schema import tables as creator_tables

                extras = media_tables + [
                    a for a in creator_tables if a.name != "studio_connections"
                ]

                tables.extend(
                    a for a in extras if a.name in inspect(db).get_table_names()
                )
            counts = {
                a.name: db.scalar(select(func.count()).select_from(a)) for a in tables
            }
            if url is None:
                return {
                    "dry_run": True,
                    "counts": counts,
                    "skipped": ([] if legacy else ["refresh_sessions"]),
                }
            dest = connect(url)
            if dest.dialect.name != "postgresql":
                raise ValueError("PostgreSQL required")
            if inspect(dest).get_table_names():
                raise ValueError("Destination must be empty")
            if legacy:
                metadata.create_all(dest)
            else:
                migrate(dest, seed=False)
            with dest.begin() as pg:
                for table in tables:
                    for chunk in db.execute(select(table)).mappings().partitions(500):
                        payload = [
                            {
                                k: v.replace(tzinfo=timezone.utc)
                                if isinstance(v, datetime)
                                else v
                                for k, v in r.items()
                            }
                            for r in chunk
                        ]
                        pg.execute(table.insert(), payload)
                    n = pg.scalar(select(func.count()).select_from(table))
                    if n != counts[table.name]:
                        raise RuntimeError("Row verification failed")
            return {
                "dry_run": False,
                "verified": counts,
                "skipped": ([] if legacy else ["refresh_sessions"]),
            }
    finally:
        src.dispose()
        if dest:
            dest.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--legacy",
        action="store_true",
        help="Archive Phase 5 tables to a separate empty database, without creating accounts",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            transfer(
                args.source,
                os.environ["RECMIND_TARGET_URL"] if args.apply else None,
                args.legacy,
            )
        )
    )
