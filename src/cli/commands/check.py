"""Check command - 执行病历差异核验."""
import json
import sys
from pathlib import Path

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.adapters.homepage_adapter import HomepageAdapter
from src.adapters.emr_adapter import EmrAdapter
from src.engine.rules_engine import RuleEngine
from src.storage.repository import DiscrepancyRepository
from src.models import DiscrepancyRecord, HomepageField


@click.command()
@click.option(
    "--homepage",
    "-h",
    required=True,
    type=click.Path(exists=True),
    help="病案首页 Excel/CSV 文件路径",
)
@click.option(
    "--emr-dir",
    "-e",
    required=True,
    type=click.Path(exists=True, file_okay=False, dir_okay=True),
    help="电子病历文件目录",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="输出文件路径（JSON格式），不指定则输出到控制台",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["json", "text"], case_sensitive=False),
    default="text",
    help="输出格式",
)
@click.option(
    "--patient-id",
    "-p",
    help="指定患者ID进行核验（不指定则处理首页中所有患者）",
)
@click.option(
    "--rules-config",
    "-c",
    type=click.Path(exists=True),
    help="规则配置文件路径",
)
@click.option(
    "--no-llm",
    is_flag=True,
    default=False,
    help="跳过LLM归因生成，仅进行规则检测",
)
@click.option(
    "--db-url",
    type=str,
    help="数据库URL，覆盖默认配置",
)
def check_command(
    homepage,
    emr_dir,
    output,
    format,
    patient_id,
    rules_config,
    no_llm,
    db_url,
):
    """执行病历差异核验.

    比对病案首页与电子病历文书，检测并记录差异。
    """
    click.echo("=" * 60)
    click.echo("病历差异归因台账 - 核验任务")
    click.echo("=" * 60)

    # Initialize components
    homepage_adapter = HomepageAdapter()
    emr_adapter = EmrAdapter()
    rules_engine = RuleEngine(config_path=rules_config)
    repo = DiscrepancyRepository(database_url=db_url)

    # Ensure tables exist
    repo.create_tables()

    # Load homepage data
    click.echo(f"\n[1/4] 加载病案首页: {homepage}")
    try:
        homepage_data = homepage_adapter.load(homepage)
        click.echo(f"      加载完成，共 {len(homepage_data)} 个患者的记录")
    except Exception as e:
        click.echo(f"      错误: 加载病案首页失败: {e}", err=True)
        sys.exit(1)

    # Filter by patient_id if specified
    if patient_id:
        if patient_id not in homepage_data:
            click.echo(f"错误: 未找到患者ID {patient_id}", err=True)
            sys.exit(1)
        homepage_data = {patient_id: homepage_data[patient_id]}
        click.echo(f"      已过滤至患者 {patient_id}")

    # Load EMR data
    click.echo(f"\n[2/4] 加载电子病历: {emr_dir}")
    try:
        emr_adapter.load_directory(emr_dir)
        emr_records_by_patient = emr_adapter.records
        total_emr = sum(len(records) for records in emr_records_by_patient.values())
        click.echo(f"      加载完成，共 {len(emr_records_by_patient)} 个患者的 {total_emr} 条记录")
    except Exception as e:
        click.echo(f"      错误: 加载电子病历失败: {e}", err=True)
        sys.exit(1)

    # Run discrepancy detection
    click.echo("\n[3/4] 执行差异检测...")
    all_records = []
    enabled_rules = rules_engine.get_enabled_rules()
    click.echo(f"      启用的规则: {', '.join(enabled_rules) if enabled_rules else '无'}")

    for hp_patient_id, hp_fields in homepage_data.items():
        emr_records = emr_records_by_patient.get(hp_patient_id, [])

        if not emr_records:
            click.echo(f"      警告: 患者 {hp_patient_id} 无对应电子病历记录")
            continue

        # Convert list of HomepageField to dict for rule engine
        hp_fields_dict = {f.field_name: f for f in hp_fields}

        # Run rule engine
        discrepancies = rules_engine.check(hp_fields_dict, emr_records)

        # Save each discrepancy
        for disc in discrepancies:
            record = DiscrepancyRecord(discrepancy=disc)
            record_id = repo.save_record(record)
            all_records.append(record)

    click.echo(f"      检测完成，发现 {len(all_records)} 条差异记录")

    # Save to database and output
    click.echo("\n[4/4] 保存结果...")
    if output:
        output_path = Path(output)
        with open(output_path, "w", encoding="utf-8") as f:
            if format == "json":
                json.dump(
                    [r.model_dump() for r in all_records],
                    f,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            else:
                # Text format
                for record in all_records:
                    f.write(f"{'=' * 40}\n")
                    f.write(f"患者ID: {record.discrepancy.patient_id}\n")
                    f.write(f"差异类型: {record.discrepancy.discrepancy_type.value}\n")
                    f.write(f"风险等级: {record.discrepancy.risk_level.value}\n")
                    f.write(f"首页字段: {record.discrepancy.homepage_field}\n")
                    f.write(f"首页值: {record.discrepancy.homepage_value}\n")
                    f.write(f"病历值: {record.discrepancy.emr_value}\n")
                    f.write(f"描述: {record.discrepancy.description}\n")
                    f.write("\n")
        click.echo(f"      结果已保存至: {output_path}")

    # Console output
    if format == "text" or not output:
        _print_results(all_records)

    click.echo("\n核验任务完成!")
    return


def _print_results(records: list[DiscrepancyRecord]):
    """Print results to console in text format."""
    if not records:
        click.echo("  未发现差异")
        return

    click.echo(f"\n差异列表（共 {len(records)} 条）:")
    click.echo("-" * 80)

    for i, record in enumerate(records, 1):
        disc = record.discrepancy
        risk_emoji = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢",
        }.get(disc.risk_level.value, "⚪")

        click.echo(f"\n{i}. {risk_emoji} [{disc.risk_level.value.upper()}] {disc.discrepancy_type.value}")
        click.echo(f"   患者ID: {disc.patient_id}")
        click.echo(f"   首页字段: {disc.homepage_field}")
        click.echo(f"   首页值: {disc.homepage_value}")
        click.echo(f"   病历值: {disc.emr_value}")
        click.echo(f"   描述: {disc.description}")
