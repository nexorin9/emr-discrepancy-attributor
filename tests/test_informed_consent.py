"""Tests for informed consent rule."""
import pytest

from src.engine.rules.informed_consent import (
    check_informed_consent,
    CONSENT_REQUIRED_PROCEDURES,
    CONSENT_DOC_KEYWORDS,
)
from src.models import EmrRecord, HomepageField, RiskLevel


class TestCheckInformedConsent:
    """Tests for informed consent checking."""

    def test_procedure_without_consent(self):
        """Test when procedure requires consent but no consent found."""
        homepage_fields = {
            "手术名称": HomepageField(
                field_name="手术名称",
                field_value="胃癌根治术",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="患者行胃癌根治术，手术顺利。",
            )
        ]

        config = {"enabled": True, "require_emergency_consent": True}
        result = check_informed_consent(homepage_fields, emr_records, config)
        # Should detect missing consent
        assert len(result) >= 1
        assert result[0].risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]

    def test_procedure_with_consent(self):
        """Test when procedure has corresponding consent document."""
        homepage_fields = {
            "手术名称": HomepageField(
                field_name="手术名称",
                field_value="阑尾切除术",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="手术记录",
                content="行阑尾切除术，手术顺利。",
            ),
            EmrRecord(
                patient_id="P001",
                record_id="EMR-002",
                record_type="知情同意",
                content="手术知情同意书：患者及家属同意行阑尾切除术。",
            ),
        ]

        config = {"enabled": True, "require_emergency_consent": True}
        result = check_informed_consent(homepage_fields, emr_records, config)
        # Should not detect discrepancy (consent found)
        # Note: Could still detect medium risk if specific consent type mismatch
        assert result == [] or all(
            d.risk_level != RiskLevel.CRITICAL for d in result
        )

    def test_disabled_rule(self):
        """Test that disabled rule returns empty list."""
        homepage_fields = {
            "手术名称": HomepageField(
                field_name="手术名称",
                field_value="手术",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="手术顺利。",
            )
        ]

        config = {"enabled": False}
        result = check_informed_consent(homepage_fields, [], config)
        assert result == []

    def test_no_procedure_fields(self):
        """Test when homepage has no procedure fields."""
        homepage_fields = {
            "诊断": HomepageField(
                field_name="诊断",
                field_value="肺炎",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="患者诊断为肺炎。",
            )
        ]

        config = {"enabled": True}
        result = check_informed_consent(homepage_fields, emr_records, config)
        assert result == []

    def test_empty_emr_records(self):
        """Test with empty EMR records list."""
        homepage_fields = {
            "手术名称": HomepageField(
                field_name="手术名称",
                field_value="手术",
            ),
        }

        config = {"enabled": True}
        result = check_informed_consent(homepage_fields, [], config)
        assert len(result) >= 1  # Should flag missing consent

    def test_high_risk_procedures_flagged(self):
        """Test that high-risk procedures are flagged as critical."""
        homepage_fields = {
            "手术名称": HomepageField(
                field_name="手术名称",
                field_value="介入治疗",
            ),
        }

        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="患者行介入治疗。",
            )
        ]

        config = {"enabled": True, "require_emergency_consent": True}
        result = check_informed_consent(homepage_fields, emr_records, config)
        assert len(result) >= 1
        #介入 should be CRITICAL
        assert result[0].risk_level == RiskLevel.CRITICAL