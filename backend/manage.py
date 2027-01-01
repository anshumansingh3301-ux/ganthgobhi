"""Trusted local provisioning. Credentials are entered interactively, never as flags."""

import argparse
import getpass

from .app.auth import Registration, create
from .app.config import Settings
from .app.database import connect, migrate

profiles = {
    "gaming": ["Gaming"],
    "technology": ["Technology"],
    "finance": ["Finance"],
    "education": ["Education"],
    "vlogging": ["Daily Vlogs"],
    "comedy": ["Comedy"],
    "mixed": ["Gaming", "Finance", "Technology"],
    "new": [],
}


def provision(engine, profile, email, password):
    admin = profile == "admin"
    body = Registration(
        email=email, password=password, name="Admin" if admin else "Demo " + profile
    )
    with engine.begin() as db:
        return create(
            db,
            body,
            demo=not admin,
            role="admin" if admin else "user",
            categories=profiles.get(profile, []),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["admin", "demo", "migrate"])
    parser.add_argument("--profile", choices=profiles, default="new")
    args = parser.parse_args()
    cfg = Settings()
    if cfg.demo != (args.action == "demo") and args.action != "migrate":
        parser.error("Set RECMIND_DEMO=true only for demo profiles")
    engine = connect(cfg.database_url.get_secret_value())
    migrate(engine)
    if args.action != "migrate":
        email = input("New account email: ")
        password = getpass.getpass("New password (12-128 characters): ")
        try:
            provision(
                engine,
                "admin" if args.action == "admin" else args.profile,
                email,
                password,
            )
            print("Account created.")
        except Exception:
            raise SystemExit("Check the email, password length and account uniqueness.")
    engine.dispose()
