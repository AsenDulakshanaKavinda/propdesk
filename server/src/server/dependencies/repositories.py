from  server.config.settings import settings
from server.database.connection import get_conection
from server.database.repositories.user_repository import UserRepository
from server.database.repositories.contractor_repository import ContractorRepository
from server.database.repositories.register_request_repository import RegisterRequestRepository
from server.database.repositories.ticket_repository import TicketRepository
from server.database.repositories.workorder_repository import WorkOrderRepository
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    db = await get_conection(settings.ASYNC_DB_URL)
    async with db.session_factory() as session:  # replace with your actual sessionmaker attribute
        yield session

async def get_user_repository() -> UserRepository:
    db = get_db()
    return UserRepository(db=db)

async def get_contractor_repository() -> ContractorRepository:
    db = get_db()
    return ContractorRepository(db=db)


async def get_register_request_repository() -> RegisterRequestRepository:
    db = get_db()
    return RegisterRequestRepository(db=db)

async def get_ticket_repository() -> TicketRepository:
    db = get_db()
    return TicketRepository(db=db)

async def get_work_order_repository() -> WorkOrderRepository:
    db = get_db()
    return WorkOrderRepository(db=db)