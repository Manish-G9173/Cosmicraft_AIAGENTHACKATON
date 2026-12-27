"""Shared pytest fixtures for isolated ClaimSaathi backend tests."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Return isolated deterministic settings backed by a temporary SQLite DB."""
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_name="ClaimSaathi API Test",
        app_env="testing",
        app_version="0.1.0-test",
        cors_origins="http://localhost:5173",
        database_path=str(tmp_path / "test.db"),
        upload_storage_dir=str(tmp_path / "uploads"),
        ai_primary_provider="gemini",
        gemini_api_key=None,
        gemini_model="",
        groq_api_key=None,
        groq_model="",
        supabase_url="",
        supabase_anon_key=None,
        supabase_service_role_key=None,
        weather_provider="none",
        allow_demo_login=False,
    )


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    app = create_app(settings_override=test_settings)
    with TestClient(app) as test_client:
        yield test_client
