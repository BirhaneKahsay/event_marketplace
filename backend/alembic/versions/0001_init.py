"""initial schema

Revision ID: 0001_init
Revises:
Create Date: 2026-07-29
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    tenant_status = sa.Enum("active", "suspended", name="tenant_status")
    global_role = sa.Enum("super_admin", "user", name="global_role")
    staff_role = sa.Enum("tenant_admin", "scan_agent", name="staff_role")
    event_status = sa.Enum("draft", "published", "cancelled", name="event_status")
    payment_status = sa.Enum("pending", "paid", "failed", "expired", name="payment_status")

    op.create_table(
        "tenants",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False, unique=True),
        sa.Column("legal_details", sa.String(2000), nullable=True),
        sa.Column("commission_rate", sa.Numeric(5, 4), nullable=False, server_default="0.05"),
        sa.Column("status", tenant_status, nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_tenants_slug", "tenants", ["slug"])

    op.create_table(
        "users",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("global_role", global_role, nullable=False, server_default="user"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "tenant_staff",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", pg.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("staff_role", staff_role, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "user_id", name="uq_tenant_staff_tenant_user"),
    )
    op.create_index("ix_tenant_staff_tenant_id", "tenant_staff", ["tenant_id"])
    op.create_index("ix_tenant_staff_user_id", "tenant_staff", ["user_id"])

    op.create_table(
        "events",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", pg.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.String(5000), nullable=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("venue", sa.String(255), nullable=False),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("capacity", sa.Integer, nullable=False),
        sa.Column("tickets_sold", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", event_status, nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("tickets_sold <= capacity", name="ck_events_sold_lte_capacity"),
    )
    op.create_index("ix_events_tenant_id", "events", ["tenant_id"])
    op.create_index("ix_events_category", "events", ["category"])
    op.create_index("ix_events_venue", "events", ["venue"])
    op.create_index("ix_events_date", "events", ["date"])
    op.create_index("ix_events_status", "events", ["status"])
    op.create_index("ix_events_status_date", "events", ["status", "date"])
    op.create_index("ix_events_category_date", "events", ["category", "date"])
    op.create_index("ix_events_venue_date", "events", ["venue", "date"])
    op.create_index("ix_events_tenant_status", "events", ["tenant_id", "status"])

    op.create_table(
        "ticket_tiers",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("event_id", pg.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("total_allocation", sa.Integer, nullable=False),
        sa.Column("available_allocation", sa.Integer, nullable=False),
        sa.CheckConstraint("available_allocation >= 0", name="ck_tier_available_nonnegative"),
        sa.CheckConstraint("available_allocation <= total_allocation", name="ck_tier_available_lte_total"),
    )
    op.create_index("ix_ticket_tiers_event_id", "ticket_tiers", ["event_id"])

    op.create_table(
        "bookings",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_id", pg.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("tenant_id", pg.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("commission_amount", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("tenant_payout_amount", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("payment_status", payment_status, nullable=False, server_default="pending"),
        sa.Column("gateway_transaction_ref", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_bookings_user_id", "bookings", ["user_id"])
    op.create_index("ix_bookings_event_id", "bookings", ["event_id"])
    op.create_index("ix_bookings_tenant_id", "bookings", ["tenant_id"])
    op.create_index("ix_bookings_payment_status", "bookings", ["payment_status"])
    op.create_index("ix_bookings_tenant_status", "bookings", ["tenant_id", "payment_status"])
    op.create_index("ix_bookings_gateway_ref", "bookings", ["gateway_transaction_ref"], unique=True)

    op.create_table(
        "tickets",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("booking_id", pg.UUID(as_uuid=True), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tier_id", pg.UUID(as_uuid=True), sa.ForeignKey("ticket_tiers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("qr_hash", sa.String(255), nullable=False, unique=True),
        sa.Column("is_checked_in", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tickets_booking_id", "tickets", ["booking_id"])
    op.create_index("ix_tickets_tier_id", "tickets", ["tier_id"])
    op.create_index("ix_tickets_qr_hash", "tickets", ["qr_hash"], unique=True)


def downgrade() -> None:
    op.drop_table("tickets")
    op.drop_table("bookings")
    op.drop_table("ticket_tiers")
    op.drop_table("events")
    op.drop_table("tenant_staff")
    op.drop_table("users")
    op.drop_table("tenants")
    for enum_name in ("payment_status", "event_status", "staff_role", "global_role", "tenant_status"):
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)
