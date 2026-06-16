from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.settlement import SettlementResponse
from app.services.settlement_service import SettlementService

router = APIRouter(prefix="/api/settlement", tags=["结算封存"])


class SettleBody(BaseModel):
    settled_by: int


class SealBody(BaseModel):
    sealed_by: int


@router.get("/{year_month}", response_model=SettlementResponse)
def get_settlement(year_month: str, db: Session = Depends(get_db)):
    service = SettlementService()
    settlement = service.get_or_create_settlement(year_month=year_month, db=db)
    return settlement


@router.get("", response_model=List[SettlementResponse])
def list_settlements(db: Session = Depends(get_db)):
    service = SettlementService()
    return service.list_settlements(db=db)


@router.post("/settle/{year_month}", response_model=SettlementResponse)
def settle(year_month: str, body: SettleBody, db: Session = Depends(get_db)):
    service = SettlementService()
    try:
        settlement = service.settle(year_month=year_month, settled_by=body.settled_by, db=db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return settlement


@router.post("/seal/{year_month}", response_model=SettlementResponse)
def seal(year_month: str, body: SealBody, db: Session = Depends(get_db)):
    service = SettlementService()
    try:
        settlement = service.seal(year_month=year_month, sealed_by=body.sealed_by, db=db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return settlement


@router.post("/reopen/{year_month}", response_model=SettlementResponse)
def reopen(year_month: str, db: Session = Depends(get_db)):
    service = SettlementService()
    try:
        settlement = service.reopen(year_month=year_month, db=db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return settlement
