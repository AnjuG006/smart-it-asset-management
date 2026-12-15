"""ORM mappings. The schema itself (constraints, indexes) lives in db/schema.sql."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Employee(Timestamped, Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[str]
    employee_name: Mapped[str]
    email: Mapped[str]
    department: Mapped[str]
    employment_status: Mapped[str] = mapped_column(default="Active")


class Asset(Timestamped, Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_code: Mapped[str]
    asset_name: Mapped[str]
    asset_category: Mapped[str]
    brand: Mapped[str]
    model: Mapped[str]
    serial_number: Mapped[str]
    purchase_date: Mapped[date]
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    warranty_expiry_date: Mapped[date]
    asset_status: Mapped[str] = mapped_column(default="Available")
    assigned_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    notes: Mapped[str | None]

    assigned_employee: Mapped[Employee | None] = relationship(lazy="selectin")


class Subscription(Timestamped, Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_name: Mapped[str]
    service_provider: Mapped[str]
    subscription_category: Mapped[str]
    subscription_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    billing_cycle: Mapped[str]
    subscription_start_date: Mapped[date]
    next_renewal_date: Mapped[date]
    total_licenses: Mapped[int]
    used_licenses: Mapped[int] = mapped_column(default=0)
    subscription_status: Mapped[str] = mapped_column(default="Active")
    auto_renewal: Mapped[bool] = mapped_column(default=False)
    notes: Mapped[str | None]


class AssetAssignment(Base):
    __tablename__ = "asset_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    employee: Mapped[Employee] = relationship(lazy="selectin")


class SubscriptionRenewal(Base):
    __tablename__ = "subscription_renewals"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id"))
    previous_renewal_date: Mapped[date]
    new_renewal_date: Mapped[date]
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    billing_cycle: Mapped[str]
    renewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
