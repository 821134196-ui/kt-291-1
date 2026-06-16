from datetime import datetime, timedelta, time
from sqlalchemy.orm import Session

from app.config import (
    SHIFT_MODE_FIXED,
    SHIFT_MODE_SCHEDULED,
    SHIFT_MODE_FLEXIBLE,
    SHIFT_MODE_COMPREHENSIVE,
    ATTENDANCE_NORMAL,
    ATTENDANCE_LATE,
    ATTENDANCE_EARLY,
    ATTENDANCE_ABSENT,
    ATTENDANCE_LEAVE,
    ATTENDANCE_BUSINESS_TRIP,
    ATTENDANCE_MISSED_PUNCH,
    APPROVAL_APPROVED,
)
from app.models import (
    AttendanceRule,
    ShiftDefinition,
    EmployeeSchedule,
    DailyAttendance,
    ClockRecord,
    LeaveApplication,
    OvertimeApplication,
    BusinessTrip,
)


class AttendanceEngine:

    def judge_day(self, employee_id: int, date: datetime, db: Session) -> DailyAttendance:
        schedule = self._load_schedule(employee_id, date, db)
        rule = self._load_rule(schedule, db)
        clock_in, clock_out = self._load_clock_records(employee_id, date, rule, db)

        leave_type, leave_hours = self._check_leave(employee_id, date, db)
        is_business_trip = self._check_business_trip(employee_id, date, db)

        if schedule and schedule.is_day_off:
            return self._build_day_off_record(employee_id, date, schedule, clock_in, clock_out, leave_type, leave_hours, is_business_trip, db)

        if leave_type and leave_hours >= 8.0:
            return self._build_special_record(employee_id, date, schedule, ATTENDANCE_LEAVE, leave_type=leave_type, leave_hours=leave_hours, db=db)

        if is_business_trip:
            return self._build_special_record(employee_id, date, schedule, ATTENDANCE_BUSINESS_TRIP, db=db)

        if rule is None:
            return self._build_special_record(employee_id, date, schedule, ATTENDANCE_NORMAL, db=db)

        if rule.shift_mode == SHIFT_MODE_FIXED:
            return self._judge_fixed(employee_id, date, schedule, rule, clock_in, clock_out, db)
        elif rule.shift_mode == SHIFT_MODE_SCHEDULED:
            return self._judge_scheduled(employee_id, date, schedule, rule, clock_in, clock_out, db)
        elif rule.shift_mode == SHIFT_MODE_FLEXIBLE:
            return self._judge_flexible(employee_id, date, schedule, rule, clock_in, clock_out, db)
        elif rule.shift_mode == SHIFT_MODE_COMPREHENSIVE:
            return self._judge_comprehensive(employee_id, date, schedule, rule, clock_in, clock_out, db)

        return self._build_special_record(employee_id, date, schedule, ATTENDANCE_NORMAL, db=db)

    def judge_month(self, employee_id: int, year_month: str, db: Session) -> list[DailyAttendance]:
        year, month = year_month.split("-")
        year = int(year)
        month = int(month)
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        first_day = datetime(year, month, 1)
        results = []
        current = first_day
        while current < next_month:
            results.append(self.judge_day(employee_id, current, db))
            current += timedelta(days=1)
        return results

    def get_monthly_summary(self, employee_id: int, year_month: str, db: Session) -> dict:
        records = self.judge_month(employee_id, year_month, db)
        total_work_days = 0
        late_count = 0
        early_count = 0
        absent_count = 0
        leave_hours = 0.0
        overtime_hours = 0.0
        actual_work_hours = 0.0

        for r in records:
            if r.status in (ATTENDANCE_NORMAL, ATTENDANCE_LATE, ATTENDANCE_EARLY, ATTENDANCE_MISSED_PUNCH):
                total_work_days += 1
            elif r.status == ATTENDANCE_ABSENT:
                absent_count += 1
            elif r.status == ATTENDANCE_LEAVE:
                total_work_days += 1
            elif r.status == ATTENDANCE_BUSINESS_TRIP:
                total_work_days += 1

            if r.late_minutes > 0:
                late_count += 1
            if r.early_minutes > 0:
                early_count += 1
            leave_hours += r.leave_hours or 0.0
            overtime_hours += r.overtime_hours or 0.0
            actual_work_hours += r.actual_work_hours or 0.0

        return {
            "total_work_days": total_work_days,
            "late_count": late_count,
            "early_count": early_count,
            "absent_count": absent_count,
            "leave_hours": round(leave_hours, 2),
            "overtime_hours": round(overtime_hours, 2),
            "actual_work_hours": round(actual_work_hours, 2),
        }

    def _load_schedule(self, employee_id: int, date: datetime, db: Session) -> EmployeeSchedule | None:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        return (
            db.query(EmployeeSchedule)
            .filter(
                EmployeeSchedule.employee_id == employee_id,
                EmployeeSchedule.schedule_date >= day_start,
                EmployeeSchedule.schedule_date < day_end,
            )
            .first()
        )

    def _load_rule(self, schedule: EmployeeSchedule | None, db: Session) -> AttendanceRule | None:
        if schedule and schedule.rule_id:
            return db.query(AttendanceRule).filter(AttendanceRule.id == schedule.rule_id, AttendanceRule.is_active == True).first()
        return db.query(AttendanceRule).filter(AttendanceRule.is_active == True).first()

    def _load_clock_records(
        self, employee_id: int, date: datetime, rule: AttendanceRule | None, db: Session
    ) -> tuple[datetime | None, datetime | None]:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        is_cross_day = rule.cross_day if rule else False

        records = (
            db.query(ClockRecord)
            .filter(
                ClockRecord.employee_id == employee_id,
                ClockRecord.clock_time >= day_start,
                ClockRecord.clock_time < day_end,
                ClockRecord.is_valid == True,
            )
            .order_by(ClockRecord.clock_time)
            .all()
        )

        if is_cross_day:
            next_day_end = day_end + timedelta(days=1)
            next_day_records = (
                db.query(ClockRecord)
                .filter(
                    ClockRecord.employee_id == employee_id,
                    ClockRecord.clock_time >= day_end,
                    ClockRecord.clock_time < next_day_end,
                    ClockRecord.is_valid == True,
                )
                .order_by(ClockRecord.clock_time)
                .all()
            )
            records = list(records) + list(next_day_records)

        clock_in = None
        clock_out = None
        for r in records:
            if r.clock_type == "in" and clock_in is None:
                clock_in = r.clock_time
            if r.clock_type == "out":
                clock_out = r.clock_time

        return clock_in, clock_out

    def _check_leave(self, employee_id: int, date: datetime, db: Session) -> tuple[str | None, float]:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        leaves = (
            db.query(LeaveApplication)
            .filter(
                LeaveApplication.employee_id == employee_id,
                LeaveApplication.start_time < day_end,
                LeaveApplication.end_time > day_start,
                LeaveApplication.approval_status == APPROVAL_APPROVED,
            )
            .all()
        )

        total_hours = 0.0
        leave_type = None
        for lv in leaves:
            effective_start = max(lv.start_time, day_start)
            effective_end = min(lv.end_time, day_end)
            hours = (effective_end - effective_start).total_seconds() / 3600.0
            total_hours += hours
            if leave_type is None:
                leave_type = lv.leave_type

        return leave_type, round(total_hours, 2) if total_hours > 0 else (None, 0.0)

    def _check_business_trip(self, employee_id: int, date: datetime, db: Session) -> bool:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        return (
            db.query(BusinessTrip)
            .filter(
                BusinessTrip.employee_id == employee_id,
                BusinessTrip.start_time < day_end,
                BusinessTrip.end_time > day_start,
                BusinessTrip.approval_status == APPROVAL_APPROVED,
            )
            .first()
            is not None
        )

    def _get_overtime_hours(self, employee_id: int, date: datetime, db: Session) -> float:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        total = 0.0
        apps = (
            db.query(OvertimeApplication)
            .filter(
                OvertimeApplication.employee_id == employee_id,
                OvertimeApplication.start_time < day_end,
                OvertimeApplication.end_time > day_start,
                OvertimeApplication.approval_status == APPROVAL_APPROVED,
            )
            .all()
        )
        for ot in apps:
            effective_start = max(ot.start_time, day_start)
            effective_end = min(ot.end_time, day_end)
            total += (effective_end - effective_start).total_seconds() / 3600.0
        return round(total, 2)

    def _save_or_update(
        self, employee_id: int, date: datetime, schedule: EmployeeSchedule | None, data: dict, db: Session
    ) -> DailyAttendance:
        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        existing = (
            db.query(DailyAttendance)
            .filter(
                DailyAttendance.employee_id == employee_id,
                DailyAttendance.attendance_date >= day_start,
                DailyAttendance.attendance_date < day_end,
            )
            .first()
        )
        if existing:
            for key, value in data.items():
                setattr(existing, key, value)
            db.commit()
            db.refresh(existing)
            return existing

        record = DailyAttendance(
            employee_id=employee_id,
            schedule_id=schedule.id if schedule else None,
            attendance_date=date,
            **data,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def _build_day_off_record(
        self, employee_id, date, schedule, clock_in, clock_out, leave_type, leave_hours, is_business_trip, db
    ) -> DailyAttendance:
        actual_hours = 0.0
        overtime = 0.0
        if clock_in and clock_out:
            actual_hours = max(0.0, (clock_out - clock_in).total_seconds() / 3600.0)
            overtime = round(actual_hours, 2)

        status = ATTENDANCE_NORMAL
        lt = leave_type
        lh = leave_hours if leave_type else 0.0
        if is_business_trip:
            status = ATTENDANCE_BUSINESS_TRIP
        elif leave_type and leave_hours >= 8.0:
            status = ATTENDANCE_LEAVE

        data = {
            "status": status,
            "clock_in_time": clock_in,
            "clock_out_time": clock_out,
            "late_minutes": 0.0,
            "early_minutes": 0.0,
            "absent_hours": 0.0,
            "actual_work_hours": round(actual_hours, 2),
            "overtime_hours": overtime,
            "leave_type": lt,
            "leave_hours": round(lh, 2),
            "remark": "day_off",
        }
        return self._save_or_update(employee_id, date, schedule, data, db)

    def _build_special_record(
        self, employee_id, date, schedule, status, leave_type=None, leave_hours=0.0, db=None
    ) -> DailyAttendance:
        data = {
            "status": status,
            "clock_in_time": None,
            "clock_out_time": None,
            "late_minutes": 0.0,
            "early_minutes": 0.0,
            "absent_hours": 0.0,
            "actual_work_hours": 0.0,
            "overtime_hours": 0.0,
            "leave_type": leave_type,
            "leave_hours": round(leave_hours, 2),
            "remark": status,
        }
        return self._save_or_update(employee_id, date, schedule, data, db)

    def _judge_fixed(
        self, employee_id, date, schedule, rule, clock_in, clock_out, db
    ) -> DailyAttendance:
        work_start_dt, work_end_dt = self._build_shift_datetimes(date, rule.work_start, rule.work_end, rule.cross_day)
        return self._apply_fixed_logic(employee_id, date, schedule, rule, clock_in, clock_out, work_start_dt, work_end_dt, rule.late_tolerance_min, rule.early_tolerance_min, db)

    def _judge_scheduled(
        self, employee_id, date, schedule, rule, clock_in, clock_out, db
    ) -> DailyAttendance:
        if schedule is None or schedule.shift_id is None:
            return self._judge_fixed(employee_id, date, schedule, rule, clock_in, clock_out, db)

        shift = db.query(ShiftDefinition).filter(ShiftDefinition.id == schedule.shift_id).first()
        if shift is None:
            return self._judge_fixed(employee_id, date, schedule, rule, clock_in, clock_out, db)

        work_start_dt, work_end_dt = self._build_shift_datetimes(date, shift.shift_start, shift.shift_end, shift.cross_day)
        return self._apply_fixed_logic(employee_id, date, schedule, rule, clock_in, clock_out, work_start_dt, work_end_dt, shift.late_tolerance_min, shift.early_tolerance_min, db)

    def _apply_fixed_logic(
        self, employee_id, date, schedule, rule, clock_in, clock_out, work_start_dt, work_end_dt, late_tol, early_tol, db
    ) -> DailyAttendance:
        is_late = False
        is_early = False
        late_minutes = 0.0
        early_minutes = 0.0
        absent_hours = 0.0
        actual_work_hours = 0.0
        status = ATTENDANCE_NORMAL

        if clock_in is None and clock_out is None:
            status = ATTENDANCE_ABSENT
            scheduled_hours = (work_end_dt - work_start_dt).total_seconds() / 3600.0
            absent_hours = round(scheduled_hours, 2)
        elif clock_in is not None and clock_out is None:
            status = ATTENDANCE_MISSED_PUNCH
            if clock_in > work_start_dt + timedelta(minutes=late_tol):
                is_late = True
                late_minutes = round((clock_in - work_start_dt).total_seconds() / 60.0, 2)
            actual_work_hours = 0.0
        elif clock_in is None and clock_out is not None:
            status = ATTENDANCE_MISSED_PUNCH
            if clock_out < work_end_dt - timedelta(minutes=early_tol):
                is_early = True
                early_minutes = round((work_end_dt - clock_out).total_seconds() / 60.0, 2)
            actual_work_hours = 0.0
        else:
            if clock_in > work_start_dt + timedelta(minutes=late_tol):
                is_late = True
                late_minutes = round((clock_in - work_start_dt).total_seconds() / 60.0, 2)
            if clock_out < work_end_dt - timedelta(minutes=early_tol):
                is_early = True
                early_minutes = round((work_end_dt - clock_out).total_seconds() / 60.0, 2)

            actual_work_hours = round((clock_out - clock_in).total_seconds() / 3600.0, 2)

            if is_late and is_early:
                status = ATTENDANCE_LATE
            elif is_late:
                status = ATTENDANCE_LATE
            elif is_early:
                status = ATTENDANCE_EARLY

        overtime_hours = self._get_overtime_hours(employee_id, date, db)

        data = {
            "status": status,
            "clock_in_time": clock_in,
            "clock_out_time": clock_out,
            "late_minutes": late_minutes,
            "early_minutes": early_minutes,
            "absent_hours": absent_hours,
            "actual_work_hours": actual_work_hours,
            "overtime_hours": overtime_hours,
            "leave_type": None,
            "leave_hours": 0.0,
            "remark": "",
        }
        return self._save_or_update(employee_id, date, schedule, data, db)

    def _judge_flexible(
        self, employee_id, date, schedule, rule, clock_in, clock_out, db
    ) -> DailyAttendance:
        status = ATTENDANCE_NORMAL
        late_minutes = 0.0
        early_minutes = 0.0
        absent_hours = 0.0
        actual_work_hours = 0.0

        if clock_in is None and clock_out is None:
            status = ATTENDANCE_ABSENT
            absent_hours = rule.flexible_required_hours or 8.0
        elif clock_in is None or clock_out is None:
            status = ATTENDANCE_MISSED_PUNCH
        else:
            actual_work_hours = round((clock_out - clock_in).total_seconds() / 3600.0, 2)

            core_start_dt, core_end_dt = None, None
            if rule.flexible_core_start and rule.flexible_core_end:
                core_start_dt = datetime.combine(date.date(), rule.flexible_core_start)
                core_end_dt = datetime.combine(date.date(), rule.flexible_core_end)

                if clock_in > core_start_dt:
                    late_minutes = round((clock_in - core_start_dt).total_seconds() / 60.0, 2)
                if clock_out < core_end_dt:
                    early_minutes = round((core_end_dt - clock_out).total_seconds() / 60.0, 2)

            required = rule.flexible_required_hours or 8.0
            if actual_work_hours < required:
                deficit = required - actual_work_hours
                if late_minutes == 0 and early_minutes == 0:
                    early_minutes = round(deficit * 60, 2)

            if late_minutes > 0 and early_minutes > 0:
                status = ATTENDANCE_LATE
            elif late_minutes > 0:
                status = ATTENDANCE_LATE
            elif early_minutes > 0:
                status = ATTENDANCE_EARLY

        overtime_hours = self._get_overtime_hours(employee_id, date, db)

        data = {
            "status": status,
            "clock_in_time": clock_in,
            "clock_out_time": clock_out,
            "late_minutes": late_minutes,
            "early_minutes": early_minutes,
            "absent_hours": absent_hours,
            "actual_work_hours": actual_work_hours,
            "overtime_hours": overtime_hours,
            "leave_type": None,
            "leave_hours": 0.0,
            "remark": "",
        }
        return self._save_or_update(employee_id, date, schedule, data, db)

    def _judge_comprehensive(
        self, employee_id, date, schedule, rule, clock_in, clock_out, db
    ) -> DailyAttendance:
        status = ATTENDANCE_NORMAL
        late_minutes = 0.0
        early_minutes = 0.0
        absent_hours = 0.0
        actual_work_hours = 0.0

        if clock_in is None and clock_out is None:
            status = ATTENDANCE_ABSENT
            absent_hours = rule.flexible_required_hours or 8.0
        elif clock_in is None or clock_out is None:
            status = ATTENDANCE_MISSED_PUNCH
        else:
            actual_work_hours = round((clock_out - clock_in).total_seconds() / 3600.0, 2)

        if rule.comprehensive_cycle_days and rule.comprehensive_cycle_hours:
            daily_required = rule.comprehensive_cycle_hours / rule.comprehensive_cycle_days
            if actual_work_hours < daily_required and status == ATTENDANCE_NORMAL:
                deficit = daily_required - actual_work_hours
                early_minutes = round(deficit * 60, 2)
                status = ATTENDANCE_EARLY

        overtime_hours = self._get_overtime_hours(employee_id, date, db)

        data = {
            "status": status,
            "clock_in_time": clock_in,
            "clock_out_time": clock_out,
            "late_minutes": late_minutes,
            "early_minutes": early_minutes,
            "absent_hours": absent_hours,
            "actual_work_hours": actual_work_hours,
            "overtime_hours": overtime_hours,
            "leave_type": None,
            "leave_hours": 0.0,
            "remark": "",
        }
        return self._save_or_update(employee_id, date, schedule, data, db)

    def _build_shift_datetimes(
        self, date: datetime, start_time: time | None, end_time: time | None, cross_day: bool
    ) -> tuple[datetime, datetime]:
        if start_time is None or end_time is None:
            return date, date + timedelta(hours=8)

        work_start_dt = datetime.combine(date.date(), start_time)
        work_end_dt = datetime.combine(date.date(), end_time)

        if cross_day and work_end_dt <= work_start_dt:
            work_end_dt += timedelta(days=1)

        return work_start_dt, work_end_dt
