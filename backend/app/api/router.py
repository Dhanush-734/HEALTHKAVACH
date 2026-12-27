"""Top-level API router."""

from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.ingestion import router as ingestion_router
from app.api.v1.normalization import router as normalization_router
from app.api.v1.privacy import router as privacy_router
from app.api.v1.research import router as research_router
from app.api.v1.system import router as system_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(system_router)
api_router.include_router(ingestion_router)
api_router.include_router(normalization_router)
api_router.include_router(privacy_router)
api_router.include_router(research_router)
