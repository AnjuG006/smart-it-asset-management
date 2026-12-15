from fastapi import APIRouter, status
from sqlalchemy import func, or_, select

from ..deps import DB, ResourceId, contains, get_or_404
from ..errors import conflict
from ..models import Employee
from ..responses import Envelope, ok
from ..schemas import EmployeeCreate, EmployeeOut, EmployeeUpdate, EmploymentStatus

router = APIRouter(prefix="/employees", tags=["Employees"])


def _ensure_unique(db: DB, data: dict, current_id: int | None = None) -> None:
    for field, label in (("employee_id", "Employee ID"), ("email", "email address")):
        if field not in data:
            continue
        query = select(Employee.id).where(func.lower(getattr(Employee, field)) == data[field].lower())
        if current_id:
            query = query.where(Employee.id != current_id)
        if db.scalar(query):
            raise conflict(f"This {label} is already in use.", field)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Envelope[EmployeeOut])
def create_employee(payload: EmployeeCreate, db: DB):
    data = payload.model_dump()
    _ensure_unique(db, data)
    employee = Employee(**data)
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return ok(employee, "Employee created successfully.")


@router.get("", response_model=Envelope[list[EmployeeOut]])
def list_employees(
    db: DB,
    department: str | None = None,
    status: EmploymentStatus | None = None,
    q: str | None = None,
):
    query = select(Employee).order_by(Employee.employee_id)
    if department:
        query = query.where(Employee.department == department)
    if status:
        query = query.where(Employee.employment_status == status)
    if q:
        pattern = contains(q.strip())
        query = query.where(or_(Employee.employee_name.ilike(pattern),
                                Employee.employee_id.ilike(pattern),
                                Employee.email.ilike(pattern)))
    return ok(db.scalars(query).all())


@router.get("/departments", response_model=Envelope[list[str]])
def list_departments(db: DB):
    query = select(Employee.department).distinct().order_by(Employee.department)
    return ok(db.scalars(query).all())


@router.get("/{employee_pk}", response_model=Envelope[EmployeeOut])
def get_employee(employee_pk: ResourceId, db: DB):
    return ok(get_or_404(db, Employee, employee_pk, "Employee"))


@router.patch("/{employee_pk}", response_model=Envelope[EmployeeOut])
def update_employee(employee_pk: ResourceId, payload: EmployeeUpdate, db: DB):
    employee = get_or_404(db, Employee, employee_pk, "Employee", lock=True)
    data = payload.model_dump(exclude_unset=True)
    _ensure_unique(db, data, current_id=employee.id)
    for field, value in data.items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return ok(employee, "Employee updated successfully.")
