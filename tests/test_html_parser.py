"""Tests for HTML parser."""
import pytest
from pathlib import Path

from src.parsers.html_parser import HtmlParser


class TestHtmlParser:
    """Tests for HtmlParser class."""

    def test_supports_html_extension(self):
        """Test that parser supports .html and .ftl files."""
        parser = HtmlParser()
        assert parser.supports("test.html")
        assert parser.supports("test.htm")
        assert parser.supports("test.ftl")
        assert not parser.supports("test.xml")

    def test_parse_valid_html(self, tmp_path):
        """Test parsing a valid HTML file."""
        html_content = """<!DOCTYPE html>
<html>
<head><title>EMR</title></head>
<body>
<div class="record">
    <div class="patient-id">P001</div>
    <div class="record-id">EMR-001</div>
    <div class="record-type">病程记录</div>
    <div class="content">患者因肺炎入院。</div>
    <div class="date">2024-01-15</div>
</div>
</body>
</html>
"""
        html_file = tmp_path / "test.html"
        html_file.write_text(html_content, encoding="utf-8")

        parser = HtmlParser()
        records = parser.parse(str(html_file))

        assert len(records) >= 1
        assert any(r.patient_id == "P001" for r in records)

    def test_parse_nonexistent_file(self):
        """Test parsing nonexistent file raises error."""
        parser = HtmlParser()
        with pytest.raises(Exception):
            parser.parse("/nonexistent/file.html")

    def test_parse_html_without_record_class(self, tmp_path):
        """Test parsing HTML without explicit record containers."""
        html_content = """<!DOCTYPE html>
<html>
<body>
<div patient-id="P002" record-id="EMR-002" record-type="手术记录" content="手术顺利" date="2024-01-16"></div>
</body>
</html>
"""
        html_file = tmp_path / "no_class.html"
        html_file.write_text(html_content, encoding="utf-8")

        parser = HtmlParser()
        records = parser.parse(str(html_file))

        # Should still parse something
        assert len(records) >= 1