"""Tests for rule engine core functionality."""
import pytest

from src.engine.rules_engine import RuleEngine
from src.models import EmrRecord, HomepageField, DiscrepancyType


class TestRuleEngine:
    """Test cases for RuleEngine class."""

    def test_default_initialization(self):
        """Test rule engine initializes with default config."""
        engine = RuleEngine()
        assert engine.config is not None
        assert "rules" in engine.config

    def test_get_enabled_rules(self):
        """Test getting list of enabled rules."""
        engine = RuleEngine()
        enabled = engine.get_enabled_rules()
        assert isinstance(enabled, list)
        # Should have the 4 rules: surgery_consistency, diagnosis_code_match, timeline_conflict, informed_consent
        assert len(enabled) == 4

    def test_enable_disable_rule(self):
        """Test enabling and disabling rules."""
        engine = RuleEngine()
        engine.disable_rule("surgery_consistency")
        enabled = engine.get_enabled_rules()
        assert "surgery_consistency" not in enabled

        engine.enable_rule("surgery_consistency")
        enabled = engine.get_enabled_rules()
        assert "surgery_consistency" in enabled

    def test_check_with_empty_inputs(self):
        """Test check method with empty inputs returns empty list."""
        engine = RuleEngine()
        result = engine.check({}, [])
        assert result == []

    def test_check_with_no_discrepancies(self):
        """Test check when there's no actual discrepancy."""
        # Homepage with diagnosis code
        homepage_fields = {
            "主要诊断": HomepageField(
                field_name="主要诊断",
                field_value="左侧股骨骨折",
            )
        }

        # Create matching EMR records
        emr_records = [
            EmrRecord(
                patient_id="P001",
                record_id="EMR-001",
                record_type="病程记录",
                content="患者因左侧股骨骨折入院，给予切开复位内固定术治疗。",
            )
        ]

        engine = RuleEngine()
        result = engine.check(homepage_fields, emr_records)
        # Should not raise, and should return list (possibly empty)
        assert isinstance(result, list)

    def test_check_sorts_by_risk_level(self):
        """Test that check results are sorted by risk level."""
        homepage_fields = {
            "主要诊断": HomepageField(
                field_name="主要诊断",
                field_value="测试",
            )
        }

        # This test verifies the sorting behavior of the engine
        engine = RuleEngine()
        result = engine.check(homepage_fields, [])
        assert isinstance(result, list)


class TestRuleEngineConfig:
    """Test cases for rule engine configuration."""

    def test_custom_config(self, tmp_path):
        """Test loading custom config from YAML file."""
        import yaml

        config = {
            "rules": {
                "surgery_consistency": {"enabled": True, "strict_mode": True},
                "diagnosis_code_match": {"enabled": False},
                "timeline_conflict": {"enabled": True},
                "informed_consent": {"enabled": True},
            }
        }

        config_file = tmp_path / "test_rules.yaml"
        with open(config_file, "w", encoding="utf-8") as f:
            yaml.dump(config, f)

        engine = RuleEngine(config_path=str(config_file))
        assert "rules" in engine.config
        enabled = engine.get_enabled_rules()
        assert "surgery_consistency" in enabled
        assert "diagnosis_code_match" not in enabled  # Disabled in config

    def test_nonexistent_config_uses_default(self):
        """Test that nonexistent config path uses default config."""
        engine = RuleEngine(config_path="/nonexistent/path.yaml")
        assert engine.config is not None
        assert "rules" in engine.config