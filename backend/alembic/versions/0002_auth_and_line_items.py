"""auth hardening + multi-tier booking line items

Revision ID: 0002_auth_and_line_items
Revises: 0001_init
Create Date: 2026-07-30
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0002_auth_and_line_items"
down_revision = "0001_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "refresh_tokens",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("family_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])

    op.create_table(
        "booking_items",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("booking_id", pg.UUID(as_uuid=True), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tier_id", pg.UUID(as_uuid=True), sa.ForeignKey("ticket_tiers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
    )
    op.create_index("ix_booking_items_booking_id", "booking_items", ["booking_id"])
    op.create_index("ix_booking_items_tier_id", "booking_items", ["tier_id"])

    op.add_column(
        "tickets",
        sa.Column("booking_item_id", pg.UUID(as_uuid=True), sa.ForeignKey("booking_items.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_tickets_booking_item_id", "tickets", ["booking_item_id"])


def downgrade() -> None:
    op.drop_index("ix_tickets_booking_item_id", table_name="tickets")
    op.drop_column("tickets", "booking_item_id")
    op.drop_table("booking_items")
    op.drop_table("refresh_tokens")
