
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import Tenants







class TenantRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_tenant_id(
        self,
        tenant_id: uuid.UUID,
    ) -> Tenants | None:

        result = await self.db.execute(
            select(Tenants).where(
                Tenants.tenant_id == tenant_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
    ) -> list[Tenants]:

        result = await self.db.execute(
            select(Tenants)
            .where(Tenants.user_id == user_id)
            .order_by(Tenants.created_at.desc())
        )

        return list(result.scalars().all())
