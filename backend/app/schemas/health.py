"""Health and readiness API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ComponentState = Literal["ok", "configured", "not_configured", "degraded", "error"]


class ComponentStatus(BaseModel):
    """Status snapshot for a single subsystem (never contains secrets)."""

    name: str
    status: ComponentState
    detail: str
    milestone: str | None = None


class HealthResponse(BaseModel):
    """Liveness response for GET /api/v1/health."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: str
    timestamp: datetime
    milestone: str = "Milestone 1 - Foundation"
    deployment_mode: Literal["local_only"] = "local_only"
    primary_ai_provider: str
    supabase_configured: bool
    gemini_configured: bool
    groq_configured: bool


class ReadinessResponse(BaseModel):
    """Detailed non-secret readiness breakdown for GET /api/v1/health/ready."""

    overall_status: Literal["ready_for_local_dev", "degraded"]
    service: str
    version: str
    timestamp: datetime
    guardrails: dict[str, int] = Field(default_factory=dict)
    components: list[ComponentStatus]
