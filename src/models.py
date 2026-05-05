"""Data models for EMR Discrepancy Attributor."""
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DiscrepancyType(str, Enum):
    """Types of discrepancies that can be detected."""
    SURGERY_NAME_MISMATCH = "surgery_name_mismatch"
    DIAGNOSIS_CODE_MISMATCH = "diagnosis_code_mismatch"
    TIMELINE_CONFLICT = "timeline_conflict"
    INFORMED_CONSENT_MISSING = "informed_consent_missing"
    PRIMARY_DIAGNOSIS_INCONSISTENT = "primary_diagnosis_inconsistent"
    MEDICATION_RECORD_MISMATCH = "medication_record_mismatch"
    ALLERGY_RECORD_MISSING = "allergy_record_missing"
    UNKNOWN = "unknown"


class RiskLevel(str, Enum):
    """Risk level for discrepancies."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EmrRecord(BaseModel):
    """Electronic Medical Record entry."""
    patient_id: str = Field(description="Patient identifier")
    record_id: str = Field(description="EMR record identifier")
    record_type: str = Field(description="Type of EMR record")
    content: str = Field(description="Raw content of the record")
    record_date: Optional[datetime] = Field(default=None, description="Date of the record")
    author: Optional[str] = Field(default=None, description="Author of the record")
    department: Optional[str] = Field(default=None, description="Department")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class HomepageField(BaseModel):
    """A field from the medical record homepage (病案首页)."""
    field_name: str = Field(description="Name of the field")
    field_value: Any = Field(description="Value of the field")
    field_code: Optional[str] = Field(default=None, description="Standard code for the field")
    source: str = Field(default="homepage", description="Data source")


class Discrepancy(BaseModel):
    """Represents a detected discrepancy between homepage and EMR."""
    patient_id: str = Field(description="Patient identifier")
    discrepancy_type: DiscrepancyType = Field(description="Type of discrepancy")
    homepage_field: str = Field(description="Homepage field name")
    homepage_value: Any = Field(description="Value from homepage")
    emr_value: Any = Field(description="Value from EMR record")
    emr_record_id: Optional[str] = Field(default=None, description="EMR record ID")
    risk_level: RiskLevel = Field(default=RiskLevel.MEDIUM, description="Risk level")
    description: str = Field(description="Human-readable description")
    detected_at: datetime = Field(default_factory=datetime.now, description="Detection timestamp")


class AttributionResult(BaseModel):
    """Result from LLM attribution analysis."""
    discrepancy_id: str = Field(description="Associated discrepancy ID")
    possible_reasons: list[str] = Field(
        default_factory=list,
        description="Possible reasons for the discrepancy"
    )
    suggested_investigation: list[str] = Field(
        default_factory=list,
        description="Suggested investigation directions"
    )
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence score"
    )
    generated_at: datetime = Field(
        default_factory=datetime.now,
        description="Generation timestamp"
    )
    model_used: str = Field(description="LLM model used")


class DiscrepancyRecord(BaseModel):
    """Complete discrepancy record with attribution."""
    discrepancy: Discrepancy
    attribution: Optional[AttributionResult] = None
    status: str = Field(default="pending", description="Review status")
    reviewed_by: Optional[str] = Field(default=None, description="Reviewer")
    reviewed_at: Optional[datetime] = Field(default=None, description="Review timestamp")
    notes: Optional[str] = Field(default=None, description="Additional notes")
