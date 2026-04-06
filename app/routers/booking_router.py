from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser, get_current_user, get_db
from app.schemas.booking_schema import (
    BookingCreateRequest,
    BookingResponse,
    BookingStatusUpdateRequest,
)
from app.services.booking_service import BookingService
from app.utils.enums import BookingStatus

booking_router = APIRouter(prefix="/bookings", tags=["Bookings"])


@booking_router.post("", response_model=BookingResponse)
async def create_booking(
    booking_request: BookingCreateRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> BookingResponse:
    service = BookingService(session)
    return await service.create_booking(
        user_id=user.user_id,
        booking_data=booking_request,
    )


@booking_router.patch("/{booking_id}/status", response_model=BookingResponse)
async def update_booking_status(
    booking_id: int,
    status_update_request: BookingStatusUpdateRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> BookingResponse:
    service = BookingService(session)
    return await service.update_booking_status(
        booking_id=booking_id,
        user_id=user.user_id,
        role=user.role,
        status_update_request=status_update_request,
    )


@booking_router.get("", response_model=list[BookingResponse])
async def list_my_bookings(
    status: BookingStatus | None = Query(default=None),
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[BookingResponse]:
    service = BookingService(session)
    return await service.list_bookings(
        user_id=user.user_id,
        role=user.role,
        status_filter=status,
    )
