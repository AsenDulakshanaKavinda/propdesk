import uuid

from pydantic import BaseModel, EmailStr, ConfigDict


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    user_id: uuid.UUID
    name: str
    email: EmailStr
    role: str
    property: str | None = None
    unit: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

class RegisterRequest(BaseModel):
    name: str
    email: str
    property: str
    unit: str
    password: str