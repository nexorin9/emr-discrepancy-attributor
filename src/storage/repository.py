"""Data access layer for discrepancy records."""
import json
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.engine import Engine

from src.models import Discrepancy, DiscrepancyRecord, AttributionResult, DiscrepancyType, RiskLevel
from src.storage.database import Base, DiscrepancyRecordModel, AttributionRecordModel
from src.config import get_settings


class DiscrepancyRepository:
    """Repository for managing discrepancy records."""

    def __init__(self, database_url: Optional[str] = None):
        """Initialize repository with database URL."""
        settings = get_settings()
        self.database_url = database_url or settings.database_url

        self._engine: Optional[Engine] = None
        self._session_factory: Optional[sessionmaker] = None

    @property
    def engine(self) -> Engine:
        """Lazy initialization of database engine."""
        if self._engine is None:
            self._engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False} if "sqlite" in self.database_url else {},
            )
        return self._engine

    @property
    def session_factory(self) -> sessionmaker:
        """Lazy initialization of session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(bind=self.engine)
        return self._session_factory

    def create_tables(self) -> None:
        """Create all database tables."""
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.session_factory()

    # --- Discrepancy Record Operations ---

    def save_discrepancy(self, discrepancy: Discrepancy) -> str:
        """Save a discrepancy record and return its ID."""
        with self.get_session() as session:
            model = DiscrepancyRecordModel(
                id=str(uuid.uuid4()),
                patient_id=discrepancy.patient_id,
                discrepancy_type=discrepancy.discrepancy_type,
                homepage_field=discrepancy.homepage_field,
                homepage_value=str(discrepancy.homepage_value),
                emr_value=str(discrepancy.emr_value),
                emr_record_id=discrepancy.emr_record_id,
                risk_level=discrepancy.risk_level,
                description=discrepancy.description,
                detected_at=discrepancy.detected_at or datetime.now(),
            )
            session.add(model)
            session.commit()
            return model.id

    def save_attribution(self, discrepancy_id: str, attribution: AttributionResult) -> str:
        """Save an attribution result for a discrepancy."""
        with self.get_session() as session:
            model = AttributionRecordModel(
                id=str(uuid.uuid4()),
                discrepancy_id=discrepancy_id,
                possible_reasons=json.dumps(attribution.possible_reasons, ensure_ascii=False),
                suggested_investigation=json.dumps(attribution.suggested_investigation, ensure_ascii=False),
                confidence=attribution.confidence,
                model_used=attribution.model_used,
                generated_at=attribution.generated_at or datetime.now(),
            )
            session.add(model)
            session.commit()
            return model.id

    def save_record(self, record: DiscrepancyRecord) -> str:
        """Save a complete discrepancy record with attribution."""
        with self.get_session() as session:
            # Save discrepancy
            discrepancy_model = DiscrepancyRecordModel(
                id=str(uuid.uuid4()),
                patient_id=record.discrepancy.patient_id,
                discrepancy_type=record.discrepancy.discrepancy_type,
                homepage_field=record.discrepancy.homepage_field,
                homepage_value=str(record.discrepancy.homepage_value),
                emr_value=str(record.discrepancy.emr_value),
                emr_record_id=record.discrepancy.emr_record_id,
                risk_level=record.discrepancy.risk_level,
                description=record.discrepancy.description,
                detected_at=record.discrepancy.detected_at or datetime.now(),
                status=record.status,
                reviewed_by=record.reviewed_by,
                reviewed_at=record.reviewed_at,
                notes=record.notes,
            )
            session.add(discrepancy_model)
            session.flush()  # Get the ID

            # Save attribution if present
            if record.attribution:
                attribution_model = AttributionRecordModel(
                    id=str(uuid.uuid4()),
                    discrepancy_id=discrepancy_model.id,
                    possible_reasons=json.dumps(record.attribution.possible_reasons, ensure_ascii=False),
                    suggested_investigation=json.dumps(record.attribution.suggested_investigation, ensure_ascii=False),
                    confidence=record.attribution.confidence,
                    model_used=record.attribution.model_used,
                    generated_at=record.attribution.generated_at or datetime.now(),
                )
                session.add(attribution_model)

            session.commit()
            return discrepancy_model.id

    def get_record(self, record_id: str) -> Optional[DiscrepancyRecord]:
        """Get a discrepancy record by ID with its attribution."""
        with self.get_session() as session:
            stmt = select(DiscrepancyRecordModel).where(DiscrepancyRecordModel.id == record_id)
            model = session.scalar(stmt)
            if not model:
                return None

            attribution = None
            if model.attribution:
                attribution = AttributionResult(
                    discrepancy_id=model.attribution.discrepancy_id,
                    possible_reasons=json.loads(model.attribution.possible_reasons),
                    suggested_investigation=json.loads(model.attribution.suggested_investigation),
                    confidence=model.attribution.confidence,
                    model_used=model.attribution.model_used,
                    generated_at=model.attribution.generated_at,
                )

            discrepancy = Discrepancy(
                patient_id=model.patient_id,
                discrepancy_type=model.discrepancy_type,
                homepage_field=model.homepage_field,
                homepage_value=model.homepage_value,
                emr_value=model.emr_value,
                emr_record_id=model.emr_record_id,
                risk_level=model.risk_level,
                description=model.description,
                detected_at=model.detected_at,
            )

            return DiscrepancyRecord(
                discrepancy=discrepancy,
                attribution=attribution,
                status=model.status,
                reviewed_by=model.reviewed_by,
                reviewed_at=model.reviewed_at,
                notes=model.notes,
            )

    def list_records(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        discrepancy_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DiscrepancyRecord]:
        """List discrepancy records with optional filters."""
        with self.get_session() as session:
            stmt = select(DiscrepancyRecordModel)

            if patient_id:
                stmt = stmt.where(DiscrepancyRecordModel.patient_id == patient_id)
            if status:
                stmt = stmt.where(DiscrepancyRecordModel.status == status)
            if discrepancy_type:
                stmt = stmt.where(DiscrepancyRecordModel.discrepancy_type == discrepancy_type)

            stmt = stmt.limit(limit).offset(offset).order_by(DiscrepancyRecordModel.detected_at.desc())
            models = session.scalars(stmt).all()

            records = []
            for model in models:
                attribution = None
                if model.attribution:
                    attribution = AttributionResult(
                        discrepancy_id=model.attribution.discrepancy_id,
                        possible_reasons=json.loads(model.attribution.possible_reasons),
                        suggested_investigation=json.loads(model.attribution.suggested_investigation),
                        confidence=model.attribution.confidence,
                        model_used=model.attribution.model_used,
                        generated_at=model.attribution.generated_at,
                    )

                discrepancy = Discrepancy(
                    patient_id=model.patient_id,
                    discrepancy_type=model.discrepancy_type,
                    homepage_field=model.homepage_field,
                    homepage_value=model.homepage_value,
                    emr_value=model.emr_value,
                    emr_record_id=model.emr_record_id,
                    risk_level=model.risk_level,
                    description=model.description,
                    detected_at=model.detected_at,
                )

                records.append(DiscrepancyRecord(
                    discrepancy=discrepancy,
                    attribution=attribution,
                    status=model.status,
                    reviewed_by=model.reviewed_by,
                    reviewed_at=model.reviewed_at,
                    notes=model.notes,
                ))

            return records

    def update_status(
        self,
        record_id: str,
        status: str,
        reviewed_by: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> bool:
        """Update the status of a discrepancy record."""
        with self.get_session() as session:
            stmt = select(DiscrepancyRecordModel).where(DiscrepancyRecordModel.id == record_id)
            model = session.scalar(stmt)
            if not model:
                return False

            model.status = status
            if reviewed_by:
                model.reviewed_by = reviewed_by
            if notes:
                model.notes = notes
            model.reviewed_at = datetime.now()

            session.commit()
            return True

    def delete_record(self, record_id: str) -> bool:
        """Delete a discrepancy record."""
        with self.get_session() as session:
            stmt = select(DiscrepancyRecordModel).where(DiscrepancyRecordModel.id == record_id)
            model = session.scalar(stmt)
            if not model:
                return False

            session.delete(model)
            session.commit()
            return True

    def count_records(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        discrepancy_type: Optional[str] = None,
    ) -> int:
        """Count records with optional filters."""
        with self.get_session() as session:
            stmt = select(func.count(DiscrepancyRecordModel.id))

            if patient_id:
                stmt = stmt.where(DiscrepancyRecordModel.patient_id == patient_id)
            if status:
                stmt = stmt.where(DiscrepancyRecordModel.status == status)
            if discrepancy_type:
                stmt = stmt.where(DiscrepancyRecordModel.discrepancy_type == discrepancy_type)

            return session.scalar(stmt) or 0

    def get_by_patient(self, patient_id: str) -> list[DiscrepancyRecord]:
        """Get all records for a specific patient."""
        return self.list_records(patient_id=patient_id)

    def get_by_status(self, status: str, limit: int = 100) -> list[DiscrepancyRecord]:
        """Get all records with a specific status."""
        return self.list_records(status=status, limit=limit)

    def get_by_type(self, discrepancy_type: str, limit: int = 100) -> list[DiscrepancyRecord]:
        """Get all records of a specific discrepancy type."""
        return self.list_records(discrepancy_type=discrepancy_type, limit=limit)

    def query(
        self,
        filters: dict,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """Query records with flexible filters, returning dicts for export."""
        with self.get_session() as session:
            stmt = select(DiscrepancyRecordModel)

            patient_id = filters.get("patient_id")
            status = filters.get("status")
            discrepancy_type = filters.get("discrepancy_type")
            risk_level = filters.get("risk_level")

            if patient_id:
                stmt = stmt.where(DiscrepancyRecordModel.patient_id == patient_id)
            if status:
                stmt = stmt.where(DiscrepancyRecordModel.status == status)
            if discrepancy_type:
                stmt = stmt.where(DiscrepancyRecordModel.discrepancy_type == discrepancy_type)
            if risk_level:
                stmt = stmt.where(DiscrepancyRecordModel.risk_level == risk_level)

            stmt = stmt.limit(limit).offset(offset).order_by(DiscrepancyRecordModel.detected_at.desc())
            models = session.scalars(stmt).all()

            records = []
            for model in models:
                record_dict = model.to_dict()
                if model.attribution:
                    record_dict["attribution"] = model.attribution.to_dict()
                else:
                    record_dict["attribution"] = None
                records.append(record_dict)

            return records
