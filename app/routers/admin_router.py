from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser, get_db, require_role
from app.schemas.booking_schema import BookingResponse
from app.services.booking_service import BookingService
from app.utils.enums import BookingStatus

admin_router = APIRouter(prefix="/admin", tags=["Admin"])


@admin_router.get("/bookings", response_model=list[BookingResponse])
async def list_all_bookings(
    status: BookingStatus | None = Query(default=None),
    customer_user_id: int | None = Query(default=None),
    beautician_profile_id: int | None = Query(default=None),
    user: CurrentUser = Depends(require_role("admin")),
    session: AsyncSession = Depends(get_db),
) -> list[BookingResponse]:
    service = BookingService(session)
    return await service.list_bookings(
        user_id=user.user_id,
        role=user.role,
        status_filter=status,
        customer_user_id=customer_user_id,
        beautician_profile_id=beautician_profile_id,
    )
