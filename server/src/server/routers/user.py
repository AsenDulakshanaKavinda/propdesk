from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.automation.service import triage_ticket
from server.database.models.models import (
    TicketsLogs,
    TicketUrgency,
    Users,
)
from server.database.repositories.tenant_repository import TenantRepository
from server.database.repositories.ticket_repository import TicketRepository
from server.dependencies.authentication import get_current_user
from server.dependencies.repositories import get_db
from server.schemas.user import (
    TicketCreateRequest,
    TicketCreateResponse,
    TicketListResponse,
    TicketResponse,
)

router = APIRouter(
    tags=["User"],
)


def _ticket_response(ticket: TicketsLogs) -> TicketResponse:
    return TicketResponse(
        ticket_id=ticket.ticket_id,
        user_id=ticket.user_id,
        tenant_id=ticket.tenant_id,
        category=ticket.category,
        urgency=getattr(ticket.urgency, "value", ticket.urgency),
        issue_description=ticket.issue_description,
        status=getattr(ticket.status, "value", ticket.status),
        repair_date=ticket.repair_date,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


@router.post(
    "/tickets",
    status_code=status.HTTP_201_CREATED,
    response_model=TicketCreateResponse,
)
async def create_ticket(
    payload: TicketCreateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: Users = Depends(get_current_user),
):
    tenant_repo = TenantRepository(db)
    tenants = await tenant_repo.get_by_user_id(current_user.user_id)

    if not tenants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No tenant record is linked to your account",
        )

    ticket_repo = TicketRepository(db)

    new_ticket = TicketsLogs(
        user_id=current_user.user_id,
        tenant_id=tenants[0].tenant_id,
        category=payload.category,
        urgency=TicketUrgency(payload.urgency),
        issue_description=payload.issue_description.strip(),
    )

    try:
        created = await ticket_repo.create(new_ticket)
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create ticket",
        )

    background_tasks.add_task(triage_ticket, created.ticket_id)

    return TicketCreateResponse(data=_ticket_response(created))


@router.get(
    "/tickets",
    response_model=TicketListResponse,
)
async def list_my_tickets(
    db: AsyncSession = Depends(get_db),
    current_user: Users = Depends(get_current_user),
):
    ticket_repo = TicketRepository(db)

    tickets = await ticket_repo.get_by_user_id(current_user.user_id)

    return TicketListResponse(data=[_ticket_response(t) for t in tickets])
