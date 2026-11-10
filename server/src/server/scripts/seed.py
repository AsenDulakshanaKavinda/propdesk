"""Seed the PropDesk database with demo data (50+ rows in every table).

Save as server/scripts/seed.py (add an empty __init__.py next to it), then run
from the project root:

    python -m server.scripts.seed            # seed an empty database
    python -m server.scripts.seed --reset    # wipe these tables first, then seed

Requires: pip install bcrypt
"""
import asyncio
import random
import sys
from datetime import UTC, datetime, timedelta
from itertools import product

import bcrypt
from sqlalchemy import delete, func, select

from server.core.settings import get_settings
from server.store.conn import get_db_session
from server.store.models import (  # <- adjust to wherever your models live
    Contractors,
    MaintenanceLogs,
    RegisterRequests,
    Tenants,
    Users,
    WorkOrders,
)

settings = get_settings()


random.seed(42)  # same data every run
NOW = datetime.now(UTC)
DEMO_PASSWORD = "Password123!"
# If your check_password() uses a different scheme (argon2, passlib...), swap this line.
PW_HASH = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt()).decode()

PROPERTIES = {
    "APX": "Apex Towers",
    "PKS": "Parkside Residences",
    "GRV": "The Grove",
    "HBR": "Harbor House",
    "OKW": "Oakwell Court",
    "MER": "Meridian Lofts",
}
FIRST = ["Avery", "Sam", "Chris", "Priya", "Alex", "Taylor", "Morgan", "Riley", "Jamie", "Dana",
         "Noor", "Elena", "Marcus", "Hana", "Luis", "Amara", "Owen", "Mei", "Tariq", "Sofia"]
LAST = ["Lewis", "Taylor", "Morgan", "Shah", "Brooks", "Reed", "Lee", "Patel", "Kim", "Nguyen",
        "Garcia", "Okafor", "Silva", "Cohen", "Ibrahim", "Rossi", "Haddad", "Tanaka", "Moore", "Diaz"]

# role -> comma-separated permissions (your column is a single Text field)
PERMISSIONS = {
    "admin": "ticket:read,workorder:manage,dispatch:approve,invoice:approve,user:manage",
    "manager": "ticket:read,workorder:manage,dispatch:approve",
    "tenant": "ticket:create,ticket:read",
}

ISSUES = {  # trade -> [(description, (min_cost, max_cost))]
    "plumbing": [
        ("Kitchen sink leak worsening", (180, 950)), ("Bathroom drain clogged", (90, 300)),
        ("Low water pressure", (150, 450)), ("Water heater not heating", (400, 1200)),
        ("Toilet running constantly", (80, 220)), ("Burst pipe under sink", (500, 1500)),
    ],
    "hvac": [
        ("AC unit not cooling", (300, 1100)), ("Heater not turning on", (250, 900)),
        ("Thermostat unresponsive", (80, 250)), ("Loud noise from vents", (120, 400)),
        ("Filter replacement due", (60, 180)), ("Boiler vibration", (300, 800)),
    ],
    "electrical": [
        ("Bedroom outlet not working", (100, 300)), ("Hall light flickers", (90, 250)),
        ("Circuit breaker keeps tripping", (150, 500)), ("Ceiling fan not working", (110, 320)),
        ("Smoke detector chirping", (60, 160)), ("Hallway fixtures need replacing", (300, 700)),
    ],
}
STEMS = {
    "plumbing": ["FlowFix", "Metro", "AquaPro", "PipeWorks", "ClearFlow", "BlueWave", "Ironclad", "TruLine", "RapidDrain", "Cascade"],
    "hvac": ["Northstar", "CoolAir", "ArcticEdge", "ThermoPro", "AirSure", "PeakComfort", "Zephyr", "CoreClimate", "BreezeLine", "HeatWise"],
    "electrical": ["VoltPro", "BrightCircuit", "AmpWorks", "SparkRight", "LiveWire", "OhmSafe", "Arcline", "PowerPath", "Ampere", "Lumen"],
}
SUFFIXES = ["Services", "& Sons", "Co.", "Group", "Pros"]


def person(i):
    f, l = random.choice(FIRST), random.choice(LAST)
    return f"{f} {l}", f"{f}.{l}{i}@example.com".lower()


def mk_user(uid, name, email, role, prop, unit, status="active"):
    return Users(user_id=uid, name=name, email=email, hashed_password=PW_HASH, role=role,
                 status=status, property=prop, unit=unit, permission=PERMISSIONS[role])


