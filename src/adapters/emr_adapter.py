"""EMR adapter for unified access to parsed EMR records."""
from typing import Dict, List

from src.models import EmrRecord
from src.parsers.registry import get_parser


class EmrAdapter:
    """Unified adapter for accessing EMR records from various file formats.

    Uses the parser registry to automatically select the appropriate parser
    based on file extension.
    """

    def __init__(self):
        """Initialize the EMR adapter."""
        self.records: Dict[str, List[EmrRecord]] = {}

    def load_file(self, file_path: str) -> List[EmrRecord]:
        """Load EMR records from a single file.

        Args:
            file_path: Path to the EMR file

        Returns:
            List of EmrRecord objects
        """
        parser = get_parser(file_path)
        if parser is None:
            raise ValueError(f"No parser found for file: {file_path}")

        records = parser.parse(file_path)

        for record in records:
            if record.patient_id not in self.records:
                self.records[record.patient_id] = []
            self.records[record.patient_id].append(record)

        return records

    def load_directory(self, dir_path: str, pattern: str = "*") -> Dict[str, List[EmrRecord]]:
        """Load EMR records from all files in a directory.

        Args:
            dir_path: Path to the directory
            pattern: Glob pattern for file matching (default: "*")

        Returns:
            Dictionary mapping patient_id to list of EmrRecord objects
        """
        from pathlib import Path

        dir_path = Path(dir_path)
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                try:
                    self.load_file(str(file_path))
                except Exception:
                    # Skip files that can't be parsed
                    pass

        return self.records

    def get_records(self, patient_id: str) -> List[EmrRecord]:
        """Get all EMR records for a patient.

        Args:
            patient_id: Patient identifier

        Returns:
            List of EmrRecord objects
        """
        return self.records.get(patient_id, [])

    def get_records_by_type(self, patient_id: str, record_type: str) -> List[EmrRecord]:
        """Get EMR records of a specific type for a patient.

        Args:
            patient_id: Patient identifier
            record_type: Type of record (e.g., "手术记录", "病程记录")

        Returns:
            List of matching EmrRecord objects
        """
        return [r for r in self.get_records(patient_id) if r.record_type == record_type]

    def get_all_patient_ids(self) -> List[str]:
        """Get all patient IDs that have been loaded.

        Returns:
            List of patient IDs
        """
        return list(self.records.keys())

    def clear(self) -> None:
        """Clear all loaded records."""
        self.records.clear()