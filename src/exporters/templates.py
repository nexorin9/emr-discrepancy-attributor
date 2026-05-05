"""台账模板格式定义"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ColumnConfig:
    """Excel 列配置"""
    header: str  # 列标题
    key: str  # 数据字典 key
    width: int = 18  # 列宽
    wrap: bool = True  # 是否自动换行


# 台账 Excel 列定义
LEDGER_COLUMNS = [
    ColumnConfig("患者ID", "patient_id", width=12),
    ColumnConfig("差异类型", "discrepancy_type", width=20),
    ColumnConfig("首页字段", "homepage_field", width=15),
    ColumnConfig("首页值", "homepage_value", width=25),
    ColumnConfig("病历值", "emr_value", width=25),
    ColumnConfig("病历记录ID", "emr_record_id", width=15),
    ColumnConfig("风险等级", "risk_level", width=10),
    ColumnConfig("描述", "description", width=35),
    ColumnConfig("检测时间", "detected_at", width=18),
    ColumnConfig("审核状态", "status", width=10),
    ColumnConfig("归因-可能原因", "possible_reasons", width=30),
    ColumnConfig("归因-建议核查", "suggested_investigation", width=30),
    ColumnConfig("归因-置信度", "confidence", width=10),
    ColumnConfig("审核人", "reviewed_by", width=12),
    ColumnConfig("审核时间", "reviewed_at", width=18),
    ColumnConfig("备注", "notes", width=20),
]

# 风险等级颜色映射
RISK_LEVEL_COLORS = {
    "low": "FF00FF00",      # 绿色
    "medium": "FFFFFF00",    # 黄色
    "high": "FFFF9900",     # 橙色
    "critical": "FFFF0000", # 红色
}

# 差异类型显示名称
DISCREPANCY_TYPE_NAMES = {
    "surgery_name_mismatch": "手术名称不一致",
    "diagnosis_code_mismatch": "诊断编码不匹配",
    "timeline_conflict": "时间序矛盾",
    "informed_consent_missing": "知情同意书缺失",
    "primary_diagnosis_inconsistent": "主诊断不一致",
    "medication_record_mismatch": "用药记录不一致",
    "allergy_record_missing": "过敏记录缺失",
    "unknown": "未知",
}
