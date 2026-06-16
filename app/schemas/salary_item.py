from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.config import SALARY_CATEGORIES


class SalaryItemCreate(BaseModel):
    code: str
    name: str
    category: str
    formula: str
    is_pretax: bool = True
    is_recurring: bool = True
    sort_order: int = 0
    is_active: bool = True
    description: str = ""
    params_schema: dict | None = None


class SalaryItemUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    category: str | None = None
    formula: str | None = None
    is_pretax: bool | None = None
    is_recurring: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None
    description: str | None = None
    params_schema: dict | None = None


class SalaryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    category: str
    formula: str
    is_pretax: bool
    is_recurring: bool
    sort_order: int
    is_active: bool
    description: str
    params_schema: dict | None
    created_at: datetime
    updated_at: datetime


class EmployeeSalaryConfigCreate(BaseModel):
    employee_id: int
    salary_item_id: int
    override_formula: str | None = None
    params: dict | None = None


class EmployeeSalaryConfigUpdate(BaseModel):
    employee_id: int | None = None
    salary_item_id: int | None = None
    override_formula: str | None = None
    params: dict | None = None


class EmployeeSalaryConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    salary_item_id: int
    override_formula: str | None
    params: dict | None
    created_at: datetime
    updated_at: datetime
