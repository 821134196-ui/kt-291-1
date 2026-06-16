from datetime import datetime, time
from sqlalchemy import String, Integer, Float, DateTime, Boolean, Time, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.config import SHIFT_MODES


class AttendanceRule(Base, TimestampMixin):
    __tablename__ = "attendance_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    shift_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    work_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    work_end: Mapped[time | None] = mapped_column(Time, nullable=True)
    late_tolerance_min: Mapped[int] = mapped_column(Integer, default=0)
    early_tolerance_min: Mapped[int] = mapped_column(Integer, default=0)
    absent_threshold_min: Mapped[int] = mapped_column(Integer, default=60)
    cross_day: Mapped[bool] = mapped_column(Boolean, default=False)
    flexible_core_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    flexible_core_end: Mapped[time | None] = mapped_column(Time, nullable=True)
    flexible_required_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    comprehensive_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comprehensive_cycle_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    shifts: Mapped[list["ShiftDefinition"]] = relationship(back_populates="rule", cascade="all, delete-orphan")


class ShiftDefinition(Base, TimestampMixin):
    __tablename__ = "shift_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[int] = mapped_column(Integer, ForeignKey("attendance_rules.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    shift_start: Mapped[time] = mapped_column(Time, nullable=False)
    shift_end: Mapped[time] = mapped_column(Time, nullable=False)
    cross_day: Mapped[bool] = mapped_column(Boolean, default=False)
    late_tolerance_min: Mapped[int] = mapped_column(Integer, default=0)
    early_tolerance_min: Mapped[int] = mapped_column(Integer, default=0)
    rest_duration_min: Mapped[int] = mapped_column(Integer, default=0)

    rule: Mapped["AttendanceRule"] = relationship(back_populates="shifts")


class EmployeeSchedule(Base, TimestampMixin):
    __tablename__ = "employee_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    rule_id: Mapped[int] = mapped_column(Integer, ForeignKey("attendance_rules.id"), nullable=False)
    shift_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("shift_definitions.id"), nullable=True)
    schedule_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_day_off: Mapped[bool] = mapped_column(Boolean, default=False)


class DailyAttendance(Base, TimestampMixin):
    __tablename__ = "daily_attendances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    schedule_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("employee_schedules.id"), nullable=True)
    attendance_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    clock_in_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    clock_out_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    late_minutes: Mapped[float] = mapped_column(Float, default=0)
    early_minutes: Mapped[float] = mapped_column(Float, default=0)
    absent_hours: Mapped[float] = mapped_column(Float, default=0)
    actual_work_hours: Mapped[float] = mapped_column(Float, default=0)
    overtime_hours: Mapped[float] = mapped_column(Float, default=0)
    leave_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    leave_hours: Mapped[float] = mapped_column(Float, default=0)
    remark: Mapped[str] = mapped_column(String(256), default="")
    detail_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
