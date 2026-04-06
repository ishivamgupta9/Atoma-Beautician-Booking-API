from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_model import UserAccount


class UserDao:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email_address: str) -> UserAccount | None:
        query = select(UserAccount).where(UserAccount.email_address == email_address)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> UserAccount | None:
        query = select(UserAccount).where(UserAccount.id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create_user(
        self,
        full_name: str,
        email_address: str,
        hashed_password: str,
        role,
    ) -> UserAccount:
        user = UserAccount(
            full_name=full_name,
            email_address=email_address,
            hashed_password=hashed_password,
            role=role,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user
