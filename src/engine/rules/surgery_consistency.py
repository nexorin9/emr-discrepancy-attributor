"""Surgery name consistency rule.

Checks if surgery names in homepage match those mentioned in EMR records.
"""
import re
from typing import Any

from src.models import Discrepancy, DiscrepancyType, EmrRecord, HomepageField, RiskLevel


def normalize_surgery_name(name: str) -> str:
    """Normalize surgery name for comparison."""
    if not name:
        return ""
    # Remove extra spaces, punctuation, and convert to lowercase
    name = re.sub(r'[\s\uff0c\uff0e\u3002\u3001\u2014\u2014]', '', str(name).lower())
    return name


def extract_surgery_names_from_text(text: str) -> list[str]:
    """Extract surgery names from EMR text content."""
    if not text:
        return []
    # Common surgery name patterns
    patterns = [
        r'行[术手術]([^\s\d]{2,10})',
        r'[术手術]([^\s\d]{2,10})术',
        r'进行了?([^\s\d]{2,10})[术手術]',
        r'实施([^\s\d]{2,10})[术手術]',
        r'([^\s\d]{2,10})切除',
        r'([^\s\d]{2,10})根治术',
        r'([^\s\d]{2,10})姑息术',
    ]
    found = []
    for pattern in patterns:
        matches = re.findall(pattern, text)
        found.extend(matches)
    return [normalize_surgery_name(m) for m in found if m]


def check_surgery_consistency(
    homepage_fields: dict[str, HomepageField],
    emr_records: list[EmrRecord],
    config: dict[str, Any],
) -> list[Discrepancy]:
    """Check consistency between homepage surgery fields and EMR records.

    Args:
        homepage_fields: Dict of homepage field name -> HomepageField
        emr_records: List of EMR records
        config: Rule configuration dict

    Returns:
        List of detected discrepancies
    """
    discrepancies = []
    enabled = config.get("enabled", True)
    strict_mode = config.get("strict_mode", False)

    if not enabled:
        return discrepancies

    # Get homepage surgery fields
    surgery_fields = [
        f for f in homepage_fields.values()
        if "手术" in f.field_name or "术式" in f.field_name
    ]

    if not surgery_fields:
        return discrepancies

    # Collect all surgery mentions from EMR
    emr_surgery_names: set[str] = set()
    for record in emr_records:
        names = extract_surgery_names_from_text(record.content)
        emr_surgery_names.update(names)

    # Check each homepage surgery against EMR mentions
    for field in surgery_fields:
        homepage_surgery = normalize_surgery_name(str(field.field_value or ""))
        if not homepage_surgery:
            continue

        # Try to find a match
        match_found = False
        matched_name = None
        for emr_surgery in emr_surgery_names:
            # Exact or substring match
            if homepage_surgery in emr_surgery or emr_surgery in homepage_surgery:
                match_found = True
                matched_name = emr_surgery
                break
            # Partial match with common suffixes/prefixes
            if (homepage_surgery[:-1] == emr_surgery[:-1]) if len(homepage_surgery) > 2 and len(emr_surgery) > 2 else False:
                match_found = True
                matched_name = emr_surgery
                break

        if not match_found:
            # Surgery in homepage but not found in EMR
            risk = RiskLevel.HIGH if strict_mode else RiskLevel.MEDIUM
            discrepancies.append(Discrepancy(
                patient_id=emr_records[0].patient_id if emr_records else "",
                discrepancy_type=DiscrepancyType.SURGERY_NAME_MISMATCH,
                homepage_field=field.field_name,
                homepage_value=field.field_value,
                emr_value=None,
                risk_level=risk,
                description=f"首页手术「{field.field_value}」在病历文书未见记录",
            ))
        elif strict_mode and matched_name and homepage_surgery != matched_name:
            # In strict mode, warn if names don't exactly match
            discrepancies.append(Discrepancy(
                patient_id=emr_records[0].patient_id if emr_records else "",
                discrepancy_type=DiscrepancyType.SURGERY_NAME_MISMATCH,
                homepage_field=field.field_name,
                homepage_value=field.field_value,
                emr_value=matched_name,
                risk_level=RiskLevel.LOW,
                description=f"首页手术「{field.field_value}」与病历记录「{matched_name}」表述不完全一致",
            ))

    return discrepancies
