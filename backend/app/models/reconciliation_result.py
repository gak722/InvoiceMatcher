"""ReconciliationResult model — mismatch records from analysis."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("requests.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(String, nullable=False)
    mismatch_type = Column(String, nullable=False)  # 'missing_in_pdf' | 'extra_in_pdf'
    pdf_page_id = Column(UUID(as_uuid=True), ForeignKey("pdf_pages.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)

    request = relationship("Request", back_populates="reconciliation_results")

    __table_args__ = (Index("ix_reconciliation_request_type", request_id, mismatch_type),)
