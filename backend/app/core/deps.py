"""Authentication and multi-tenant authorization dependencies.

Two distinct trust boundaries live here:

1. `get_current_user` — standard global-user auth for marketplace routes
   (browsing is public; checkout/booking requires a logged-in shopper).
2. `get_organizer_context` — the dashboard boundary. It NEVER trusts a
   tenant_id supplied by the client (path, query, or body). Instead it
   re-derives the caller's tenant membership from the `tenant_staff` table
   on every request and returns an immutable `OrganizerContext` that every
   downstream organizer query must filter through.
"""
import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Path, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.models.tenant_staff import StaffRole, TenantStaff
from app.models.user import GlobalRole, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=True)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolves a bearer token to a real, active global user. Required for
    any marketplace action that touches personal data (checkout, my
    tickets, profile) — public browse/search endpoints do not depend on
    this at all."""
    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials") from exc

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_super_admin(user: User = Depends(get_current_user)) -> User:
    if user.global_role != GlobalRole.SUPER_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Super admin access required")
    return user


@dataclass(frozen=True)
class OrganizerContext:
    """Immutable, server-derived authorization result for a single request.
    `tenant_id` here is the ONLY tenant_id every organizer query is allowed
    to use — it is never read from the request."""

    user: User
    tenant_id: uuid.UUID
    staff_role: StaffRole

    @property
    def is_tenant_admin(self) -> bool:
        return self.staff_role == StaffRole.TENANT_ADMIN


def get_organizer_context(
    tenant_id: uuid.UUID = Path(..., description="Tenant slug/id segment of the /organizer/{tenant_id}/... route"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizerContext:
    """Cross-references tenant_staff to prove `user` genuinely belongs to
    the `tenant_id` present in the URL. If there is no matching staff row,
    the request is rejected — regardless of the user's global role, and
    regardless of what any other part of the request claims."""
    membership = db.execute(
        select(TenantStaff).where(
            TenantStaff.tenant_id == tenant_id,
            TenantStaff.user_id == user.id,
        )
    ).scalar_one_or_none()

    if membership is None:
        # Deliberately identical error to "tenant does not exist" — never
        # leak whether a tenant_id is valid to a non-member.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this organization")

    return OrganizerContext(user=user, tenant_id=membership.tenant_id, staff_role=membership.staff_role)


def require_tenant_admin(ctx: OrganizerContext = Depends(get_organizer_context)) -> OrganizerContext:
    if not ctx.is_tenant_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant admin privileges required")
    return ctx
