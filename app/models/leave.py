from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin
from app.config import LEAVE_TYPES, APPROVAL_STATUSES


class LeaveQuota(Base, TimestampMixin):
    __tablename__ = "leave_quotas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type: Mapped[str] = mapped_column(String(32), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    total_hours: Mapped[float] = mapped_column(Float, default=0)
    used_hours: Mapped[float] = mapped_column(Float, default=0)
    remaining_hours: Mapped[float] = mapped_column(Float, default=0)


class LeaveApplication(Base, TimestampMixin):
    __tablename__ = "leave_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type: Mapped[str] = mapped_column(String(32), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    hours: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), default="")
    approval_status: Mapped[str] = mapped_column(String(16), default="pending")
    approver_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approval_remark: Mapped[str] = mapped_column(String(256), default="")


class OvertimeApplication(Base, TimestampMixin):
    __tablename__ = "overtime_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    hours: Mapped[float] = mapped_column(Float, nullable=False)
    overtime_type: Mapped[str] = mapped_column(String(32), nullable=False)
    compensatory_type: Mapped[str] = mapped_column(String(32), default="pay")
    reason: Mapped[str] = mapped_column(String(256), default="")
    approval_status: Mapped[str] = mapped_column(String(16), default="pending")
    approver_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approval_remark: Mapped[str] = mapped_column(String(256), default="")


class BusinessTrip(Base, TimestampMixin):
    __tablename__ = "business_trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    destination: Mapped[str] = mapped_column(String(128), default="")
    reason: Mapped[str] = mapped_column(String(256), default="")
    approval_status: Mapped[str] = mapped_column(String(16), default="pending")
    approver_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approval_remark: Mapped[str] = mapped_column(String(256), default="")
