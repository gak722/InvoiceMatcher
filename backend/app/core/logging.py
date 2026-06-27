"""Structured logging configuration.

Every log line includes:
- timestamp (ISO 8601)
- level
- request_id (from X-Request-ID header or generated)
- method, path, status_code, duration_ms
"""

import logging
import time
import uuid
from collections.abc import Callable
from contextvars import ContextVar

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id() -> str:
    return request_id_var.get()


class RequestLogMiddleware(BaseHTTPMiddleware):
    """Middleware that logs each request with structured fields."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
        request_id_var.set(request_id)

        start_time = time.monotonic()
        response = await call_next(request)
        duration_ms = (time.monotonic() - start_time) * 1000

        logger = logging.getLogger("api")
        logger.info(
            "",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )
        return response


class StructuredFormatter(logging.Formatter):
    """Formats log records as JSON lines."""

    def format(self, record: logging.LogRecord) -> str:
        import json

        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        # Include extra fields
        for key in ("request_id", "method", "path", "status_code", "duration_ms"):
            val = getattr(record, key, None)
            if val is not None:
                log_entry[key] = val
        return json.dumps(log_entry)


def setup_logging() -> None:
    """Configure root logger with structured JSON output to stdout."""
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter(datefmt="%Y-%m-%dT%H:%M:%S"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    # Silence noisy libs
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def add_request_id_middleware(app: FastAPI) -> None:
    """Attach the request-logging middleware to a FastAPI app."""
    app.add_middleware(RequestLogMiddleware)
