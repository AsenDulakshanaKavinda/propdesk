from server.config.settings import settings


from server.database.models.models import RegisterRequests, Users, UserStatus
from server.database.repositories.register_request_repository import RegisterRequestRepository
from server.database.repositories.user_repository import UserRepository
from fastapi import APIRouter, Depends, HTTPException, status

from server.dependencies.authentication import get_current_user
from server.dependencies.repositories import get_db
from server.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from server.security.access_token import create_access_token
from server.security.password import hash_password, verify_password




router = APIRouter(
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
):

    user_repo = UserRepository(db)

    user = await user_repo.get_by_email(
        request.email
    )

    if user is None or not verify_password(
        request.password,
        user.hashed_password,
    ):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.status != UserStatus.ACTIVE:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active",
        )

    access_token = create_access_token(
        user_id=user.user_id,
        role=user.role,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_user_response(user),
    )


def _user_response(user: Users) -> UserResponse:
    return UserResponse(
        user_id=user.user_id,
        name=user.name,
        email=user.email,
        role=getattr(user.role, "value", user.role),
        property=user.property_name,
        unit=user.unit_number,
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
async def me(
    current_user: Users = Depends(get_current_user),
):
    return _user_response(current_user)


@router.post(
    "/create-register-request",
    status_code=status.HTTP_201_CREATED,
)
async def create_register_request(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    request_repo = RegisterRequestRepository(db)

    new_request = RegisterRequests(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        property_name=payload.property,
        unit_number=payload.unit,
    )

    try:
        created = await request_repo.create(new_request)
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create registration request",
        )

    return {
        "data": {
            "request_id": str(created.request_id),
            "name": created.name,
            "email": created.email,
            "property": created.property_name,
            "unit": created.unit_number,
            "status": created.status.value,
            "requested_at": created.requested_at,
        }
    }
