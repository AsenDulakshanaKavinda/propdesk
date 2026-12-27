
import uuid

from sqlalchemy import Enum as SQLEnum, Index, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from database.models.base import Base
from database.models.enums import RegistrationStatus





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
        ),
        nullable=False,
        default=RegistrationStatus.PENDING,
    )

    requested_at: Mapped = mapped_column(
        server_default=__import__("sqlalchemy").func.now(),
        nullable=False,
    )
