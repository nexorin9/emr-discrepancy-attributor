"""CLI main entry point for EMR Discrepancy Attributor.

Usage:
    python -m src.cli.main check --homepage <path> --emr-dir <path>
    python -m src.cli.main list [--patient-id <id>] [--status <status>]
    python -m src.cli.main export --format <format> --output <path>
    python -m src.cli.main serve [--host <host>] [--port <port>]
"""
import sys
from pathlib import Path

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.cli.commands.check import check_command
from src.cli.commands.list_cmd import list_command
from src.cli.commands.export import export_command
from src.cli.commands.serve import serve_command


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """EMR Discrepancy Attributor - 病历差异归因台账

    自动比对病案首页字段与电子病历文书内容，规则引擎标记可疑不一致，
    LLM生成差异可能来源说明，输出归因清单供质控员审核。
    """
    pass


# Register commands
cli.add_command(check_command, name="check")
cli.add_command(list_command, name="list")
cli.add_command(export_command, name="export")
cli.add_command(serve_command, name="serve")


if __name__ == "__main__":
    cli()
