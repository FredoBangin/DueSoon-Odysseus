from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.duesoon.config.settings import DueSoonSettings


DUESOON_ENV_VARS = (
    "DUESOON_ENV",
    "DUESOON_DATABASE_URL",
    "DATABASE_URL",
    "DUESOON_DRY_RUN",
    "DUESOON_SCHEDULER_ENABLED",
    "DUESOON_SCHEDULER_WORKERS",
    "DUESOON_SCHEDULER_INTERVAL_SECONDS",
    "DUESOON_DAILY_DIGEST_ENABLED",
    "DUESOON_DAILY_DIGEST_HOUR",
    "DUESOON_DAILY_DIGEST_MAX_ITEMS",
    "DUESOON_API_TOKEN",
    "DUESOON_NTFY_ENABLED",
    "DUESOON_NTFY_URL",
    "DUESOON_NTFY_TOPIC",
    "DUESOON_NTFY_TOKEN",
    "DUESOON_CANVAS_ENABLED",
    "DUESOON_CANVAS_BASE_URL",
    "DUESOON_CANVAS_ACCESS_TOKEN",
    "DUESOON_CANVAS_TIMEOUT_SECONDS",
    "DUESOON_CANVAS_MAX_ATTEMPTS",
)


@pytest.fixture(autouse=True)
def clean_duesoon_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in DUESOON_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def test_safe_defaults_are_dry_run_and_single_worker() -> None:
    settings = DueSoonSettings(_env_file=None)

    assert settings.environment == "development"
    assert settings.database_url == "sqlite:///./data/duesoon.db"
    assert settings.dry_run is True
    assert settings.scheduler_enabled is False
    assert settings.scheduler_workers == 1
    assert settings.scheduler_interval_seconds == 300
    assert settings.daily_digest_enabled is True
    assert settings.daily_digest_hour == 8
    assert settings.daily_digest_max_items == 5
    assert settings.ntfy_enabled is False
    assert settings.canvas_enabled is False
    assert settings.canvas_timeout_seconds == 15.0
    assert settings.canvas_max_attempts == 3


def test_environment_values_are_parsed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DUESOON_ENV", "production")
    monkeypatch.setenv("DUESOON_DRY_RUN", "false")
    monkeypatch.setenv("DUESOON_SCHEDULER_ENABLED", "true")
    monkeypatch.setenv("DUESOON_SCHEDULER_INTERVAL_SECONDS", "600")
    monkeypatch.setenv("DUESOON_DAILY_DIGEST_ENABLED", "false")
    monkeypatch.setenv("DUESOON_DAILY_DIGEST_HOUR", "10")
    monkeypatch.setenv("DUESOON_API_TOKEN", "test-api-token")
    monkeypatch.setenv("DUESOON_CANVAS_ENABLED", "true")
    monkeypatch.setenv("DUESOON_CANVAS_BASE_URL", "https://canvas.example.test")
    monkeypatch.setenv("DUESOON_CANVAS_ACCESS_TOKEN", "canvas-secret")
    monkeypatch.setenv("DUESOON_NTFY_ENABLED", "true")
    monkeypatch.setenv("DUESOON_NTFY_URL", "https://ntfy.example.test")
    monkeypatch.setenv("DUESOON_NTFY_TOPIC", "student-topic")
    monkeypatch.setenv("DUESOON_NTFY_TOKEN", "ntfy-secret")

    settings = DueSoonSettings(_env_file=None)

    assert settings.environment == "production"
    assert settings.dry_run is False
    assert settings.scheduler_enabled is True
    assert settings.scheduler_interval_seconds == 600
    assert settings.daily_digest_enabled is False
    assert settings.daily_digest_hour == 10
    assert settings.api_token is not None
    assert settings.api_token.get_secret_value() == "test-api-token"


def test_sqlite_scheduler_rejects_multiple_workers() -> None:
    with pytest.raises(ValidationError, match="exactly one scheduler worker"):
        DueSoonSettings(
            _env_file=None,
            scheduler_enabled=True,
            scheduler_workers=2,
        )


