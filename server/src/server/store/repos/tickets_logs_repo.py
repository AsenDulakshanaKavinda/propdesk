from typing import Literal
from uuid import uuid4

from fastapi import Depends
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession


from server.app.schemas.schema import CurrentUser
from server.store.models import TicketsLogs as TicketsLogsModel


class TicketLogNotFoundError(Exception): ...


class TicketCreate(BaseModel):
    category: Literal["plumbing", "hvac", "electrical"]
    urgency: Literal["standard", "urgent"] = "standard"
    issue_description: str = Field(min_length=5, max_length=2000)

from typing import Literal, Optional
from pydantic import BaseModel


class TicketUpdate(BaseModel):
    ticket_id: str
    repair_date: Optional[str] = None
    status: Literal["Triage", "Awaiting approval", "Dispatched", "Completed"]
    contractor_name: Optional[str] = None
    visit_window: Optional[str] = None




class TicketsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_new_ticket(
        self,
        payload: TicketCreate,
        current_user: CurrentUser,
    ):
        # 1. create a ticket id
        ticket_id = str(uuid4())

        # 2.
        ticket = payload.model_dump()
        ticket["ticket_id"] = ticket_id
        ticket["user_id"] = current_user.user_id
        ticket["unit_number"] = current_user.unit
        ticket["property_name"] = current_user.property
        ticket["status"] = "Triage"

        new_ticket = TicketsLogsModel(**ticket)

        try:
            self.db.add(new_ticket)
            await self.db.commit()
            await self.db.refresh(new_ticket)
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(
                f"A registration request with this email or ID already exists: {e!s}"
            ) from e
        # handle other general db errors
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RuntimeError(f"Database error occurred: {e!s}") from e

        return new_ticket


    async def get_ticket_by_id(self, ticket_id: str) -> TicketsLogsModel:
        try:
            result = await self.db.execute(
                select(TicketsLogsModel).where(TicketsLogsModel.ticket_id == ticket_id)
            )
            ticket = result.scalar_one_or_none()

        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while ticket by id: {e!s}"
            ) from e

        if ticket is None:
            raise TicketLogNotFoundError(f"ticket with id: {id} not found")

        return ticket

    async def get_all_tickets(
        self,
        current_user: CurrentUser,
    ) -> list[TicketsLogsModel]:
        try:
            result = await self.db.execute(
                select(TicketsLogsModel)
                .where(TicketsLogsModel.user_id == current_user.user_id)
                .order_by(TicketsLogsModel.created_at.desc())
            )
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while fetching ticket: {e!s}"
            ) from e

    async def disposition_ticket_log(
        self,
        payload: TicketUpdate,
        current_user: CurrentUser,
    ) -> TicketsLogsModel:
        try:
            result = await self.db.execute(
                update(TicketsLogsModel)
                .where(TicketsLogsModel.ticket_id == payload.ticket_id)
                .values(
                    status=payload.status, 
                    contractor_name=payload.contractor_name, 
                    repair_date=payload.repair_date, 
                    visit_window=payload.visit_window
                )
            )
            return result
        except SQLAlchemyError as e:
            raise RuntimeError(
                f"Database error occurred while updating ticket: {e!s}"
            ) from e



