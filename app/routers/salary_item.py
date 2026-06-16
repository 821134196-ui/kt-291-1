from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SalaryItem, EmployeeSalaryConfig
from app.schemas.salary_item import (
    SalaryItemCreate,
    SalaryItemUpdate,
    SalaryItemResponse,
    EmployeeSalaryConfigCreate,
    EmployeeSalaryConfigResponse,
)
from app.utils.formula import FormulaEngine

router = APIRouter(prefix="/api/salary-items", tags=["薪资项配置"])


@router.post("", response_model=SalaryItemResponse)
def create_salary_item(body: SalaryItemCreate, db: Session = Depends(get_db)):
    item = SalaryItem(**body.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("", response_model=List[SalaryItemResponse])
def list_salary_items(db: Session = Depends(get_db)):
    return db.query(SalaryItem).filter(SalaryItem.is_active == True).all()


@router.get("/{item_id}", response_model=SalaryItemResponse)
def get_salary_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(SalaryItem).filter(SalaryItem.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Salary item not found")
    return item


@router.put("/{item_id}", response_model=SalaryItemResponse)
def update_salary_item(item_id: int, body: SalaryItemUpdate, db: Session = Depends(get_db)):
    item = db.query(SalaryItem).filter(SalaryItem.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Salary item not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}", response_model=SalaryItemResponse)
def deactivate_salary_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(SalaryItem).filter(SalaryItem.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Salary item not found")
    item.is_active = False
    db.commit()
    db.refresh(item)
    return item


@router.post("/employee-config", response_model=EmployeeSalaryConfigResponse)
def set_employee_salary_config(body: EmployeeSalaryConfigCreate, db: Session = Depends(get_db)):
    existing = (
        db.query(EmployeeSalaryConfig)
        .filter(
            EmployeeSalaryConfig.employee_id == body.employee_id,
            EmployeeSalaryConfig.salary_item_id == body.salary_item_id,
        )
        .first()
    )
    if existing:
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing
    config = EmployeeSalaryConfig(**body.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.get("/employee-config/{employee_id}", response_model=List[EmployeeSalaryConfigResponse])
def get_employee_salary_configs(employee_id: int, db: Session = Depends(get_db)):
    return (
        db.query(EmployeeSalaryConfig)
        .filter(EmployeeSalaryConfig.employee_id == employee_id)
        .all()
    )


class ValidateFormulaBody(BaseModel):
    formula: str


@router.post("/validate-formula")
def validate_formula(body: ValidateFormulaBody):
    engine = FormulaEngine()
    try:
        variables = engine.validate_formula(body.formula)
        return {"valid": True, "variables": variables}
    except (SyntaxError, ValueError) as e:
        return {"valid": False, "error": str(e)}
