
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import Contractors






class ContractorRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        contractor: Contractors,
    ) -> Contractors:
        self.db.add(contractor)

        await self.db.flush()
        await self.db.refresh(contractor)

        return contractor

    async def get_all(self) -> list[Contractors]:
        result = await self.db.execute(
            select(Contractors)
            .order_by(Contractors.vendor_name.asc())
        )

        return list(result.scalars().all())

    async def get_by_id(
        self,
        contractor_id: uuid.UUID,
    ) -> Contractors | None:
        result = await self.db.execute(
            select(Contractors).where(
                Contractors.contractor_id == contractor_id
            )
        )

        return result.scalar_one_or_none()
