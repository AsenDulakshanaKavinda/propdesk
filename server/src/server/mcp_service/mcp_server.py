import json

from fastmcp import FastMCP

from server.store.conn import get_db_session
from server.store.repos.contractors_repo import ContractorsRepository
from server.store.repos.tickets_logs_repo import TicketsRepository
from server.store.repos.work_orders_repo import CreateWorkOrder, WorkOrdersRepository

mcp = FastMCP("propdesk")


@mcp.tool(
    name="get-maintenance-ticket",
    description="Get the maintenance request ticket for a specific property unit using ticket_id. Returns a JSON string of ticket record.",
)
async def get_maintenance_ticket(ticket_id: str) -> str:
    """Get the maintenance request ticket for a specific property unit using ticket_id"""
    async with get_db_session() as db:
        tickets_logs_repo = TicketsRepository(db=db)
        ticket = await tickets_logs_repo.get_ticket_by_id(ticket_id=ticket_id)

        ticket_dict = {
            col.name: getattr(ticket, col.name) for col in ticket.__table__.columns
        }

        return json.dumps(ticket_dict, default=str)


@mcp.tool(
    name="find-contractors",
    description="Find active contractors for a specific trade (e.g., 'plumbing', 'hvac', 'electrical'), ordered by rating descending. use this tool to retrieve a valid contractor_id before creating a work order draft.",
)
async def find_contractors(trade: str, limit: int = 10) -> str:
    """Active contractors for a trade, best rated first."""
    async with get_db_session() as db:
        contractors_repo = ContractorsRepository(db=db)
        contractors = await contractors_repo.filter_contractors(
            trade=trade, limit=limit
        )

        contractors_json = [
            {
                "contractor_id": str(contractor.contractor_id),
                "vendor_name": contractor.vendor_name,
                "trade": contractor.trade,
                "rating": float(contractor.rating) if contractor.rating else 0.0,
                "contact_email": contractor.contact_email,
                "is_active": contractor.is_active,
            }
            for contractor in contractors
        ]

        return json.dumps(contractors_json, default=str)


@mcp.tool(
    name="create-work-order-draft",
    description="Create a work order draft awaiting human approval. CRITICAL REQUIREMENT: call 'find-contractors' first to obtain a valid UUID contractor_id. Never use placeholder strings like 'unknown'.",
)
async def create_work_order_draft(
    unit_number: str,
    issue_description: str,
    estimated_cost: float,
    contractor_id: str,
    rationale: str,
    approval_status="pending_approval",
) -> str:
    """Creates a work order awaiting human approval. It does NOT dispatch."""
    async with get_db_session() as db:
        work_order_repo = WorkOrdersRepository(db)
        payload = CreateWorkOrder(
            unit_number=unit_number,
            contractor_id=contractor_id,
            issue_description=issue_description,
            estimated_cost=estimated_cost,
            approval_status=approval_status,
        )

        order = await work_order_repo.create_work_order(payload=payload)

        order_dict = {
            col.name: getattr(order, col.name) for col in order.__table__.columns
        }
        order_dict["rationale"] = rationale
        order_dict["created_by"] = "ai"

        return json.dumps(order_dict, default=str)


if __name__ == "__main__":
    mcp.run(transport="stdio")
