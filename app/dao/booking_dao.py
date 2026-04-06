from sqlalchemy import Select, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking_model import Booking
from app.models.beautician_model import BeauticianAvailability
from app.utils.enums import BookingStatus


class BookingDao:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def book_slot(self, slot_id: int) -> bool:
        query = (
            update(BeauticianAvailability)
            .where(BeauticianAvailability.id == slot_id)
            .where(BeauticianAvailability.is_booked.is_(False))
            .values(is_booked=True)
        )
        result = await self.session.execute(query)
        return result.rowcount == 1

    async def free_slot(self, slot_id: int) -> None:
        query = (
            update(BeauticianAvailability)
            .where(BeauticianAvailability.id == slot_id)
            .values(is_booked=False)
        )
        await self.session.execute(query)

    async def create_booking(
        self,
        user_id: int,
        beautician_profile_id: int,
        slot_id: int,
        service_name: str,
        customer_lat: float,
        customer_lng: float,
        start_time,
        end_time,
    ) -> Booking:
        booking = Booking(
            customer_user_id=user_id,
            beautician_profile_id=beautician_profile_id,
            availability_slot_id=slot_id,
            requested_service_name=service_name.strip().lower(),
            customer_latitude=customer_lat,
            customer_longitude=customer_lng,
            booking_start_time=start_time,
            booking_end_time=end_time,
            status=BookingStatus.REQUESTED,
        )
        self.session.add(booking)
        await self.session.flush()
        await self.session.refresh(booking)
        return booking

    async def get_booking_by_id(self, booking_id: int) -> Booking | None:
        query = select(Booking).where(Booking.id == booking_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_bookings(
        self,
        status: BookingStatus | None = None,
        customer_user_id: int | None = None,
        beautician_profile_id: int | None = None,
    ) -> list[Booking]:
        query: Select[tuple[Booking]] = select(Booking)

        if status is not None:
            query = query.where(Booking.status == status)
        if customer_user_id is not None:
            query = query.where(Booking.customer_user_id == customer_user_id)
        if beautician_profile_id is not None:
            query = query.where(Booking.beautician_profile_id == beautician_profile_id)

        query = query.order_by(Booking.id.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())
