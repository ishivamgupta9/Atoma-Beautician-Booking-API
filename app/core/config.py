import os

from pydantic import BaseModel


class AppSettings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./atoma_booking.db")
    redis_url: str | None = os.getenv("REDIS_URL")
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "super-secret-key")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    booking_lock_ttl_seconds: int = int(os.getenv("BOOKING_LOCK_TTL_SECONDS", "30"))

settings = AppSettings()
