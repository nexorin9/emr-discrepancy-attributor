"""Tests for prompt templates."""
import pytest

from src.llm.prompt_templates import PromptTemplates


class TestPromptTemplates:
    """Tests for PromptTemplates class."""

    def test_get_system_prompt(self):
        """Test getting system prompt."""
        prompts = PromptTemplates()
        system = prompts.get_system_prompt()

        assert isinstance(system, str)
        assert len(system) > 0
        # Should contain medical quality control context
        assert "归因" in system or "质控" in system

    def test_get_attribution_prompt(self):
        """Test getting attribution prompt."""
        prompts = PromptTemplates()
        prompt = prompts.get_attribution_prompt(
            discrepancy_type="surgery_name_mismatch",
            homepage_field="手术名称",
            homepage_value="阑尾切除术",
            emr_value=None,
            patient_id="P001",
        )

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        # Should contain the provided information
        assert "P001" in prompt
        assert "手术名称" in prompt
        assert "阑尾切除术" in prompt

    def test_get_attribution_prompt_with_context(self):
        """Test getting attribution prompt with EMR context."""
        prompts = PromptTemplates()
        prompt = prompts.get_attribution_prompt(
            discrepancy_type="diagnosis_code_mismatch",
            homepage_field="主要诊断编码",
            homepage_value="A00.1",
            emr_value="B00.1",
            patient_id="P002",
            emr_context="病历中提到的诊断与首页不一致",
        )

        assert isinstance(prompt, str)
        assert "病历中提到的诊断与首页不一致" in prompt

    def test_system_prompt_consistency(self):
        """Test that system prompt is consistent across calls."""
        prompts = PromptTemplates()
        system1 = prompts.get_system_prompt()
        system2 = prompts.get_system_prompt()

        assert system1 == system2

    def test_attribution_prompt_format(self):
        """Test that attribution prompt contains proper formatting."""
        prompts = PromptTemplates()
        prompt = prompts.get_attribution_prompt(
            discrepancy_type="timeline_conflict",
            homepage_field="入院日期",
            homepage_value="2024-01-15",
            emr_value="2024-01-10",
            patient_id="P003",
        )

        # Should contain structured information
        assert "timeline_conflict" in prompt
        assert "P003" in prompt
        assert "入院日期" in prompt