from typing import Literal

from pydantic import BaseModel


class RegisterRequestDisposition(BaseModel):
    request_id: str
    status: Literal["approved", "rejected"]
    role: Literal["tenant", "admin"]
    permission: Literal["admin", "tenant"]


class CurrentUser(BaseModel):
    user_id: str
    name: str
    email: str
    status: str
    role: str
    property: str | None = None
    unit: str | None = None
    permissions: str | None = None
    
class LoginRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    name: str
    email: str
    property: str
    unit: str
    password: str