"""
Seed the PropDesk database with 20 records in each application table.

Tables:
    contractors
    register_requests
    users
    tenants
    tickets_logs
    work_orders

Usage:
    1. Adjust the model import below to match your project.
    2. Set DATABASE_URL to your async SQLAlchemy database URL.
    3. Install dependencies: uv add "pwdlib[argon2]" asyncpg
    4. Run: uv run python scripts/seed_db.py

Example DATABASE_URL:
    postgresql+asyncpg://postgres:password@localhost:5432/propdesk

This script INSERTS 20 additional records into each table every time it runs.
It does not delete existing data. Email addresses and contractor emails use a
unique run suffix so repeated runs do not violate unique constraints.
"""

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from importlib import import_module

from pwdlib import PasswordHash
from server.database.models.models import Contractors, LeaseStatus, RegisterRequests, RegistrationStatus, Tenants, TicketStatus, TicketUrgency, TicketsLogs, UserRole, UserStatus, Users, WorkOrderStatus, WorkOrders
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from dotenv import load_dotenv
load_dotenv()


PASSWORD = "Password123!"
RECORD_COUNT = 20

password_hasher = PasswordHash.recommended()

PROPERTY_NAMES = [
    "Cedar Heights", "Lakeview Residences", "Green Valley Apartments",
    "Royal Gardens", "Sunrise Towers", "Oakwood Apartments",
    "Palm Grove Residences", "Hillcrest Apartments",
    "Silverline Towers", "Parkside Residences",
]

FIRST_NAMES = [
    "Amara", "Nimal", "Kavindu", "Ishara", "Sahan",
    "Tharushi", "Dinesh", "Anjali", "Ravindu", "Mihiri",
    "Kasun", "Nethmi", "Chamath", "Dinithi", "Ashen",
    "Sachini", "Isuru", "Malsha", "Gayan", "Kavisha",
]

LAST_NAMES = [
    "Perera", "Fernando", "Silva", "Jayasinghe", "Wickramasinghe",
    "Bandara", "Gunawardena", "De Silva", "Karunaratne", "Rajapaksha",
]

TRADES = [
    "Plumbing", "Electrical", "HVAC", "Carpentry", "Painting",
    "Roofing", "Masonry", "Landscaping", "Pest Control", "Cleaning",
]

TICKET_CATEGORIES = [
    "Plumbing", "Electrical", "Air Conditioning", "Elevator",
    "Water Supply", "Lighting", "Structural", "Cleaning",
    "Security", "Common Area",
]

TICKET_DESCRIPTIONS = [
    "Water is leaking from the bathroom ceiling.",
    "The kitchen power outlet is not working.",
    "Air conditioning is producing insufficient cooling.",
    "The elevator door is not closing correctly.",
    "Low water pressure has been reported in the unit.",
    "The corridor lighting needs replacement.",
    "A crack has appeared on the living room wall.",
    "The common area requires additional cleaning.",
    "The main entrance access system is malfunctioning.",
    "The drainage system is blocked.",
    "A window lock is damaged and needs repair.",
    "The bathroom exhaust fan is making unusual noise.",
    "The parking area lights are not functioning.",
    "The water heater is not heating water.",
    "The balcony door handle is loose.",
    "The ceiling fan is not operating correctly.",
    "The fire alarm panel requires inspection.",
    "The garbage disposal area needs maintenance.",
    "The intercom system is not working.",
    "The rooftop water tank requires inspection.",
]


def enum_values(enum_class):
    """Return all enum members as a list."""
    return list(enum_class)


def make_email(prefix: str, index: int, run_id: str) -> str:
    return f"{prefix}.{index:02d}.{run_id}@example.com"


