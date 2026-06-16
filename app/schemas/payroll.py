from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.config import PAYSLIP_STATUSES


class PayslipItemCreate(BaseModel):
    payslip_id: int
    salary_item_code: str
    salary_item_name: str
    category: str
    formula_used: str = ""
    amount: float = 0
    is_pretax: bool = True
    trace_json: dict | None = None


class PayslipItemUpdate(BaseModel):
    payslip_id: int | None = None
    salary_item_code: str | None = None
    salary_item_name: str | None = None
    category: str | None = None
    formula_used: str | None = None
    amount: float | None = None
    is_pretax: bool | None = None
    trace_json: dict | None = None


class PayslipItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payslip_id: int
    salary_item_code: str
    salary_item_name: str
    category: str
    formula_used: str
    amount: float
    is_pretax: bool
    trace_json: dict | None
    created_at: datetime
    updated_at: datetime


class PayslipCreate(BaseModel):
    employee_id: int
    year_month: str
    gross_pay: float = 0
    total_deduction: float = 0
    net_pay: float = 0
    status: str = "draft"
    issued_at: datetime | None = None
    confirmed_at: datetime | None = None
    settlement_id: int | None = None


class PayslipUpdate(BaseModel):
    employee_id: int | None = None
    year_month: str | None = None
    gross_pay: float | None = None
    total_deduction: float | None = None
    net_pay: float | None = None
    status: str | None = None
    issued_at: datetime | None = None
    confirmed_at: datetime | None = None
    settlement_id: int | None = None


class PayslipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    year_month: str
    gross_pay: float
    total_deduction: float
    net_pay: float
    status: str
    issued_at: datetime | None
    confirmed_at: datetime | None
    settlement_id: int | None
    created_at: datetime
    updated_at: datetime
