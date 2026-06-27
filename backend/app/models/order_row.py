"""OrderRow model — individual order row parsed from uploaded Excel/CSV."""

import uuid

from sqlalchemy import Column, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class OrderRow(Base):
    __tablename__ = "order_rows"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("requests.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(String, nullable=False)
    raw_data = Column(JSONB, nullable=True)
    row_number = Column(Integer, nullable=False)

    request = relationship("Request", back_populates="order_rows")

    __table_args__ = (
        Index("ix_order_rows_request_id", request_id),
        Index("ix_order_rows_request_order", request_id, order_id),
    )
