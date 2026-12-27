
import uuid
from decimal import Decimal

from sqlalchemy import (
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Numeric,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from database.models.base import Base, TimestampMixin
from database.models.contractor import Contractors
from database.models.enums import WorkOrderStatus
from database.models.tenant import Tenants
from database.models.ticket import TicketsLogs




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
        SQLEnum(WorkOrderStatus, name="work_order_status"),
        nullable=False,
        default=WorkOrderStatus.PENDING_APPROVAL,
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
