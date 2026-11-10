from fastmcp import FastMCP

from server.store.conn import get_db_session
from server.store.repos.contractors_repo import ContractorsRepository
from server.store.repos.maintenance_logs_repo import MaintenanceLogsRepository
from server.store.repos.work_orders_repo import CreateWorkOrder, WorkOrdersRepository

mcp = FastMCP("propdesk")


@mcp.tool(
    name="get-maintenance-history",
    description="get all maintenance logs for a unit with a limit",
)
async def get_maintenance_history(unit_number: str, limit: int = 20):
    """Past repairs for a unit, newest first."""
    # query MaintenanceLogs
    async with get_db_session() as db:
        maintenance_logs_repo = MaintenanceLogsRepository(db=db)

        logs = await maintenance_logs_repo.get_all_logs(
            unit_number=unit_number, limit=limit
        )

        logs_json = [
            {
                "log_id": log.log_id,
                "unit_number": log.unit_number,
                "issue_description": log.issue_description,
                "repair_date": log.repair_date,
                "cost": log.cost,
                "status": log.status,
                "created_at": log.created_at,
                "updated_at": log.updated_at,
            }
            for log in logs
        ]
        return logs_json


@mcp.tool(
    name="find-contractors",
    description="find active contractors for a trade, best rated first",
)
async def find_contractors(trade: str, limit: int = 10) -> list[dict]:
    """Active contractors for a trade (plumbing, hvac, electrical), best rated first."""
    # query Contractors where is_active and trade == trade, order by rating desc
    async with get_db_session() as db:
        contractors_repo = ContractorsRepository(db=db)
        contractors = await contractors_repo.filter_contractors(
            trade=trade, limit=limit
        )

        contractors_json = [
            {
                "contractor_id": contractor.contractor_id,
                "vendor_name": contractor.vendor_name,
                "trade": contractor.trade,
                "rating": contractor.rating,
                "contact_email": contractor.contact_email,
                "is_active": contractor.is_active,
            }
            for contractor in contractors
        ]

        return contractors_json


@mcp.tool(
    name="create-work-order-draft",
    description="create a work order draft awaiting human approval",
)
async def create_work_order_draft(
    unit_number: str,
    issue_description: str,
    estimated_cost: float,
    contractor_id: str,
    rationale: str,
) -> dict:
    """Creates a work order awaiting human approval. It does NOT dispatch."""
    # insert with approval_status="pending_approval", created_by="ai", ai_rationale=rationale

    async with get_db_session() as db:
        work_order_repo = WorkOrdersRepository(db)
        payload = CreateWorkOrder(
            unit_number=unit_number,
            contractor_id=contractor_id,
            issue_description=issue_description,
            estimated_cost=estimated_cost,
            approval_status="pending_approval",
        )

        order = await work_order_repo.create_work_order(payload=payload)

        order_dict = {
            col.name: getattr(order, col.name) for col in order.__table__.columns
        }
        order_dict["rationale"] = rationale  # reason
        order_dict["created_by"] = "ai"

        return order_dict


if __name__ == "__main__":
    mcp.run(transport="stdio")
