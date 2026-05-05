"""Export command - 导出差异记录."""
import sys
from pathlib import Path

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.storage.repository import DiscrepancyRepository

# Try to import ExcelExporter, but allow fallback to CSV/JSON only
try:
    from src.exporters.excel_exporter import ExcelExporter
    EXCEL_EXPORTER_AVAILABLE = True
except ImportError:
    ExcelExporter = None
    EXCEL_EXPORTER_AVAILABLE = False


@click.command()
@click.option(
    "--output",
    "-o",
    required=True,
    type=click.Path(),
    help="输出文件路径",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["excel", "csv", "json"], case_sensitive=False),
    default="excel",
    help="导出格式",
)
@click.option(
    "--patient-id",
    "-p",
    help="按患者ID筛选导出",
)
@click.option(
    "--status",
    "-s",
    help="按状态筛选导出",
)
@click.option(
    "--discrepancy-type",
    "-t",
    help="按差异类型筛选导出",
)
@click.option(
    "--db-url",
    type=str,
    help="数据库URL，覆盖默认配置",
)
def export_command(
    output,
    format,
    patient_id,
    status,
    discrepancy_type,
    db_url,
):
    """导出差异记录到文件.

    支持 Excel、CSV、JSON 三种格式。
    """
    repo = DiscrepancyRepository(database_url=db_url)
    repo.create_tables()

    # Get records
    records = repo.list_records(
        patient_id=patient_id,
        status=status,
        discrepancy_type=discrepancy_type,
        limit=10000,  # Export all
    )

    if not records:
        click.echo("警告: 未找到匹配的记录，导出空文件")
        records = []

    output_path = Path(output)
    format = format.lower()

    click.echo(f"正在导出 {len(records)} 条记录到 {output_path}...")

    try:
        if format == "excel":
            if not EXCEL_EXPORTER_AVAILABLE:
                click.echo("错误: Excel导出模块尚未实现（Task 10 尚未完成）", err=True)
                click.echo("提示: 请使用 --format csv 或 --format json 导出", err=True)
                sys.exit(1)
            exporter = ExcelExporter(repository=repo)
            exporter.export(records, str(output_path))
        elif format == "csv":
            _export_csv(records, output_path)
        elif format == "json":
            _export_json(records, output_path)

        click.echo(f"导出成功: {output_path}")
    except Exception as e:
        click.echo(f"导出失败: {e}", err=True)
        sys.exit(1)


def _export_csv(records, output_path):
    """Export records to CSV format."""
    import csv

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        # Header
        writer.writerow([
            "患者ID",
            "差异类型",
            "风险等级",
            "状态",
            "首页字段",
            "首页值",
            "病历值",
            "描述",
            "EMR记录ID",
            "检测时间",
            "归因可能原因",
            "归因建议",
            "LLM模型",
            "置信度",
        ])

        for record in records:
            disc = record.discrepancy
            attr = record.attribution

            writer.writerow([
                disc.patient_id,
                disc.discrepancy_type.value,
                disc.risk_level.value,
                record.status,
                disc.homepage_field,
                disc.homepage_value,
                disc.emr_value,
                disc.description,
                disc.emr_record_id or "",
                disc.detected_at.isoformat() if disc.detected_at else "",
                ", ".join(attr.possible_reasons) if attr and attr.possible_reasons else "",
                ", ".join(attr.suggested_investigation) if attr and attr.suggested_investigation else "",
                attr.model_used if attr else "",
                attr.confidence if attr else "",
            ])


def _export_json(records, output_path):
    """Export records to JSON format."""
    import json

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            [r.model_dump() for r in records],
            f,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
