"""Settings. Everything fails closed: the default environment is "production", where development
authentication, fixture seeding and any non-mock provider are refused."""
from __future__ import annotations

import os
import socket
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]  # app/backend/mailflow_app -> repository (or /src in the image)
ALLOWED_PROVIDERS = ("mock",)  # M1: no real AI provider exists in the application


class ConfigError(RuntimeError):
    """Refused configuration (message never contains secrets)."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MAILFLOW_", extra="ignore")

    env: str = "production"
    database_url: str = "postgresql+psycopg://mailflow:mailflow_dev_only@127.0.0.1:15432/mailflow"
    dev_auth_user: str | None = None
    seed_fixtures: bool = False
    classifier_provider: str = "mock"
    taxonomy_path: Path = REPO_ROOT / "knowledge-base" / "taxonomy.json"
    priority_rules_path: Path = REPO_ROOT / "knowledge-base" / "priority_rules.json"
    fixtures_path: Path = REPO_ROOT / "app" / "fixtures" / "emails.json"
    mock_answers_path: Path = REPO_ROOT / "app" / "fixtures" / "mock_answers.json"
    worker_id: str = f"{socket.gethostname()}-{os.getpid()}"
    job_lease_seconds: int = 60
    job_max_attempts: int = 3
    job_backoff_base_seconds: float = 2.0
    worker_poll_seconds: float = 1.0

    # --- M2: Gmail read-only connection (all off / empty by default: fail closed) -------------------------------
    public_origin: str = "http://localhost:18080"          # the exact origin the operator's browser uses
    allowed_hosts: str = "localhost,127.0.0.1"              # Host header allowlist (blocks DNS rebinding)
    admin_users: str = ""                                   # comma-separated MailFlow users allowed to manage Gmail
    gmail_enabled: bool = False
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: SecretStr | None = None
    google_oauth_redirect_uri: str = "http://localhost:18080/api/gmail/oauth/callback"
    token_encryption_key: SecretStr | None = None           # Fernet key, kept outside the database
    gmail_expected_mailbox: str | None = None               # the only mailbox MailFlow accepts
    gmail_label: str = "INBOX"
    gmail_initial_max_messages: int = 20
    gmail_sync_max_messages: int = 100
    gmail_page_size: int = 50
    gmail_sync_interval_seconds: int = 0                    # 0 = manual synchronisation only
    oauth_state_ttl_seconds: int = 600
    cookie_secure: bool = False                             # True behind HTTPS

    @property
    def is_development(self) -> bool:
        return self.env == "development"

    @property
    def admins(self) -> set[str]:
        return {u.strip() for u in self.admin_users.split(",") if u.strip()}


def validate_settings(settings: Settings) -> Settings:
    if settings.classifier_provider not in ALLOWED_PROVIDERS:
        raise ConfigError("Only the mock classification provider is allowed in M1")
    if settings.dev_auth_user and not settings.is_development:
        raise ConfigError("Development authentication is only allowed when MAILFLOW_ENV=development")
    if settings.seed_fixtures and not settings.is_development:
        raise ConfigError("Fictional fixtures can only be seeded in development")
    lowered = settings.database_url.lower()
    if "11434" in lowered or "ollama" in lowered:
        raise ConfigError("MailFlow never connects to the shared Ollama service")
    if settings.gmail_enabled:
        missing = [name for name, value in (
            ("MAILFLOW_GOOGLE_OAUTH_CLIENT_ID", settings.google_oauth_client_id),
            ("MAILFLOW_GOOGLE_OAUTH_CLIENT_SECRET", settings.google_oauth_client_secret),
            ("MAILFLOW_TOKEN_ENCRYPTION_KEY", settings.token_encryption_key),
            ("MAILFLOW_GMAIL_EXPECTED_MAILBOX", settings.gmail_expected_mailbox),
            ("MAILFLOW_ADMIN_USERS", settings.admin_users.strip())) if not value]
        if missing:
            raise ConfigError("Gmail is enabled but these settings are missing: " + ", ".join(missing))
        if settings.google_oauth_redirect_uri != settings.public_origin.rstrip("/") + "/api/gmail/oauth/callback":
            raise ConfigError("MAILFLOW_GOOGLE_OAUTH_REDIRECT_URI must be MAILFLOW_PUBLIC_ORIGIN + /api/gmail/oauth/callback")
        try:
            from cryptography.fernet import Fernet
            Fernet(settings.token_encryption_key.get_secret_value().encode())
        except Exception:  # noqa: BLE001 - never echo the key
            raise ConfigError("MAILFLOW_TOKEN_ENCRYPTION_KEY is not a valid Fernet key") from None
        if not 1 <= settings.gmail_initial_max_messages <= 500 or not 1 <= settings.gmail_sync_max_messages <= 1000:
            raise ConfigError("Gmail synchronisation limits are out of bounds")
    return settings


@lru_cache
def get_settings() -> Settings:
    return validate_settings(Settings())
