import logging

from fastapi import FastAPI

from app.core.database import Base, engine
from app.models import beautician_model, booking_model, user_model  # noqa: F401
from app.routers.admin_router import admin_router
from app.routers.auth_router import auth_router
from app.routers.beautician_router import beautician_router
from app.routers.booking_router import booking_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

application = FastAPI(
    title="Atoma Beautician Booking API",
    version="1.0.0",
    description="Backend assessment implementation for Cuatro Labs.",
)


@application.on_event("startup")
async def create_tables() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


@application.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}


application.include_router(auth_router)
application.include_router(beautician_router)
application.include_router(booking_router)
application.include_router(admin_router)
