"""PDFPage model — extracted data from a single PDF page."""

import uuid

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class PDFPage(Base):
    __tablename__ = "pdf_pages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pdf_file_id = Column(UUID(as_uuid=True), ForeignKey("pdf_files.id", ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=False)
    extracted_order_id = Column(String, nullable=True)
    is_parsed = Column(Boolean, nullable=False, default=False)

    # Phase 3 columns (nullable, added here for forward-compatibility)
    corrected_order_id = Column(String, nullable=True)
    corrected_by = Column(UUID(as_uuid=True), nullable=True)
    corrected_at = Column(String, nullable=True)
    is_manually_reviewed = Column(Boolean, nullable=True)

    pdf_file = relationship("PDFFile", back_populates="pages")

    __table_args__ = (UniqueConstraint("pdf_file_id", "page_number", name="uq_pdf_page"),)
