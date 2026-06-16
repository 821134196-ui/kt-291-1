from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.clock_record import ClockRecordResponse, MakeupApplicationResponse
from app.services.clock_service import ClockService

router = APIRouter(prefix="/api/clock", tags=["打卡与补卡"])


class ClockPunchBody(BaseModel):
    employee_id: int
    clock_time: datetime
    clock_type: str
    source: str
    device_id: str = ""


class BatchImportBody(BaseModel):
    source: str
    records: list[dict]


class MakeupApplyBody(BaseModel):
    employee_id: int
    clock_date: datetime
    clock_type: str
    reason: str


class MakeupApproveBody(BaseModel):
    approver_id: int
    approved: bool
    remark: str = ""


@router.post("/record", response_model=ClockRecordResponse)
def record_clock(body: ClockPunchBody, db: Session = Depends(get_db)):
    service = ClockService()
    try:
        record = service.record_clock(
            employee_id=body.employee_id,
            clock_time=body.clock_time,
            clock_type=body.clock_type,
            source=body.source,
            device_id=body.device_id,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return record


@router.post("/batch-import", response_model=List[ClockRecordResponse])
def batch_import(body: BatchImportBody, db: Session = Depends(get_db)):
    service = ClockService()
    try:
        records = service.batch_import(records=body.records, source=body.source, db=db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return records


@router.post("/makeup/apply", response_model=MakeupApplicationResponse)
def apply_makeup(body: MakeupApplyBody, db: Session = Depends(get_db)):
    service = ClockService()
    application = service.apply_makeup(
        employee_id=body.employee_id,
        clock_date=body.clock_date,
        clock_type=body.clock_type,
        reason=body.reason,
        db=db,
    )
    return application


@router.put("/makeup/{application_id}/approve", response_model=MakeupApplicationResponse)
def approve_makeup(application_id: int, body: MakeupApproveBody, db: Session = Depends(get_db)):
    service = ClockService()
    try:
        application = service.approve_makeup(
            application_id=application_id,
            approver_id=body.approver_id,
            approved=body.approved,
            remark=body.remark,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return application


@router.get("/makeup/pending", response_model=List[MakeupApplicationResponse])
def list_pending_makeup(db: Session = Depends(get_db)):
    service = ClockService()
    return service.get_pending_makeup_applications(db)


@router.get("/records/{employee_id}/{date}", response_model=List[ClockRecordResponse])
def get_employee_clock_records(employee_id: int, date: str, db: Session = Depends(get_db)):
    date_dt = datetime.strptime(date, "%Y-%m-%d")
    service = ClockService()
    return service.get_employee_clock_records(employee_id, date_dt, db)
