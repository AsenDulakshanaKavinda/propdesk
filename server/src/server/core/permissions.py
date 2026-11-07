
from enum import StrEnum


class Perm(StrEnum):
    TICKET_READ = "ticket:read"
    TICKET_CREATE = "ticket:create"
    WORKORDER_MANAGE = "workorder:manage"
    DISPATCH_APPROVE = "dispatch:approve"
    INVOICE_APPROVE = "invoice:approve"
    USER_MANAGE = "user:manage"


ROLE_DEFAULTS = {
    "tenant": [Perm.TICKET_CREATE, Perm.TICKET_READ],
    "manager": [Perm.TICKET_READ, Perm.WORKORDER_MANAGE, Perm.DISPATCH_APPROVE],
    "admin": list(Perm),
}


def parse_permissions(raw: str | None) -> list[str]:
    """DB text column -> list, e.g. 'ticket:read,ticket:create' -> ['ticket:read', ...]"""
    return [p.strip() for p in (raw or "").split(",") if p.strip()]


def serialize_permissions(perms) -> str:
    invalid = set(perms) - set(Perm)
    if invalid:
        raise ValueError(f"Unknown permissions: {sorted(invalid)}")
    return ",".join(sorted(set(perms)))