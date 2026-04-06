from datetime import datetime

from pydantic import BaseModel, Field

from app.utils.enums import BookingStatus


class BookingCreateRequest(BaseModel):
    requested_service_name: str = Field(min_length=2, max_length=120)
    requested_start_time: datetime
    requested_end_time: datetime
    customer_latitude: float
    customer_longitude: float


class BookingStatusUpdateRequest(BaseModel):
    status: BookingStatus


class BookingResponse(BaseModel):
    id: int
    customer_user_id: int
    beautician_profile_id: int
    requested_service_name: str
    booking_start_time: datetime
    booking_end_time: datetime
    status: BookingStatus

    model_config = {"from_attributes": True}
