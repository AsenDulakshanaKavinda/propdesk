


from typing import Literal
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.store.models import WorkOrders as WorkOrderModel


class WorkOrdersNotFoundError(Exception):
    ...

class CreateWorkOrder(BaseModel):
    unit_number: str
    contractor_id: str
    issue_description: str
    estimated_cost: float
    approval_status: Literal['pending_approval', 'approved', 'dispatched', 'rejected']


class WorkOrdersRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_order_by_id(self, order_id: str) -> WorkOrderModel:
        try:
            result = await self.db.execute(
                select(WorkOrderModel).where(WorkOrderModel.order_id == order_id)
            )
            order = result.scalar_one_or_none()

        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while order by id: {e!s}"
            ) from e

        if order is None:
            raise WorkOrdersNotFoundError(f"order with id: {id} not found")

        return order

    async def create_work_order(self, payload: CreateWorkOrder) -> WorkOrderModel:
        data = payload.model_dump()

        data["order_id"] = str(uuid4())

        new_request = WorkOrderModel(**data)

        try:
            self.db.add(new_request)
            await self.db.commit()
            await self.db.refresh(new_request)

        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(
                f"work order with this ID already exists: {e!s}"
            ) from e
        # handle other general db errors
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RuntimeError(f"Database error occurred: {e!s}") from e

        return new_request

    async def get_all_work_orders(self) -> list[WorkOrderModel]:
        try:
            result = await self.db.execute(
                select(WorkOrderModel)
                .order_by(WorkOrderModel.created_at.desc())
            )
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RuntimeError(f"Database error occurred: {e!s}") from e


    async def filter_work_orders(self, approval_status: str) -> list[WorkOrderModel]:
        try:
            result = await self.db.execute(
                select(WorkOrderModel)
                .order_by(WorkOrderModel.created_at.desc())
                .where(WorkOrderModel.approval_status ==  approval_status)
            )
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RuntimeError(f"Database error occurred: {e!s}") from e
    
    

