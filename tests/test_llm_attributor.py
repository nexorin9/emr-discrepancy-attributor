"""Tests for LLM attributor."""
import pytest
from unittest.mock import Mock, patch

from src.llm.attributor import LLMAttributor
from src.models import Discrepancy, DiscrepancyType, RiskLevel, AttributionResult


class TestLLMAttributor:
    """Tests for LLMAttributor class."""

    @pytest.fixture
    def mock_client(self):
        """Create a mock LLM client."""
        client = Mock()
        return client

    @pytest.fixture
    def sample_discrepancy(self):
        """Create a sample discrepancy for testing."""
        return Discrepancy(
            patient_id="P001",
            discrepancy_type=DiscrepancyType.SURGERY_NAME_MISMATCH,
            homepage_field="手术名称",
            homepage_value="阑尾切除术",
            emr_value=None,
            risk_level=RiskLevel.MEDIUM,
            description="首页手术「阑尾切除术」在病历文书未见记录",
        )

    def test_generate_attribution_with_mock(self, mock_client, sample_discrepancy):
        """Test attribution generation with mocked LLM response."""
        # Setup mock to return valid JSON
        mock_response = '{"possible_reasons": ["手术名称可能录入错误"], "suggested_investigation": ["检查手术记录"], "confidence": 0.8}'
        mock_client.generate.return_value = mock_response

        attributor = LLMAttributor(client=mock_client)
        result = attributor.generate_attribution(sample_discrepancy)

        assert isinstance(result, AttributionResult)
        assert len(result.possible_reasons) > 0
        assert result.confidence > 0

    def test_generate_attribution_handles_invalid_json(self, mock_client, sample_discrepancy):
        """Test that invalid JSON response is handled gracefully."""
        mock_client.generate.return_value = "This is not valid JSON"
        mock_client.provider = "mock"
        mock_client.model = "mock-model"

        attributor = LLMAttributor(client=mock_client)
        result = attributor.generate_attribution(sample_discrepancy)

        # Should still return a result via fallback
        assert isinstance(result, AttributionResult)
        assert result.confidence == 0.0

    def test_generate_attribution_handles_exception(self, mock_client, sample_discrepancy):
        """Test that exceptions in LLM call are handled gracefully."""
        mock_client.generate.side_effect = Exception("API Error")
        mock_client.provider = "mock"
        mock_client.model = "mock-model"

        attributor = LLMAttributor(client=mock_client)
        result = attributor.generate_attribution(sample_discrepancy)

        assert isinstance(result, AttributionResult)
        assert result.confidence == 0.0
        assert "归因生成失败" in result.possible_reasons[0]

    def test_parse_valid_json(self, mock_client):
        """Test JSON parsing with valid JSON."""
        mock_client.provider = "mock"
        mock_client.model = "mock-model"

        attributor = LLMAttributor(client=mock_client)
        parsed = attributor._parse_response('{"key": "value"}')

        assert parsed == {"key": "value"}

    def test_parse_invalid_json_with_fallback(self, mock_client):
        """Test fallback parsing when JSON is malformed."""
        mock_client.provider = "mock"
        mock_client.model = "mock-model"

        attributor = LLMAttributor(client=mock_client)
        parsed = attributor._parse_response("Plain text response")

        # Should use fallback
        assert isinstance(parsed, dict)

    def test_parse_json_in_text(self, mock_client):
        """Test parsing JSON embedded in text."""
        mock_client.provider = "mock"
        mock_client.model = "mock-model"

        attributor = LLMAttributor(client=mock_client)
        text = 'Here is the result: {"possible_reasons": ["reason"], "confidence": 0.9}'
        parsed = attributor._parse_response(text)

        assert parsed["possible_reasons"] == ["reason"]
        assert parsed["confidence"] == 0.9

    def test_attribution_with_emr_context(self, mock_client, sample_discrepancy):
        """Test attribution generation with EMR context."""
        mock_response = '{"possible_reasons": ["context relevant reason"], "suggested_investigation": ["review notes"], "confidence": 0.85}'
        mock_client.generate.return_value = mock_response

        attributor = LLMAttributor(client=mock_client)
        result = attributor.generate_attribution(
            sample_discrepancy,
            emr_context="术前诊断为阑尾炎，但手术记录未找到"
        )

        assert isinstance(result, AttributionResult)
        # Verify generate was called
        mock_client.generate.assert_called_once()