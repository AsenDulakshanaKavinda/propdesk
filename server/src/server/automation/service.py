import logging
import uuid
from decimal import Decimal, InvalidOperation

import httpx

from server.automation.mcp_server.agent import extract_draft, resume_agent, start_agent
from server.config.settings import settings
from server.database.connection import get_conection
from server.database.models.models import (
    WorkOrders,
    WorkOrderStatus,
)
from server.database.repositories.contractor_repository import ContractorRepository
from server.database.repositories.ticket_repository import TicketRepository
from server.database.repositories.workorder_repository import WorkOrderRepository

logger = logging.getLogger(__name__)

ACTIVE_ORDER_STATUSES = {
    WorkOrderStatus.PENDING_APPROVAL,
    WorkOrderStatus.APPROVED,
    WorkOrderStatus.DISPATCHED,
    WorkOrderStatus.COMPLETED,
}

MAX_ESTIMATED_COST = Decimal("1000000.00")


def _has_active_order(work_orders: list[WorkOrders]) -> bool:
    return any(w.approval_status in ACTIVE_ORDER_STATUSES for w in work_orders)


def _parse_cost(raw_cost) -> Decimal:
    try:
        cost = Decimal(str(raw_cost))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("invalid estimated_cost")

    if not cost.is_finite() or cost <= 0 or cost > MAX_ESTIMATED_COST:
        raise ValueError("estimated_cost must be between 0 and 1,000,000")

    return cost.quantize(Decimal("0.01"))


async def _save_pending_order(
    db,
    ticket,
    thread_id: str,
    draft: dict,
) -> WorkOrders:
    try:
        contractor_id = uuid.UUID(str(draft.get("contractor_id")))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("invalid contractor_id")

    contractor = await ContractorRepository(db).get_by_id(contractor_id)
    if contractor is None:
        raise ValueError("contractor does not exist")
    if not contractor.is_active:
        raise ValueError("contractor is not active")

    draft_ticket_id = draft.get("ticket_id")
    if draft_ticket_id and str(draft_ticket_id) != str(ticket.ticket_id):
        raise ValueError("draft ticket_id does not match the ticket being processed")

    cost = _parse_cost(draft.get("estimated_cost"))

    description = str(draft.get("issue_description") or "").strip()
    if not description:
        description = ticket.issue_description
    description = description[:2000]

    work_order = WorkOrders(
        ticket_id=ticket.ticket_id,
        tenant_id=ticket.tenant_id,
        contractor_id=contractor.contractor_id,
        issue_description=description,
        estimated_cost=cost,
        approval_status=WorkOrderStatus.PENDING_APPROVAL,
        agent_thread_id=thread_id,
    )

    return await WorkOrderRepository(db).create(work_order)


async def triage_ticket(ticket_id: uuid.UUID) -> None:
    """Run the triage agent for a new ticket and save a pending_approval work order."""
    try:
        database = await get_conection(settings.ASYNC_DB_URL)

        async with database.get_session() as db:
            ticket = await TicketRepository(db).get_by_id(ticket_id)
            if ticket is None:
                logger.warning("Ticket %s not found; skipping triage", ticket_id)
                return

            existing = await WorkOrderRepository(db).get_by_ticket_id(ticket_id)
            if _has_active_order(existing):
                logger.info("Ticket %s already has an active work order", ticket_id)
                return

        thread_id = f"ticket:{ticket_id}"
        result = await start_agent(thread_id, str(ticket_id))
        draft = extract_draft(result)

        if draft is None:
            logger.info("Agent finished without proposing a work order for ticket %s", ticket_id)
            return

        async with database.get_session() as db:
            ticket = await TicketRepository(db).get_by_id(ticket_id)
            if ticket is None:
                logger.warning("Ticket %s disappeared before work order creation", ticket_id)
                return

            existing = await WorkOrderRepository(db).get_by_ticket_id(ticket_id)
            if _has_active_order(existing):
                logger.info("Ticket %s already has an active work order", ticket_id)
                return

            try:
                work_order = await _save_pending_order(db, ticket, thread_id, draft)
            except ValueError as exc:
                logger.warning(
                    "Work order draft rejected for ticket %s: %s", ticket_id, exc
                )
                return

            await db.commit()

            logger.info(
                "Created pending work order %s for ticket %s",
                work_order.order_id,
                ticket_id,
            )
    except httpx.HTTPStatusError as exc:
        body = exc.response.text[:300]
        logger.error(
            "Ticket %s triage skipped: the model provider rejected the request (HTTP %s). "
            "Check MISTRAL_API_KEY / GROQ_API_KEY and AGENT_MODEL in server/.env. Provider said: %s",
            ticket_id,
            exc.response.status_code,
            body,
        )
    except Exception:
        logger.exception("Ticket triage failed for ticket %s", ticket_id)


async def resume_after_decision(
    thread_id: str,
    decision: str,
    note: str | None = None,
) -> None:
    """Resume a paused agent thread with the human decision (approve or reject)."""
    try:
        await resume_agent(thread_id, decision, note)
    except Exception:
        logger.exception("Failed to resume agent thread %s", thread_id)
