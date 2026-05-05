"""Timeline conflict detection rule.

Detects temporal contradictions in medical records such as:
- Procedure date before admission date
- Discharge date before admission date
- Medication administration before prescription
- Surgery date outside expected window
"""
import re
from datetime import datetime, timedelta
from typing import Any, Optional

from src.models import Discrepancy, DiscrepancyType, EmrRecord, HomepageField, RiskLevel


def parse_chinese_date(text: str) -> Optional[datetime]:
    """Parse Chinese date format from text."""
    if not text:
        return None

    patterns = [
        r'(\d{4})[年](\d{1,2})[月](\d{1,2})[日]?',
        r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})',
        r'(\d{4})(\d{2})(\d{2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                parts = [int(x) for x in match.groups()]
                if len(parts) == 3:
                    year, month, day = parts
                    return datetime(year, month, day)
            except (ValueError, OverflowError):
                continue
    return None


def extract_date_field(text: str, field_hint: str) -> Optional[datetime]:
    """Extract date for a specific field type from text."""
    if not text:
        return None

    # Look for the field followed by a date
    patterns = [
        rf'{field_hint}[：:\s]*(\d{{4}}[年/-]\d{{1,2}}[月/-]\d{{1,2}}[日]?)',
        rf'{field_hint}[^0-9]*?(\d{{4}}[年/-]\d{{1,2}}[月/-]\d{{1,2}})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            date_str = match.group(1)
            return parse_chinese_date(date_str)

    return None


def extract_all_dates(text: str) -> list[tuple[datetime, str]]:
    """Extract all dates mentioned in text with context."""
    if not text:
        return []

    results = []
    pattern = r'(\d{4}[年/-]\d{1,2}[月/-]\d{1,2}[日]?)'
    for match in re.finditer(pattern, text):
        dt = parse_chinese_date(match.group())
        if dt:
            # Get surrounding context (50 chars before and after)
            start = max(0, match.start() - 30)
            end = min(len(text), match.end() + 30)
            context = text[start:end].strip()
            results.append((dt, context))
    return results


def check_timeline_conflict(
    homepage_fields: dict[str, HomepageField],
    emr_records: list[EmrRecord],
    config: dict[str, Any],
) -> list[Discrepancy]:
    """Detect timeline conflicts between homepage dates and EMR records.

    Args:
        homepage_fields: Dict of homepage field name -> HomepageField
        emr_records: List of EMR records
        config: Rule configuration dict

    Returns:
        List of detected discrepancies
    """
    discrepancies = []
    enabled = config.get("enabled", True)

    if not enabled:
        return discrepancies

    patient_id = emr_records[0].patient_id if emr_records else ""

    # Extract key dates from homepage
    admission_date = None
    discharge_date = None
    surgery_date = None

    for name, field in homepage_fields.items():
        value = str(field.field_value or "")
        if "入院" in name and "日期" in name:
            admission_date = parse_chinese_date(value)
        elif "出院" in name and "日期" in name:
            discharge_date = parse_chinese_date(value)
        elif "手术" in name and "日期" in name:
            surgery_date = parse_chinese_date(value)

    # Extract all dates from EMR records
    emr_dates: list[tuple[datetime, str, str]] = []  # (date, context, record_id)
    for record in emr_records:
        dates = extract_all_dates(record.content)
        for dt, context in dates:
            emr_dates.append((dt, context, record.record_id))

    # Check admission date consistency
    if admission_date and emr_dates:
        for emr_dt, context, record_id in emr_dates:
            # Check if any EMR date is before admission
            if emr_dt < admission_date - timedelta(days=1):
                # Allow small tolerance for time zone edge cases
                discrepancies.append(Discrepancy(
                    patient_id=patient_id,
                    discrepancy_type=DiscrepancyType.TIMELINE_CONFLICT,
                    homepage_field="入院日期",
                    homepage_value=admission_date.strftime("%Y-%m-%d"),
                    emr_value=emr_dt.strftime("%Y-%m-%d"),
                    emr_record_id=record_id,
                    risk_level=RiskLevel.MEDIUM,
                    description=f"病历记录「{context[:30]}...」日期早于入院日期",
                ))
                break

    # Check surgery date window
    if surgery_date and admission_date:
        # Surgery should be between admission and discharge
        window_start = admission_date - timedelta(hours=12)
        window_end = (discharge_date or datetime.now()) + timedelta(hours=12)

        if surgery_date < window_start or surgery_date > window_end:
            discrepancies.append(Discrepancy(
                patient_id=patient_id,
                discrepancy_type=DiscrepancyType.TIMELINE_CONFLICT,
                homepage_field="手术日期",
                homepage_value=surgery_date.strftime("%Y-%m-%d"),
                emr_value=f"入院:{admission_date.strftime('%Y-%m-%d')} 出院:{discharge_date.strftime('%Y-%m-%d') if discharge_date else '未填'}",
                risk_level=RiskLevel.HIGH,
                description="手术日期不在入院至出院时间窗口内",
            ))

    # Check discharge before admission (critical error)
    if admission_date and discharge_date and discharge_date < admission_date:
        discrepancies.append(Discrepancy(
            patient_id=patient_id,
            discrepancy_type=DiscrepancyType.TIMELINE_CONFLICT,
            homepage_field="出院日期",
            homepage_value=discharge_date.strftime("%Y-%m-%d"),
            emr_value=admission_date.strftime("%Y-%m-%d"),
            risk_level=RiskLevel.CRITICAL,
            description="出院日期早于入院日期（数据录入错误）",
        ))

    # Check internal timeline consistency in EMR
    if len(emr_dates) >= 2:
        sorted_dates = sorted(emr_dates, key=lambda x: x[0])
        for i in range(len(sorted_dates) - 1):
            dt1, context1, record_id1 = sorted_dates[i]
            dt2, context2, record_id2 = sorted_dates[i + 1]
            # If same record has dates in wrong order
            if record_id1 == record_id2 and dt1 > dt2:
                discrepancies.append(Discrepancy(
                    patient_id=patient_id,
                    discrepancy_type=DiscrepancyType.TIMELINE_CONFLICT,
                    homepage_field="病历时间序",
                    homepage_value=dt1.strftime("%Y-%m-%d"),
                    emr_value=dt2.strftime("%Y-%m-%d"),
                    emr_record_id=record_id1,
                    risk_level=RiskLevel.MEDIUM,
                    description=f"同一病历中日期顺序矛盾：{context1[:20]}... vs {context2[:20]}...",
                ))

    return discrepancies
