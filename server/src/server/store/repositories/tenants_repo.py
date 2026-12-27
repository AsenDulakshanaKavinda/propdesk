
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.store.models import Tenants as TenantsModel


class TenantNotFoundError(Exception):
    ...

class TenantsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_tenants_by_id(self, tenant_id: str) -> TenantsModel:
        try:
            result = await self.db.execute(
                select(TenantsModel).where(TenantsModel.tenant_id == tenant_id)
            )
            tenant = result.scalar_one_or_none()

        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while tenant by id: {e!s}"
            ) from e

        if tenant is None:
            raise TenantNotFoundError(f"tenant with id: {id} not found")

        return tenant