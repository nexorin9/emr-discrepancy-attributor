"""SQLAlchemy database models for EMR Discrepancy Attributor."""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    Enum as SQLEnum,
    Index,
)
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column

from src.models import DiscrepancyType, RiskLevel


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class DiscrepancyRecordModel(Base):
    """Database model for discrepancy records."""

    __tablename__ = "discrepancy_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    discrepancy_type: Mapped[str] = mapped_column(SQLEnum(DiscrepancyType), nullable=False)
    homepage_field: Mapped[str] = mapped_column(String(128), nullable=False)
    homepage_value: Mapped[str] = mapped_column(Text, nullable=False)
    emr_value: Mapped[str] = mapped_column(Text, nullable=False)
    emr_record_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    risk_level: Mapped[str] = mapped_column(SQLEnum(RiskLevel), default=RiskLevel.MEDIUM)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship to attribution
    attribution: Mapped[Optional["AttributionRecordModel"]] = relationship(
        "AttributionRecordModel",
        back_populates="discrepancy",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_patient_type", "patient_id", "discrepancy_type"),
        Index("idx_status_detected", "status", "detected_at"),
    )

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "discrepancy_type": self.discrepancy_type.value if isinstance(self.discrepancy_type, DiscrepancyType) else self.discrepancy_type,
            "homepage_field": self.homepage_field,
            "homepage_value": self.homepage_value,
            "emr_value": self.emr_value,
            "emr_record_id": self.emr_record_id,
            "risk_level": self.risk_level.value if isinstance(self.risk_level, RiskLevel) else self.risk_level,
            "description": self.description,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "status": self.status,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "notes": self.notes,
        }


class AttributionRecordModel(Base):
    """Database model for attribution records."""

    __tablename__ = "attribution_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    discrepancy_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("discrepancy_records.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    possible_reasons: Mapped[str] = mapped_column(Text, nullable=False)  # JSON serialized
    suggested_investigation: Mapped[str] = mapped_column(Text, nullable=False)  # JSON serialized
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    model_used: Mapped[str] = mapped_column(String(128), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Relationship back to discrepancy
    discrepancy: Mapped["DiscrepancyRecordModel"] = relationship(
        "DiscrepancyRecordModel",
        back_populates="attribution",
    )

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        import json

        return {
            "id": self.id,
            "discrepancy_id": self.discrepancy_id,
            "possible_reasons": json.loads(self.possible_reasons),
            "suggested_investigation": json.loads(self.suggested_investigation),
            "confidence": self.confidence,
            "model_used": self.model_used,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }


def init_database():
    """Initialize the database - create all tables."""
    from sqlalchemy import create_engine
    from src.config import get_settings

    settings = get_settings()
    engine = create_engine(settings.database_url, echo=False)
    Base.metadata.create_all(engine)
    return engine