def test_settings_reject_unavailable_timezone() -> None:
    with pytest.raises(ValidationError, match="available IANA timezone"):
        DueSoonSettings(_env_file=None, timezone="Mars/Olympus_Mons")


def test_scheduler_requires_canvas_ingestion() -> None:
    with pytest.raises(ValidationError, match="Canvas ingestion"):
        DueSoonSettings(_env_file=None, scheduler_enabled=True)


def test_live_scheduler_requires_ntfy_delivery() -> None:
    with pytest.raises(ValidationError, match="ntfy delivery"):
        DueSoonSettings(
            _env_file=None,
            scheduler_enabled=True,
            dry_run=False,
            canvas_enabled=True,
            canvas_base_url="https://canvas.example.test",
            canvas_access_token="canvas-secret",
        )


def test_production_requires_api_token() -> None:
    with pytest.raises(ValidationError, match="DUESOON_API_TOKEN"):
        DueSoonSettings(_env_file=None, environment="production")


def test_enabled_ntfy_requires_private_delivery_settings() -> None:
    with pytest.raises(ValidationError, match="DUESOON_NTFY_URL"):
        DueSoonSettings(_env_file=None, ntfy_enabled=True)


def test_production_ntfy_requires_https() -> None:
    with pytest.raises(ValidationError, match="HTTPS"):
        DueSoonSettings(
            _env_file=None,
            environment="production",
            api_token="api-secret",
            ntfy_enabled=True,
            ntfy_url="http://ntfy:80",
            ntfy_topic="student-topic",
            ntfy_token="ntfy-secret",
        )


def test_secret_values_are_redacted_from_repr() -> None:
    settings = DueSoonSettings(
        _env_file=None,
        api_token="api-secret",
        ntfy_token="ntfy-secret",
        canvas_access_token="canvas-secret",
    )

    rendered = repr(settings)
    assert "api-secret" not in rendered
    assert "ntfy-secret" not in rendered
    assert "canvas-secret" not in rendered


def test_enabled_canvas_requires_url_and_token() -> None:
    with pytest.raises(ValidationError, match="DUESOON_CANVAS_BASE_URL"):
        DueSoonSettings(_env_file=None, canvas_enabled=True)


def test_canvas_base_url_is_normalized() -> None:
    settings = DueSoonSettings(
        _env_file=None,
        canvas_enabled=True,
        canvas_base_url="https://school.instructure.com/",
        canvas_access_token="canvas-secret",
    )

    assert settings.canvas_base_url == "https://school.instructure.com"


def test_production_canvas_requires_https() -> None:
    with pytest.raises(ValidationError, match="Canvas requires HTTPS"):
        DueSoonSettings(
            _env_file=None,
            environment="production",
            api_token="api-secret",
            canvas_enabled=True,
            canvas_base_url="http://canvas.example.test",
            canvas_access_token="canvas-secret",
        )


def test_database_url_fallback_and_postgres_driver_normalization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DUESOON_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://user:pass@host.example.test/db?sslmode=require"
    )

    settings = DueSoonSettings(_env_file=None)

    assert settings.database_url.startswith("postgresql+psycopg://user:pass@")


def test_duesoon_database_url_wins_over_database_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@host.example.test/db")
    monkeypatch.setenv("DUESOON_DATABASE_URL", "sqlite:///./data/duesoon.db")

    settings = DueSoonSettings(_env_file=None)

    assert settings.database_url == "sqlite:///./data/duesoon.db"


def test_production_vercel_shape_validates_without_canvas_or_scheduler() -> None:
    settings = DueSoonSettings(
        _env_file=None,
        environment="production",
        database_url="postgresql://user:pass@host.example.test/db",
        api_token="test-api-token",
        web_enabled=True,
        public_origin="https://duesoon.fredoo.dev",
        owner_password_hash="test-hash",
        scheduler_enabled=False,
        ntfy_enabled=False,
        canvas_enabled=False,
        dry_run=True,
    )

    assert settings.public_origin == "https://duesoon.fredoo.dev"
    assert settings.database_url.startswith("postgresql+psycopg://")