async def seed_database() -> None:
    database_url = os.getenv("ASYNC_DB_URL")
    if not database_url:
        raise RuntimeError(
            "ASYNC_DB_URL is not set. Configure it before running this script."
        )

    if not database_url.startswith("postgresql+asyncpg://"):
        raise RuntimeError(
            "This script expects a PostgreSQL async URL beginning with "
            "'postgresql+asyncpg://'."
        )

    # A short unique suffix avoids unique-email conflicts on repeated runs.
    run_id = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)

    # Hash once: every seeded account gets the same password hash.
    hashed_password = password_hasher.hash(PASSWORD)

    engine = create_async_engine(database_url, echo=False, pool_pre_ping=True)
    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    try:
        async with session_factory() as session:
            async with session.begin():
                # ---------------------------------------------------------
                # 1. CONTRACTORS (20)
                # ---------------------------------------------------------
                contractors = []

                for i in range(RECORD_COUNT):
                    contractor = Contractors(
                        vendor_name=f"{FIRST_NAMES[i]} {LAST_NAMES[i % len(LAST_NAMES)]} Services",
                        trade=TRADES[i % len(TRADES)],
                        rating=Decimal(f"{4 + (i % 10) / 10:.2f}"),
                        contact_email=make_email("contractor", i + 1, run_id),
                        is_active=(i % 5 != 0),
                    )
                    contractors.append(contractor)

                session.add_all(contractors)
                await session.flush()

                # ---------------------------------------------------------
                # 2. USERS (20)
                #    First 2: admins
                #    Next 3: managers
                #    Remaining 15: tenants
                # ---------------------------------------------------------
                users = []

                for i in range(RECORD_COUNT):
                    if i < 2:
                        role = UserRole.ADMIN
                        permissions = [
                            "users:read", "users:write",
                            "tenants:read", "tenants:write",
                            "tickets:read", "tickets:write",
                            "work_orders:read", "work_orders:write",
                            "contractors:read", "contractors:write",
                        ]
                    elif i < 5:
                        role = UserRole.MANAGER
                        permissions = [
                            "tenants:read", "tickets:read", "tickets:write",
                            "work_orders:read", "work_orders:write",
                            "contractors:read",
                        ]
                    else:
                        role = UserRole.TENANT
                        permissions = [
                            "tickets:create", "tickets:read",
                            "profile:read", "profile:write",
                        ]

                    user = Users(
                        name=f"{FIRST_NAMES[i]} {LAST_NAMES[i % len(LAST_NAMES)]}",
                        email=make_email("user", i + 1, run_id),
                        hashed_password=hashed_password,
                        role=role,
                        status=UserStatus.ACTIVE,
                        property_name=PROPERTY_NAMES[i % len(PROPERTY_NAMES)]
                        if role == UserRole.TENANT else None,
                        unit_number=f"{101 + i}" if role == UserRole.TENANT else None,
                        permissions=permissions,
                    )
                    users.append(user)

                session.add_all(users)
                await session.flush()

                # ---------------------------------------------------------
                # 3. TENANTS (20)
                #    The first 15 are linked to tenant-role user accounts.
                #    Five are legacy/unlinked tenant records (user_id=NULL).
                # ---------------------------------------------------------
                tenants = []

                for i in range(RECORD_COUNT):
                    property_name = PROPERTY_NAMES[i % len(PROPERTY_NAMES)]
                    unit_number = f"{101 + i}"

                    tenants.append(
                        Tenants(
                            user_id=users[i + 5].user_id if i < 15 else None,
                            tenant_name=(
                                f"{FIRST_NAMES[i]} "
                                f"{LAST_NAMES[i % len(LAST_NAMES)]}"
                            ),
                            property_name=property_name,
                            unit_number=unit_number,
                            lease_status=enum_values(LeaseStatus)[i % len(LeaseStatus)],
                            phone=f"+9477{1000000 + i:07d}",
                        )
                    )

                session.add_all(tenants)
                await session.flush()

                # ---------------------------------------------------------
                # 4. REGISTRATION REQUESTS (20)
                # ---------------------------------------------------------
                registration_requests = []

                for i in range(RECORD_COUNT):
                    registration_requests.append(
                        RegisterRequests(
                            name=(
                                f"{FIRST_NAMES[i]} "
                                f"{LAST_NAMES[i % len(LAST_NAMES)]}"
                            ),
                            email=make_email("registration", i + 1, run_id),
                            hashed_password=hashed_password,
                            property_name=PROPERTY_NAMES[i % len(PROPERTY_NAMES)],
                            unit_number=f"B{201 + i}",
                            status=enum_values(RegistrationStatus)[
                                i % len(RegistrationStatus)
                            ],
                        )
                    )

                session.add_all(registration_requests)
                await session.flush()

                # ---------------------------------------------------------
                # 5. TICKETS (20)
                #    Every ticket references an existing user and tenant.
                # ---------------------------------------------------------
                tickets = []

                for i in range(RECORD_COUNT):
                    tickets.append(
                        TicketsLogs(
                            user_id=users[(i + 5) % RECORD_COUNT].user_id,
                            tenant_id=tenants[i].tenant_id,
                            category=TICKET_CATEGORIES[i % len(TICKET_CATEGORIES)],
                            urgency=enum_values(TicketUrgency)[
                                i % len(TicketUrgency)
                            ],
                            issue_description=TICKET_DESCRIPTIONS[i],
                            status=enum_values(TicketStatus)[i % len(TicketStatus)],
                            repair_date=(
                                now + timedelta(days=i + 1)
                                if i % 3 == 0
                                else None
                            ),
                        )
                    )

                session.add_all(tickets)
                await session.flush()

                # ---------------------------------------------------------
                # 6. WORK ORDERS (20)
                #    Every work order references an existing tenant.
                #    Ticket and contractor references are also populated.
                # ---------------------------------------------------------
                work_orders = []

                for i in range(RECORD_COUNT):
                    work_orders.append(
                        WorkOrders(
                            ticket_id=tickets[i].ticket_id,
                            tenant_id=tenants[i].tenant_id,
                            contractor_id=contractors[i].contractor_id,
                            issue_description=(
                                f"Maintenance work order for: "
                                f"{TICKET_CATEGORIES[i % len(TICKET_CATEGORIES)]}"
                            ),
                            estimated_cost=Decimal(
                                f"{1500 + (i * 725) + 0.00:.2f}"
                            ),
                            approval_status=enum_values(WorkOrderStatus)[
                                i % len(WorkOrderStatus)
                            ],
                        )
                    )

                session.add_all(work_orders)
                await session.flush()

            # The transaction commits automatically when session.begin exits.
            print("\nDatabase seeding completed successfully.")
            print("----------------------------------------")
            print(f"Contractors:         {len(contractors)}")
            print(f"Register requests:   {len(registration_requests)}")
            print(f"Users:               {len(users)}")
            print(f"  Admins:            {sum(u.role == UserRole.ADMIN for u in users)}")
            print(f"  Managers:          {sum(u.role == UserRole.MANAGER for u in users)}")
            print(f"  Tenants:           {sum(u.role == UserRole.TENANT for u in users)}")
            print(f"Tenants:             {len(tenants)}")
            print(f"Tickets:             {len(tickets)}")
            print(f"Work orders:         {len(work_orders)}")
            print("----------------------------------------")
            print(f"Login password for all seeded users: {PASSWORD}")
            print("Seed run ID:", run_id)

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
