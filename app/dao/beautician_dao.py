from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.beautician_model import (
    BeauticianAvailability,
    BeauticianProfile,
    BeauticianService,
)


class BeauticianDao:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_profile(self, user_id: int) -> BeauticianProfile | None:
        query = select(BeauticianProfile).where(BeauticianProfile.user_account_id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create_profile(
        self,
        user_id: int,
        bio: str | None,
        city_name: str,
        current_latitude: float,
        current_longitude: float,
    ) -> BeauticianProfile:
        profile = BeauticianProfile(
            user_account_id=user_id,
            bio=bio,
            city_name=city_name,
            current_latitude=current_latitude,
            current_longitude=current_longitude,
        )
        self.session.add(profile)
        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def update_profile(
        self,
        profile: BeauticianProfile,
        bio: str | None,
        city_name: str,
        current_latitude: float,
        current_longitude: float,
    ) -> BeauticianProfile:
        self._fill_profile(
            profile=profile,
            bio=bio,
            city_name=city_name,
            current_latitude=current_latitude,
            current_longitude=current_longitude,
        )
        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def set_services(self, profile_id: int, services: list[str]) -> None:
        await self.session.execute(
            delete(BeauticianService).where(
                BeauticianService.beautician_profile_id == profile_id
            )
        )

        for service_name in services:
            self.session.add(
                BeauticianService(
                    beautician_profile_id=profile_id,
                    service_name=service_name.strip().lower(),
                )
            )

        await self.session.flush()

    async def create_slot(
        self,
        profile_id: int,
        start_time: datetime,
        end_time: datetime,
    ) -> BeauticianAvailability:
        slot = BeauticianAvailability(
            beautician_profile_id=profile_id,
            slot_start_time=start_time,
            slot_end_time=end_time,
        )
        self.session.add(slot)
        await self.session.flush()
        await self.session.refresh(slot)
        return slot

    async def has_slot_overlap(
        self,
        profile_id: int,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        query = select(BeauticianAvailability).where(
            BeauticianAvailability.beautician_profile_id == profile_id
        )
        query = query.where(BeauticianAvailability.slot_start_time < end_time)
        query = query.where(BeauticianAvailability.slot_end_time > start_time)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def find_open_slots(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[tuple[BeauticianProfile, BeauticianAvailability]]:
        query = (
            select(BeauticianProfile, BeauticianAvailability)
            .join(
                BeauticianService,
                BeauticianService.beautician_profile_id == BeauticianProfile.id,
            )
            .join(
                BeauticianAvailability,
                BeauticianAvailability.beautician_profile_id == BeauticianProfile.id,
            )
            .where(BeauticianProfile.is_active.is_(True))
            .where(BeauticianService.service_name == service_name.strip().lower())
            .where(BeauticianAvailability.slot_start_time == start_time)
            .where(BeauticianAvailability.slot_end_time == end_time)
            .where(BeauticianAvailability.is_booked.is_(False))
        )
        result = await self.session.execute(query)
        return list(result.all())

    async def slot_exists(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        query = (
            select(BeauticianAvailability.id)
            .join(
                BeauticianProfile,
                BeauticianAvailability.beautician_profile_id == BeauticianProfile.id,
            )
            .join(
                BeauticianService,
                BeauticianService.beautician_profile_id == BeauticianProfile.id,
            )
            .where(BeauticianProfile.is_active.is_(True))
            .where(BeauticianService.service_name == service_name.strip().lower())
            .where(BeauticianAvailability.slot_start_time == start_time)
            .where(BeauticianAvailability.slot_end_time == end_time)
        )
        result = await self.session.execute(query)
        return result.first() is not None

    def _fill_profile(
        self,
        profile: BeauticianProfile,
        bio: str | None,
        city_name: str,
        current_latitude: float,
        current_longitude: float,
    ) -> None:
        profile.bio = bio
        profile.city_name = city_name
        profile.current_latitude = current_latitude
        profile.current_longitude = current_longitude
