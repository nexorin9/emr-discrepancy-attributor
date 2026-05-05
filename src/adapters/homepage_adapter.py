"""Homepage adapter for reading medical record homepage (病案首页) data from Excel/CSV."""
import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl
from src.models import HomepageField


class HomepageAdapter:
    """Adapter for reading homepage (病案首页) data from Excel or CSV files.

    Supports field mapping configuration to handle different hospital-specific
    column names.
    """

    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """Initialize the homepage adapter.

        Args:
            field_mapping: Optional mapping from standard field names to
                          hospital-specific column names.
                          Example: {"patient_id": "patientID", "name": "patientName"}
        """
        self.field_mapping = field_mapping or {}

    def load(self, file_path: str) -> Dict[str, List[HomepageField]]:
        """Load homepage records from Excel or CSV file.

        Args:
            file_path: Path to the homepage file (xlsx, xls, or csv)

        Returns:
            Dictionary mapping patient_id to list of HomepageField objects
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in (".xlsx", ".xls"):
            return self._load_excel(file_path)
        elif suffix == ".csv":
            return self._load_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    def _load_excel(self, file_path: str) -> Dict[str, List[HomepageField]]:
        """Load data from Excel file."""
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active

        headers = [cell.value for cell in ws[1]]
        records: Dict[str, List[HomepageField]] = {}

        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue

            record_fields: List[HomepageField] = []
            patient_id = None

            for header, value in zip(headers, row):
                if header is None:
                    continue

                field_name = self._get_field_name(header)
                if field_name == "patient_id" and value:
                    patient_id = str(value)

                record_fields.append(HomepageField(
                    field_name=field_name,
                    field_value=value,
                    source="homepage"
                ))

            if patient_id and record_fields:
                if patient_id not in records:
                    records[patient_id] = []
                records[patient_id].extend(record_fields)

        return records

    def _load_csv(self, file_path: str) -> Dict[str, List[HomepageField]]:
        """Load data from CSV file."""
        records: Dict[str, List[HomepageField]] = {}
        patient_id = None

        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                record_fields: List[HomepageField] = []
                for header, value in row.items():
                    if header is None:
                        continue
                    field_name = self._get_field_name(header)
                    if field_name == "patient_id" and value:
                        patient_id = value
                    record_fields.append(HomepageField(
                        field_name=field_name,
                        field_value=value,
                        source="homepage"
                    ))

                if patient_id and record_fields:
                    if patient_id not in records:
                        records[patient_id] = []
                    records[patient_id].extend(record_fields)

        return records

    def _get_field_name(self, header: str) -> str:
        """Map header to standard field name."""
        header_lower = header.lower().strip()
        if header_lower in self.field_mapping:
            return self.field_mapping[header_lower]
        # Default mapping for common Chinese hospital field names
        standard_mappings = {
            "patient_id": ["patientid", "patient_id", "patientno", "patient_no", "病案号"],
            "name": ["name", "patientname", "patient_name", "姓名"],
            "age": ["age", "patient_age", "年龄"],
            "gender": ["gender", "sex", "patient_sex", "性别"],
            "department": ["department", "dept", "科室"],
            "admission_date": ["admission_date", "admissiondate", "入院日期"],
            "discharge_date": ["discharge_date", "dischargedate", "出院日期"],
            "diagnosis": ["diagnosis", "primary_diagnosis", "主诊断"],
            "surgery": ["surgery", "operation", "手术"],
            "drg_code": ["drg_code", "drgcode", "drg", "DRG编码"],
        }
        for standard, aliases in standard_mappings.items():
            if header_lower in aliases:
                return standard
        return header_lower

    def get_field(self, patient_id: str, field_name: str,
                  records: Dict[str, List[HomepageField]]) -> Optional[Any]:
        """Get a specific field value for a patient.

        Args:
            patient_id: Patient identifier
            field_name: Standard field name
            records: Records loaded from load()

        Returns:
            Field value or None if not found
        """
        if patient_id not in records:
            return None

        for field in records[patient_id]:
            if field.field_name == field_name:
                return field.field_value
        return None

    def get_all_fields(self, patient_id: str,
                       records: Dict[str, List[HomepageField]]) -> Dict[str, Any]:
        """Get all field values for a patient as a dictionary.

        Args:
            patient_id: Patient identifier
            records: Records loaded from load()

        Returns:
            Dictionary of field_name -> field_value
        """
        if patient_id not in records:
            return {}
        return {f.field_name: f.field_value for f in records[patient_id]}