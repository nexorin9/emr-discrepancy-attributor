"""LLM-based attribution generator for discrepancies."""
import json
import uuid
from datetime import datetime
from typing import Optional

from src.llm.client import LLMClient
from src.llm.prompt_templates import PromptTemplates
from src.models import AttributionResult, Discrepancy


class LLMAttributor:
    """Generates attribution explanations for discrepancies using LLM."""

    def __init__(self, client: Optional[LLMClient] = None):
        """Initialize the attributor.

        Args:
            client: LLM client instance. Creates default if not provided.
        """
        self.client = client or LLMClient()
        self.prompts = PromptTemplates()

    def generate_attribution(
        self,
        discrepancy: Discrepancy,
        emr_context: Optional[str] = None,
    ) -> AttributionResult:
        """Generate attribution for a discrepancy.

        Args:
            discrepancy: The discrepancy to analyze
            emr_context: Additional EMR context (optional)

        Returns:
            AttributionResult with possible reasons and investigation suggestions
        """
        system_prompt = self.prompts.get_system_prompt()
        user_prompt = self.prompts.get_attribution_prompt(
            discrepancy_type=discrepancy.discrepancy_type.value,
            homepage_field=discrepancy.homepage_field,
            homepage_value=str(discrepancy.homepage_value),
            emr_value=str(discrepancy.emr_value),
            patient_id=discrepancy.patient_id,
            emr_context=emr_context,
        )

        try:
            response = self.client.generate(
                prompt=user_prompt,
                system=system_prompt,
                temperature=0.3,
                max_tokens=1024,
            )
            parsed = self._parse_response(response)
            return AttributionResult(
                discrepancy_id=str(uuid.uuid4()),
                possible_reasons=parsed.get("possible_reasons", []),
                suggested_investigation=parsed.get("suggested_investigation", []),
                confidence=parsed.get("confidence", 0.5),
                generated_at=datetime.now(),
                model_used=f"{self.client.provider}/{self.client.model}",
            )
        except Exception as e:
            return AttributionResult(
                discrepancy_id=str(uuid.uuid4()),
                possible_reasons=[f"归因生成失败: {str(e)}"],
                suggested_investigation=["请人工审核此差异"],
                confidence=0.0,
                generated_at=datetime.now(),
                model_used=f"{self.client.provider}/{self.client.model}",
            )

    def _parse_response(self, response: str) -> dict:
        """Parse LLM JSON response safely.

        Args:
            response: Raw LLM response

        Returns:
            Parsed dictionary
        """
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._fallback_parse(response)

    def _fallback_parse(self, response: str) -> dict:
        """Fallback parsing when JSON is not well-formed.

        Args:
            response: Raw response text

        Returns:
            Extracted dictionary (best effort)
        """
        import re

        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return {
            "possible_reasons": [response[:500] if response else "无法解析LLM响应"],
            "suggested_investigation": ["请人工审核此差异"],
            "confidence": 0.0,
        }