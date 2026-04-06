from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.utils.enums import BookingStatus


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    customer_user_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    beautician_profile_id: Mapped[int] = mapped_column(
        ForeignKey("beautician_profiles.id"),
        index=True,
    )
    availability_slot_id: Mapped[int] = mapped_column(
        ForeignKey("beautician_availability.id"),
        index=True,
    )
    requested_service_name: Mapped[str] = mapped_column(String(120), index=True)
    customer_latitude: Mapped[float] = mapped_column(Float)
    customer_longitude: Mapped[float] = mapped_column(Float)
    booking_start_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    booking_end_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status_enum"),
        default=BookingStatus.REQUESTED,
        index=True,
    )
