from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select

from ..deps import DB, ResourceId, contains, get_or_404
from ..errors import conflict, invalid
from ..models import Asset, AssetAssignment, Employee
from ..responses import Envelope, csv_response, ok
from ..schemas import (AssetCategory, AssetCreate, AssetDetailOut, AssetOut, AssetStatus,
                       AssetUpdate, AssignmentOut, AssignRequest)

router = APIRouter(prefix="/assets", tags=["IT Assets"])


class AssetFilters:
    """Query parameters shared by the list and CSV export endpoints."""

    def __init__(
        self,
        category: AssetCategory | None = None,
        status: AssetStatus | None = None,
        assigned_employee_id: int | None = Query(None, ge=1, le=2_147_483_647),
        q: str | None = Query(None, description="Search name, Asset ID or serial number"),
        sort_by: Literal["asset_code", "purchase_price", "purchase_date"] = "asset_code",
        order: Literal["asc", "desc"] = "asc",
    ):
        self.category, self.status = category, status
        self.assigned_employee_id, self.q = assigned_employee_id, q
        self.sort_by, self.order = sort_by, order

    def query(self):
        query = select(Asset)
        if self.category:
            query = query.where(Asset.asset_category == self.category)
        if self.status:
            query = query.where(Asset.asset_status == self.status)
        if self.assigned_employee_id:
            query = query.where(Asset.assigned_employee_id == self.assigned_employee_id)
        if self.q and self.q.strip():
            pattern = contains(self.q.strip())
            query = query.where(or_(Asset.asset_name.ilike(pattern),
                                    Asset.asset_code.ilike(pattern),
                                    Asset.serial_number.ilike(pattern)))
        column = getattr(Asset, self.sort_by)
        return query.order_by(column.desc() if self.order == "desc" else column.asc(), Asset.id)


def _ensure_unique(db: DB, data: dict, current_id: int | None = None) -> None:
    for field, label in (("asset_code", "Asset ID"), ("serial_number", "serial number")):
        if field not in data:
            continue
        query = select(Asset.id).where(func.lower(getattr(Asset, field)) == data[field].lower())
        if current_id:
            query = query.where(Asset.id != current_id)
        if db.scalar(query):
            raise conflict(f"This {label} is already in use.", field)


def _check_dates(purchase_date, warranty_expiry_date) -> None:
    if warranty_expiry_date < purchase_date:
        raise invalid("Warranty expiry date cannot be earlier than the purchase date.",
                      "warranty_expiry_date")


def _detail(db: DB, asset: Asset) -> AssetDetailOut:
    db.refresh(asset)
    history = db.scalars(
        select(AssetAssignment)
        .where(AssetAssignment.asset_id == asset.id)
        .order_by(AssetAssignment.assigned_at.desc(), AssetAssignment.id.desc())
    ).all()
    out = AssetDetailOut.model_validate(asset)
    out.history = [AssignmentOut.model_validate(row) for row in history]
    return out


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Envelope[AssetDetailOut])
def create_asset(payload: AssetCreate, db: DB):
    data = payload.model_dump()
    _check_dates(data["purchase_date"], data["warranty_expiry_date"])
    _ensure_unique(db, data)
    asset = Asset(**data, asset_status="Available")
    db.add(asset)
    db.commit()
    return ok(_detail(db, asset), "Asset registered successfully.")


@router.get("", response_model=Envelope[list[AssetOut]])
def list_assets(db: DB, filters: AssetFilters = Depends()):
    return ok(db.scalars(filters.query()).all())


@router.get("/export", summary="Download the filtered asset list as CSV")
def export_assets(db: DB, filters: AssetFilters = Depends()):
    header = ["Asset ID", "Asset Name", "Category", "Brand", "Model", "Serial Number",
              "Purchase Date", "Purchase Price (INR)", "Warranty Expiry", "Status", "Assigned To"]
    rows = [[a.asset_code, a.asset_name, a.asset_category, a.brand, a.model, a.serial_number,
             a.purchase_date, a.purchase_price, a.warranty_expiry_date, a.asset_status,
             a.assigned_employee.employee_name if a.assigned_employee else ""]
            for a in db.scalars(filters.query()).all()]
    return csv_response("assets.csv", header, rows)


@router.get("/{asset_pk}", response_model=Envelope[AssetDetailOut])
def get_asset(asset_pk: ResourceId, db: DB):
    return ok(_detail(db, get_or_404(db, Asset, asset_pk, "Asset")))


@router.patch("/{asset_pk}", response_model=Envelope[AssetDetailOut])
def update_asset(asset_pk: ResourceId, payload: AssetUpdate, db: DB):
    asset = get_or_404(db, Asset, asset_pk, "Asset", lock=True)
    data = payload.model_dump(exclude_unset=True)

    new_status = data.get("asset_status")
    if new_status and new_status != asset.asset_status:
        if new_status == "Assigned":
            raise conflict("Use the assign action to mark an asset as Assigned.", "asset_status")
        if asset.asset_status == "Assigned":
            raise conflict("Unassign the asset before changing its status.", "asset_status")

    _check_dates(data.get("purchase_date", asset.purchase_date),
                 data.get("warranty_expiry_date", asset.warranty_expiry_date))
    _ensure_unique(db, data, current_id=asset.id)
    for field, value in data.items():
        setattr(asset, field, value)
    db.commit()
    return ok(_detail(db, asset), "Asset updated successfully.")


@router.post("/{asset_pk}/assign", response_model=Envelope[AssetDetailOut])
def assign_asset(asset_pk: ResourceId, payload: AssignRequest, db: DB):
    # The row lock makes two simultaneous assign requests run one after the other,
    # so the second one sees status 'Assigned' and is rejected.
    asset = get_or_404(db, Asset, asset_pk, "Asset", lock=True)
    if asset.asset_status == "Assigned":
        raise conflict("This asset is already assigned. Unassign it first.")
    if asset.asset_status != "Available":
        raise conflict(f"An asset that is '{asset.asset_status}' cannot be assigned.")
    employee = get_or_404(db, Employee, payload.employee_id, "Employee", lock=True)
    if employee.employment_status != "Active":
        raise conflict("Only active employees can receive IT assets.", "employee_id")

    asset.assigned_employee_id = employee.id
    asset.asset_status = "Assigned"
    db.add(AssetAssignment(asset_id=asset.id, employee_id=employee.id))
    db.commit()
    return ok(_detail(db, asset), f"Asset assigned to {employee.employee_name}.")


@router.post("/{asset_pk}/unassign", response_model=Envelope[AssetDetailOut])
def unassign_asset(asset_pk: ResourceId, db: DB):
    asset = get_or_404(db, Asset, asset_pk, "Asset", lock=True)
    if asset.asset_status != "Assigned":
        raise conflict("This asset is not assigned to anyone.")
    open_rows = db.scalars(select(AssetAssignment).where(
        AssetAssignment.asset_id == asset.id, AssetAssignment.unassigned_at.is_(None)))
    for row in open_rows:
        row.unassigned_at = func.now()
    asset.assigned_employee_id = None
    asset.asset_status = "Available"
    db.commit()
    return ok(_detail(db, asset), "Asset unassigned. It is now Available.")
