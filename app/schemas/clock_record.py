from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.config import CLOCK_SOURCES, APPROVAL_STATUSES


class ClockRecordCreate(BaseModel):
    employee_id: int
    clock_time: datetime
    clock_type: str
    source: str
    device_id: str = ""
    raw_data: dict | None = None
    is_valid: bool = True


class ClockRecordUpdate(BaseModel):
    employee_id: int | None = None
    clock_time: datetime | None = None
    clock_type: str | None = None
    source: str | None = None
    device_id: str | None = None
    raw_data: dict | None = None
    is_valid: bool | None = None


class ClockRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    clock_time: datetime
    clock_type: str
    source: str
    device_id: str
    raw_data: dict | None
    is_valid: bool
    created_at: datetime
    updated_at: datetime


class MakeupApplicationCreate(BaseModel):
    employee_id: int
    clock_date: datetime
    clock_type: str
    reason: str
    approval_status: str = "pending"
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str = ""


class MakeupApplicationUpdate(BaseModel):
    employee_id: int | None = None
    clock_date: datetime | None = None
    clock_type: str | None = None
    reason: str | None = None
    approval_status: str | None = None
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str | None = None


class MakeupApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    clock_date: datetime
    clock_type: str
    reason: str
    approval_status: str
    approver_id: int | None
    approved_at: datetime | None
    approval_remark: str
    created_at: datetime
    updated_at: datetime
