
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from database.models.base import Base, TimestampMixin
from database.models.enums import TicketStatus, TicketUrgency
from database.models.tenant import Tenants
from database.models.user import Users
from database.models.work_order import WorkOrders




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
        SQLEnum(TicketUrgency, name="ticket_urgency"),
        nullable=False,
        default=TicketUrgency.MEDIUM,
    )

    issue_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[TicketStatus] = mapped_column(
        SQLEnum(TicketStatus, name="ticket_status"),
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
