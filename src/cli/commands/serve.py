"""Serve command - 启动API服务."""
import sys
from pathlib import Path

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))


@click.command()
@click.option(
    "--host",
    default="127.0.0.1",
    help="服务监听地址",
)
@click.option(
    "--port",
    "-p",
    default=8000,
    help="服务监听端口",
)
@click.option(
    "--reload",
    is_flag=True,
    default=False,
    help="启用热重载（开发模式）",
)
@click.option(
    "--db-url",
    type=str,
    help="数据库URL，覆盖默认配置",
)
def serve_command(host, port, reload, db_url):
    """启动FastAPI服务.

    提供REST API接口供外部系统调用。
    """
    try:
        import uvicorn
    except ImportError:
        click.echo("错误: uvicorn 未安装。请运行: pip install uvicorn", err=True)
        sys.exit(1)

    # Import here to get proper error message
    try:
        from src.api.app import create_app
    except ImportError as e:
        click.echo(f"错误: 无法导入API应用: {e}", err=True)
        click.echo("提示: API模块可能尚未实现或存在导入错误", err=True)
        sys.exit(1)

    # Create app with optional db_url override
    app = create_app(db_url=db_url)

    click.echo("=" * 60)
    click.echo("EMR Discrepancy Attributor - API服务")
    click.echo("=" * 60)
    click.echo(f"监听地址: {host}:{port}")
    click.echo(f"热重载: {'启用' if reload else '禁用'}")
    click.echo(f"数据库: {db_url or '默认配置'}")
    click.echo("-" * 60)
    click.echo("API文档: http://{host}:{port}/docs".format(host=host, port=port))
    click.echo("-" * 60)

    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
    )
