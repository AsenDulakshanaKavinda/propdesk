import uuid
from datetime import datetime

from pydantic import BaseModel


class RegisterRequestResponse(BaseModel):
    request_id: uuid.UUID
    name: str
    email: str
    property: str
    unit: str
    status: str
    requested_at: datetime


class RegisterRequestListResponse(BaseModel):
    data: list[RegisterRequestResponse]


class ContractorResponse(BaseModel):
    contractor_id: uuid.UUID
    vendor_name: str
    trade: str
    rating: float
    contact_email: str
    is_active: bool


class ContractorListResponse(BaseModel):
    data: list[ContractorResponse]
