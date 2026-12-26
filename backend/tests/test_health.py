"""Tests for root, liveness, readiness, CORS, and security headers."""

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "ClaimSaathi API Test"
    assert payload["health"] == "/api/v1/health"


def test_health_endpoint_returns_ok_and_hides_secrets(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["deployment_mode"] == "local_only"
    assert data["supabase_configured"] is False
    assert data["gemini_configured"] is False
    assert data["groq_configured"] is False
    assert "api_key" not in str(data).lower()


def test_security_headers_are_present(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_readiness_endpoint_lists_expected_components(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["overall_status"] == "ready_for_local_dev"
    assert data["guardrails"]["agent_max_steps"] == 12
    component_names = {item["name"] for item in data["components"]}
    assert {
        "api_server",
        "supabase_database",
        "document_storage",
        "ai_provider_gemini",
        "ai_provider_groq",
        "weather_corroboration",
    }.issubset(component_names)


def test_readiness_marks_gemini_degraded_if_key_set_without_model() -> None:
    secret_marker = "test-secret-do-not-leak"
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        gemini_api_key=SecretStr(secret_marker),
        gemini_model="",
    )
    app = create_app(settings_override=settings)
    with TestClient(app) as local_client:
        response = local_client.get("/api/v1/health/ready")
    assert response.status_code == 200
    body_text = response.text
    assert secret_marker not in body_text
    gemini_entry = next(
        c for c in response.json()["components"] if c["name"] == "ai_provider_gemini"
    )
    assert gemini_entry["status"] == "degraded"


def test_cors_allows_configured_local_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
