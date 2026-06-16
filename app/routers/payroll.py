from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.payroll import PayslipResponse
from app.services.payroll_service import PayrollService

router = APIRouter(prefix="/api/payroll", tags=["薪资条"])


@router.post("/generate/{employee_id}/{year_month}", response_model=PayslipResponse)
def generate_payslip(employee_id: int, year_month: str, db: Session = Depends(get_db)):
    service = PayrollService()
    payslip = service.generate_payslip(employee_id=employee_id, year_month=year_month, db=db)
    if payslip is None:
        raise HTTPException(status_code=404, detail="Failed to generate payslip")
    return payslip


@router.post("/batch-generate/{year_month}", response_model=List[PayslipResponse])
def batch_generate(year_month: str, db: Session = Depends(get_db)):
    service = PayrollService()
    return service.batch_generate(year_month=year_month, db=db)


@router.put("/issue/{payslip_id}", response_model=PayslipResponse)
def issue_payslip(payslip_id: int, db: Session = Depends(get_db)):
    service = PayrollService()
    payslip = service.issue_payslip(payslip_id=payslip_id, db=db)
    if payslip is None:
        raise HTTPException(status_code=404, detail="Payslip not found")
    return payslip


@router.post("/batch-issue/{year_month}", response_model=List[PayslipResponse])
def batch_issue(year_month: str, db: Session = Depends(get_db)):
    service = PayrollService()
    return service.batch_issue(year_month=year_month, db=db)


@router.put("/confirm/{payslip_id}", response_model=PayslipResponse)
def confirm_payslip(payslip_id: int, db: Session = Depends(get_db)):
    service = PayrollService()
    payslip = service.confirm_payslip(payslip_id=payslip_id, db=db)
    if payslip is None:
        raise HTTPException(status_code=404, detail="Payslip not found")
    return payslip


@router.get("/{payslip_id}", response_model=PayslipResponse)
def get_payslip(payslip_id: int, db: Session = Depends(get_db)):
    service = PayrollService()
    payslip = service.get_payslip(payslip_id=payslip_id, db=db)
    if payslip is None:
        raise HTTPException(status_code=404, detail="Payslip not found")
    return payslip


@router.get("/employee/{employee_id}", response_model=List[PayslipResponse])
def get_employee_payslips(employee_id: int, db: Session = Depends(get_db)):
    service = PayrollService()
    return service.get_employee_payslips(employee_id=employee_id, db=db)


@router.get("/month/{year_month}", response_model=List[PayslipResponse])
def get_month_payslips(year_month: str, db: Session = Depends(get_db)):
    service = PayrollService()
    return service.get_month_payslips(year_month=year_month, db=db)
