"""Tests for validated environment settings and Supabase preparation guardrails."""

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.supabase import SupabaseNotConfiguredError, get_supabase_client, get_supabase_status


def test_prefix_normalization() -> None:
    settings = Settings(_env_file=None, api_v1_prefix="api/v1/")  # type: ignore[call-arg]
    assert settings.api_v1_prefix == "/api/v1"


def test_cors_origin_parsing() -> None:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        cors_origins=" http://localhost:5173 , http://127.0.0.1:5173 ",
    )
    assert settings.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_ai_and_supabase_flags_never_claim_configured_without_required_values() -> None:
    # Key without model ID should NOT report Gemini as fully configured.
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        gemini_api_key=SecretStr("dummy-key-placeholder"),
        gemini_model="",
        supabase_url="https://example.supabase.co",
        supabase_anon_key=None,
        supabase_service_role_key=None,
    )
    assert settings.gemini_key_present is True
    assert settings.gemini_configured is False
    assert settings.supabase_configured is False
    assert get_supabase_status(settings)["status"] == "not_configured"


def test_supabase_client_raises_clear_error_when_unconfigured() -> None:
    settings = Settings(_env_file=None, supabase_url="")  # type: ignore[call-arg]
    with pytest.raises(SupabaseNotConfiguredError, match="SUPABASE_URL"):
        get_supabase_client(settings=settings)
