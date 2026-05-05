"""Base parser abstract class for EMR records."""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

from src.models import EmrRecord


class EmrParser(ABC):
    """Abstract base class for EMR parsers."""

    @abstractmethod
    def parse(self, file_path: str) -> List[EmrRecord]:
        """Parse an EMR file and return a list of records.

        Args:
            file_path: Path to the EMR file

        Returns:
            List of EmrRecord objects
        """
        pass

    @abstractmethod
    def supports(self, file_path: str) -> bool:
        """Check if this parser supports the given file.

        Args:
            file_path: Path to the file

        Returns:
            True if the parser can handle this file type
        """
        pass


class ParserError(Exception):
    """Raised when a parser encounters an error."""
    pass