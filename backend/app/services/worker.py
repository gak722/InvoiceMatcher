"""Background analysis worker — runs parse + reconcile in a background thread.

Uses synchronous SQLAlchemy to avoid async event-loop conflicts.
For production scale, replace with Celery + Redis (see Phase 2 ops spec).
"""

import logging
import threading
import uuid
from datetime import UTC, datetime

from sqlalchemy import select, func

from app.core.config import settings
from app.db.session import sync_session_factory
from app.models import AnalysisJob, PDFFile, Request
from app.services.reconciliation import run_reconciliation_sync

logger = logging.getLogger("worker")

# Track running jobs to prevent double-enqueue
_running_jobs: set[str] = set()
_lock = threading.Lock()


async def enqueue_analysis(request_id: uuid.UUID) -> uuid.UUID:
    """Create a job record and start background processing. Returns job_id."""
    global _running_jobs

    rid = str(request_id)
    with _lock:
        if rid in _running_jobs:
            raise ValueError("ANALYSIS_IN_PROGRESS")
        _running_jobs.add(rid)

    # Use sync session to create the job (avoids async loop issues)
    sync_session = sync_session_factory()
    try:
        req = sync_session.get(Request, request_id)
        if req is None:
            with _lock:
                _running_jobs.discard(rid)
            raise ValueError("Request not found")

        job = AnalysisJob(
            id=uuid.uuid4(),
            request_id=request_id,
            status="queued",
        )
        sync_session.add(job)
        sync_session.flush()
        sync_session.refresh(job)

        req.status = "processing"
        sync_session.commit()
        job_id = job.id
    except Exception:
        sync_session.rollback()
        with _lock:
            _running_jobs.discard(rid)
        raise
    finally:
        sync_session.close()

    # Fire-and-forget background task
    _start_background(job_id, request_id)

    return job_id


def _start_background(job_id: uuid.UUID, request_id: uuid.UUID) -> None:
    """Run the analysis in a background thread with its own sync session."""

    def _run():
        try:
            _do_analysis(job_id, request_id)
        finally:
            with _lock:
                _running_jobs.discard(str(request_id))

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()


def _do_analysis(job_id: uuid.UUID, request_id: uuid.UUID) -> None:
    """Execute the analysis pipeline using sync SQLAlchemy."""
    session = sync_session_factory()
    try:
        job = session.get(AnalysisJob, job_id)
        if job is None:
            return

        # Phase 1: Parsing
        job.status = "parsing"
        job.progress_phase = "parsing"
        job.started_at = datetime.now(UTC)

        # Count PDF files for progress estimation
        pdf_count = session.execute(
            select(func.count(PDFFile.id)).where(PDFFile.request_id == request_id)
        ).scalar_one()

        job.progress_total = max(pdf_count, 1)
        session.commit()

        logger.info(
            "worker.analysis.started",
            extra={"event": "analysis.started", "request_id": str(request_id), "job_id": str(job_id)},
        )

        # Phase 2: Reconciling
        job = session.get(AnalysisJob, job_id)
        job.status = "reconciling"
        job.progress_phase = "reconciling"
        job.progress_current = job.progress_total or 0
        session.commit()

        # Run reconciliation (sync version)
        summary = run_reconciliation_sync(request_id, session)

        # Mark as completed
        job = session.get(AnalysisJob, job_id)
        job.status = "completed"
        job.progress_phase = "completed"
        job.progress_current = job.progress_total or 0
        job.completed_at = datetime.now(UTC)

        req = session.get(Request, request_id)
        if req:
            req.status = "completed"
            req.updated_at = datetime.now(UTC)
        session.commit()

        logger.info(
            "worker.analysis.completed",
            extra={
                "event": "analysis.completed",
                "request_id": str(request_id),
                "job_id": str(job_id),
                "summary": summary,
            },
        )

    except Exception as e:
        logger.error(
            "worker.analysis.failed",
            extra={"event": "analysis.failed", "request_id": str(request_id), "job_id": str(job_id), "error": str(e)},
        )
        try:
            session.rollback()
            job = session.get(AnalysisJob, job_id)
            if job:
                job.status = "failed"
                job.error_message = str(e)
                job.completed_at = datetime.now(UTC)
            req = session.get(Request, request_id)
            if req:
                req.status = "error"
                req.error_message = str(e)
                req.updated_at = datetime.now(UTC)
            session.commit()
        except Exception:
            pass
    finally:
        session.close()
