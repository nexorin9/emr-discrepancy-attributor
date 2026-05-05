"""Data loader for unified access to homepage and EMR data."""
from typing import Dict, List, Optional

from src.adapters.homepage_adapter import HomepageAdapter
from src.adapters.emr_adapter import EmrAdapter
from src.models import EmrRecord, HomepageField


class DataLoader:
    """Unified data loader that coordinates homepage and EMR adapters.

    Provides a single interface for loading both homepage and EMR data
    for discrepancy detection.
    """

    def __init__(self, homepage_field_mapping: Optional[Dict[str, str]] = None):
        """Initialize the data loader.

        Args:
            homepage_field_mapping: Optional field mapping for homepage adapter
        """
        self.homepage_adapter = HomepageAdapter(homepage_field_mapping)
        self.emr_adapter = EmrAdapter()
        self.homepage_records: Dict[str, List[HomepageField]] = {}

    def load_homepage(self, file_path: str) -> Dict[str, List[HomepageField]]:
        """Load homepage data from file.

        Args:
            file_path: Path to homepage Excel/CSV file

        Returns:
            Dictionary mapping patient_id to list of HomepageField objects
        """
        self.homepage_records = self.homepage_adapter.load(file_path)
        return self.homepage_records

    def load_emr_file(self, file_path: str) -> List[EmrRecord]:
        """Load EMR data from a single file.

        Args:
            file_path: Path to EMR file

        Returns:
            List of EmrRecord objects
        """
        return self.emr_adapter.load_file(file_path)

    def load_emr_directory(self, dir_path: str, pattern: str = "*") -> Dict[str, List[EmrRecord]]:
        """Load EMR data from all files in a directory.

        Args:
            dir_path: Path to directory containing EMR files
            pattern: Glob pattern for file matching

        Returns:
            Dictionary mapping patient_id to list of EmrRecord objects
        """
        return self.emr_adapter.load_directory(dir_path, pattern)

    def get_homepage_fields(self, patient_id: str) -> Dict[str, any]:
        """Get all homepage fields for a patient.

        Args:
            patient_id: Patient identifier

        Returns:
            Dictionary of field_name -> field_value
        """
        return self.homepage_adapter.get_all_fields(patient_id, self.homepage_records)

    def get_homepage_field(self, patient_id: str, field_name: str) -> any:
        """Get a specific homepage field for a patient.

        Args:
            patient_id: Patient identifier
            field_name: Field name

        Returns:
            Field value or None
        """
        return self.homepage_adapter.get_field(patient_id, field_name, self.homepage_records)

    def get_emr_records(self, patient_id: str) -> List[EmrRecord]:
        """Get all EMR records for a patient.

        Args:
            patient_id: Patient identifier

        Returns:
            List of EmrRecord objects
        """
        return self.emr_adapter.get_records(patient_id)

    def get_emr_records_by_type(self, patient_id: str, record_type: str) -> List[EmrRecord]:
        """Get EMR records of a specific type for a patient.

        Args:
            patient_id: Patient identifier
            record_type: Record type

        Returns:
            List of matching EmrRecord objects
        """
        return self.emr_adapter.get_records_by_type(patient_id, record_type)

    def get_all_patient_ids(self) -> List[str]:
        """Get all patient IDs that have data in both homepage and EMR.

        Returns:
            List of patient IDs present in both data sources
        """
        homepage_ids = set(self.homepage_records.keys())
        emr_ids = set(self.emr_adapter.get_all_patient_ids())
        return list(homepage_ids & emr_ids)

    def get_patients_with_homepage_only(self) -> List[str]:
        """Get patient IDs that have homepage data but no EMR data.

        Returns:
            List of patient IDs
        """
        homepage_ids = set(self.homepage_records.keys())
        emr_ids = set(self.emr_adapter.get_all_patient_ids())
        return list(homepage_ids - emr_ids)

    def get_patients_with_emr_only(self) -> List[str]:
        """Get patient IDs that have EMR data but no homepage data.

        Returns:
            List of patient IDs
        """
        homepage_ids = set(self.homepage_records.keys())
        emr_ids = set(self.emr_adapter.get_all_patient_ids())
        return list(emr_ids - homepage_ids)