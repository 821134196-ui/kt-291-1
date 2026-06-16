from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Settlement, Payslip, PayslipItem
from app.services.payroll_service import PayrollService


class SettlementService:

    def get_or_create_settlement(self, year_month: str, db: Session) -> Settlement:
        settlement = (
            db.query(Settlement)
            .filter(Settlement.year_month == year_month)
            .first()
        )
        if settlement is None:
            settlement = Settlement(year_month=year_month, status="open")
            db.add(settlement)
            db.commit()
            db.refresh(settlement)
        return settlement

    def settle(self, year_month: str, settled_by: int, db: Session) -> Settlement:
        settlement = self.get_or_create_settlement(year_month, db)
        if settlement.status != "open":
            raise ValueError(f"Cannot settle: current status is '{settlement.status}', expected 'open'")

        payroll_service = PayrollService()
        payslips = payroll_service.batch_generate(year_month, db)

        for payslip in payslips:
            payslip.settlement_id = settlement.id

        summary_json = {
            "employee_count": len(payslips),
            "total_gross_pay": round(sum(p.gross_pay for p in payslips), 2),
            "total_deduction": round(sum(p.total_deduction for p in payslips), 2),
            "total_net_pay": round(sum(p.net_pay for p in payslips), 2),
        }

        settlement.status = "settled"
        settlement.settled_at = datetime.now()
        settlement.settled_by = settled_by
        settlement.summary_json = summary_json

        db.commit()
        db.refresh(settlement)
        return settlement

    def seal(self, year_month: str, sealed_by: int, db: Session) -> Settlement:
        settlement = self.get_settlement(year_month, db)
        if settlement is None:
            raise ValueError(f"No settlement found for {year_month}")
        if settlement.status != "settled":
            raise ValueError(f"Cannot seal: current status is '{settlement.status}', expected 'settled'")

        settlement.status = "sealed"
        settlement.sealed_at = datetime.now()
        settlement.sealed_by = sealed_by

        db.commit()
        db.refresh(settlement)
        return settlement

    def reopen(self, year_month: str, db: Session) -> Settlement:
        settlement = self.get_settlement(year_month, db)
        if settlement is None:
            raise ValueError(f"No settlement found for {year_month}")
        if settlement.status == "sealed":
            raise ValueError("Cannot reopen a sealed settlement")
        if settlement.status != "settled":
            raise ValueError(f"Cannot reopen: current status is '{settlement.status}', expected 'settled'")

        db.query(PayslipItem).filter(
            PayslipItem.payslip_id.in_(
                db.query(Payslip.id).filter(Payslip.settlement_id == settlement.id)
            )
        ).delete(synchronize_session="fetch")

        db.query(Payslip).filter(Payslip.settlement_id == settlement.id).delete(synchronize_session="fetch")

        settlement.status = "open"
        settlement.settled_at = None
        settlement.settled_by = None
        settlement.summary_json = None

        db.commit()
        db.refresh(settlement)
        return settlement

    def is_sealed(self, year_month: str, db: Session) -> bool:
        settlement = self.get_settlement(year_month, db)
        return settlement is not None and settlement.status == "sealed"

    def get_settlement(self, year_month: str, db: Session) -> Settlement | None:
        return (
            db.query(Settlement)
            .filter(Settlement.year_month == year_month)
            .first()
        )

    def list_settlements(self, db: Session) -> list[Settlement]:
        return (
            db.query(Settlement)
            .order_by(Settlement.year_month.desc())
            .all()
        )
