from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.config import SETTLEMENT_STATUSES


class SettlementCreate(BaseModel):
    year_month: str
    status: str = "open"
    settled_at: datetime | None = None
    sealed_at: datetime | None = None
    settled_by: int | None = None
    sealed_by: int | None = None
    summary_json: dict | None = None


class SettlementUpdate(BaseModel):
    year_month: str | None = None
    status: str | None = None
    settled_at: datetime | None = None
    sealed_at: datetime | None = None
    settled_by: int | None = None
    sealed_by: int | None = None
    summary_json: dict | None = None


class SettlementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    year_month: str
    status: str
    settled_at: datetime | None
    sealed_at: datetime | None
    settled_by: int | None
    sealed_by: int | None
    summary_json: dict | None
    created_at: datetime
    updated_at: datetime
