from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import AttendanceRule, ShiftDefinition, EmployeeSchedule
from app.schemas.attendance_rule import (
    AttendanceRuleCreate,
    AttendanceRuleUpdate,
    AttendanceRuleResponse,
    ShiftDefinitionCreate,
    ShiftDefinitionUpdate,
    ShiftDefinitionResponse,
    EmployeeScheduleCreate,
    EmployeeScheduleResponse,
    DailyAttendanceResponse,
)
from app.services.attendance_engine import AttendanceEngine

router = APIRouter(prefix="/api/attendance-rules", tags=["考勤规则"])


@router.post("", response_model=AttendanceRuleResponse)
def create_attendance_rule(body: AttendanceRuleCreate, db: Session = Depends(get_db)):
    rule = AttendanceRule(**body.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("", response_model=List[AttendanceRuleResponse])
def list_attendance_rules(db: Session = Depends(get_db)):
    return db.query(AttendanceRule).all()


@router.get("/{rule_id}", response_model=AttendanceRuleResponse)
def get_attendance_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = (
        db.query(AttendanceRule)
        .options(joinedload(AttendanceRule.shifts))
        .filter(AttendanceRule.id == rule_id)
        .first()
    )
    if rule is None:
        raise HTTPException(status_code=404, detail="Attendance rule not found")
    return rule


@router.put("/{rule_id}", response_model=AttendanceRuleResponse)
def update_attendance_rule(rule_id: int, body: AttendanceRuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(AttendanceRule).filter(AttendanceRule.id == rule_id).first()
    if rule is None:
        raise HTTPException(status_code=404, detail="Attendance rule not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{rule_id}")
def delete_attendance_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(AttendanceRule).filter(AttendanceRule.id == rule_id).first()
    if rule is None:
        raise HTTPException(status_code=404, detail="Attendance rule not found")
    db.delete(rule)
    db.commit()
    return {"detail": "Deleted"}


@router.post("/{rule_id}/shifts", response_model=ShiftDefinitionResponse)
def add_shift_definition(rule_id: int, body: ShiftDefinitionCreate, db: Session = Depends(get_db)):
    rule = db.query(AttendanceRule).filter(AttendanceRule.id == rule_id).first()
    if rule is None:
        raise HTTPException(status_code=404, detail="Attendance rule not found")
    shift = ShiftDefinition(**body.model_dump())
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift


@router.put("/{rule_id}/shifts/{shift_id}", response_model=ShiftDefinitionResponse)
def update_shift_definition(rule_id: int, shift_id: int, body: ShiftDefinitionUpdate, db: Session = Depends(get_db)):
    shift = db.query(ShiftDefinition).filter(ShiftDefinition.id == shift_id, ShiftDefinition.rule_id == rule_id).first()
    if shift is None:
        raise HTTPException(status_code=404, detail="Shift definition not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(shift, key, value)
    db.commit()
    db.refresh(shift)
    return shift


@router.delete("/{rule_id}/shifts/{shift_id}")
def delete_shift_definition(rule_id: int, shift_id: int, db: Session = Depends(get_db)):
    shift = db.query(ShiftDefinition).filter(ShiftDefinition.id == shift_id, ShiftDefinition.rule_id == rule_id).first()
    if shift is None:
        raise HTTPException(status_code=404, detail="Shift definition not found")
    db.delete(shift)
    db.commit()
    return {"detail": "Deleted"}


@router.post("/schedule", response_model=EmployeeScheduleResponse)
def assign_employee_schedule(body: EmployeeScheduleCreate, db: Session = Depends(get_db)):
    schedule = EmployeeSchedule(**body.model_dump())
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("/judge/{employee_id}/{date}", response_model=DailyAttendanceResponse)
def judge_attendance(employee_id: int, date: str, db: Session = Depends(get_db)):
    date_dt = datetime.strptime(date, "%Y-%m-%d")
    engine = AttendanceEngine()
    result = engine.judge_day(employee_id, date_dt, db)
    return result


@router.post("/judge-month/{employee_id}/{year_month}", response_model=List[DailyAttendanceResponse])
def judge_month_attendance(employee_id: int, year_month: str, db: Session = Depends(get_db)):
    engine = AttendanceEngine()
    results = engine.judge_month(employee_id, year_month, db)
    return results
