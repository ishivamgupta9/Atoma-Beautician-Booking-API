from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser, get_db, require_role
from app.schemas.beautician_schema import (
    BeauticianAvailabilityRequest,
    BeauticianProfileRequest,
    BeauticianProfileResponse,
)
from app.services.beautician_service import BeauticianService

beautician_router = APIRouter(prefix="/beauticians", tags=["Beauticians"])


@beautician_router.post("/profile", response_model=BeauticianProfileResponse)
async def save_beautician_profile(
    profile_request: BeauticianProfileRequest,
    user: CurrentUser = Depends(require_role("beautician")),
    session: AsyncSession = Depends(get_db),
) -> BeauticianProfileResponse:
    service = BeauticianService(session)
    return await service.save_profile(
        user_id=user.user_id,
        profile_data=profile_request,
    )


@beautician_router.post("/availability")
async def add_beautician_availability(
    availability_request: BeauticianAvailabilityRequest,
    user: CurrentUser = Depends(require_role("beautician")),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = BeauticianService(session)
    return await service.add_availability(
        user_id=user.user_id,
        slot_data=availability_request,
    )
