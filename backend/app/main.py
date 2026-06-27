"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import settings
from app.core.errors import add_error_handlers
from app.core.logging import add_request_id_middleware, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup / shutdown."""
    setup_logging()
    yield


app = FastAPI(
    title="Invoice Matcher Pro API",
    version="0.0.1",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request-logging middleware
add_request_id_middleware(app)

# Global error handlers
add_error_handlers(app)

# API routes
app.include_router(api_router)
