"""Parser registry and factory."""
from pathlib import Path
from typing import List

from src.parsers.base_parser import EmrParser, ParserError
from src.parsers.xml_parser import XmlParser
from src.parsers.html_parser import HtmlParser
from src.parsers.text_parser import TextParser


# Global registry of parsers
_PARSERS: List[EmrParser] = [
    XmlParser(),
    HtmlParser(),
    TextParser(),
]


def get_parser(file_path: str) -> EmrParser:
    """Get the appropriate parser for a file based on extension.

    Args:
        file_path: Path to the file

    Returns:
        The appropriate EmrParser instance

    Raises:
        ParserError: If no parser supports the file type
    """
    for parser in _PARSERS:
        if parser.supports(file_path):
            return parser

    suffix = Path(file_path).suffix.lower()
    raise ParserError(f"No parser found for file type: {suffix}")


def parse_file(file_path: str) -> List:
    """Parse a file using the appropriate parser.

    Args:
        file_path: Path to the file

    Returns:
        List of EmrRecord objects

    Raises:
        ParserError: If parsing fails
    """
    parser = get_parser(file_path)
    return parser.parse(file_path)


def register_parser(parser: EmrParser) -> None:
    """Register a new parser.

    Args:
        parser: Parser instance to register
    """
    _PARSERS.insert(0, parser)


def get_supported_extensions() -> List[str]:
    """Get list of all supported file extensions.

    Returns:
        List of supported file extensions including dots
    """
    extensions = []
    for parser in _PARSERS:
        # Get extensions from parser class
        if isinstance(parser, XmlParser):
            extensions.extend([".xml", ".xmlx"])
        elif isinstance(parser, HtmlParser):
            extensions.extend([".html", ".htm", ".ftl"])
        elif isinstance(parser, TextParser):
            extensions.extend([".txt", ".text", ".log"])
    return extensions