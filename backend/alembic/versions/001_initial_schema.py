"""Initial schema — create all core tables.

Revision ID: 001
Revises:
Create Date: 2026-06-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- requests ---
    op.create_table(
        "requests",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("order_file_name", sa.String(), nullable=True),
        sa.Column("order_file_path", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="uploaded"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_requests_created_at", "requests", [sa.text("created_at DESC")])

    # --- order_rows ---
    op.create_table(
        "order_rows",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("order_id", sa.String(), nullable=False),
        sa.Column("raw_data", postgresql.JSONB(), nullable=True),
        sa.Column("row_number", sa.Integer(), nullable=False),
    )
    op.create_index("ix_order_rows_request_id", "order_rows", ["request_id"])
    op.create_index("ix_order_rows_request_order", "order_rows", ["request_id", "order_id"])

    # --- pdf_files ---
    op.create_table(
        "pdf_files",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("file_name", sa.String(), nullable=False),
        sa.Column("file_path", sa.String(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # --- pdf_pages ---
    op.create_table(
        "pdf_pages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "pdf_file_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pdf_files.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("extracted_order_id", sa.String(), nullable=True),
        sa.Column(
            "is_parsed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        # Phase 3 forward-compat columns
        sa.Column("corrected_order_id", sa.String(), nullable=True),
        sa.Column("corrected_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("corrected_at", sa.String(), nullable=True),
        sa.Column("is_manually_reviewed", sa.Boolean(), nullable=True),
    )
    op.create_unique_constraint("uq_pdf_page", "pdf_pages", ["pdf_file_id", "page_number"])

    # --- reconciliation_results ---
    op.create_table(
        "reconciliation_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("order_id", sa.String(), nullable=False),
        sa.Column("mismatch_type", sa.String(), nullable=False),
        sa.Column(
            "pdf_page_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pdf_pages.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_reconciliation_request_type", "reconciliation_results", ["request_id", "mismatch_type"])


def downgrade() -> None:
    op.drop_table("reconciliation_results")
    op.drop_table("pdf_pages")
    op.drop_table("pdf_files")
    op.drop_table("order_rows")
    op.drop_table("requests")
