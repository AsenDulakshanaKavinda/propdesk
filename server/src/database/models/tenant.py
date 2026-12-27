
import uuid

from sqlalchemy import (
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from database.models.base import Base, TimestampMixin
from database.models.enums import LeaseStatus
from database.models.ticket import TicketsLogs
from database.models.user import Users
from database.models.work_order import WorkOrders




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
        SQLEnum(LeaseStatus, name="lease_status"),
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
