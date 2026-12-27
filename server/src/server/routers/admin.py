from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from server.database.models.models import Users
from server.database.repositories.contractor_repository import ContractorRepository
from server.database.repositories.register_request_repository import (
    RegisterRequestRepository,
)
from server.dependencies.authorization import require_roles
from server.dependencies.repositories import get_db
from server.schemas.admin import (
    ContractorListResponse,
    ContractorResponse,
    RegisterRequestListResponse,
    RegisterRequestResponse,
)

router = APIRouter(
    tags=["Admin"],
)


@router.get(
    "/register-requests",
    response_model=RegisterRequestListResponse,
)
async def list_register_requests(
    db: AsyncSession = Depends(get_db),
):
    request_repo = RegisterRequestRepository(db)

    requests = await request_repo.get_all()

    return RegisterRequestListResponse(
        data=[
            RegisterRequestResponse(
                request_id=r.request_id,
                name=r.name,
                email=r.email,
                property=r.property_name,
                unit=r.unit_number,
                status=getattr(r.status, "value", r.status),
                requested_at=r.requested_at,
            )
            for r in requests
        ]
    )


@router.get(
    "/contractors",
    response_model=ContractorListResponse,
)
async def list_contractors(
    db: AsyncSession = Depends(get_db),
):
    contractor_repo = ContractorRepository(db)

    contractors = await contractor_repo.get_all()

    return ContractorListResponse(
        data=[
            ContractorResponse(
                contractor_id=c.contractor_id,
                vendor_name=c.vendor_name,
                trade=c.trade,
                rating=float(c.rating),
                contact_email=c.contact_email,
                is_active=c.is_active,
            )
            for c in contractors
        ]
    )
