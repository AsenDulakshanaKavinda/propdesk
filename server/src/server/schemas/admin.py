import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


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


class WorkOrderResponse(BaseModel):
    order_id: uuid.UUID
    ticket_id: uuid.UUID | None
    tenant_id: uuid.UUID
    contractor_id: uuid.UUID | None
    issue_description: str
    estimated_cost: float
    approval_status: str
    approval_note: str | None = None
    created_at: datetime
    updated_at: datetime


class WorkOrderListResponse(BaseModel):
    data: list[WorkOrderResponse]


class WorkOrderDetailResponse(BaseModel):
    data: WorkOrderResponse


class WorkOrderDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=1000)


class WorkOrderDecisionResponse(BaseModel):
    data: WorkOrderResponse


class OverviewStatsResponse(BaseModel):
    pending_approvals: int
    active_dispatches: int
    avg_resolution_hours: float | None = None
    sla_breaches: int = 0


class OverviewStatsEnvelope(BaseModel):
    data: OverviewStatsResponse


class TicketTriageResponse(BaseModel):
    ticket_id: uuid.UUID
    status: str


class TicketTriageRetryResponse(BaseModel):
    data: TicketTriageResponse
