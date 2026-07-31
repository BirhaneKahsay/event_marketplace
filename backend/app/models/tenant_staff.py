from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.user import User

class StaffRole(str, enum.Enum):
    TENANT_ADMIN = "tenant_admin"
    SCAN_AGENT = "scan_agent"


class TenantStaff(Base):
    """Join table: which global users work for which tenant, and at what
    privilege level. This is the sole source of truth the organizer-auth
    dependency consults to authorize dashboard access."""

    __tablename__ = "tenant_staff"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_tenant_staff_tenant_user"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    staff_role: Mapped[StaffRole] = mapped_column(Enum(StaffRole, name="staff_role"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tenant: Mapped["Tenant"] = relationship(back_populates="staff")
    user: Mapped["User"] = relationship(back_populates="staff_memberships")
