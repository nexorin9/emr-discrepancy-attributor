"""Tests for XML parser."""
import pytest
from pathlib import Path

from src.parsers.xml_parser import XmlParser
from src.parsers.registry import get_parser
from src.models import EmrRecord


class TestXmlParser:
    """Tests for XmlParser class."""

    def test_supports_xml_extension(self):
        """Test that parser supports .xml files."""
        parser = XmlParser()
        assert parser.supports("test.xml")
        assert parser.supports("test.XML")
        assert not parser.supports("test.txt")

    def test_parse_valid_xml(self, tmp_path):
        """Test parsing a valid XML file."""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<medicalRecords>
  <record>
    <patient_id>P001</patient_id>
    <record_id>EMR-001</record_id>
    <record_type>病程记录</record_type>
    <content>患者因肺炎入院。</content>
    <record_date>2024-01-15</record_date>
    <author>李医生</author>
    <department>内科</department>
  </record>
</medicalRecords>
"""
        xml_file = tmp_path / "test.xml"
        xml_file.write_text(xml_content, encoding="utf-8")

        parser = XmlParser()
        records = parser.parse(str(xml_file))

        assert len(records) == 1
        assert records[0].patient_id == "P001"
        assert records[0].record_id == "EMR-001"
        assert records[0].record_type == "病程记录"
        assert records[0].content == "患者因肺炎入院。"

    def test_parse_nonexistent_file(self):
        """Test parsing nonexistent file raises error."""
        parser = XmlParser()
        with pytest.raises(Exception):
            parser.parse("/nonexistent/file.xml")

    def test_parse_multiple_records(self, tmp_path):
        """Test parsing XML with multiple records."""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<medicalRecords>
  <record>
    <patient_id>P001</patient_id>
    <record_id>EMR-001</record_id>
    <record_type>病程记录</record_type>
    <content>首次病程记录。</content>
  </record>
  <record>
    <patient_id>P001</patient_id>
    <record_id>EMR-002</record_id>
    <record_type>手术记录</record_type>
    <content>手术顺利。</content>
  </record>
</medicalRecords>
"""
        xml_file = tmp_path / "multi.xml"
        xml_file.write_text(xml_content, encoding="utf-8")

        parser = XmlParser()
        records = parser.parse(str(xml_file))

        assert len(records) == 2
        assert records[0].record_id == "EMR-001"
        assert records[1].record_id == "EMR-002"

    def test_parse_empty_content(self, tmp_path):
        """Test parsing XML with empty content field."""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<medicalRecords>
  <record>
    <patient_id>P001</patient_id>
    <record_id>EMR-001</record_id>
    <record_type>病程记录</record_type>
    <content></content>
  </record>
</medicalRecords>
"""
        xml_file = tmp_path / "empty.xml"
        xml_file.write_text(xml_content, encoding="utf-8")

        parser = XmlParser()
        records = parser.parse(str(xml_file))

        assert len(records) == 1
        # Content field is empty but record exists


class TestParserRegistry:
    """Tests for parser registry."""

    def test_get_parser_for_xml(self):
        """Test getting parser for XML file."""
        parser = get_parser("test.xml")
        assert isinstance(parser, XmlParser)

    def test_get_parser_for_unknown_extension(self):
        """Test getting parser for unknown extension raises error."""
        with pytest.raises(Exception, match="No parser found"):
            get_parser("test.xyz")