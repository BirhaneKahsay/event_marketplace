"""Tenant financial dashboard. Aggregation runs directly against `bookings`
using its denormalized `tenant_id` column, filtered exclusively by
`ctx.tenant_id` — a tenant admin can never see another tenant's revenue,
regardless of what id appears anywhere in the request."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import OrganizerContext, require_tenant_admin
from app.database import get_db
from app.models.booking import Booking, PaymentStatus
from app.schemas.organizer import TenantRevenueSummary

router = APIRouter(prefix="/organizer/{tenant_id}/dashboard", tags=["organizer"])


@router.get("/revenue", response_model=TenantRevenueSummary)
def revenue_summary(
    ctx: OrganizerContext = Depends(require_tenant_admin),
    db: Session = Depends(get_db),
):
    row = db.execute(
        select(
            func.coalesce(func.sum(Booking.total_amount), 0),
            func.coalesce(func.sum(Booking.commission_amount), 0),
            func.coalesce(func.sum(Booking.tenant_payout_amount), 0),
            func.count(Booking.id),
        ).where(
            Booking.tenant_id == ctx.tenant_id,
            Booking.payment_status == PaymentStatus.PAID,
        )
    ).one()

    gross, commission, payout, count = row
    return TenantRevenueSummary(
        tenant_id=str(ctx.tenant_id),
        gross_sales=float(gross),
        total_commission=float(commission),
        net_payout=float(payout),
        paid_bookings_count=count,
    )
