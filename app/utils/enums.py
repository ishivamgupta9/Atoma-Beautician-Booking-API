from enum import Enum


class AccountRole(str, Enum):
    USER = "user"
    BEAUTICIAN = "beautician"
    ADMIN = "admin"


class BookingStatus(str, Enum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
