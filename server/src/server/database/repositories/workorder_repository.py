
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import WorkOrders, WorkOrderStatus


class WorkOrderRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        work_order: WorkOrders,
    ) -> WorkOrders:
        self.db.add(work_order)

        await self.db.flush()
        await self.db.refresh(work_order)

        return work_order

    async def get_by_order_id(
        self,
        order_id: uuid.UUID,
    ) -> WorkOrders | None:
        result = await self.db.execute(
            select(WorkOrders).where(
                WorkOrders.order_id == order_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_ticket_id(
        self,
        ticket_id: uuid.UUID,
    ) -> list[WorkOrders]:
        result = await self.db.execute(
            select(WorkOrders)
            .where(WorkOrders.ticket_id == ticket_id)
            .order_by(WorkOrders.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_by_tenant_id(
        self,
        tenant_id: uuid.UUID,
    ) -> list[WorkOrders]:
        result = await self.db.execute(
            select(WorkOrders)
            .where(WorkOrders.tenant_id == tenant_id)
            .order_by(WorkOrders.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_by_contractor_id(
        self,
        contractor_id: uuid.UUID,
    ) -> list[WorkOrders]:
        result = await self.db.execute(
            select(WorkOrders)
            .where(WorkOrders.contractor_id == contractor_id)
            .order_by(WorkOrders.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_all(self) -> list[WorkOrders]:
        result = await self.db.execute(
            select(WorkOrders).order_by(WorkOrders.created_at.desc())
        )

        return list(result.scalars().all())

    async def set_approval_status(
        self,
        work_order: WorkOrders,
        approval_status: WorkOrderStatus,
        approval_note: str | None = None,
    ) -> WorkOrders:
        work_order.approval_status = approval_status
        work_order.approval_note = approval_note

        await self.db.flush()
        await self.db.refresh(work_order)

        return work_order
