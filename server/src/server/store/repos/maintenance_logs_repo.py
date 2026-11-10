

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.store.models import MaintenanceLogs as MaintenanceLogsModel


class MaintenanceLogsNotFoundError(Exception):
    ...

class MaintenanceLogsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_log_by_id(self, log_id: str) -> MaintenanceLogsModel:
        try:
            result = await self.db.execute(
                select(MaintenanceLogsModel).where(MaintenanceLogsModel.log_id == log_id)
            )
            log = result.scalar_one_or_none()

        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while log by id: {e!s}"
            ) from e

        if log is None:
            raise MaintenanceLogsNotFoundError(f"log with id: {id} not found")

        return log


    async def get_all_logs(self, unit_number:str, limit: int) -> list[MaintenanceLogsModel]:
        try:
            result = await self.db.execute(
                select(MaintenanceLogsModel)
                .where(MaintenanceLogsModel.unit_number == unit_number)
                .order_by(MaintenanceLogsModel.created_at.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while fetching request: {e!s}"
            ) from e