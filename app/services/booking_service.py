import logging

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis_client import lock_slot, unlock_slot
from app.dao.beautician_dao import BeauticianDao
from app.dao.booking_dao import BookingDao
from app.dao.user_dao import UserDao
from app.schemas.booking_schema import (
    BookingCreateRequest,
    BookingResponse,
    BookingStatusUpdateRequest,
)
from app.utils.distance_helper import calculate_distance_in_kilometers
from app.utils.enums import AccountRole, BookingStatus

logger = logging.getLogger(__name__)

ALLOWED_TRANSITIONS = {
    BookingStatus.REQUESTED: {BookingStatus.ACCEPTED, BookingStatus.CANCELLED},
    BookingStatus.ACCEPTED: {BookingStatus.IN_PROGRESS, BookingStatus.CANCELLED},
    BookingStatus.IN_PROGRESS: {BookingStatus.COMPLETED},
    BookingStatus.COMPLETED: set(),
    BookingStatus.CANCELLED: set(),
}

ROLE_STATUS_ACCESS = {
    AccountRole.USER.value: {BookingStatus.CANCELLED},
    AccountRole.BEAUTICIAN.value: {
        BookingStatus.ACCEPTED,
        BookingStatus.IN_PROGRESS,
        BookingStatus.COMPLETED,
        BookingStatus.CANCELLED,
    },
    AccountRole.ADMIN.value: {
        BookingStatus.ACCEPTED,
        BookingStatus.IN_PROGRESS,
        BookingStatus.COMPLETED,
        BookingStatus.CANCELLED,
    },
}


class BookingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_dao = UserDao(session)
        self.beautician_dao = BeauticianDao(session)
        self.booking_dao = BookingDao(session)

    async def create_booking(
        self,
        user_id: int,
        booking_data: BookingCreateRequest,
    ) -> BookingResponse:
        if booking_data.requested_end_time <= booking_data.requested_start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking end time must be after start time.",
            )

        customer = await self.user_dao.get_user_by_id(user_id)
        if customer is None or customer.role != AccountRole.USER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only users can create bookings.",
            )

        has_slot = await self.beautician_dao.slot_exists(
            service_name=booking_data.requested_service_name,
            start_time=booking_data.requested_start_time,
            end_time=booking_data.requested_end_time,
        )
        open_slots = await self.beautician_dao.find_open_slots(
            service_name=booking_data.requested_service_name,
            start_time=booking_data.requested_start_time,
            end_time=booking_data.requested_end_time,
        )

        if not open_slots:
            if has_slot:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This slot has already been booked. Please choose another time.",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No available beautician found for the requested slot.",
            )

        open_slots.sort(
            key=lambda item: calculate_distance_in_kilometers(
                booking_data.customer_latitude,
                booking_data.customer_longitude,
                item[0].current_latitude,
                item[0].current_longitude,
            ),
        )

        for beautician, slot in open_slots:
            lock_key = f"booking_slot:{slot.id}"
            try:
                got_lock = await lock_slot(
                    lock_key,
                    settings.booking_lock_ttl_seconds,
                )
                if not got_lock:
                    logger.info("Redis lock already exists for slot %s.", slot.id)
                    continue

                slot_booked = await self.booking_dao.book_slot(slot.id)
                if not slot_booked:
                    logger.info(
                        "Slot %s was already booked by another request.",
                        slot.id,
                    )
                    await unlock_slot(lock_key)
                    continue

                booking = await self.booking_dao.create_booking(
                    user_id=user_id,
                    beautician_profile_id=beautician.id,
                    slot_id=slot.id,
                    service_name=booking_data.requested_service_name,
                    customer_lat=booking_data.customer_latitude,
                    customer_lng=booking_data.customer_longitude,
                    start_time=booking_data.requested_start_time,
                    end_time=booking_data.requested_end_time,
                )
                await self.session.commit()
                await unlock_slot(lock_key)

                logger.info(
                    "Created booking %s for user %s with beautician %s.",
                    booking.id,
                    user_id,
                    beautician.id,
                )
                return BookingResponse.model_validate(booking)
            except Exception:
                await self.session.rollback()
                await unlock_slot(lock_key)
                raise

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested slot was taken during assignment. Please try again.",
        )

    async def update_booking_status(
        self,
        booking_id: int,
        user_id: int,
        role: str,
        status_update_request: BookingStatusUpdateRequest,
    ) -> BookingResponse:
        booking = await self.booking_dao.get_booking_by_id(booking_id)
        if booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking was not found.",
            )

        if role == AccountRole.USER.value and booking.customer_user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot update another user's booking.",
            )
        if role == AccountRole.BEAUTICIAN.value:
            profile = await self.beautician_dao.get_profile(user_id)
            if profile is None or profile.id != booking.beautician_profile_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You cannot update another beautician's booking.",
                )

        allowed_statuses = ROLE_STATUS_ACCESS.get(role, set())
        if status_update_request.status not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This role cannot apply the requested booking status.",
            )

        if booking.status not in ALLOWED_TRANSITIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current booking status is invalid.",
            )

        next_statuses = ALLOWED_TRANSITIONS[booking.status]
        if status_update_request.status not in next_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Requested booking status transition is not allowed.",
            )

        booking.status = status_update_request.status

        if status_update_request.status == BookingStatus.CANCELLED:
            await self.booking_dao.free_slot(booking.availability_slot_id)

        await self.session.commit()
        await self.session.refresh(booking)
        return BookingResponse.model_validate(booking)

    async def list_bookings(
        self,
        user_id: int,
        role: str,
        status_filter: BookingStatus | None,
        customer_user_id: int | None = None,
        beautician_profile_id: int | None = None,
    ) -> list[BookingResponse]:
        if role == AccountRole.ADMIN.value:
            bookings = await self.booking_dao.list_bookings(
                status=status_filter,
                customer_user_id=customer_user_id,
                beautician_profile_id=beautician_profile_id,
            )
        elif role == AccountRole.USER.value:
            bookings = await self.booking_dao.list_bookings(
                status=status_filter,
                customer_user_id=user_id,
            )
        else:
            profile = await self.beautician_dao.get_by_user_id(user_id)
            if profile is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Beautician profile was not found.",
                )
            bookings = await self.booking_dao.list_bookings(
                status=status_filter,
                beautician_profile_id=profile.id,
            )

        return [BookingResponse.model_validate(booking) for booking in bookings]
