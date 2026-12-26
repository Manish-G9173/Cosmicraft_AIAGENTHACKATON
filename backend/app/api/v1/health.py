"""Health and local development readiness endpoints."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.supabase import get_supabase_status
from app.schemas.health import ComponentStatus, HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["Health"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("", response_model=HealthResponse, summary="Liveness check")
def health_check(settings: SettingsDep) -> HealthResponse:
    """Return service health metadata without exposing secrets or keys."""
    return HealthResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
        milestone="ClaimSaathi Full Local App v1.0",
        primary_ai_provider=settings.ai_primary_provider,
        supabase_configured=settings.supabase_configured,
        gemini_configured=settings.gemini_configured,
        groq_configured=settings.groq_configured,
    )


@router.get("/ready", response_model=ReadinessResponse, summary="Subsystem readiness check")
def readiness_check(settings: SettingsDep) -> ReadinessResponse:
    """Inspect non-secret configuration status for upcoming milestone subsystems."""
    sb_info = get_supabase_status(settings)

    gemini_state: str = "configured" if settings.gemini_configured else "not_configured"
    if settings.gemini_configured:
        gemini_detail = f"Gemini key and model ({settings.gemini_model}) configured."
    elif settings.gemini_key_present:
        gemini_state = "degraded"
        gemini_detail = "GEMINI_API_KEY is set, but GEMINI_MODEL is empty."
    else:
        gemini_detail = "GEMINI_API_KEY and GEMINI_MODEL not set. AI engine starts in Milestone 5."

    groq_state: str = "configured" if settings.groq_configured else "not_configured"
    groq_detail = (
        f"Groq key and model ({settings.groq_model}) configured."
        if settings.groq_configured
        else "Optional secondary provider not configured (Milestone 5)."
    )

    components = [
        ComponentStatus(
            name="api_server",
            status="ok",
            detail="FastAPI backend is running locally.",
            milestone="Milestone 1",
        ),
        ComponentStatus(
            name="supabase_database",
            status=sb_info["status"],  # type: ignore[arg-type]
            detail=sb_info["detail"],
            milestone="Milestone 2",
        ),
        ComponentStatus(
            name="document_storage",
            status="configured",
            detail=(
                f"Local upload limit set to {settings.max_upload_size_mb} MB. "
                "Upload pipeline starts in Milestone 3."
            ),
            milestone="Milestone 3",
        ),
        ComponentStatus(
            name="ai_provider_gemini",
            status=gemini_state,  # type: ignore[arg-type]
            detail=gemini_detail,
            milestone="Milestone 5",
        ),
        ComponentStatus(
            name="ai_provider_groq",
            status=groq_state,  # type: ignore[arg-type]
            detail=groq_detail,
            milestone="Milestone 5",
        ),
        ComponentStatus(
            name="weather_corroboration",
            status="configured" if settings.weather_provider != "none" else "not_configured",
            detail=(
                f"Provider: {settings.weather_provider}"
                if settings.weather_provider != "none"
                else "Weather provider interface planned for Milestone 4."
            ),
            milestone="Milestone 4",
        ),
    ]

    has_error = any(component.status == "error" for component in components)
    return ReadinessResponse(
        overall_status="degraded" if has_error else "ready_for_local_dev",
        service=settings.app_name,
        version=settings.app_version,
        timestamp=datetime.now(UTC),
        guardrails={
            "agent_max_steps": settings.agent_max_steps,
            "agent_max_retries": settings.agent_max_retries,
            "max_upload_size_mb": settings.max_upload_size_mb,
        },
        components=components,
    )
