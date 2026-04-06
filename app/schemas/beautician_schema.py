from datetime import datetime

from pydantic import BaseModel, Field


class BeauticianProfileRequest(BaseModel):
    bio: str | None = Field(default=None, max_length=500)
    city_name: str = Field(min_length=2, max_length=120)
    current_latitude: float
    current_longitude: float
    offered_services: list[str] = Field(min_length=1)


class BeauticianAvailabilityRequest(BaseModel):
    slot_start_time: datetime
    slot_end_time: datetime


class BeauticianProfileResponse(BaseModel):
    id: int
    user_account_id: int
    bio: str | None
    city_name: str
    current_latitude: float
    current_longitude: float
    offered_services: list[str]

    model_config = {"from_attributes": True}
