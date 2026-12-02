"""Single initialisation entry point: ``python -m mailflow_app.cli init`` (migrations, then fictional seed in
development only). Also: ``migrate``, ``seed``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from .config import get_settings
from .db import make_engine, make_session_factory
from .ingestion import ingest, load_fixture_file

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_LOCK = 724_001  # pg advisory lock id: one migrator at a time


def alembic_config(database_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def migrate(database_url: str) -> None:
    engine = make_engine(database_url)
    with engine.connect() as conn:
        conn.execute(text("SELECT pg_advisory_lock(:k)"), {"k": MIGRATION_LOCK})
        try:
            cfg = alembic_config(database_url)
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
            conn.commit()
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": MIGRATION_LOCK})
            conn.commit()
    engine.dispose()


def seed() -> dict[str, int]:
    settings = get_settings()
    if not (settings.is_development and settings.seed_fixtures):
        raise SystemExit("Seeding fictional fixtures requires MAILFLOW_ENV=development and MAILFLOW_SEED_FIXTURES=true")
    factory = make_session_factory(make_engine(settings.database_url))
    report = ingest(factory, load_fixture_file(settings.fixtures_path), max_attempts=settings.job_max_attempts)
    return {"inserted": len(report.inserted), "unchanged": len(report.unchanged), "conflicting": len(report.conflicting)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mailflow")
    parser.add_argument("command", choices=("init", "migrate", "seed"))
    args = parser.parse_args(argv)
    settings = get_settings()
    if args.command in ("init", "migrate"):
        migrate(settings.database_url)
        print("migrations: up to date")
    if args.command == "seed" or (args.command == "init" and settings.is_development and settings.seed_fixtures):
        print(f"fictional fixtures: {seed()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
