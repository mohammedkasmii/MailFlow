"""PostgreSQL integration test fixtures. Requires the local database: ``docker compose up -d db`` (app/compose.yaml).
Tests use the separate ``mailflow_test`` database; they never touch the application database."""
from __future__ import annotations

import os

import pytest
from sqlalchemy import text

from mailflow_app.classification.mock_provider import MockProvider
from mailflow_app.cli import migrate
from mailflow_app.config import Settings
from mailflow_app.db import make_engine, make_session_factory
from mailflow_app.ingestion import ingest, load_fixture_file
from mailflow_app.taxonomy import load_taxonomy
from mailflow_app.worker import process_one

TEST_DB = os.environ.get("MAILFLOW_TEST_DATABASE_URL",
                         "postgresql+psycopg://mailflow:mailflow_dev_only@127.0.0.1:15432/mailflow_test")
TABLES = "audit_events, classification_runs, jobs, attachments, messages, gmail_accounts, oauth_states"


def make_settings(**overrides) -> Settings:
    values = dict(env="development", dev_auth_user="Testeur", database_url=TEST_DB, job_backoff_base_seconds=0.0,
                  job_lease_seconds=60, worker_id="worker-test", allowed_hosts="localhost,127.0.0.1,testserver")
    values.update(overrides)
    return Settings(**values)


def reset_schema(engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session")
def engine():
    eng = make_engine(TEST_DB)
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.exit(f"PostgreSQL test database unreachable ({type(exc).__name__}); run: docker compose up -d db",
                    returncode=2)
    reset_schema(eng)
    migrate(TEST_DB)
    yield eng
    eng.dispose()


@pytest.fixture
def settings():
    return make_settings()


@pytest.fixture
def factory(engine):
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    return make_session_factory(engine)


@pytest.fixture(scope="session")
def taxonomy():
    s = make_settings()
    return load_taxonomy(s.taxonomy_path, s.priority_rules_path)


@pytest.fixture(scope="session")
def provider():
    return MockProvider.from_file(make_settings().mock_answers_path)


@pytest.fixture(scope="session")
def fixtures():
    return load_fixture_file(make_settings().fixtures_path)


def drain(factory, provider, taxonomy, settings, limit: int = 500) -> list[str]:
    results = []
    for _ in range(limit):
        result = process_one(factory, provider, taxonomy, settings)
        if result == "idle":
            return results
        results.append(result)
    raise AssertionError("worker did not become idle")


@pytest.fixture
def seeded(factory, provider, taxonomy, settings, fixtures):
    report = ingest(factory, fixtures, max_attempts=settings.job_max_attempts)
    assert len(report.inserted) == len(fixtures)
    drain(factory, provider, taxonomy, settings)
    return factory
