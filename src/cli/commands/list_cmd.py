"""List command - 查询差异记录列表."""
import json
import sys
from pathlib import Path

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.storage.repository import DiscrepancyRepository
from src.models import DiscrepancyType, RiskLevel


@click.command(name="list")
@click.option(
    "--patient-id",
    "-p",
    help="按患者ID筛选",
)
@click.option(
    "--status",
    "-s",
    type=click.Choice(["pending", "reviewed", "confirmed", "resolved"], case_sensitive=False),
    help="按状态筛选",
)
@click.option(
    "--type",
    "-t",
    "discrepancy_type",
    type=click.Choice([t.value for t in DiscrepancyType], case_sensitive=False),
    help="按差异类型筛选",
)
@click.option(
    "--risk",
    "-r",
    "risk_level",
    type=click.Choice([r.value for r in RiskLevel], case_sensitive=False),
    help="按风险等级筛选",
)
@click.option(
    "--limit",
    "-l",
    default=100,
    help="返回记录数量上限",
)
@click.option(
    "--offset",
    "-o",
    default=0,
    help="分页偏移量",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["table", "json", "csv"], case_sensitive=False),
    default="table",
    help="输出格式",
)
@click.option(
    "--db-url",
    type=str,
    help="数据库URL，覆盖默认配置",
)
def list_command(
    patient_id,
    status,
    discrepancy_type,
    risk_level,
    limit,
    offset,
    format,
    db_url,
):
    """查询差异记录列表.

    支持按患者ID、状态、类型、风险等级筛选。
    """
    repo = DiscrepancyRepository(database_url=db_url)
    repo.create_tables()

    # Get records
    records = repo.list_records(
        patient_id=patient_id,
        status=status,
        discrepancy_type=discrepancy_type,
        limit=limit,
        offset=offset,
    )

    # Get total count for pagination info
    total = repo.count_records(
        patient_id=patient_id,
        status=status,
        discrepancy_type=discrepancy_type,
    )

    if format == "json":
        output = json.dumps(
            [r.model_dump() for r in records],
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        click.echo(output)
    elif format == "csv":
        _print_csv(records)
    else:
        _print_table(records, total, offset, limit)


def _print_table(records, total, offset, limit):
    """Print records in table format."""
    if not records:
        click.echo("未找到匹配的记录")
        return

    # Header
    click.echo(f"\n差异记录列表 (显示 {offset + 1}-{min(offset + len(records), total)} / 共 {total} 条)")
    click.echo("-" * 100)
    click.echo(f"{'ID':<8} {'患者ID':<12} {'类型':<25} {'风险':<8} {'状态':<10} {'首页字段':<15}")
    click.echo("-" * 100)

    for record in records:
        disc = record.discrepancy
        # Truncate long values
        type_str = disc.discrepancy_type.value[:23]
        field_str = disc.homepage_field[:13]

        click.echo(
            f"{disc.patient_id[:8]:<8} "
            f"{disc.patient_id[:12]:<12} "
            f"{type_str:<25} "
            f"{disc.risk_level.value:<8} "
            f"{record.status:<10} "
            f"{field_str:<15}"
        )

    click.echo("-" * 100)


def _print_csv(records):
    """Print records in CSV format."""
    click.echo("patient_id,discrepancy_type,risk_level,status,homepage_field,homepage_value,emr_value,description")
    for record in records:
        disc = record.discrepancy
        # Escape values with commas or quotes
        def escape(val):
            val = str(val) if val is not None else ""
            if "," in val or '"' in val:
                return '"' + val.replace('"', '""') + '"'
            return val

        click.echo(
            f"{escape(disc.patient_id)},"
            f"{escape(disc.discrepancy_type.value)},"
            f"{escape(disc.risk_level.value)},"
            f"{escape(record.status)},"
            f"{escape(disc.homepage_field)},"
            f"{escape(disc.homepage_value)},"
            f"{escape(disc.emr_value)},"
            f"{escape(disc.description)}"
        )
