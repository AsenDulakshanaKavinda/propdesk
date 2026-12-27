import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from server.automation.service import resume_after_decision, triage_ticket
from server.database.models.models import (
    TicketsLogs,
    TicketStatus,
    Users,
    WorkOrders,
    WorkOrderStatus,
)
from server.database.repositories.contractor_repository import ContractorRepository
from server.database.repositories.register_request_repository import (
    RegisterRequestRepository,
)
from server.database.repositories.ticket_repository import TicketRepository
from server.database.repositories.workorder_repository import WorkOrderRepository
from server.dependencies.authorization import require_roles
from server.dependencies.repositories import get_db
from server.schemas.admin import (
    ContractorListResponse,
    ContractorResponse,
    OverviewStatsEnvelope,
    OverviewStatsResponse,
    RegisterRequestListResponse,
    RegisterRequestResponse,
    TicketTriageResponse,
    TicketTriageRetryResponse,
    WorkOrderDecisionRequest,
    WorkOrderDecisionResponse,
    WorkOrderDetailResponse,
    WorkOrderListResponse,
    WorkOrderResponse,
)

router = APIRouter(
    tags=["Admin"],
)


def _work_order_response(w: WorkOrders) -> WorkOrderResponse:
    return WorkOrderResponse(
        order_id=w.order_id,
        ticket_id=w.ticket_id,
        tenant_id=w.tenant_id,
        contractor_id=w.contractor_id,
        issue_description=w.issue_description,
        estimated_cost=float(w.estimated_cost),
        approval_status=getattr(w.approval_status, "value", w.approval_status),
        approval_note=w.approval_note,
        created_at=w.created_at,
        updated_at=w.updated_at,
    )


@router.get(
    "/register-requests",
    response_model=RegisterRequestListResponse,
)
async def list_register_requests(
    db: AsyncSession = Depends(get_db),
):
    request_repo = RegisterRequestRepository(db)

    requests = await request_repo.get_all()

    return RegisterRequestListResponse(
        data=[
            RegisterRequestResponse(
                request_id=r.request_id,
                name=r.name,
                email=r.email,
                property=r.property_name,
                unit=r.unit_number,
                status=getattr(r.status, "value", r.status),
                requested_at=r.requested_at,
            )
            for r in requests
        ]
    )


@router.get(
    "/contractors",
    response_model=ContractorListResponse,
)
async def list_contractors(
    db: AsyncSession = Depends(get_db),
):
    contractor_repo = ContractorRepository(db)

    contractors = await contractor_repo.get_all()

    return ContractorListResponse(
        data=[
            ContractorResponse(
                contractor_id=c.contractor_id,
                vendor_name=c.vendor_name,
                trade=c.trade,
                rating=float(c.rating),
                contact_email=c.contact_email,
                is_active=c.is_active,
            )
            for c in contractors
        ]
    )


@router.get(
    "/overview/stats",
    response_model=OverviewStatsEnvelope,
)
async def overview_stats(
    db: AsyncSession = Depends(get_db),
):
    pending = await db.scalar(
        select(func.count())
        .select_from(WorkOrders)
        .where(WorkOrders.approval_status == WorkOrderStatus.PENDING_APPROVAL)
    )
    dispatched = await db.scalar(
        select(func.count())
        .select_from(WorkOrders)
        .where(WorkOrders.approval_status == WorkOrderStatus.DISPATCHED)
    )

    # Average hours from ticket creation to recorded repair date.
    resolved = (
        await db.execute(
            select(TicketsLogs.created_at, TicketsLogs.repair_date).where(
                TicketsLogs.repair_date.is_not(None)
            )
        )
    ).all()
    durations = [
        (repair_date - created_at).total_seconds() / 3600
        for created_at, repair_date in resolved
        if created_at is not None and repair_date is not None
    ]
    avg_hours = round(sum(durations) / len(durations), 1) if durations else None

    return OverviewStatsEnvelope(
        data=OverviewStatsResponse(
            pending_approvals=pending or 0,
            active_dispatches=dispatched or 0,
            avg_resolution_hours=avg_hours,
            sla_breaches=0,
        )
    )


@router.get(
    "/work-orders",
    response_model=WorkOrderListResponse,
)
async def list_work_orders(
    db: AsyncSession = Depends(get_db),
):
    work_order_repo = WorkOrderRepository(db)

    work_orders = await work_order_repo.get_all()

    return WorkOrderListResponse(data=[_work_order_response(w) for w in work_orders])


@router.get(
    "/work-orders/{order_id}",
    response_model=WorkOrderDetailResponse,
)
async def get_work_order(
    order_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    work_order = await WorkOrderRepository(db).get_by_order_id(order_id)

    if work_order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order not found",
        )

    return WorkOrderDetailResponse(data=_work_order_response(work_order))


@router.post(
    "/work-orders/{order_id}/decision",
    response_model=WorkOrderDecisionResponse,
)
async def decide_work_order(
    order_id: uuid.UUID,
    payload: WorkOrderDecisionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: Users = Depends(require_roles("admin", "manager")),
):
    work_order_repo = WorkOrderRepository(db)
    work_order = await work_order_repo.get_by_order_id(order_id)

    if work_order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order not found",
        )

    if work_order.approval_status != WorkOrderStatus.PENDING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Work order has already been decided",
        )

    note = (payload.note or "").strip() or None

    if payload.decision == "approved":
        new_status = WorkOrderStatus.APPROVED
    else:
        new_status = WorkOrderStatus.REJECTED

    await work_order_repo.set_approval_status(work_order, new_status, note)

    if payload.decision == "approved" and work_order.ticket_id is not None:
        ticket = await TicketRepository(db).get_by_id(work_order.ticket_id)
        if ticket is not None and ticket.status == TicketStatus.OPEN:
            ticket.status = TicketStatus.IN_PROGRESS

    await db.commit()
    await db.refresh(work_order)

    if work_order.agent_thread_id:
        background_tasks.add_task(
            resume_after_decision,
            work_order.agent_thread_id,
            "approve" if payload.decision == "approved" else "reject",
            note,
        )

    return WorkOrderDecisionResponse(data=_work_order_response(work_order))


@router.post(
    "/tickets/{ticket_id}/triage",
    response_model=TicketTriageRetryResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def retry_ticket_triage(
    ticket_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: Users = Depends(require_roles("admin", "manager")),
):
    ticket = await TicketRepository(db).get_by_id(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    if ticket.status in (TicketStatus.CLOSED, TicketStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ticket is closed or cancelled",
        )

    background_tasks.add_task(triage_ticket, ticket_id)

    return TicketTriageRetryResponse(
        data=TicketTriageResponse(ticket_id=ticket_id, status="scheduled")
    )
