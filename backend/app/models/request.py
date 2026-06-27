"""Request model — represents an upload batch / reconciliation session."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class Request(Base):
    __tablename__ = "requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_by = Column(UUID(as_uuid=True), nullable=True)  # FK → users.id in Phase 2
    name = Column(String, nullable=True)
    order_file_name = Column(String, nullable=True)
    order_file_path = Column(String, nullable=True)
    status = Column(String, nullable=False, default="uploaded")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    order_rows = relationship("OrderRow", back_populates="request", cascade="all, delete-orphan")
    pdf_files = relationship("PDFFile", back_populates="request", cascade="all, delete-orphan")
    reconciliation_results = relationship(
        "ReconciliationResult", back_populates="request", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_requests_created_at", created_at.desc()),)
