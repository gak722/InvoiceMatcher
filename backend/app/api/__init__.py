"""API route registration."""

from fastapi import APIRouter

from app.api.analysis import router as analysis_router
from app.api.analysis_status import router as analysis_status_router
from app.api.auth import router as auth_router
from app.api.exports import router as exports_router
from app.api.health import router as health_router
from app.api.orders import router as orders_router
from app.api.pdfs import router as pdfs_router
from app.api.requests import router as requests_router
from app.api.sticker_grid import router as sticker_grid_router

api_router = APIRouter()
api_router.include_router(health_router)  # health is public
api_router.include_router(auth_router)    # auth is public (login)
# All other routes are gated by auth dependencies inside each router
api_router.include_router(requests_router)
api_router.include_router(orders_router)
api_router.include_router(pdfs_router)
api_router.include_router(analysis_router)
api_router.include_router(analysis_status_router)
api_router.include_router(exports_router)
api_router.include_router(sticker_grid_router)

__all__ = ["api_router"]
