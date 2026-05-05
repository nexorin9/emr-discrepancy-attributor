"""Core orchestrator for EMR discrepancy detection pipeline.

Orchestrates the full flow: data loading -> rule checking -> LLM attribution -> storage.
"""
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.adapters.loader import DataLoader
from src.engine.rules_engine import RuleEngine
from src.llm.attributor import LLMAttributor
from src.models import (
    Discrepancy,
    DiscrepancyRecord,
    DiscrepancyType,
    EmrRecord,
    HomepageField,
    RiskLevel,
)
from src.storage.repository import DiscrepancyRepository


class Orchestrator:
    """Main orchestrator for the discrepancy detection pipeline.

    Coordinates data loading, rule checking, LLM attribution, and storage
    to produce complete discrepancy records with attribution.
    """

    def __init__(
        self,
        data_loader: Optional[DataLoader] = None,
        rule_engine: Optional[RuleEngine] = None,
        llm_attributor: Optional[LLMAttributor] = None,
        repository: Optional[DiscrepancyRepository] = None,
        config_path: Optional[str] = None,
    ):
        """Initialize the orchestrator with all components.

        Args:
            data_loader: Optional DataLoader instance (creates default if None)
            rule_engine: Optional RuleEngine instance (creates default if None)
            llm_attributor: Optional LLMAttributor instance (creates default if None)
            repository: Optional DiscrepancyRepository instance (creates default if None)
            config_path: Optional path to rules configuration YAML
        """
        self.data_loader = data_loader or DataLoader()
        self.rule_engine = rule_engine or RuleEngine(config_path=config_path)
        self.llm_attributor = llm_attributor or LLMAttributor()
        self.repository = repository or DiscrepancyRepository()

        # Ensure database tables exist
        self.repository.create_tables()

    def check_pipeline(
        self,
        patient_id: str,
        homepage_path: str,
        emr_dir: str,
        use_llm_attribution: bool = True,
        save_results: bool = True,
    ) -> list[DiscrepancyRecord]:
        """Run the complete discrepancy detection pipeline for a patient.

        Args:
            patient_id: Patient identifier to check
            homepage_path: Path to homepage Excel/CSV file
            emr_dir: Path to directory containing EMR files
            use_llm_attribution: Whether to generate LLM attribution (default True)
            save_results: Whether to save results to database (default True)

        Returns:
            List of DiscrepancyRecord objects with detected discrepancies and attribution
        """
        # Load data
        self.data_loader.load_homepage(homepage_path)
        self.data_loader.load_emr_directory(emr_dir)

        # Get patient data
        homepage_fields = self.data_loader.get_homepage_fields(patient_id)
        emr_records = self.data_loader.get_emr_records(patient_id)

        if not homepage_fields or not emr_records:
            return []

        # Run rule engine to detect discrepancies
        discrepancies = self.rule_engine.check(homepage_fields, emr_records)

        # Build DiscrepancyRecord list with optional attribution
        records: list[DiscrepancyRecord] = []

        for discrepancy in discrepancies:
            attribution = None
            if use_llm_attribution:
                # Get EMR context for better attribution
                emr_context = self._build_emr_context(discrepancy, emr_records)
                try:
                    attribution = self.llm_attributor.generate_attribution(
                        discrepancy, emr_context=emr_context
                    )
                except Exception as e:
                    # Log but continue without attribution
                    print(f"LLM attribution failed for {discrepancy.discrepancy_type}: {e}")

            record = DiscrepancyRecord(
                discrepancy=discrepancy,
                attribution=attribution,
                status="pending",
            )
            records.append(record)

            # Save to database if requested
            if save_results:
                try:
                    self.repository.save_record(record)
                except Exception as e:
                    print(f"Failed to save record: {e}")

        return records

    def check_multiple_patients(
        self,
        patient_ids: list[str],
        homepage_path: str,
        emr_dir: str,
        use_llm_attribution: bool = True,
        save_results: bool = True,
    ) -> dict[str, list[DiscrepancyRecord]]:
        """Run the pipeline for multiple patients.

        Args:
            patient_ids: List of patient identifiers
            homepage_path: Path to homepage Excel/CSV file
            emr_dir: Path to directory containing EMR files
            use_llm_attribution: Whether to generate LLM attribution
            save_results: Whether to save results to database

        Returns:
            Dictionary mapping patient_id to list of DiscrepancyRecord objects
        """
        results = {}
        for patient_id in patient_ids:
            try:
                records = self.check_pipeline(
                    patient_id=patient_id,
                    homepage_path=homepage_path,
                    emr_dir=emr_dir,
                    use_llm_attribution=use_llm_attribution,
                    save_results=save_results,
                )
                results[patient_id] = records
            except Exception as e:
                print(f"Failed to process patient {patient_id}: {e}")
                results[patient_id] = []

        return results

    def check_all_patients(
        self,
        homepage_path: str,
        emr_dir: str,
        use_llm_attribution: bool = True,
        save_results: bool = True,
    ) -> dict[str, list[DiscrepancyRecord]]:
        """Run the pipeline for all patients with both homepage and EMR data.

        Args:
            homepage_path: Path to homepage Excel/CSV file
            emr_dir: Path to directory containing EMR files
            use_llm_attribution: Whether to generate LLM attribution
            save_results: Whether to save results to database

        Returns:
            Dictionary mapping patient_id to list of DiscrepancyRecord objects
        """
        # Load data first
        self.data_loader.load_homepage(homepage_path)
        self.data_loader.load_emr_directory(emr_dir)

        # Get all patients with both data sources
        patient_ids = self.data_loader.get_all_patient_ids()

        return self.check_multiple_patients(
            patient_ids=patient_ids,
            homepage_path=homepage_path,
            emr_dir=emr_dir,
            use_llm_attribution=use_llm_attribution,
            save_results=save_results,
        )

    def _build_emr_context(
        self, discrepancy: Discrepancy, emr_records: list[EmrRecord]
    ) -> Optional[str]:
        """Build context string from relevant EMR records for attribution.

        Args:
            discrepancy: The discrepancy to build context for
            emr_records: List of all EMR records

        Returns:
            Context string or None if no relevant records found
        """
        relevant_records = []

        for record in emr_records:
            # Include records from the same department or containing relevant keywords
            if discrepancy.emr_record_id and record.record_id == discrepancy.emr_record_id:
                relevant_records.append(record)
                continue

            # Include records of related types
            if discrepancy.discrepancy_type == DiscrepancyType.SURGERY_NAME_MISMATCH:
                if record.record_type in ("surgery", "operation", "手术记录"):
                    relevant_records.append(record)
            elif discrepancy.discrepancy_type == DiscrepancyType.DIAGNOSIS_CODE_MISMATCH:
                if record.record_type in ("diagnosis", "诊断", "病程"):
                    relevant_records.append(record)
            elif discrepancy.discrepancy_type == DiscrepancyType.INFORMED_CONSENT_MISSING:
                if record.record_type in ("consent", "知情同意", "签字"):
                    relevant_records.append(record)

        if not relevant_records:
            return None

        context_parts = []
        for record in relevant_records[:5]:  # Limit to 5 records
            content = record.content[:500] if len(record.content) > 500 else record.content
            context_parts.append(f"[{record.record_type}] {content}")

        return "\n\n".join(context_parts)

    def get_record(self, record_id: str) -> Optional[DiscrepancyRecord]:
        """Get a discrepancy record by ID.

        Args:
            record_id: Record identifier

        Returns:
            DiscrepancyRecord or None if not found
        """
        return self.repository.get_record(record_id)

    def list_records(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        discrepancy_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DiscrepancyRecord]:
        """List discrepancy records with filters.

        Args:
            patient_id: Optional patient filter
            status: Optional status filter
            discrepancy_type: Optional type filter
            limit: Maximum number of records to return
            offset: Number of records to skip

        Returns:
            List of matching DiscrepancyRecord objects
        """
        return self.repository.list_records(
            patient_id=patient_id,
            status=status,
            discrepancy_type=discrepancy_type,
            limit=limit,
            offset=offset,
        )

    def update_record_status(
        self,
        record_id: str,
        status: str,
        reviewed_by: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> bool:
        """Update the status of a discrepancy record.

        Args:
            record_id: Record identifier
            status: New status (pending/reviewed/confirmed/false_positive)
            reviewed_by: Reviewer name
            notes: Optional notes

        Returns:
            True if updated successfully, False otherwise
        """
        return self.repository.update_status(
            record_id=record_id,
            status=status,
            reviewed_by=reviewed_by,
            notes=notes,
        )

    def get_statistics(self) -> dict:
        """Get statistics about stored discrepancy records.

        Returns:
            Dictionary with counts by type, status, and risk level
        """
        stats = {
            "total": self.repository.count_records(),
            "by_status": {},
            "by_type": {},
            "by_risk": {},
        }

        for status in ("pending", "reviewed", "confirmed", "false_positive"):
            count = self.repository.count_records(status=status)
            if count > 0:
                stats["by_status"][status] = count

        for dtype in DiscrepancyType:
            count = self.repository.count_records(discrepancy_type=dtype.value)
            if count > 0:
                stats["by_type"][dtype.value] = count

        for risk in RiskLevel:
            count = self.repository.count_records(
                filters={"risk_level": risk.value}
            )
            if count > 0:
                stats["by_risk"][risk.value] = count

        return stats