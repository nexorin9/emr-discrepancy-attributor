"""Core rule engine for discrepancy detection.

Orchestrates multiple rule checkers and aggregates results.
"""
from pathlib import Path
from typing import Any

import yaml

from src.models import Discrepancy, DiscrepancyType, EmrRecord, HomepageField

from .rules.surgery_consistency import check_surgery_consistency
from .rules.diagnosis_code_match import check_diagnosis_code_match
from .rules.timeline_conflict import check_timeline_conflict
from .rules.informed_consent import check_informed_consent


class RuleEngine:
    """Main rule engine for detecting discrepancies between homepage and EMR.

    The engine loads rules from YAML configuration and applies each rule
    to detect specific types of discrepancies.
    """

    def __init__(self, config_path: str | Path | None = None):
        """Initialize rule engine.

        Args:
            config_path: Path to rules YAML config. If None, uses default rules.
        """
        self.config = self._load_config(config_path)
        self.rules = self._build_rules_map()

    def _load_config(self, config_path: str | Path | None) -> dict[str, Any]:
        """Load rules configuration from YAML file."""
        if config_path is None:
            return self._default_config()

        config_path = Path(config_path)
        if not config_path.exists():
            return self._default_config()

        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _default_config(self) -> dict[str, Any]:
        """Return default rules configuration."""
        return {
            "rules": {
                "surgery_consistency": {"enabled": True, "strict_mode": False},
                "diagnosis_code_match": {"enabled": True, "strict_code_match": False},
                "timeline_conflict": {"enabled": True},
                "informed_consent": {"enabled": True, "require_emergency_consent": True},
            }
        }

    def _build_rules_map(self) -> dict[str, Any]:
        """Build mapping of rule names to checker functions."""
        return {
            "surgery_consistency": check_surgery_consistency,
            "diagnosis_code_match": check_diagnosis_code_match,
            "timeline_conflict": check_timeline_conflict,
            "informed_consent": check_informed_consent,
        }

    def check(
        self,
        homepage_fields: dict[str, HomepageField],
        emr_records: list[EmrRecord],
    ) -> list[Discrepancy]:
        """Run all enabled rules and return aggregated discrepancies.

        Args:
            homepage_fields: Dict of field name -> HomepageField from 病案首页
            emr_records: List of EMR records from 电子病历

        Returns:
            List of Discrepancy objects sorted by risk level (highest first)
        """
        all_discrepancies: list[Discrepancy] = []
        rules_config = self.config.get("rules", {})

        for rule_name, checker_func in self.rules.items():
            rule_config = rules_config.get(rule_name, {"enabled": True})
            if not rule_config.get("enabled", True):
                continue

            try:
                discrepancies = checker_func(homepage_fields, emr_records, rule_config)
                if discrepancies:
                    all_discrepancies.extend(discrepancies)
            except Exception as e:
                # Log error but continue with other rules
                print(f"Rule {rule_name} failed: {e}")

        # Sort by risk level (CRITICAL > HIGH > MEDIUM > LOW)
        risk_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_discrepancies.sort(
            key=lambda d: risk_order.get(d.risk_level.value, 99)
        )

        return all_discrepancies

    def get_enabled_rules(self) -> list[str]:
        """Return list of enabled rule names."""
        enabled = []
        rules_config = self.config.get("rules", {})
        for name, config in rules_config.items():
            if config.get("enabled", True):
                enabled.append(name)
        return enabled

    def update_rule_config(self, rule_name: str, updates: dict[str, Any]) -> None:
        """Update configuration for a specific rule.

        Args:
            rule_name: Name of the rule to update
            updates: Dict of config values to update
        """
        if "rules" not in self.config:
            self.config["rules"] = {}
        if rule_name not in self.config["rules"]:
            self.config["rules"][rule_name] = {}
        self.config["rules"][rule_name].update(updates)

    def enable_rule(self, rule_name: str) -> None:
        """Enable a rule by name."""
        self.update_rule_config(rule_name, {"enabled": True})

    def disable_rule(self, rule_name: str) -> None:
        """Disable a rule by name."""
        self.update_rule_config(rule_name, {"enabled": False})
