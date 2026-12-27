
import uuid

from sqlalchemy import JSON, Enum as SQLEnum, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from database.models.base import Base, TimestampMixin
from database.models.enums import UserRole, UserStatus
from database.models.tenant import Tenants
from database.models.ticket import TicketsLogs




class Users(Base, TimestampMixin):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(Text, nullable=False)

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
        SQLEnum(UserRole, name="user_role"),
        nullable=False,
        default=UserRole.TENANT,
    )

    status: Mapped[UserStatus] = mapped_column(
        SQLEnum(UserStatus, name="user_status"),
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

    created_at: Mapped = mapped_column(
        server_default=__import__("sqlalchemy").func.now(),
        nullable=False,
    )

    updated_at: Mapped = mapped_column(
        server_default=__import__("sqlalchemy").func.now(),
        onupdate=__import__("sqlalchemy").func.now(),
        nullable=False,
    )

    # Relationships

    tenants: Mapped[list["Tenants"]] = relationship(
        back_populates="user",
    )

    created_tickets: Mapped[list["TicketsLogs"]] = relationship(
        back_populates="created_by",
        foreign_keys="TicketsLogs.user_id",
    )
