
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import RegisterRequests, RegistrationStatus







class RegisterRequestRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        request: RegisterRequests,
    ) -> RegisterRequests:

        self.db.add(request)

        await self.db.flush()
        await self.db.refresh(request)

        return request

    async def get_by_id(
        self,
        request_id: uuid.UUID,
    ) -> RegisterRequests | None:

        result = await self.db.execute(
            select(RegisterRequests).where(
                RegisterRequests.request_id == request_id
            )
        )

        return result.scalar_one_or_none()

    async def get_all(self) -> list[RegisterRequests]:

        result = await self.db.execute(
            select(RegisterRequests).order_by(
                RegisterRequests.requested_at.desc()
            )
        )

        return list(result.scalars().all())

    async def approve_request(
        self,
        request_id: uuid.UUID,
    ) -> RegisterRequests | None:

        request = await self.get_by_id(request_id)

        if request is None:
            return None

        request.status = RegistrationStatus.APPROVED

        await self.db.flush()
        await self.db.refresh(request)

        return request

    async def reject_request(
        self,
        request_id: uuid.UUID,
    ) -> RegisterRequests | None:

        request = await self.get_by_id(request_id)

        if request is None:
            return None

        request.status = RegistrationStatus.REJECTED

        await self.db.flush()
        await self.db.refresh(request)

        return request
