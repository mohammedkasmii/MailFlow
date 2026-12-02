"""Fail-closed configuration: development authentication, seeding and providers outside development."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from mailflow_app.api import create_app
from mailflow_app.config import ConfigError, validate_settings

from .conftest import make_settings


def test_dev_auth_refused_outside_development():
    with pytest.raises(ConfigError):
        create_app(make_settings(env="production", dev_auth_user="Opérateur"))


@pytest.mark.parametrize("overrides", [{"env": "production", "dev_auth_user": None},
                                       {"env": "staging", "dev_auth_user": None},
                                       {"env": "development", "dev_auth_user": None}])
def test_api_fails_closed_without_development_identity(factory, overrides):
    with TestClient(create_app(make_settings(**overrides))) as c:
        assert c.get("/api/health").status_code == 200
        for path in ("/api/me", "/api/views", "/api/messages", "/api/messages/1", "/api/taxonomy"):
            assert c.get(path).status_code == 401, path
        assert c.post("/api/messages/1/triage", json={"version": 1, "state": "TRIE"}).status_code == 401


def test_default_settings_are_production_and_closed():
    s = make_settings()
    assert type(s)().env == "production" and type(s)().dev_auth_user is None and type(s)().seed_fixtures is False


@pytest.mark.parametrize("overrides", [{"env": "production", "seed_fixtures": True},
                                       {"database_url": "postgresql+psycopg://x@ollama:11434/x"}])
def test_seeding_outside_development_and_ollama_urls_are_refused(overrides):
    with pytest.raises(ConfigError):
        validate_settings(make_settings(dev_auth_user=None, **overrides))


def test_api_exposes_no_interactive_docs(factory):
    with TestClient(create_app(make_settings())) as c:
        assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
