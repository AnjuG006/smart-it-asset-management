"""Request validation (*Create / *Update) and response shapes (*Out)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, computed_field, model_validator

from .services import expenses
from .services.dates import alert_window_end, today_ist

EmploymentStatus = Literal["Active", "Inactive"]
AssetCategory = Literal["Laptop", "Desktop", "Mobile Phone", "Monitor",
                        "Networking Equipment", "Accessories", "Other"]
AssetStatus = Literal["Available", "Assigned", "Under Maintenance", "Retired"]
SubscriptionCategory = Literal["Productivity Software", "Cloud Infrastructure",
                               "Artificial Intelligence", "Developer Tools", "Security",
                               "Domain and Hosting", "Communication", "Other"]
BillingCycle = Literal["Monthly", "Quarterly", "Half-Yearly", "Yearly"]
SubscriptionStatus = Literal["Active", "Expired", "Cancelled"]


def text(max_length: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
LicenseCount = Annotated[int, Field(gt=0, le=1_000_000)]
UsedCount = Annotated[int, Field(ge=0, le=1_000_000)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Patch(Input):
    """Partial update: omit a field to keep it. Only `nullable` fields accept null."""
    nullable: ClassVar[set[str]] = {"notes"}

    @model_validator(mode="after")
    def reject_nulls(self):
        for name in self.model_fields_set - self.nullable:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Employees ----------
class EmployeeCreate(Input):
    employee_id: text(30)
    employee_name: text(120)
    email: EmailStr
    department: text(80)
    employment_status: EmploymentStatus = "Active"


class EmployeeUpdate(Patch):
    employee_id: text(30) | None = None
    employee_name: text(120) | None = None
    email: EmailStr | None = None
    department: text(80) | None = None
    employment_status: EmploymentStatus | None = None


class EmployeeOut(Output):
    id: int
    employee_id: str
    employee_name: str
    email: str
    department: str
    employment_status: EmploymentStatus
    created_at: datetime
    updated_at: datetime


class EmployeeBrief(Output):
    id: int
    employee_id: str
    employee_name: str
    employment_status: EmploymentStatus


# ---------- Assets ----------
class AssetCreate(Input):
    asset_code: text(30)
    asset_name: text(150)
    asset_category: AssetCategory
    brand: text(80)
    model: text(100)
    serial_number: text(100)
    purchase_date: date
    purchase_price: Money
    warranty_expiry_date: date
    notes: Notes | None = None


class AssetUpdate(Patch):
    asset_code: text(30) | None = None
    asset_name: text(150) | None = None
    asset_category: AssetCategory | None = None
    brand: text(80) | None = None
    model: text(100) | None = None
    serial_number: text(100) | None = None
    purchase_date: date | None = None
    purchase_price: Money | None = None
    warranty_expiry_date: date | None = None
    asset_status: AssetStatus | None = None
    notes: Notes | None = None


class AssignRequest(Input):
    employee_id: int = Field(ge=1, le=2_147_483_647, description="Employee's primary key (`id`)")


class AssetOut(Output):
    id: int
    asset_code: str
    asset_name: str
    asset_category: AssetCategory
    brand: str
    model: str
    serial_number: str
    purchase_date: date
    purchase_price: Decimal
    warranty_expiry_date: date
    asset_status: AssetStatus
    assigned_employee_id: int | None
    assigned_employee: EmployeeBrief | None
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def warranty_expiring_soon(self) -> bool:
        return (self.asset_status != "Retired"
                and today_ist() <= self.warranty_expiry_date <= alert_window_end())


class AssignmentOut(Output):
    id: int
    employee: EmployeeBrief
    assigned_at: datetime
    unassigned_at: datetime | None


class AssetDetailOut(AssetOut):
    history: list[AssignmentOut] = []


# ---------- Subscriptions ----------
class SubscriptionCreate(Input):
    subscription_name: text(150)
    service_provider: text(120)
    subscription_category: SubscriptionCategory
    subscription_cost: Money
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: LicenseCount
    used_licenses: UsedCount = 0
    subscription_status: SubscriptionStatus = "Active"
    auto_renewal: bool = False
    notes: Notes | None = None


class SubscriptionUpdate(Patch):
    subscription_name: text(150) | None = None
    service_provider: text(120) | None = None
    subscription_category: SubscriptionCategory | None = None
    subscription_cost: Money | None = None
    billing_cycle: BillingCycle | None = None
    subscription_start_date: date | None = None
    next_renewal_date: date | None = None
    total_licenses: LicenseCount | None = None
    used_licenses: UsedCount | None = None
    subscription_status: SubscriptionStatus | None = None
    auto_renewal: bool | None = None
    notes: Notes | None = None


class RenewRequest(Input):
    expected_renewal_date: date | None = Field(
        default=None,
        description="If sent, renewal is refused unless it matches the stored date "
                    "(protects against renewing twice by accident).",
    )


class SubscriptionOut(Output):
    id: int
    subscription_name: str
    service_provider: str
    subscription_category: SubscriptionCategory
    subscription_cost: Decimal
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: int
    used_licenses: int
    subscription_status: SubscriptionStatus
    auto_renewal: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def unused_licenses(self) -> int:
        return self.total_licenses - self.used_licenses

    @computed_field
    @property
    def license_utilization(self) -> float:
        return float(expenses.money(expenses.utilization_percent(self.used_licenses, self.total_licenses)))

    @computed_field
    @property
    def low_utilization(self) -> bool:
        return expenses.is_low_utilization(self.used_licenses, self.total_licenses)

    @computed_field
    @property
    def monthly_equivalent_cost(self) -> Decimal:
        return expenses.money(expenses.monthly_equivalent(self.subscription_cost, self.billing_cycle))

    @computed_field
    @property
    def annual_equivalent_cost(self) -> Decimal:
        return expenses.money(expenses.annual_equivalent(self.subscription_cost, self.billing_cycle))

    @computed_field
    @property
    def unused_license_monthly_cost(self) -> Decimal:
        return expenses.money(expenses.unused_license_monthly_cost(
            self.subscription_cost, self.billing_cycle, self.used_licenses, self.total_licenses))

    @computed_field
    @property
    def days_until_renewal(self) -> int:
        return (self.next_renewal_date - today_ist()).days


class RenewalOut(Output):
    id: int
    previous_renewal_date: date
    new_renewal_date: date
    cost: Decimal
    billing_cycle: BillingCycle
    renewed_at: datetime


class SubscriptionDetailOut(SubscriptionOut):
    renewals: list[RenewalOut] = []
