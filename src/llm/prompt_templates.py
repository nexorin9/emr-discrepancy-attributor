"""Prompt templates for LLM attribution generation."""
from typing import Optional


class PromptTemplates:
    """Collection of prompt templates for discrepancy attribution."""

    @staticmethod
    def get_system_prompt() -> str:
        """Get the system prompt for attribution."""
        return """你是一个医疗质控专家，专注于分析病案首页与电子病历文书之间的差异原因。
你的任务是分析给定的差异信息，并生成可能的归因说明和调查建议。

重要原则：
1. 仅基于提供的信息进行分析，不要凭空猜测
2. 归因说明要符合中国医院实务语境，避免使用西式律政隐喻
3. 建议的调查方向要实际可操作
4. 保持客观中立，不做有罪推定
5. 输出格式为JSON，包含 possible_reasons 和 suggested_investigation 两个字段

归因类别（仅供参照，实际分析须结合具体差异）：
- 数据录入错误：手工录入时的笔误或选择错误
- 系统转换问题：从旧系统迁移数据时的格式丢失或映射错误
- 口径不一致：不同系统/部门对同一概念的定义不同
- 时间差导致的：在某一时间点前的记录与后的记录不一致
- 知情同意缺失：相关操作/手术缺少必要的知情同意书
- 编码映射问题：诊断码/手术码在不同编码体系间转换时的差异
"""

    @staticmethod
    def get_attribution_prompt(
        discrepancy_type: str,
        homepage_field: str,
        homepage_value: str,
        emr_value: str,
        patient_id: str,
        emr_context: Optional[str] = None,
    ) -> str:
        """Generate user prompt for discrepancy attribution.

        Args:
            discrepancy_type: Type of discrepancy
            homepage_field: Homepage field name
            homepage_value: Value from homepage
            emr_value: Value from EMR
            patient_id: Patient ID
            emr_context: Additional EMR context (optional)

        Returns:
            Formatted user prompt
        """
        context_section = f"\n\n电子病历上下文：\n{emr_context}" if emr_context else ""

        return f"""分析以下病案差异：

患者ID：{patient_id}
差异类型：{discrepancy_type}
首页字段：{homepage_field}
首页值：{homepage_value}
病历值：{emr_value}{context_section}

请以JSON格式输出分析结果：
{{
    "possible_reasons": ["原因1", "原因2", ...],
    "suggested_investigation": ["建议1", "建议2", ...],
    "confidence": 0.0-1.0
}}

仅输出JSON，不要有其他内容。"""