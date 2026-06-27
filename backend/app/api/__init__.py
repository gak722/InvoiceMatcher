"""API route registration."""

from fastapi import APIRouter

from app.api.analysis import router as analysis_router
from app.api.exports import router as exports_router
from app.api.health import router as health_router
from app.api.orders import router as orders_router
from app.api.pdfs import router as pdfs_router
from app.api.requests import router as requests_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(requests_router)
api_router.include_router(orders_router)
api_router.include_router(pdfs_router)
api_router.include_router(analysis_router)
api_router.include_router(exports_router)

__all__ = ["api_router"]
