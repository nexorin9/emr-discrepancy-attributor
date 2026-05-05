"""Pydantic schemas for API requests and responses."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class CheckRequest(BaseModel):
    """Request body for /check endpoint."""
    patient_id: str = Field(description="Patient identifier")
    homepage_data: dict = Field(description="Homepage field data as dictionary")
    emr_content: str = Field(description="EMR record content")


class CheckResponse(BaseModel):
    """Response for /check endpoint."""
    success: bool
    discrepancies: list[dict] = Field(default_factory=list)
    message: Optional[str] = None


class DiscrepancyResponse(BaseModel):
    """Schema for discrepancy record."""
    id: str
    patient_id: str
    discrepancy_type: str
    homepage_field: str
    homepage_value: Any
    emr_value: Any
    emr_record_id: Optional[str] = None
    risk_level: str
    description: str
    detected_at: datetime
    status: str = "pending"
    attribution: Optional[dict] = None


class RecordsQueryParams(BaseModel):
    """Query parameters for /records endpoint."""
    patient_id: Optional[str] = None
    discrepancy_type: Optional[str] = None
    risk_level: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(default=100, le=1000)
    offset: int = Field(default=0, ge=0)


class ExportRequest(BaseModel):
    """Request for /export endpoint."""
    format: str = Field(default="excel", description="Export format: excel or csv")
    filters: Optional[dict] = None