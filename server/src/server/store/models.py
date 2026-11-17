"""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Users(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)  # 'tenant', 'manager', 'admin'
    status: Mapped[str] = mapped_column(Text, nullable=False)
    property: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    permission: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    tenants: Mapped[list["Tenants"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class RegisterRequests(Base):
    __tablename__ = "register_requests"

    request_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    property: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Tenants(Base):
    __tablename__ = "tenants"

    tenant_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"), nullable=True)
    tenant_name: Mapped[str] = mapped_column(Text, nullable=False)
    property_name: Mapped[str] = mapped_column(Text, nullable=False)
    unit_number: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    lease_status: Mapped[str] = mapped_column(Text, nullable=False)  # 'active', 'expired', 'pending'
    phone: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    user: Mapped["Users | None"] = relationship(back_populates="tenants")
    maintenance_logs: Mapped[list["MaintenanceLogs"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")


class Contractors(Base):
    __tablename__ = "contractors"

    contractor_id: Mapped[str] = mapped_column(primary_key=True)
    vendor_name: Mapped[str] = mapped_column(Text, nullable=False)
    trade: Mapped[str] = mapped_column(Text, nullable=False)  # 'plumbing', 'hvac', 'electrical'
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    contact_email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)

    # Relationships
    work_orders: Mapped[list["WorkOrders"]] = relationship(back_populates="contractor")


class MaintenanceLogs(Base):
    __tablename__ = "maintenance_logs"

    log_id: Mapped[str] = mapped_column(primary_key=True)
    unit_number: Mapped[str] = mapped_column(ForeignKey("tenants.unit_number"), nullable=False)
    issue_description: Mapped[Text] = mapped_column(Text, nullable=False)
    repair_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="completed")  # 'completed', 'pending'
    created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), server_default=func.now(), nullable=False
        )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    tenant: Mapped["Tenants"] = relationship(back_populates="maintenance_logs")

class TicketsLogs(Base):
    __tablename__ = "tickets_logs"
    ticket_id: Mapped[str] = mapped_column(primary_key=True)
    unit_number: Mapped[str] = mapped_column(ForeignKey("tenants.unit_number"), nullable=False)
    property_name: Mapped[str] = mapped_column(ForeignKey("tenants.property_name"), nullable=False)
    category: Mapped[Text] = mapped_column(Text, nullable=False)
    urgency: Mapped[Text] = mapped_column(Text, nullable=False)
    issue_description: Mapped[Text] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    repair_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=True)



class WorkOrders(Base):
    __tablename__ = "work_orders"

    order_id: Mapped[str] = mapped_column(primary_key=True)
    unit_number: Mapped[str] = mapped_column(ForeignKey("tenants.unit_number"), nullable=False)
    contractor_id: Mapped[str | None] = mapped_column(ForeignKey("contractors.contractor_id"), nullable=True)
    issue_description: Mapped[Text] = mapped_column(Text, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    approval_status: Mapped[str] = mapped_column(Text, nullable=False, default="pending_approval")  # 'pending_approval', 'approved', 'dispatched', 'rejected'
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    contractor: Mapped["Contractors | None"] = relationship(back_populates="work_orders")

"""


from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Users(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)  # 'tenant', 'manager', 'admin'
    status: Mapped[str] = mapped_column(Text, nullable=False)
    property: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    permission: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    tenants: Mapped[list["Tenants"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    created_tickets: Mapped[list["TicketsLogs"]] = relationship(back_populates="created_by")



class RegisterRequests(Base):
    __tablename__ = "register_requests"

    request_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    property: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Tenants(Base):
    __tablename__ = "tenants"

    tenant_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"), nullable=True)
    tenant_name: Mapped[str] = mapped_column(Text, nullable=False)
    property_name: Mapped[str] = mapped_column(Text, nullable=False)
    unit_number: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    lease_status: Mapped[str] = mapped_column(Text, nullable=False)  # 'active', 'expired', 'pending'
    phone: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    user: Mapped["Users | None"] = relationship(back_populates="tenants")
    tickets: Mapped[list["TicketsLogs"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")


class Contractors(Base):
    __tablename__ = "contractors"

    contractor_id: Mapped[str] = mapped_column(primary_key=True)
    vendor_name: Mapped[str] = mapped_column(Text, nullable=False)
    trade: Mapped[str] = mapped_column(Text, nullable=False)  # 'plumbing', 'hvac', 'electrical'
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    contact_email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)

    # Relationships
    work_orders: Mapped[list["WorkOrders"]] = relationship(back_populates="contractor")


class TicketsLogs(Base):
    __tablename__ = "tickets_logs"

    ticket_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    unit_number: Mapped[str] = mapped_column(ForeignKey("tenants.unit_number"), nullable=False)
    property_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    urgency: Mapped[str] = mapped_column(Text, nullable=False)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    contractor_name: Mapped[str] = mapped_column(Text, nullable=True)
    visit_window: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    repair_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    created_by: Mapped["Users"] = relationship(back_populates="created_tickets")
    tenant: Mapped["Tenants"] = relationship(back_populates="tickets")
    work_orders: Mapped[list["WorkOrders"]] = relationship(back_populates="ticket")


class WorkOrders(Base):
    __tablename__ = "work_orders"

    order_id: Mapped[str] = mapped_column(primary_key=True)
    ticket_id: Mapped[str | None] = mapped_column(ForeignKey("tickets_logs.ticket_id"), nullable=True)
    unit_number: Mapped[str] = mapped_column(ForeignKey("tenants.unit_number"), nullable=False)
    contractor_id: Mapped[str | None] = mapped_column(ForeignKey("contractors.contractor_id"), nullable=True)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    approval_status: Mapped[str] = mapped_column(Text, nullable=False, default="pending_approval")  # 'pending_approval', 'approved', 'dispatched', 'rejected'
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    contractor: Mapped["Contractors | None"] = relationship(back_populates="work_orders")
    ticket: Mapped["TicketsLogs | None"] = relationship(back_populates="work_orders")

