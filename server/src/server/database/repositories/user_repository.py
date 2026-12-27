
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import UserStatus, Users








class UserRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user: Users,
    ) -> Users:

        self.db.add(user)

        await self.db.flush()
        await self.db.refresh(user)

        return user

    async def get_by_id(
        self,
        user_id: uuid.UUID,
    ) -> Users | None:

        result = await self.db.execute(
            select(Users).where(
                Users.user_id == user_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_email(
        self,
        email: str,
    ) -> Users | None:

        result = await self.db.execute(
            select(Users).where(
                Users.email == email
            )
        )

        return result.scalar_one_or_none()

    async def approve_user(
        self,
        user_id: uuid.UUID,
        permissions: list[str],
    ) -> Users | None:

        user = await self.get_by_id(user_id)

        if user is None:
            return None

        user.status = UserStatus.ACTIVE
        user.permissions = list(permissions)

        await self.db.flush()
        await self.db.refresh(user)

        return user

    async def reject_user(
        self,
        user_id: uuid.UUID,
    ) -> Users | None:

        user = await self.get_by_id(user_id)

        if user is None:
            return None

        user.status = UserStatus.DISABLED
        user.permissions = []

        await self.db.flush()
        await self.db.refresh(user)

        return user
