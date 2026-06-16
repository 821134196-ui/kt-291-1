from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.leave import (
    LeaveQuotaResponse,
    LeaveApplicationResponse,
    OvertimeApplicationResponse,
    BusinessTripResponse,
)
from app.services.leave_service import LeaveService

router = APIRouter(prefix="/api/leave", tags=["假勤管理"])


class QuotaInitBody(BaseModel):
    employee_id: int
    year: int


class QuotaAdjustBody(BaseModel):
    employee_id: int
    leave_type: str
    year: int
    delta_hours: float


class LeaveApplyBody(BaseModel):
    employee_id: int
    leave_type: str
    start_time: datetime
    end_time: datetime
    reason: str = ""


class ApproveBody(BaseModel):
    approver_id: int
    approved: bool
    remark: str = ""


class OvertimeApplyBody(BaseModel):
    employee_id: int
    start_time: datetime
    end_time: datetime
    overtime_type: str
    compensatory_type: str = "pay"
    reason: str = ""


class TripApplyBody(BaseModel):
    employee_id: int
    start_time: datetime
    end_time: datetime
    destination: str = ""
    reason: str = ""


@router.post("/quota/init", response_model=List[LeaveQuotaResponse])
def init_employee_quotas(body: QuotaInitBody, db: Session = Depends(get_db)):
    service = LeaveService()
    return service.init_quota(employee_id=body.employee_id, year=body.year, db=db)


@router.put("/quota/adjust", response_model=LeaveQuotaResponse)
def adjust_quota(body: QuotaAdjustBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        quota = service.adjust_quota(
            employee_id=body.employee_id,
            leave_type=body.leave_type,
            year=body.year,
            delta_hours=body.delta_hours,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return quota


@router.get("/quota/{employee_id}/{year}", response_model=List[LeaveQuotaResponse])
def get_quotas(employee_id: int, year: int, db: Session = Depends(get_db)):
    service = LeaveService()
    return service.get_quotas(employee_id=employee_id, year=year, db=db)


@router.post("/apply", response_model=LeaveApplicationResponse)
def apply_leave(body: LeaveApplyBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        application = service.apply_leave(
            employee_id=body.employee_id,
            leave_type=body.leave_type,
            start_time=body.start_time,
            end_time=body.end_time,
            reason=body.reason,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return application


@router.put("/application/{application_id}/approve", response_model=LeaveApplicationResponse)
def approve_leave(application_id: int, body: ApproveBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        application = service.approve_leave(
            application_id=application_id,
            approver_id=body.approver_id,
            approved=body.approved,
            remark=body.remark,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return application


@router.get("/applications/{employee_id}/{year_month}", response_model=List[LeaveApplicationResponse])
def get_leave_applications(employee_id: int, year_month: str, db: Session = Depends(get_db)):
    service = LeaveService()
    return service.get_leave_applications(employee_id=employee_id, year_month=year_month, db=db)


@router.post("/overtime/apply", response_model=OvertimeApplicationResponse)
def apply_overtime(body: OvertimeApplyBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        application = service.apply_overtime(
            employee_id=body.employee_id,
            start_time=body.start_time,
            end_time=body.end_time,
            overtime_type=body.overtime_type,
            compensatory_type=body.compensatory_type,
            reason=body.reason,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return application


@router.put("/overtime/{application_id}/approve", response_model=OvertimeApplicationResponse)
def approve_overtime(application_id: int, body: ApproveBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        application = service.approve_overtime(
            application_id=application_id,
            approver_id=body.approver_id,
            approved=body.approved,
            remark=body.remark,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return application


@router.get("/overtime/{employee_id}/{year_month}", response_model=List[OvertimeApplicationResponse])
def get_overtime_applications(employee_id: int, year_month: str, db: Session = Depends(get_db)):
    service = LeaveService()
    return service.get_overtime_applications(employee_id=employee_id, year_month=year_month, db=db)


@router.post("/trip/apply", response_model=BusinessTripResponse)
def apply_business_trip(body: TripApplyBody, db: Session = Depends(get_db)):
    service = LeaveService()
    trip = service.apply_trip(
        employee_id=body.employee_id,
        start_time=body.start_time,
        end_time=body.end_time,
        destination=body.destination,
        reason=body.reason,
        db=db,
    )
    return trip


@router.put("/trip/{trip_id}/approve", response_model=BusinessTripResponse)
def approve_business_trip(trip_id: int, body: ApproveBody, db: Session = Depends(get_db)):
    service = LeaveService()
    try:
        trip = service.approve_trip(
            application_id=trip_id,
            approver_id=body.approver_id,
            approved=body.approved,
            remark=body.remark,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return trip


@router.get("/trips/{employee_id}/{year_month}", response_model=List[BusinessTripResponse])
def get_business_trips(employee_id: int, year_month: str, db: Session = Depends(get_db)):
    service = LeaveService()
    return service.get_trips(employee_id=employee_id, year_month=year_month, db=db)