def build_users_and_tenants():
    users, tenants = [], []
    # staff: 2 admins + 4 managers
    users.append(mk_user("USR-A01", "Maya Chen", "admin@propdesk.example", "admin", "Apex Towers", "OFFICE"))
    users.append(mk_user("USR-A02", "Sam Rivera", "admin2@propdesk.example", "admin", "Apex Towers", "OFFICE"))
    for n in range(4):
        name, email = person(100 + n)
        if n == 0:
            name, email = "Alex Brooks", "manager@propdesk.example"
        users.append(mk_user(f"USR-M{n + 1:02d}", name, email, "manager",
                             list(PROPERTIES.values())[n], "OFFICE"))
    # 60 tenant records; the first 54 are linked to a login
    codes = list(PROPERTIES)
    for i in range(60):
        code, floor = codes[i % 6], i // 6 + 1          # (code, floor) is unique -> unit_number is unique
        unit = f"{code}-{floor}{random.choice('ABCD')}"
        prop = PROPERTIES[code]
        if i < 54:
            name, email = ("Jordan Miller", "jordan.miller@example.com") if i == 0 else person(i)
            status = "suspended" if i in (52, 53) else "active"   # to test the 403 path
            users.append(mk_user(f"USR-T{i + 1:03d}", name, email, "tenant", prop, unit, status))
            uid = f"USR-T{i + 1:03d}"
        else:
            name, uid = person(i)[0], None
        lease = "pending" if i >= 54 else "expired" if i in (10, 20, 30) else "active"
        tenants.append(Tenants(tenant_id=f"TEN-{i + 1:03d}", user_id=uid, tenant_name=name,
                               property_name=prop, unit_number=unit, lease_status=lease,
                               phone=f"(212) 555-{1000 + i:04d}"))
    return users, tenants


def build_contractors():
    out, n = [], 0
    for trade, stems in STEMS.items():
        for stem, suffix in random.sample(list(product(stems, SUFFIXES)), 17):  # 3 x 17 = 51
            n += 1
            name = f"{stem} {suffix}"
            out.append(Contractors(contractor_id=f"CON-{n:03d}", vendor_name=name, trade=trade,
                                   rating=round(random.uniform(4.0, 5.0), 1),
                                   contact_email=f"dispatch{n}@{stem.lower()}.example",
                                   is_active=n % 13 != 0))  # a few inactive
    return out


def build_logs(tenants):
    units = [t.unit_number for t in tenants if t.lease_status == "active"]
    out = []
    for n in range(1, 81):
        trade = random.choice(list(ISSUES))
        desc, (lo, hi) = random.choice(ISSUES[trade])
        out.append(MaintenanceLogs(
            log_id=f"LOG-{n:03d}", unit_number=random.choice(units), issue_description=desc,
            repair_date=NOW - timedelta(days=random.randint(1, 365)),
            cost=round(random.uniform(lo, hi), 2),
            status=random.choices(["completed", "pending"], [9, 1])[0]))
    return out


def build_work_orders(tenants, contractors):
    units = [t.unit_number for t in tenants if t.lease_status == "active"]
    active = [c for c in contractors if c.is_active]
    out = []
    for n in range(1, 61):
        trade = random.choice(list(ISSUES))
        desc, (lo, hi) = random.choice(ISSUES[trade])
        pick = random.choice([c for c in active if c.trade == trade]) if random.random() > 0.15 else None
        out.append(WorkOrders(
            order_id=f"WO-{1000 + n}", unit_number=random.choice(units),
            contractor_id=pick.contractor_id if pick else None, issue_description=desc,
            estimated_cost=round(random.uniform(lo, hi), 2),
            approval_status=random.choices(
                ["pending_approval", "approved", "dispatched", "rejected"], [22, 14, 16, 8])[0],
            created_at=NOW - timedelta(hours=random.randint(1, 24 * 30))))
    return out


def build_register_requests():
    statuses = ["pending"] * 30 + ["approved"] * 12 + ["rejected"] * 8
    random.shuffle(statuses)
    out = []
    for n, status in enumerate(statuses, start=1):
        name, _ = person(n)
        code = random.choice(list(PROPERTIES))
        out.append(RegisterRequests(
            request_id=f"REQ-{n:03d}", name=name, email=f"applicant{n}@example.com",
            hashed_password=PW_HASH, property=PROPERTIES[code],
            unit=f"{code}-{random.randint(11, 20)}{random.choice('ABCD')}", status=status,
            requested_at=NOW - timedelta(days=random.randint(0, 45))))
    return out


async def main(reset: bool):
    async with get_db_session() as session:
        if reset:
            # children first, so foreign keys never block the delete
            for model in (WorkOrders, MaintenanceLogs, Contractors, Tenants, RegisterRequests, Users):
                await session.execute(delete(model))
            await session.flush()
        elif await session.scalar(select(func.count()).select_from(Users)):
            print("Database already has users. Re-run with --reset to wipe and reseed.")
            return

        users, tenants = build_users_and_tenants()
        contractors = build_contractors()
        # parents before children so foreign keys resolve
        session.add_all(users)
        await session.flush()
        session.add_all(tenants + contractors)
        await session.flush()
        session.add_all(build_logs(tenants) + build_work_orders(tenants, contractors) + build_register_requests())
        await session.commit()

    print(f"Seeded: {len(users)} users, {len(tenants)} tenants, {len(contractors)} contractors, "
          "80 maintenance logs, 60 work orders, 50 register requests.")
    print(f"Demo logins (password: {DEMO_PASSWORD}):")
    print("  admin@propdesk.example · manager@propdesk.example · jordan.miller@example.com")


if __name__ == "__main__":
    asyncio.run(main("--reset" in sys.argv))