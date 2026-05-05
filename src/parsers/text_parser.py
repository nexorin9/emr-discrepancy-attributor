"""Plain text format EMR parser."""
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.models import EmrRecord
from src.parsers.base_parser import EmrParser, ParserError


class TextParser(EmrParser):
    """Parser for plain text format electronic medical records."""

    # Field patterns for text parsing
    PATIENT_ID_PATTERN = re.compile(
        r"(?:patient[_-]?id|pid|patientid)[\s:]*([A-Z0-9\-]+)",
        re.IGNORECASE
    )
    RECORD_ID_PATTERN = re.compile(
        r"(?:record[_-]?id|rid|recordid)[\s:]*([A-Z0-9\-]+)",
        re.IGNORECASE
    )
    RECORD_TYPE_PATTERN = re.compile(
        r"(?:record[_-]?type|type)[\s:]*([^\s\n]+)",
        re.IGNORECASE
    )
    DATE_PATTERN = re.compile(
        r"(?:date|record[_-]?date|create[_-]?time)[\s:]*(\d{4}[-/]\d{2}[-/]\d{2}(?:\s+\d{2}:\d{2}:\d{2})?)",
        re.IGNORECASE
    )
    AUTHOR_PATTERN = re.compile(
        r"(?:author|writer|physician|doctor)[\s:]*([^\n]+)",
        re.IGNORECASE
    )
    DEPARTMENT_PATTERN = re.compile(
        r"(?:department|dept|department)[\s:]*([^\n]+)",
        re.IGNORECASE
    )

    # Record separators for multi-record files
    RECORD_SEPARATORS = [
        re.compile(r"={20,}", re.IGNORECASE),  # =====...
        re.compile(r"-{20,}", re.IGNORECASE),   # -----...
        re.compile(r"\n\s*\n\s*记录\d+", re.IGNORECASE),
        re.compile(r"\n\s*\n\s*RECORD\s*\d+", re.IGNORECASE),
    ]

    def supports(self, file_path: str) -> bool:
        """Check if the file is a text file."""
        return Path(file_path).suffix.lower() in [".txt", ".text", ".log"]

    def parse(self, file_path: str) -> List[EmrRecord]:
        """Parse text EMR file.

        Args:
            file_path: Path to text file

        Returns:
            List of EmrRecord objects
        """
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"File not found: {file_path}")

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            return self._parse_content(content)
        except Exception as e:
            raise ParserError(f"Failed to parse text file {file_path}: {e}")

    def _parse_content(self, content: str) -> List[EmrRecord]:
        """Parse text content into records."""
        records = []
        # Split by separators first
        chunks = self._split_records(content)

        for i, chunk in enumerate(chunks):
            record = self._chunk_to_record(chunk, i)
            if record:
                records.append(record)

        # If no records found via separators, treat as single record
        if not records:
            record = self._chunk_to_record(content, 0)
            if record:
                records.append(record)

        return records

    def _split_records(self, content: str) -> List[str]:
        """Split content into individual record chunks."""
        chunks = [content]
        for sep in self.RECORD_SEPARATORS:
            new_chunks = []
            for chunk in chunks:
                parts = sep.split(chunk)
                new_chunks.extend([p.strip() for p in parts if p.strip()])
            if len(new_chunks) > len(chunks):
                chunks = new_chunks
                break
        return chunks

    def _chunk_to_record(self, chunk: str, index: int) -> Optional[EmrRecord]:
        """Convert a text chunk into an EmrRecord."""
        if not chunk.strip():
            return None

        try:
            patient_id = self._extract_field(chunk, self.PATIENT_ID_PATTERN) or f"TXT{index:04d}"
            record_id = self._extract_field(chunk, self.RECORD_ID_PATTERN) or f"REC{index:04d}"
            record_type = self._extract_field(chunk, self.RECORD_TYPE_PATTERN) or "text"
            record_date = self._parse_date(self._extract_field(chunk, self.DATE_PATTERN))
            author = self._extract_field(chunk, self.AUTHOR_PATTERN)
            department = self._extract_field(chunk, self.DEPARTMENT_PATTERN)

            # Content is the whole chunk, cleaned up
            content = self._clean_content(chunk)

            return EmrRecord(
                patient_id=patient_id,
                record_id=record_id,
                record_type=record_type,
                content=content,
                record_date=record_date,
                author=author.strip() if author else None,
                department=department.strip() if department else None,
            )
        except Exception:
            return None

    def _extract_field(self, text: str, pattern: re.Pattern) -> Optional[str]:
        """Extract field value using regex pattern."""
        match = pattern.search(text)
        if match:
            return match.group(1).strip()
        return None

    def _clean_content(self, text: str) -> str:
        """Clean up text content."""
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if stripped and not self._is_header_line(stripped):
                cleaned.append(stripped)
        return "\n".join(cleaned)

    def _is_header_line(self, line: str) -> bool:
        """Check if a line is a header/field marker that should be excluded."""
        header_patterns = [
            r"^(patient[_-]?id|pid|patientid)",
            r"^(record[_-]?id|rid|recordid)",
            r"^(record[_-]?type|type)",
            r"^(date|record[_-]?date|create[_-]?time)",
            r"^(author|writer|physician|doctor)",
            r"^(department|dept)",
        ]
        for pattern in header_patterns:
            if re.match(pattern, line, re.IGNORECASE):
                return True
        return False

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