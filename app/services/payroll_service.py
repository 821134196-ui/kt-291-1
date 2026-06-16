from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models import Payslip, PayslipItem, Employee
from app.services.salary_engine import SalaryEngine


class PayrollService:

    def generate_payslip(self, employee_id: int, year_month: str, db: Session) -> Payslip:
        existing = (
            db.query(Payslip)
            .filter(
                Payslip.employee_id == employee_id,
                Payslip.year_month == year_month,
                Payslip.status == "draft",
            )
            .first()
        )
        if existing:
            db.delete(existing)
            db.flush()

        engine = SalaryEngine()
        result = engine.calculate_employee_salary(employee_id, year_month, db)

        payslip = Payslip(
            employee_id=employee_id,
            year_month=year_month,
            gross_pay=result["gross_pay"],
            total_deduction=result["total_deduction"],
            net_pay=result["net_pay"],
            status="draft",
        )
        db.add(payslip)
        db.flush()

        for item_data in result["items"]:
            item = PayslipItem(
                payslip_id=payslip.id,
                salary_item_code=item_data["code"],
                salary_item_name=item_data["name"],
                category=item_data["category"],
                formula_used=item_data["formula_used"],
                amount=item_data["amount"],
                is_pretax=item_data["is_pretax"],
                trace_json=item_data.get("trace"),
            )
            db.add(item)

        db.commit()
        db.refresh(payslip)
        return payslip

    def batch_generate(self, year_month: str, db: Session) -> list[Payslip]:
        employees = (
            db.query(Employee).filter(Employee.is_active == True).all()
        )
        payslips = []
        for emp in employees:
            payslip = self.generate_payslip(emp.id, year_month, db)
            payslips.append(payslip)
        return payslips

    def issue_payslip(self, payslip_id: int, db: Session) -> Payslip:
        payslip = db.query(Payslip).filter(Payslip.id == payslip_id).first()
        payslip.status = "issued"
        payslip.issued_at = datetime.now()
        db.commit()
        db.refresh(payslip)
        return payslip

    def batch_issue(self, year_month: str, db: Session) -> list[Payslip]:
        drafts = (
            db.query(Payslip)
            .filter(
                Payslip.year_month == year_month,
                Payslip.status == "draft",
            )
            .all()
        )
        now = datetime.now()
        for payslip in drafts:
            payslip.status = "issued"
            payslip.issued_at = now
        db.commit()
        for payslip in drafts:
            db.refresh(payslip)
        return drafts

    def confirm_payslip(self, payslip_id: int, db: Session) -> Payslip:
        payslip = db.query(Payslip).filter(Payslip.id == payslip_id).first()
        payslip.status = "confirmed"
        payslip.confirmed_at = datetime.now()
        db.commit()
        db.refresh(payslip)
        return payslip

    def get_payslip(self, payslip_id: int, db: Session) -> Payslip:
        return (
            db.query(Payslip)
            .options(joinedload(Payslip.items))
            .filter(Payslip.id == payslip_id)
            .first()
        )

    def get_employee_payslips(self, employee_id: int, db: Session) -> list[Payslip]:
        return (
            db.query(Payslip)
            .filter(Payslip.employee_id == employee_id)
            .all()
        )

    def get_month_payslips(self, year_month: str, db: Session) -> list[Payslip]:
        return (
            db.query(Payslip)
            .filter(Payslip.year_month == year_month)
            .all()
        )
