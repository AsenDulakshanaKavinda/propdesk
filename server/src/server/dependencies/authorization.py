from fastapi import Depends, HTTPException, status

from server.database.models.models import Users
from server.dependencies.authentication import get_current_user


def require_roles(*allowed_roles: str):

    async def role_checker(
        current_user: Users = Depends(get_current_user),
    ) -> Users:

        if current_user.role not in allowed_roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this resource",
            )

        return current_user

    return role_checker