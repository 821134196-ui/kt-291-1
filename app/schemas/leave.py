from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.config import LEAVE_TYPES, APPROVAL_STATUSES


class LeaveQuotaCreate(BaseModel):
    employee_id: int
    leave_type: str
    year: int
    total_hours: float = 0
    used_hours: float = 0
    remaining_hours: float = 0


class LeaveQuotaUpdate(BaseModel):
    employee_id: int | None = None
    leave_type: str | None = None
    year: int | None = None
    total_hours: float | None = None
    used_hours: float | None = None
    remaining_hours: float | None = None


class LeaveQuotaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type: str
    year: int
    total_hours: float
    used_hours: float
    remaining_hours: float
    created_at: datetime
    updated_at: datetime


class LeaveApplicationCreate(BaseModel):
    employee_id: int
    leave_type: str
    start_time: datetime
    end_time: datetime
    hours: float
    reason: str = ""
    approval_status: str = "pending"
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str = ""


class LeaveApplicationUpdate(BaseModel):
    employee_id: int | None = None
    leave_type: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    hours: float | None = None
    reason: str | None = None
    approval_status: str | None = None
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str | None = None


class LeaveApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type: str
    start_time: datetime
    end_time: datetime
    hours: float
    reason: str
    approval_status: str
    approver_id: int | None
    approved_at: datetime | None
    approval_remark: str
    created_at: datetime
    updated_at: datetime


class OvertimeApplicationCreate(BaseModel):
    employee_id: int
    start_time: datetime
    end_time: datetime
    hours: float
    overtime_type: str
    compensatory_type: str = "pay"
    reason: str = ""
    approval_status: str = "pending"
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str = ""


class OvertimeApplicationUpdate(BaseModel):
    employee_id: int | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    hours: float | None = None
    overtime_type: str | None = None
    compensatory_type: str | None = None
    reason: str | None = None
    approval_status: str | None = None
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str | None = None


class OvertimeApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    start_time: datetime
    end_time: datetime
    hours: float
    overtime_type: str
    compensatory_type: str
    reason: str
    approval_status: str
    approver_id: int | None
    approved_at: datetime | None
    approval_remark: str
    created_at: datetime
    updated_at: datetime


class BusinessTripCreate(BaseModel):
    employee_id: int
    start_time: datetime
    end_time: datetime
    destination: str = ""
    reason: str = ""
    approval_status: str = "pending"
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str = ""


class BusinessTripUpdate(BaseModel):
    employee_id: int | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    destination: str | None = None
    reason: str | None = None
    approval_status: str | None = None
    approver_id: int | None = None
    approved_at: datetime | None = None
    approval_remark: str | None = None


class BusinessTripResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    start_time: datetime
    end_time: datetime
    destination: str
    reason: str
    approval_status: str
    approver_id: int | None
    approved_at: datetime | None
    approval_remark: str
    created_at: datetime
    updated_at: datetime
