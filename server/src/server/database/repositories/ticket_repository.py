
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import TicketsLogs








class TicketRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        ticket: TicketsLogs,
    ) -> TicketsLogs:
        self.db.add(ticket)

        await self.db.flush()
        await self.db.refresh(ticket)

        return ticket

    async def get_all(self) -> list[TicketsLogs]:
        result = await self.db.execute(
            select(TicketsLogs)
            .order_by(TicketsLogs.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_by_id(
        self,
        ticket_id: uuid.UUID,
    ) -> TicketsLogs | None:
        result = await self.db.execute(
            select(TicketsLogs).where(
                TicketsLogs.ticket_id == ticket_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
    ) -> list[TicketsLogs]:
        result = await self.db.execute(
            select(TicketsLogs)
            .where(TicketsLogs.user_id == user_id)
            .order_by(TicketsLogs.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_by_tenant_id(
        self,
        tenant_id: uuid.UUID,
    ) -> list[TicketsLogs]:
        result = await self.db.execute(
            select(TicketsLogs)
            .where(TicketsLogs.tenant_id == tenant_id)
            .order_by(TicketsLogs.created_at.desc())
        )

        return list(result.scalars().all())
