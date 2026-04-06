from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.dao.user_dao import UserDao
from app.schemas.auth_schema import LoginRequest, SignupRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_dao = UserDao(session)

    async def signup(self, signup_request: SignupRequest) -> TokenResponse:
        existing_user = await self.user_dao.get_user_by_email(signup_request.email_address)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address is already registered.",
            )

        user = await self.user_dao.create_user(
            full_name=signup_request.full_name,
            email_address=signup_request.email_address,
            hashed_password=hash_password(signup_request.password),
            role=signup_request.role,
        )
        await self.session.commit()

        token = create_access_token(user_id=str(user.id), role=user.role.value)
        return TokenResponse(access_token=token, role=user.role)

    async def login(self, login_request: LoginRequest) -> TokenResponse:
        user = await self.user_dao.get_user_by_email(login_request.email_address)
        if user is None or not verify_password(
            login_request.password,
            user.hashed_password,
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email address or password.",
            )

        token = create_access_token(user_id=str(user.id), role=user.role.value)
        return TokenResponse(access_token=token, role=user.role)
