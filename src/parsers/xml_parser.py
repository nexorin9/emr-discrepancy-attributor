"""XML format EMR parser."""
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.models import EmrRecord
from src.parsers.base_parser import EmrParser, ParserError


class XmlParser(EmrParser):
    """Parser for XML format electronic medical records."""

    # Common XML tag mappings
    TAG_PATIENT_ID = ["patient_id", "patientid", "patient-id"]
    TAG_RECORD_ID = ["record_id", "recordid", "record-id", "id"]
    TAG_RECORD_TYPE = ["record_type", "recordtype", "type", "record-type"]
    TAG_CONTENT = ["content", "text", "body", "clinical_text", "clinicaltext"]
    TAG_RECORD_DATE = ["record_date", "recorddate", "date", "record-date", "create_time", "createtime"]
    TAG_AUTHOR = ["author", "writer", "physician", "doctor"]
    TAG_DEPARTMENT = ["department", "dept", "section"]

    def supports(self, file_path: str) -> bool:
        """Check if the file is an XML file."""
        return Path(file_path).suffix.lower() in [".xml", ".xmlx"]

    def parse(self, file_path: str) -> List[EmrRecord]:
        """Parse XML EMR file.

        Args:
            file_path: Path to XML file

        Returns:
            List of EmrRecord objects
        """
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"File not found: {file_path}")

        try:
            tree = ET.parse(path)
            root = tree.getroot()
            return self._parse_records(root)
        except ET.ParseError as e:
            raise ParserError(f"Failed to parse XML file {file_path}: {e}")

    def _parse_records(self, root: ET.Element) -> List[EmrRecord]:
        """Extract EmrRecord objects from XML root element."""
        records = []
        # Handle both single record and multiple records formats
        for elem in root.iter():
            if elem.tag.lower() in ["record", "emr", "medicalrecord", "clinicalrecord"]:
                record = self._elem_to_record(elem)
                if record:
                    records.append(record)
        return records

    def _elem_to_record(self, elem: ET.Element) -> Optional[EmrRecord]:
        """Convert an XML element to an EmrRecord."""
        try:
            patient_id = self._find_field(elem, self.TAG_PATIENT_ID) or "UNKNOWN"
            record_id = self._find_field(elem, self.TAG_RECORD_ID) or elem.attrib.get("id", "UNKNOWN")
            record_type = self._find_field(elem, self.TAG_RECORD_TYPE) or elem.tag
            content = self._find_field(elem, self.TAG_CONTENT) or self._get_all_text(elem)
            record_date = self._parse_date(self._find_field(elem, self.TAG_RECORD_DATE))
            author = self._find_field(elem, self.TAG_AUTHOR)
            department = self._find_field(elem, self.TAG_DEPARTMENT)

            return EmrRecord(
                patient_id=str(patient_id),
                record_id=str(record_id),
                record_type=str(record_type),
                content=str(content),
                record_date=record_date,
                author=author,
                department=department,
            )
        except Exception:
            return None

    def _find_field(self, elem: ET.Element, tags: List[str]) -> Optional[str]:
        """Find a field value from element children by tag names."""
        for tag in tags:
            found = elem.find(f".//{tag}")
            if found is not None and found.text:
                return found.text.strip()
            # Also check attributes
            if tag in elem.attrib:
                return elem.attrib[tag]
        return None

    def _get_all_text(self, elem: ET.Element) -> str:
        """Get all text content from an element."""
        texts = []
        for t in elem.itertext():
            if t and t.strip():
                texts.append(t.strip())
        return " ".join(texts) if texts else ""

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime."""
        if not date_str:
            return None
        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y%m%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        return None