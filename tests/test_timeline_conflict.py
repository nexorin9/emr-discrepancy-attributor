"""Tests for timeline conflict detection rule."""
import pytest
from datetime import datetime

from src.engine.rules.timeline_conflict import (
    check_timeline_conflict,
    parse_chinese_date,
    extract_date_field,
    extract_all_dates,
)
from src.models import EmrRecord, HomepageField


class TestParseChineseDate:
    """Tests for Chinese date parsing."""

    def test_parse_standard_format(self):
        """Test parsing standard Chinese date format."""
        result = parse_chinese_date("2024年1月15日")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_parse_iso_format(self):
        """Test parsing ISO format date."""
        result = parse_chinese_date("2024-01-15")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_parse_slash_format(self):
        """Test parsing slash-separated date."""
        result = parse_chinese_date("2024/01/15")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_parse_empty_string(self):
        """Test parsing empty string."""
        result = parse_chinese_date("")
        assert result is None

    def test_parse_invalid_date(self):
        """Test parsing invalid date."""
        result = parse_chinese_date("not a date")
        assert result is None


class TestExtractAllDates:
    """Tests for extracting all dates from text."""

    def test_extract_multiple_dates(self):
        """Test extracting multiple dates from text."""
        text = "入院日期：2024-01-15，手术日期：2024-01-17，出院日期：2024-01-22"
        result = extract_all_dates(text)
        assert len(result) >= 3

    def test_extract_no_dates(self):
        """Test text with no dates."""
        text = "患者一般情况良好，无特殊不适。"
        result = extract_all_dates(text)
        assert len(result) == 0


class TestCheckTimelineConflict:
    """Tests for timeline conflict detection."""

    def test_discharge_before_admission(self):
        """Test detection of discharge date before admission date."""
        homepage_fields = {
            "入院日期": HomepageField(
                field_name="入院日期",
                field_value="2024-01-20",
            ),
            "出院日期": HomepageField(
                field_name="出院日期",
                field_value="2024-01-15",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="2024-01-20 入院，2024-01-15 出院",
            )
        ]

        config = {"enabled": True}
        result = check_timeline_conflict(homepage_fields, emr_records, config)
        # Should detect timeline conflict - either critical for discharge before admission
        # or medium for the date being before admission
        assert len(result) >= 1
        assert result[0].risk_level.value in ["critical", "medium"]

    def test_surgery_outside_window(self):
        """Test detection of surgery date outside expected window."""
        homepage_fields = {
            "入院日期": HomepageField(
                field_name="入院日期",
                field_value="2024-01-15",
            ),
            "出院日期": HomepageField(
                field_name="出院日期",
                field_value="2024-01-22",
            ),
            "手术日期": HomepageField(
                field_name="手术日期",
                field_value="2024-01-10",  # Before admission
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="2024-01-15 入院",
            )
        ]

        config = {"enabled": True}
        result = check_timeline_conflict(homepage_fields, emr_records, config)
        # Should detect timeline conflict
        assert len(result) >= 1

    def test_disabled_rule_returns_empty(self):
        """Test that disabled rule returns empty list."""
        homepage_fields = {
            "入院日期": HomepageField(
                field_name="入院日期",
                field_value="2024-01-20",
            ),
            "出院日期": HomepageField(
                field_name="出院日期",
                field_value="2024-01-15",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="2024-01-20 入院",
            )
        ]

        config = {"enabled": False}
        result = check_timeline_conflict(homepage_fields, emr_records, config)
        assert result == []

    def test_no_date_fields(self):
        """Test when homepage has no date fields."""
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
                content="2024-01-15 患者入院",
            )
        ]

        config = {"enabled": True}
        result = check_timeline_conflict(homepage_fields, emr_records, config)
        assert result == []

    def test_empty_emr_records(self):
        """Test with empty EMR records list."""
        homepage_fields = {
            "入院日期": HomepageField(
                field_name="入院日期",
                field_value="2024-01-15",
            ),
        }

        config = {"enabled": True}
        result = check_timeline_conflict(homepage_fields, [], config)
        assert result == []