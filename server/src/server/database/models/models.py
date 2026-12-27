
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)
from sqlalchemy.types import Uuid

# BASE


class Base(DeclarativeBase):
    pass



# MIXINS


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )



# ENUMS


class UserRole(str, Enum):
    TENANT = "tenant"
    MANAGER = "manager"
    ADMIN = "admin"


class UserStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    DISABLED = "disabled"


class RegistrationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class LeaseStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    PENDING = "pending"
    TERMINATED = "terminated"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class TicketUrgency(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


class WorkOrderStatus(str, Enum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    DISPATCHED = "dispatched"
    REJECTED = "rejected"
    COMPLETED = "completed"
    CANCELLED = "cancelled"



# CONTRACTORS
class Contractors(Base):
    __tablename__ = "contractors"

    __table_args__ = (
        Index("ix_contractors_is_active", "is_active"),
        Index("ix_contractors_trade", "trade"),
    )

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    vendor_name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    trade: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        nullable=False,
        default=Decimal("5.00"),
    )

    contact_email: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # Relationships

    work_orders: Mapped[list["WorkOrders"]] = relationship(
        back_populates="contractor",
    )



# REGISTRATION REQUESTS
class RegisterRequests(Base):
    __tablename__ = "register_requests"

    __table_args__ = (
        Index("ix_register_requests_email", "email"),
        Index("ix_register_requests_status", "status"),
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    hashed_password: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    property_name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    unit_number: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[RegistrationStatus] = mapped_column(
        SQLEnum(
            RegistrationStatus,
            name="registration_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=RegistrationStatus.PENDING,
    )

    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )



# USERS
class Users(Base, TimestampMixin):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        index=True,
    )

    hashed_password: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    role: Mapped[UserRole] = mapped_column(
        SQLEnum(
            UserRole,
            name="user_role",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=UserRole.TENANT,
    )

    status: Mapped[UserStatus] = mapped_column(
        SQLEnum(
            UserStatus,
            name="user_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=UserStatus.PENDING,
    )

    property_name: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    unit_number: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    permissions: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    # Relationships

    tenants: Mapped[list["Tenants"]] = relationship(
        back_populates="user",
    )

    created_tickets: Mapped[list["TicketsLogs"]] = relationship(
        back_populates="created_by",
        foreign_keys="TicketsLogs.user_id",
    )



# TENANTS
class Tenants(Base, TimestampMixin):
    __tablename__ = "tenants"

    __table_args__ = (
        UniqueConstraint(
            "property_name",
            "unit_number",
            name="uq_tenant_property_unit",
        ),
        Index("ix_tenants_user_id", "user_id"),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    )

    tenant_name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    property_name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    unit_number: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    lease_status: Mapped[LeaseStatus] = mapped_column(
        SQLEnum(
            LeaseStatus,
            name="lease_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=LeaseStatus.PENDING,
    )

    phone: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Relationships

    user: Mapped["Users | None"] = relationship(
        back_populates="tenants",
    )

    tickets: Mapped[list["TicketsLogs"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    work_orders: Mapped[list["WorkOrders"]] = relationship(
        back_populates="tenant",
    )



# TICKETS
class TicketsLogs(Base, TimestampMixin):
    __tablename__ = "tickets_logs"

    __table_args__ = (
        Index("ix_tickets_user_id", "user_id"),
        Index("ix_tickets_tenant_id", "tenant_id"),
        Index("ix_tickets_status", "status"),
        Index("ix_tickets_created_at", "created_at"),
    )

    ticket_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.tenant_id", ondelete="RESTRICT"),
        nullable=False,
    )

    category: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    urgency: Mapped[TicketUrgency] = mapped_column(
        SQLEnum(
            TicketUrgency,
            name="ticket_urgency",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=TicketUrgency.MEDIUM,
    )

    issue_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[TicketStatus] = mapped_column(
        SQLEnum(
            TicketStatus,
            name="ticket_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=TicketStatus.OPEN,
    )

    repair_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships

    created_by: Mapped["Users"] = relationship(
        back_populates="created_tickets",
        foreign_keys=[user_id],
    )

    tenant: Mapped["Tenants"] = relationship(
        back_populates="tickets",
    )

    work_orders: Mapped[list["WorkOrders"]] = relationship(
        back_populates="ticket",
    )



# WORK ORDERS
class WorkOrders(Base, TimestampMixin):
    __tablename__ = "work_orders"

    __table_args__ = (
        Index("ix_work_orders_ticket_id", "ticket_id"),
        Index("ix_work_orders_tenant_id", "tenant_id"),
        Index("ix_work_orders_contractor_id", "contractor_id"),
        Index("ix_work_orders_status", "approval_status"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    ticket_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tickets_logs.ticket_id", ondelete="SET NULL"),
        nullable=True,
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.tenant_id", ondelete="RESTRICT"),
        nullable=False,
    )

    contractor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("contractors.contractor_id", ondelete="SET NULL"),
        nullable=True,
    )

    issue_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    approval_status: Mapped[WorkOrderStatus] = mapped_column(
        SQLEnum(
            WorkOrderStatus,
            name="work_order_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=WorkOrderStatus.PENDING_APPROVAL,
    )

    approval_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    agent_thread_id: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships

    contractor: Mapped["Contractors | None"] = relationship(
        back_populates="work_orders",
    )

    ticket: Mapped["TicketsLogs | None"] = relationship(
        back_populates="work_orders",
    )

    tenant: Mapped["Tenants"] = relationship(
        back_populates="work_orders",
    )
