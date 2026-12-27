import uuid

import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.ext.asyncio import AsyncSession


from server.database.models.models import UserStatus, Users
from server.database.repositories.user_repository import UserRepository
from server.dependencies.repositories import get_db
from server.security.access_token import decode_access_token




bearer_scheme = HTTPBearer(
    auto_error=False,
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: AsyncSession = Depends(get_db),
) -> Users:

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:

        payload = decode_access_token(
            credentials.credentials
        )

        user_id = uuid.UUID(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise unauthorized

    user_repo = UserRepository(db)

    user = await user_repo.get_by_id(user_id)

    if user is None:
        raise unauthorized

    if user.status != UserStatus.ACTIVE:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active",
        )

    return user