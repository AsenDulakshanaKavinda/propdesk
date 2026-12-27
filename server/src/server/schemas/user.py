import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TicketCreateRequest(BaseModel):
    category: Literal["plumbing", "hvac", "electrical"]
    urgency: Literal["low", "medium", "high", "emergency"] = "medium"
    issue_description: str = Field(min_length=5, max_length=2000)


class TicketResponse(BaseModel):
    ticket_id: uuid.UUID
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    category: str
    urgency: str
    issue_description: str
    status: str
    repair_date: datetime | None
    created_at: datetime
    updated_at: datetime


class TicketCreateResponse(BaseModel):
    data: TicketResponse


class TicketListResponse(BaseModel):
    data: list[TicketResponse]
