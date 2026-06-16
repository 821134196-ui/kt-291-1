from datetime import datetime, time
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.config import SHIFT_MODES


class AttendanceRuleCreate(BaseModel):
    name: str
    shift_mode: str
    work_start: time | None = None
    work_end: time | None = None
    late_tolerance_min: int = 0
    early_tolerance_min: int = 0
    absent_threshold_min: int = 60
    cross_day: bool = False
    flexible_core_start: time | None = None
    flexible_core_end: time | None = None
    flexible_required_hours: float | None = None
    comprehensive_cycle_days: int | None = None
    comprehensive_cycle_hours: float | None = None
    is_active: bool = True


class AttendanceRuleUpdate(BaseModel):
    name: str | None = None
    shift_mode: str | None = None
    work_start: time | None = None
    work_end: time | None = None
    late_tolerance_min: int | None = None
    early_tolerance_min: int | None = None
    absent_threshold_min: int | None = None
    cross_day: bool | None = None
    flexible_core_start: time | None = None
    flexible_core_end: time | None = None
    flexible_required_hours: float | None = None
    comprehensive_cycle_days: int | None = None
    comprehensive_cycle_hours: float | None = None
    is_active: bool | None = None


class AttendanceRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    shift_mode: str
    work_start: time | None
    work_end: time | None
    late_tolerance_min: int
    early_tolerance_min: int
    absent_threshold_min: int
    cross_day: bool
    flexible_core_start: time | None
    flexible_core_end: time | None
    flexible_required_hours: float | None
    comprehensive_cycle_days: int | None
    comprehensive_cycle_hours: float | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ShiftDefinitionCreate(BaseModel):
    rule_id: int
    name: str
    shift_start: time
    shift_end: time
    cross_day: bool = False
    late_tolerance_min: int = 0
    early_tolerance_min: int = 0
    rest_duration_min: int = 0


class ShiftDefinitionUpdate(BaseModel):
    rule_id: int | None = None
    name: str | None = None
    shift_start: time | None = None
    shift_end: time | None = None
    cross_day: bool | None = None
    late_tolerance_min: int | None = None
    early_tolerance_min: int | None = None
    rest_duration_min: int | None = None


class ShiftDefinitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_id: int
    name: str
    shift_start: time
    shift_end: time
    cross_day: bool
    late_tolerance_min: int
    early_tolerance_min: int
    rest_duration_min: int
    created_at: datetime
    updated_at: datetime


class EmployeeScheduleCreate(BaseModel):
    employee_id: int
    rule_id: int
    shift_id: int | None = None
    schedule_date: datetime
    is_day_off: bool = False


class EmployeeScheduleUpdate(BaseModel):
    employee_id: int | None = None
    rule_id: int | None = None
    shift_id: int | None = None
    schedule_date: datetime | None = None
    is_day_off: bool | None = None


class EmployeeScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    rule_id: int
    shift_id: int | None
    schedule_date: datetime
    is_day_off: bool
    created_at: datetime
    updated_at: datetime


class DailyAttendanceCreate(BaseModel):
    employee_id: int
    schedule_id: int | None = None
    attendance_date: datetime
    status: str
    clock_in_time: datetime | None = None
    clock_out_time: datetime | None = None
    late_minutes: float = 0
    early_minutes: float = 0
    absent_hours: float = 0
    actual_work_hours: float = 0
    overtime_hours: float = 0
    leave_type: str | None = None
    leave_hours: float = 0
    remark: str = ""
    detail_json: dict | None = None


class DailyAttendanceUpdate(BaseModel):
    employee_id: int | None = None
    schedule_id: int | None = None
    attendance_date: datetime | None = None
    status: str | None = None
    clock_in_time: datetime | None = None
    clock_out_time: datetime | None = None
    late_minutes: float | None = None
    early_minutes: float | None = None
    absent_hours: float | None = None
    actual_work_hours: float | None = None
    overtime_hours: float | None = None
    leave_type: str | None = None
    leave_hours: float | None = None
    remark: str | None = None
    detail_json: dict | None = None


class DailyAttendanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    schedule_id: int | None
    attendance_date: datetime
    status: str
    clock_in_time: datetime | None
    clock_out_time: datetime | None
    late_minutes: float
    early_minutes: float
    absent_hours: float
    actual_work_hours: float
    overtime_hours: float
    leave_type: str | None
    leave_hours: float
    remark: str
    detail_json: dict | None
    created_at: datetime
    updated_at: datetime
