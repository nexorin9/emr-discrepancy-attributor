"""API routes for EMR Discrepancy Attributor."""
import asyncio
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..models import (
    Discrepancy,
    DiscrepancyType,
    RiskLevel,
    DiscrepancyRecord,
    AttributionResult,
)
from ..engine.rules_engine import RuleEngine
from ..llm.attributor import LLMAttributor
from ..storage.repository import DiscrepancyRepository
from .schemas import (
    CheckRequest,
    CheckResponse,
    DiscrepancyResponse,
    RecordsQueryParams,
    ExportRequest,
)

router = APIRouter(prefix="/api/v1", tags=["discrepancy"])

# Global instances - initialized lazily
_rule_engine: Optional[RuleEngine] = None
_llm_attributor: Optional[LLMAttributor] = None
_repository: Optional[DiscrepancyRepository] = None


def get_rule_engine() -> RuleEngine:
    """Get or create RuleEngine instance."""
    global _rule_engine
    if _rule_engine is None:
        _rule_engine = RuleEngine()
    return _rule_engine


def get_llm_attributor() -> LLMAttributor:
    """Get or create LLM Attributor instance."""
    global _llm_attributor
    if _llm_attributor is None:
        _llm_attributor = LLMAttributor()
    return _llm_attributor


def get_repository() -> DiscrepancyRepository:
    """Get or create DiscrepancyRepository instance."""
    global _repository
    if _repository is None:
        _repository = DiscrepancyRepository()
    return _repository


@router.post("/check", response_model=CheckResponse)
async def check_discrepancy(request: CheckRequest) -> CheckResponse:
    """
    Check for discrepancies between homepage data and EMR content.

    This endpoint performs real-time discrepancy detection on provided data.
    Results are also stored in the database for later retrieval.
    """
    try:
        engine = get_rule_engine()

        # Build homepage field dict and emr content
        homepage_fields = request.homepage_data
        emr_content = request.emr_content

        # Run rule engine to detect discrepancies
        discrepancies = engine.check(
            homepage_fields,
            emr_content,
        )

        # Store results
        repo = get_repository()
        stored_records = []
        for disc in discrepancies:
            record = DiscrepancyRecord(
                discrepancy=disc,
                status="pending",
            )
            repo.save(record)
            stored_records.append(disc)

        return CheckResponse(
            success=True,
            discrepancies=[d.model_dump() for d in stored_records],
            message=f"Found {len(stored_records)} discrepancies",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/records", response_model=list[DiscrepancyResponse])
async def list_records(
    patient_id: Optional[str] = Query(None),
    discrepancy_type: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(default=100, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[DiscrepancyResponse]:
    """
    Query discrepancy records with optional filters.
    """
    repo = get_repository()

    records = repo.list_records(
        patient_id=patient_id,
        status=status,
        discrepancy_type=discrepancy_type,
        limit=limit,
        offset=offset,
    )
    return [_record_to_response(r) for r in records]


@router.get("/records/{record_id}", response_model=DiscrepancyResponse)
async def get_record(record_id: str) -> DiscrepancyResponse:
    """
    Get a specific discrepancy record with attribution details.
    """
    repo = get_repository()
    record = repo.get_by_id(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return _record_to_response(record)


@router.post("/records/{record_id}/attrite")
async def generate_attribution(record_id: str) -> dict:
    """
    Generate LLM attribution for a specific discrepancy record.
    """
    repo = get_repository()
    record = repo.get_by_id(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found")

    # Generate attribution
    attributor = get_llm_attributor()
    attribution = await asyncio.to_thread(
        attributor.generate_attribution,
        record.discrepancy,
    )

    # Update record with attribution
    record.attribution = attribution
    repo.update(record)

    return {
        "success": True,
        "attribution": attribution.model_dump() if attribution else None,
    }


@router.get("/export")
async def export_records(
    format: str = Query(default="excel"),
    patient_id: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
) -> dict:
    """
    Export discrepancy records in specified format.

    Returns download information. Actual file generation should be handled
    by the exporter module.
    """
    if format not in ("excel", "csv"):
        raise HTTPException(
            status_code=400,
            detail="Format must be 'excel' or 'csv'",
        )

    repo = get_repository()

    records = repo.list_records(
        patient_id=patient_id,
        limit=10000,
    )

    # Return metadata for client to download
    return {
        "success": True,
        "count": len(records),
        "format": format,
        "filters": {"patient_id": patient_id, "risk_level": risk_level},
        "message": "Use /export/download endpoint with filters for actual file",
    }


def _record_to_response(record: DiscrepancyRecord) -> DiscrepancyResponse:
    """Convert DiscrepancyRecord to DiscrepancyResponse."""
    disc = record.discrepancy
    resp = DiscrepancyResponse(
        id=f"{disc.patient_id}_{disc.discrepancy_type.value}_{disc.detected_at.timestamp()}",
        patient_id=disc.patient_id,
        discrepancy_type=disc.discrepancy_type.value,
        homepage_field=disc.homepage_field,
        homepage_value=disc.homepage_value,
        emr_value=disc.emr_value,
        emr_record_id=disc.emr_record_id,
        risk_level=disc.risk_level.value,
        description=disc.description,
        detected_at=disc.detected_at,
        status=record.status,
        attribution=record.attribution.model_dump() if record.attribution else None,
    )
    return resp