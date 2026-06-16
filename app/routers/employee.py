from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict

from app.database import get_db
from app.models.base import Employee

router = APIRouter(prefix="/api/employees", tags=["员工管理"])


class EmployeeCreate(BaseModel):
    name: str
    employee_no: str
    department: str = ""
    position: str = ""
    hire_date: datetime | None = None
    resign_date: datetime | None = None


class EmployeeUpdate(BaseModel):
    name: str | None = None
    department: str | None = None
    position: str | None = None
    hire_date: datetime | None = None
    resign_date: datetime | None = None
    is_active: bool | None = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    employee_no: str
    department: str
    position: str
    hire_date: datetime | None
    resign_date: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


@router.post("", response_model=EmployeeResponse)
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    emp = Employee(**data.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


@router.get("", response_model=list[EmployeeResponse])
def list_employees(is_active: bool | None = None, db: Session = Depends(get_db)):
    q = db.query(Employee)
    if is_active is not None:
        q = q.filter(Employee.is_active == is_active)
    return q.all()


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")
    return emp


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: int, data: EmployeeUpdate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(404, "Employee not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(emp, k, v)
    db.commit()
    db.refresh(emp)
    return emp
