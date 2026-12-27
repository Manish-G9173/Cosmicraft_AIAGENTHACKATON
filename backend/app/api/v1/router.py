"""Aggregated v1 API router."""

from fastapi import APIRouter

from app.api.v1.agent_tick import router as agent_tick_router
from app.api.v1.ai_routes import router as ai_router
from app.api.v1.auth import router as auth_router
from app.api.v1.documents import router as documents_router
from app.api.v1.domain import router as domain_router
from app.api.v1.health import router as health_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(agent_tick_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(domain_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(ai_router)
