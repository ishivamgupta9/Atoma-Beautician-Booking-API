from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dao.beautician_dao import BeauticianDao
from app.models.beautician_model import BeauticianService as BeauticianServiceTable
from app.schemas.beautician_schema import (
    BeauticianAvailabilityRequest,
    BeauticianProfileRequest,
    BeauticianProfileResponse,
)


class BeauticianService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.dao = BeauticianDao(session)

    async def save_profile(
        self,
        user_id: int,
        profile_data: BeauticianProfileRequest,
    ) -> BeauticianProfileResponse:
        services = self._clean_services(profile_data.offered_services)
        if not services:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one service must be provided.",
            )

        profile = await self.dao.get_profile(user_id)

        if profile is None:
            profile = await self.dao.create_profile(
                user_id=user_id,
                bio=profile_data.bio,
                city_name=profile_data.city_name,
                current_latitude=profile_data.current_latitude,
                current_longitude=profile_data.current_longitude,
            )
        else:
            profile = await self.dao.update_profile(
                profile=profile,
                bio=profile_data.bio,
                city_name=profile_data.city_name,
                current_latitude=profile_data.current_latitude,
                current_longitude=profile_data.current_longitude,
            )

        await self.dao.set_services(profile.id, services)
        await self.session.commit()
        services = await self._get_service_names(profile.id)
        return BeauticianProfileResponse(
            id=profile.id,
            user_account_id=profile.user_account_id,
            bio=profile.bio,
            city_name=profile.city_name,
            current_latitude=profile.current_latitude,
            current_longitude=profile.current_longitude,
            offered_services=services,
        )

    async def add_availability(
        self,
        user_id: int,
        slot_data: BeauticianAvailabilityRequest,
    ) -> dict[str, str]:
        if slot_data.slot_end_time <= slot_data.slot_start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Availability end time must be after start time.",
            )

        profile = await self.dao.get_profile(user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Beautician profile was not found.",
            )

        has_overlap = await self.dao.has_slot_overlap(
            profile_id=profile.id,
            start_time=slot_data.slot_start_time,
            end_time=slot_data.slot_end_time,
        )
        if has_overlap:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This availability slot overlaps with an existing slot.",
            )

        await self.dao.create_slot(
            profile_id=profile.id,
            start_time=slot_data.slot_start_time,
            end_time=slot_data.slot_end_time,
        )
        await self.session.commit()
        return {"message": "Availability slot added successfully."}

    async def _get_service_names(self, beautician_profile_id: int) -> list[str]:
        query = select(BeauticianServiceTable.service_name).where(
            BeauticianServiceTable.beautician_profile_id == beautician_profile_id
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    def _clean_services(self, service_names: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()

        for service_name in service_names:
            cleaned_name = service_name.strip().lower()
            if not cleaned_name or cleaned_name in seen:
                continue
            cleaned.append(cleaned_name)
            seen.add(cleaned_name)

        return cleaned
