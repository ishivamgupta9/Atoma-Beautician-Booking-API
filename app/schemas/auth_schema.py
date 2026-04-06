from pydantic import BaseModel, EmailStr, Field

from app.utils.enums import AccountRole


class SignupRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email_address: EmailStr
    password: str = Field(min_length=6, max_length=64)
    role: AccountRole


class LoginRequest(BaseModel):
    email_address: EmailStr
    password: str = Field(min_length=6, max_length=64)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: AccountRole
