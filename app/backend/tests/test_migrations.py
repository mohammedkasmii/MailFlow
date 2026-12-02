"""Migration checks: upgrade on an empty database, no drift between models and migrations, clean downgrade."""
from __future__ import annotations

from alembic import command
from sqlalchemy import inspect

from mailflow_app.cli import alembic_config, migrate

from .conftest import TEST_DB, reset_schema

APP_TABLES = {"messages", "attachments", "jobs", "classification_runs", "audit_events"}


def test_upgrade_check_downgrade_upgrade(engine):
    reset_schema(engine)
    migrate(TEST_DB)
    assert APP_TABLES <= set(inspect(engine).get_table_names())
    cfg = alembic_config(TEST_DB)
    command.check(cfg)  # raises if the models and the migrations differ
    command.downgrade(cfg, "base")
    assert not APP_TABLES & set(inspect(engine).get_table_names())
    migrate(TEST_DB)
    migrate(TEST_DB)  # idempotent: running the initialisation twice is harmless
    assert APP_TABLES <= set(inspect(engine).get_table_names())
