"""Diagnosis code matching rule.

Checks if diagnosis codes in homepage match those in EMR records.
Supports ICD-10, ICD-9 and custom code systems.
"""
import re
from typing import Any

from src.models import Discrepancy, DiscrepancyType, EmrRecord, HomepageField, RiskLevel


# ICD-10 chapter patterns for validation
ICD10_PATTERNS = [
    r'[A-R]\d{2}(\.\d{1,4})?',  # ICD-10 codes like A00, B20.1
    r'U00-U99',  # ICD-10 provisional codes
]

# ICD-9 patterns
ICD9_PATTERNS = [
    r'E8\d{3}(\.\d{1,2})?',  # ICD-9 E-codes
    r'V\d{2}(\.\d{1,2})?',  # ICD-9 V-codes
    r'\d{3}(\.\d{1,2})?',  # ICD-9 numeric codes
]


def normalize_code(code: str) -> str:
    """Normalize diagnosis code for comparison."""
    if not code:
        return ""
    # Remove spaces, dots (except as separators), and convert to uppercase
    code = str(code).upper().strip()
    code = re.sub(r'[\s\u3000\u00A0]', '', code)
    return code


def extract_codes_from_text(text: str) -> list[tuple[str, str]]:
    """Extract diagnosis codes and their descriptions from EMR text.

    Returns:
        List of (code, description) tuples
    """
    if not text:
        return []

    found = []
    # Pattern for codes with descriptions
    patterns = [
        r'(?:诊断|出院诊断|入院诊断|主要诊断|次要诊断)[：:\s]*([A-Z]\d{2,6}(?:\.\d+)?)[^\w\s]*([^\n\r]{2,20})?',
        r'ICD[-]?(10|9)[：:\s]*([A-Z]\d{2,6}(?:\.\d+)?)',
        r'([A-Z]\d{2,6}(?:\.\d+)?)\s*[\u201c\u201d\u300c\u300d\uff0c\u3001]?\s*([^_\n\d]{2,15})?',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            if len(match) >= 2:
                code = normalize_code(match[0])
                desc = match[1].strip() if match[1] else ""
                if code:
                    found.append((code, desc))

    return found


def is_valid_icd_code(code: str) -> bool:
    """Check if code looks like a valid ICD code."""
    code = normalize_code(code)
    for pattern in ICD10_PATTERNS + ICD9_PATTERNS:
        if re.match(pattern, code):
            return True
    return False


def check_diagnosis_code_match(
    homepage_fields: dict[str, HomepageField],
    emr_records: list[EmrRecord],
    config: dict[str, Any],
) -> list[Discrepancy]:
    """Check consistency between homepage diagnosis codes and EMR records.

    Args:
        homepage_fields: Dict of homepage field name -> HomepageField
        emr_records: List of EMR records
        config: Rule configuration dict

    Returns:
        List of detected discrepancies
    """
    discrepancies = []
    enabled = config.get("enabled", True)
    strict_code_match = config.get("strict_code_match", False)

    if not enabled:
        return discrepancies

    # Get homepage diagnosis code fields
    diagnosis_fields = [
        f for f in homepage_fields.values()
        if any(kw in f.field_name for kw in ["诊断", "诊断编码", "ICD", "出院诊断", "入院诊断"])
    ]

    if not diagnosis_fields:
        return discrepancies

    # Collect all diagnosis codes from EMR
    emr_codes: dict[str, str] = {}  # code -> description
    for record in emr_records:
        codes = extract_codes_from_text(record.content)
        for code, desc in codes:
            if is_valid_icd_code(code):
                emr_codes[code] = desc

    patient_id = emr_records[0].patient_id if emr_records else ""

    for field in diagnosis_fields:
        homepage_code = normalize_code(str(field.field_value or ""))
        if not homepage_code:
            continue

        # Try exact match first
        if homepage_code in emr_codes:
            continue

        # Try with/without decimal point
        without_decimal = homepage_code.replace(".", "")
        found_similar = False
        matched_emr_code = None
        for emr_code in emr_codes:
            emr_without_decimal = emr_code.replace(".", "")
            if without_decimal == emr_without_decimal:
                found_similar = True
                matched_emr_code = emr_code
                break

        if not found_similar and strict_code_match:
            # Code not found at all
            discrepancies.append(Discrepancy(
                patient_id=patient_id,
                discrepancy_type=DiscrepancyType.DIAGNOSIS_CODE_MISMATCH,
                homepage_field=field.field_name,
                homepage_value=field.field_value,
                emr_value=None,
                risk_level=RiskLevel.HIGH,
                description=f"首页诊断编码「{field.field_value}」在病历文书中未找到匹配",
            ))
        elif found_similar and strict_code_match:
            # Code found but different format
            discrepancies.append(Discrepancy(
                patient_id=patient_id,
                discrepancy_type=DiscrepancyType.DIAGNOSIS_CODE_MISMATCH,
                homepage_field=field.field_name,
                homepage_value=field.field_value,
                emr_value=matched_emr_code,
                risk_level=RiskLevel.MEDIUM,
                description=f"首页诊断编码「{field.field_value}」与病历编码「{matched_emr_code}」格式不一致",
            ))

    return discrepancies
