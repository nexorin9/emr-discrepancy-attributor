"""HTML/FREEMARKER format EMR parser."""
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from bs4 import BeautifulSoup

from src.models import EmrRecord
from src.parsers.base_parser import EmrParser, ParserError


class HtmlParser(EmrParser):
    """Parser for HTML and FreeMarker format electronic medical records."""

    # HTML tag mappings
    TAG_PATIENT_ID = ["patient-id", "patientid", "patient_id", "pid"]
    TAG_RECORD_ID = ["record-id", "recordid", "record_id", "id", "rid"]
    TAG_RECORD_TYPE = ["record-type", "recordtype", "type", "record_type"]
    TAG_CONTENT = ["content", "text", "body", "clinical-text", "clinicaltext"]
    TAG_RECORD_DATE = ["record-date", "recorddate", "date", "create-time", "createtime"]
    TAG_AUTHOR = ["author", "writer", "physician", "doctor"]
    TAG_DEPARTMENT = ["department", "dept", "section"]

    # Record container selectors
    RECORD_SELECTORS = [
        "div.record",
        "div.emr-record",
        "div.clinical-record",
        "div.record-item",
        "tr.record",
        "section.record",
    ]

    def supports(self, file_path: str) -> bool:
        """Check if the file is an HTML file."""
        return Path(file_path).suffix.lower() in [".html", ".htm", ".ftl"]

    def parse(self, file_path: str) -> List[EmrRecord]:
        """Parse HTML/Freemarker EMR file.

        Args:
            file_path: Path to HTML file

        Returns:
            List of EmrRecord objects
        """
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"File not found: {file_path}")

        try:
            with open(path, "r", encoding="utf-8") as f:
                soup = BeautifulSoup(f.read(), "lxml")
            return self._parse_records(soup)
        except Exception as e:
            raise ParserError(f"Failed to parse HTML file {file_path}: {e}")

    def _parse_records(self, soup: BeautifulSoup) -> List[EmrRecord]:
        """Extract EmrRecord objects from BeautifulSoup tree."""
        records = []
        # Try to find record containers
        containers = self._find_record_containers(soup)

        if containers:
            for container in containers:
                record = self._container_to_record(container)
                if record:
                    records.append(record)
        else:
            # Fallback: treat the whole document as a single record
            record = self._soup_to_record(soup)
            if record:
                records.append(record)

        return records

    def _find_record_containers(self, soup: BeautifulSoup) -> List[BeautifulSoup]:
        """Find record container elements."""
        containers = []
        for selector in self.RECORD_SELECTORS:
            found = soup.select(selector)
            if found:
                containers.extend(found)
        return containers

    def _container_to_record(self, container: BeautifulSoup) -> Optional[EmrRecord]:
        """Convert a container element to EmrRecord."""
        try:
            patient_id = self._find_field(container, self.TAG_PATIENT_ID) or "UNKNOWN"
            record_id = self._find_field(container, self.TAG_RECORD_ID) or "UNKNOWN"
            record_type = self._find_field(container, self.TAG_RECORD_TYPE) or "UNKNOWN"
            content = self._find_field(container, self.TAG_CONTENT) or container.get_text()
            record_date = self._parse_date(self._find_field(container, self.TAG_RECORD_DATE))
            author = self._find_field(container, self.TAG_AUTHOR)
            department = self._find_field(container, self.TAG_DEPARTMENT)

            return EmrRecord(
                patient_id=str(patient_id),
                record_id=str(record_id),
                record_type=str(record_type),
                content=str(content).strip(),
                record_date=record_date,
                author=author,
                department=department,
            )
        except Exception:
            return None

    def _soup_to_record(self, soup: BeautifulSoup) -> Optional[EmrRecord]:
        """Convert entire soup to a record (fallback)."""
        return self._container_to_record(soup)

    def _find_field(self, elem, tags: List[str]) -> Optional[str]:
        """Find a field value from element by tag names, ids, or classes."""
        for tag in tags:
            # Check direct children with matching tag
            found = elem.find(tag.lower())
            if found and found.get_text(strip=True):
                return found.get_text(strip=True)

            # Check by id
            by_id = elem.find(lambda t: t.name and t.get("id") == tag)
            if by_id and by_id.get_text(strip=True):
                return by_id.get_text(strip=True)

            # Check by class
            by_class = elem.find_all(lambda t: t.name and tag in t.get("class", []))
            if by_class:
                for c in by_class:
                    text = c.get_text(strip=True)
                    if text:
                        return text
        return None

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