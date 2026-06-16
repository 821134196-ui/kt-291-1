from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.config import (
    LEAVE_TYPE_ANNUAL,
    LEAVE_TYPE_COMPENSATORY,
    LEAVE_TYPE_SICK,
    LEAVE_TYPE_PERSONAL,
    LEAVE_TYPES,
    APPROVAL_PENDING,
    APPROVAL_APPROVED,
    APPROVAL_REJECTED,
)
from app.models import LeaveQuota, LeaveApplication, OvertimeApplication, BusinessTrip

DEFAULT_QUOTA_HOURS = {
    LEAVE_TYPE_ANNUAL: 80,
    LEAVE_TYPE_COMPENSATORY: 0,
    LEAVE_TYPE_SICK: 48,
    LEAVE_TYPE_PERSONAL: 16,
}

QUOTA_CHECK_TYPES = {LEAVE_TYPE_ANNUAL, LEAVE_TYPE_COMPENSATORY, LEAVE_TYPE_PERSONAL}


class LeaveService:

    def init_quota(self, employee_id: int, year: int, db: Session) -> list[LeaveQuota]:
        quotas = []
        for leave_type in LEAVE_TYPES:
            total = DEFAULT_QUOTA_HOURS[leave_type]
            quota = LeaveQuota(
                employee_id=employee_id,
                leave_type=leave_type,
                year=year,
                total_hours=total,
                used_hours=0,
                remaining_hours=total,
            )
            db.add(quota)
            quotas.append(quota)
        db.commit()
        for q in quotas:
            db.refresh(q)
        return quotas

    def adjust_quota(
        self, employee_id: int, leave_type: str, year: int, delta_hours: float, db: Session
    ) -> LeaveQuota:
        quota = (
            db.query(LeaveQuota)
            .filter(
                LeaveQuota.employee_id == employee_id,
                LeaveQuota.leave_type == leave_type,
                LeaveQuota.year == year,
            )
            .first()
        )
        if quota is None:
            raise ValueError(f"Quota not found for employee_id={employee_id}, leave_type={leave_type}, year={year}")
        quota.total_hours += delta_hours
        quota.remaining_hours = quota.total_hours - quota.used_hours
        db.commit()
        db.refresh(quota)
        return quota

    def get_quotas(self, employee_id: int, year: int, db: Session) -> list[LeaveQuota]:
        return (
            db.query(LeaveQuota)
            .filter(LeaveQuota.employee_id == employee_id, LeaveQuota.year == year)
            .all()
        )

    def apply_leave(
        self,
        employee_id: int,
        leave_type: str,
        start_time: datetime,
        end_time: datetime,
        reason: str,
        db: Session,
    ) -> LeaveApplication:
        hours = self._calculate_leave_hours(start_time, end_time)

        if leave_type in QUOTA_CHECK_TYPES:
            year = start_time.year
            quota = (
                db.query(LeaveQuota)
                .filter(
                    LeaveQuota.employee_id == employee_id,
                    LeaveQuota.leave_type == leave_type,
                    LeaveQuota.year == year,
                )
                .first()
            )
            if quota is None:
                raise ValueError(f"No quota found for leave_type={leave_type}, year={year}")
            if quota.remaining_hours < hours:
                raise ValueError(
                    f"Insufficient quota: remaining={quota.remaining_hours}, requested={hours}"
                )

        application = LeaveApplication(
            employee_id=employee_id,
            leave_type=leave_type,
            start_time=start_time,
            end_time=end_time,
            hours=hours,
            reason=reason,
            approval_status=APPROVAL_PENDING,
        )
        db.add(application)
        db.commit()
        db.refresh(application)
        return application

    def approve_leave(
        self,
        application_id: int,
        approver_id: int,
        approved: bool,
        remark: str,
        db: Session,
    ) -> LeaveApplication:
        application = (
            db.query(LeaveApplication).filter(LeaveApplication.id == application_id).first()
        )
        if application is None:
            raise ValueError(f"LeaveApplication {application_id} not found")

        application.approval_status = APPROVAL_APPROVED if approved else APPROVAL_REJECTED
        application.approver_id = approver_id
        application.approved_at = datetime.now()
        application.approval_remark = remark

        if approved:
            year = application.start_time.year
            quota = (
                db.query(LeaveQuota)
                .filter(
                    LeaveQuota.employee_id == application.employee_id,
                    LeaveQuota.leave_type == application.leave_type,
                    LeaveQuota.year == year,
                )
                .first()
            )
            if quota is not None:
                quota.used_hours += application.hours
                quota.remaining_hours = quota.total_hours - quota.used_hours

        db.commit()
        db.refresh(application)
        return application

    def get_leave_applications(
        self, employee_id: int, year_month: str, db: Session
    ) -> list[LeaveApplication]:
        range_start, range_end = self._parse_year_month(year_month)
        return (
            db.query(LeaveApplication)
            .filter(
                LeaveApplication.employee_id == employee_id,
                LeaveApplication.start_time >= range_start,
                LeaveApplication.start_time < range_end,
            )
            .all()
        )

    def apply_overtime(
        self,
        employee_id: int,
        start_time: datetime,
        end_time: datetime,
        overtime_type: str,
        compensatory_type: str,
        reason: str,
        db: Session,
    ) -> OvertimeApplication:
        hours = self._calculate_leave_hours(start_time, end_time)

        application = OvertimeApplication(
            employee_id=employee_id,
            start_time=start_time,
            end_time=end_time,
            hours=hours,
            overtime_type=overtime_type,
            compensatory_type=compensatory_type,
            reason=reason,
            approval_status=APPROVAL_PENDING,
        )
        db.add(application)
        db.commit()
        db.refresh(application)
        return application

    def approve_overtime(
        self,
        application_id: int,
        approver_id: int,
        approved: bool,
        remark: str,
        db: Session,
    ) -> OvertimeApplication:
        application = (
            db.query(OvertimeApplication).filter(OvertimeApplication.id == application_id).first()
        )
        if application is None:
            raise ValueError(f"OvertimeApplication {application_id} not found")

        application.approval_status = APPROVAL_APPROVED if approved else APPROVAL_REJECTED
        application.approver_id = approver_id
        application.approved_at = datetime.now()
        application.approval_remark = remark

        if approved and application.compensatory_type == "compensatory":
            year = application.start_time.year
            self.adjust_quota(
                application.employee_id,
                LEAVE_TYPE_COMPENSATORY,
                year,
                application.hours,
                db,
            )

        db.commit()
        db.refresh(application)
        return application

    def get_overtime_applications(
        self, employee_id: int, year_month: str, db: Session
    ) -> list[OvertimeApplication]:
        range_start, range_end = self._parse_year_month(year_month)
        return (
            db.query(OvertimeApplication)
            .filter(
                OvertimeApplication.employee_id == employee_id,
                OvertimeApplication.start_time >= range_start,
                OvertimeApplication.start_time < range_end,
            )
            .all()
        )

    def apply_trip(
        self,
        employee_id: int,
        start_time: datetime,
        end_time: datetime,
        destination: str,
        reason: str,
        db: Session,
    ) -> BusinessTrip:
        trip = BusinessTrip(
            employee_id=employee_id,
            start_time=start_time,
            end_time=end_time,
            destination=destination,
            reason=reason,
            approval_status=APPROVAL_PENDING,
        )
        db.add(trip)
        db.commit()
        db.refresh(trip)
        return trip

    def approve_trip(
        self,
        application_id: int,
        approver_id: int,
        approved: bool,
        remark: str,
        db: Session,
    ) -> BusinessTrip:
        trip = db.query(BusinessTrip).filter(BusinessTrip.id == application_id).first()
        if trip is None:
            raise ValueError(f"BusinessTrip {application_id} not found")

        trip.approval_status = APPROVAL_APPROVED if approved else APPROVAL_REJECTED
        trip.approver_id = approver_id
        trip.approved_at = datetime.now()
        trip.approval_remark = remark

        db.commit()
        db.refresh(trip)
        return trip

    def get_trips(
        self, employee_id: int, year_month: str, db: Session
    ) -> list[BusinessTrip]:
        range_start, range_end = self._parse_year_month(year_month)
        return (
            db.query(BusinessTrip)
            .filter(
                BusinessTrip.employee_id == employee_id,
                BusinessTrip.start_time >= range_start,
                BusinessTrip.start_time < range_end,
            )
            .all()
        )

    def _calculate_leave_hours(self, start_time: datetime, end_time: datetime) -> float:
        total_hours = 0.0
        current = start_time.replace(hour=0, minute=0, second=0, microsecond=0)
        end_day = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        if end_time > end_day:
            end_day += timedelta(days=1)

        while current < end_day:
            if current.weekday() < 5:
                total_hours += 8
            current += timedelta(days=1)

        return total_hours

    def _parse_year_month(self, year_month: str) -> tuple[datetime, datetime]:
        year, month = year_month.split("-")
        year = int(year)
        month = int(month)
        range_start = datetime(year, month, 1)
        if month == 12:
            range_end = datetime(year + 1, 1, 1)
        else:
            range_end = datetime(year, month + 1, 1)
        return range_start, range_end
