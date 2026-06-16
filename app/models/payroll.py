from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.config import PAYSLIP_STATUSES


class PayslipItem(Base, TimestampMixin):
    __tablename__ = "payslip_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payslip_id: Mapped[int] = mapped_column(Integer, ForeignKey("payslips.id"), nullable=False)
    salary_item_code: Mapped[str] = mapped_column(String(64), nullable=False)
    salary_item_name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    formula_used: Mapped[str] = mapped_column(String(512), default="")
    amount: Mapped[float] = mapped_column(Float, default=0)
    is_pretax: Mapped[bool] = mapped_column(default=True)
    trace_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Payslip(Base, TimestampMixin):
    __tablename__ = "payslips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id"), nullable=False)
    year_month: Mapped[str] = mapped_column(String(7), nullable=False)
    gross_pay: Mapped[float] = mapped_column(Float, default=0)
    total_deduction: Mapped[float] = mapped_column(Float, default=0)
    net_pay: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(16), default="draft")
    issued_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    settlement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("settlements.id"), nullable=True)

    items: Mapped[list["PayslipItem"]] = relationship(back_populates="payslip", cascade="all, delete-orphan")
    settlement = relationship("Settlement", back_populates="payslips")


PayslipItem.payslip = relationship("Payslip", back_populates="items")
