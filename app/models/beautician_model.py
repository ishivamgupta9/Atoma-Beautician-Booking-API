from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class BeauticianProfile(Base):
    __tablename__ = "beautician_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), unique=True)
    bio: Mapped[str | None] = mapped_column(String(500), nullable=True)
    city_name: Mapped[str] = mapped_column(String(120))
    current_latitude: Mapped[float] = mapped_column(Float)
    current_longitude: Mapped[float] = mapped_column(Float)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    offered_services: Mapped[list["BeauticianService"]] = relationship(
        back_populates="beautician_profile",
        cascade="all, delete-orphan",
    )
    available_slots: Mapped[list["BeauticianAvailability"]] = relationship(
        back_populates="beautician_profile",
        cascade="all, delete-orphan",
    )


class BeauticianService(Base):
    __tablename__ = "beautician_services"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    beautician_profile_id: Mapped[int] = mapped_column(
        ForeignKey("beautician_profiles.id"),
        index=True,
    )
    service_name: Mapped[str] = mapped_column(String(120), index=True)

    beautician_profile: Mapped["BeauticianProfile"] = relationship(
        back_populates="offered_services"
    )


class BeauticianAvailability(Base):
    __tablename__ = "beautician_availability"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    beautician_profile_id: Mapped[int] = mapped_column(
        ForeignKey("beautician_profiles.id"),
        index=True,
    )
    slot_start_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    slot_end_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    is_booked: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    beautician_profile: Mapped["BeauticianProfile"] = relationship(
        back_populates="available_slots"
    )
