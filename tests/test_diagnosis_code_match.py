"""Tests for diagnosis code matching rule."""
import pytest

from src.engine.rules.diagnosis_code_match import (
    check_diagnosis_code_match,
    normalize_code,
    extract_codes_from_text,
    is_valid_icd_code,
)
from src.models import EmrRecord, HomepageField, DiscrepancyType


class TestNormalizeCode:
    """Tests for diagnosis code normalization."""

    def test_normalize_removes_spaces(self):
        """Test that spaces are removed from codes."""
        result = normalize_code("A00 . 1")
        assert " " not in result

    def test_normalize_uppercase(self):
        """Test that codes are converted to uppercase."""
        result = normalize_code("a00")
        assert result == "A00"

    def test_normalize_empty_string(self):
        """Test normalization of empty string."""
        result = normalize_code("")
        assert result == ""


class TestIsValidIcdCode:
    """Tests for ICD code validation."""

    def test_valid_icd10_code(self):
        """Test that valid ICD-10 codes are recognized."""
        assert is_valid_icd_code("A00")
        assert is_valid_icd_code("B20.1")
        assert is_valid_icd_code("J18.9")

    def test_valid_icd9_code(self):
        """Test that valid ICD-9 codes are recognized."""
        assert is_valid_icd_code("E800")
        assert is_valid_icd_code("V20")

    def test_invalid_code(self):
        """Test that invalid codes are rejected."""
        assert not is_valid_icd_code("INVALID")
        assert not is_valid_icd_code("")
        # Note: The regex is permissive for ICD-9 numeric codes


class TestExtractCodesFromText:
    """Tests for diagnosis code extraction from text."""

    def test_extract_with_chinese_label(self):
        """Test extraction with Chinese diagnosis label."""
        text = "出院诊断：A00.1 霍乱"
        result = extract_codes_from_text(text)
        assert len(result) > 0

    def test_extract_with_icd_label(self):
        """Test extraction with ICD label."""
        text = "诊断：ICD-10 A00.1 霍乱"
        result = extract_codes_from_text(text)
        assert len(result) > 0

    def test_extract_no_codes(self):
        """Test text with no diagnosis codes."""
        text = "患者一般情况良好，无特殊不适。"
        result = extract_codes_from_text(text)
        assert len(result) == 0


class TestCheckDiagnosisCodeMatch:
    """Tests for diagnosis code matching logic."""

    def test_exact_match_found(self):
        """Test when diagnosis code matches exactly."""
        homepage_fields = {
            "主要诊断编码": HomepageField(
                field_name="主要诊断编码",
                field_value="A00.1",
            )
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="出院诊断：A00.1 霍乱。",
            )
        ]

        config = {"enabled": True, "strict_code_match": True}
        result = check_diagnosis_code_match(homepage_fields, emr_records, config)
        # Exact match found, no discrepancy
        assert len(result) == 0

    def test_no_match_found(self):
        """Test when diagnosis code not found in EMR."""
        homepage_fields = {
            "主要诊断编码": HomepageField(
                field_name="主要诊断编码",
                field_value="A00.1",
            )
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="患者一般情况良好。",
            )
        ]

        config = {"enabled": True, "strict_code_match": True}
        result = check_diagnosis_code_match(homepage_fields, emr_records, config)
        # Code not found, should have discrepancy
        assert len(result) == 1

    def test_disabled_rule(self):
        """Test that disabled rule returns empty list."""
        homepage_fields = {
            "主要诊断编码": HomepageField(
                field_name="主要诊断编码",
                field_value="A00.1",
            )
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="A00.1 霍乱",
            )
        ]

        config = {"enabled": False}
        result = check_diagnosis_code_match(homepage_fields, emr_records, config)
        assert result == []

    def test_no_diagnosis_fields(self):
        """Test when homepage has no diagnosis fields."""
        homepage_fields = {
            "姓名": HomepageField(
                field_name="姓名",
                field_value="张三",
            )
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="A00.1 霍乱",
            )
        ]

        config = {"enabled": True}
        result = check_diagnosis_code_match(homepage_fields, emr_records, config)
        assert result == []