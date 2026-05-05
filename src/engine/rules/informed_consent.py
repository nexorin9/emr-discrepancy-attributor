"""Informed consent association rule.

Checks if procedures that typically require informed consent have
corresponding consent documents in the EMR records.
"""
import re
from typing import Any

from src.models import Discrepancy, DiscrepancyType, EmrRecord, HomepageField, RiskLevel


# Procedures that typically require informed consent
CONSENT_REQUIRED_PROCEDURES = [
    "手术", "麻醉", "侵入性操作", "穿刺", "活检", "内镜",
    "造影", "介入", "放疗", "化疗", "输血", "特殊检查",
]

# Consent document type keywords in EMR
CONSENT_DOC_KEYWORDS = [
    "知情同意", "同意书", "授权委托", "告知书",
    "手术同意", "麻醉同意", "特殊检查同意",
]


def check_informed_consent(
    homepage_fields: dict[str, HomepageField],
    emr_records: list[EmrRecord],
    config: dict[str, Any],
) -> list[Discrepancy]:
    """Check if procedures requiring informed consent have corresponding documents.

    Args:
        homepage_fields: Dict of homepage field name -> HomepageField
        emr_records: List of EMR records
        config: Rule configuration dict

    Returns:
        List of detected discrepancies
    """
    discrepancies = []
    enabled = config.get("enabled", True)
    require_emergency_consent = config.get("require_emergency_consent", True)

    if not enabled:
        return discrepancies

    patient_id = emr_records[0].patient_id if emr_records else ""

    # Find procedures in homepage that require consent
    procedures_requiring_consent: list[str] = []

    for field in homepage_fields.values():
        field_value = str(field.field_value or "")
        field_name = field.field_name

        # Check surgery/procedure fields
        if any(kw in field_name for kw in ["手术", "操作", "治疗"]):
            if field_value and len(field_value) >= 2:
                procedures_requiring_consent.append(field_value)

        # Check specific procedure indicators
        for proc in CONSENT_REQUIRED_PROCEDURES:
            if proc in field_value and field_value not in procedures_requiring_consent:
                procedures_requiring_consent.append(field_value)

    if not procedures_requiring_consent:
        return discrepancies

    # Check if EMR contains consent documents
    has_consent_doc = False
    consent_doc_types: set[str] = set()
    emr_content_all = "\n".join(r.content for r in emr_records)

    for keyword in CONSENT_DOC_KEYWORDS:
        if keyword in emr_content_all:
            has_consent_doc = True
            consent_doc_types.add(keyword)

    # Also check record types
    for record in emr_records:
        for keyword in CONSENT_DOC_KEYWORDS:
            if keyword in (record.record_type or ""):
                has_consent_doc = True
                consent_doc_types.add(keyword)

    # Report missing consent for procedures
    if not has_consent_doc and procedures_requiring_consent:
        # Determine risk based on procedure type
        high_risk_procedures = {"手术", "麻醉", "介入", "放疗", "化疗", "输血"}
        procedure_text = "、".join(procedures_requiring_consent[:3])

        risk = RiskLevel.HIGH
        for proc in high_risk_procedures:
            if proc in procedure_text:
                risk = RiskLevel.CRITICAL
                break

        discrepancies.append(Discrepancy(
            patient_id=patient_id,
            discrepancy_type=DiscrepancyType.INFORMED_CONSENT_MISSING,
            homepage_field="手术/操作",
            homepage_value=procedure_text,
            emr_value=None,
            risk_level=risk,
            description=f"存在需知情同意的操作（{procedure_text}），但病历中未找到知情同意文书",
        ))
    elif has_consent_doc:
        # Verify consent document type matches procedure
        procedure_text = "、".join(procedures_requiring_consent[:2])

        # Check if surgery consent present for surgery
        if any(p in procedure_text for p in ["手术"]) and "手术同意" not in consent_doc_types:
            discrepancies.append(Discrepancy(
                patient_id=patient_id,
                discrepancy_type=DiscrepancyType.INFORMED_CONSENT_MISSING,
                homepage_field="手术知情同意",
                homepage_value=procedure_text,
                emr_value="、".join(consent_doc_types) if consent_doc_types else None,
                risk_level=RiskLevel.MEDIUM,
                description="存在手术操作，但仅有通用知情同意，未见手术专项知情同意",
            ))

        # Check if anesthesia consent present for surgery
        if any(p in procedure_text for p in ["手术"]) and "麻醉同意" not in consent_doc_types:
            # Only warn if anesthesia is mentioned or surgery is major
            if any(kw in emr_content_all for kw in ["全麻", "椎管内麻醉", "全身麻醉"]):
                discrepancies.append(Discrepancy(
                    patient_id=patient_id,
                    discrepancy_type=DiscrepancyType.INFORMED_CONSENT_MISSING,
                    homepage_field="麻醉知情同意",
                    homepage_value=procedure_text,
                    emr_value="、".join(consent_doc_types) if consent_doc_types else None,
                    risk_level=RiskLevel.MEDIUM,
                    description="病历提及麻醉方式，但未见麻醉专项知情同意文书",
                ))

    return discrepancies
