
import uuid
from decimal import Decimal

from sqlalchemy import Boolean, Index, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from database.models.base import Base
from database.models.work_order import WorkOrders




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
