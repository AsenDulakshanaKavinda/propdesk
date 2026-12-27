


from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.store.models import Contractors as ContractorModel


class ContractorNotFoundError(Exception):
    ...

class ContractorsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_contractor_by_id(self, contractor_id: str) -> ContractorModel:
        try:
            result = await self.db.execute(
                select(ContractorModel).where(ContractorModel.contractor_id == contractor_id)
            )
            contractor = result.scalar_one_or_none()

        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while contractor by id: {e!s}"
            ) from e

        if contractor is None:
            raise ContractorNotFoundError(f"contractor with id: {id} not found")

        return contractor


    async def filter_contractors(self, trade: str, limit: int = 10) -> list[ContractorModel]:
        try:
            result = await self.db.execute(
                select(ContractorModel)
                .where(ContractorModel.trade == trade)
                .order_by(ContractorModel.rating.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while fetching request: {e!s}"
            ) from e