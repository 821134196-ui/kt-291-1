from datetime import datetime, time

from sqlalchemy.orm import Session

from app.config import CLOCK_SOURCES
from app.models import ClockRecord, MakeupApplication, AttendanceRule, EmployeeSchedule, ShiftDefinition


class ClockService:

    def record_clock(
        self,
        employee_id: int,
        clock_time: datetime,
        clock_type: str,
        source: str,
        device_id: str = "",
        raw_data: dict = None,
        db: Session = None,
    ) -> ClockRecord:
        if source not in CLOCK_SOURCES:
            raise ValueError(f"Invalid clock source: {source}")
        record = ClockRecord(
            employee_id=employee_id,
            clock_time=clock_time,
            clock_type=clock_type,
            source=source,
            device_id=device_id,
            raw_data=raw_data,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def batch_import(
        self,
        records: list[dict],
        source: str,
        db: Session,
    ) -> list[ClockRecord]:
        created = []
        for r in records:
            record = ClockRecord(
                employee_id=r["employee_id"],
                clock_time=r["clock_time"],
                clock_type=r["clock_type"],
                source=source,
                device_id=r.get("device_id", ""),
            )
            db.add(record)
            created.append(record)
        db.commit()
        for record in created:
            db.refresh(record)
        return created

    def apply_makeup(
        self,
        employee_id: int,
        clock_date: datetime,
        clock_type: str,
        reason: str,
        db: Session,
    ) -> MakeupApplication:
        application = MakeupApplication(
            employee_id=employee_id,
            clock_date=clock_date,
            clock_type=clock_type,
            reason=reason,
            approval_status="pending",
        )
        db.add(application)
        db.commit()
        db.refresh(application)
        return application

    def approve_makeup(
        self,
        application_id: int,
        approver_id: int,
        approved: bool,
        remark: str = "",
        db: Session = None,
    ) -> MakeupApplication:
        application = db.query(MakeupApplication).filter(MakeupApplication.id == application_id).first()
        if application is None:
            raise ValueError(f"MakeupApplication {application_id} not found")
        application.approval_status = "approved" if approved else "rejected"
        application.approver_id = approver_id
        application.approved_at = datetime.now()
        application.approval_remark = remark

        if approved:
            clock_time = self._resolve_makeup_clock_time(
                application.employee_id, application.clock_date, application.clock_type, db
            )
            record = ClockRecord(
                employee_id=application.employee_id,
                clock_time=clock_time,
                clock_type=application.clock_type,
                source="makeup",
            )
            db.add(record)

        db.commit()
        db.refresh(application)
        return application

    def _resolve_makeup_clock_time(
        self,
        employee_id: int,
        clock_date: datetime,
        clock_type: str,
        db: Session,
    ) -> datetime:
        schedule = (
            db.query(EmployeeSchedule)
            .filter(
                EmployeeSchedule.employee_id == employee_id,
                EmployeeSchedule.schedule_date == clock_date,
            )
            .first()
        )

        target_time: time | None = None

        if schedule and schedule.shift_id:
            shift = db.query(ShiftDefinition).filter(ShiftDefinition.id == schedule.shift_id).first()
            if shift:
                target_time = shift.shift_start if clock_type == "in" else shift.shift_end

        if target_time is None and schedule:
            rule = db.query(AttendanceRule).filter(AttendanceRule.id == schedule.rule_id).first()
            if rule:
                target_time = rule.work_start if clock_type == "in" else rule.work_end

        if target_time is None:
            target_time = time(9, 0) if clock_type == "in" else time(18, 0)

        return datetime.combine(clock_date.date(), target_time)

    def get_employee_clock_records(
        self,
        employee_id: int,
        date: datetime,
        db: Session,
    ) -> list[ClockRecord]:
        start = datetime.combine(date.date(), time.min)
        end = datetime.combine(date.date(), time.max)
        return (
            db.query(ClockRecord)
            .filter(
                ClockRecord.employee_id == employee_id,
                ClockRecord.clock_time >= start,
                ClockRecord.clock_time <= end,
            )
            .all()
        )

    def get_pending_makeup_applications(self, db: Session) -> list[MakeupApplication]:
        return (
            db.query(MakeupApplication)
            .filter(MakeupApplication.approval_status == "pending")
            .all()
        )
