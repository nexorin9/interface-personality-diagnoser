"""CLI 命令实现"""

import click
import sys
from pathlib import Path
from typing import Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.parser.parser_factory import ParserFactory
from src.diagnostics.diagnosis_engine import DiagnosisEngine
from src.data_simulator.simulator import InterfaceSimulator
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint


console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """接口人格诊断器 - 医院信息系统接口消息分析工具

    自动分析 HIS/LIS/RIS/PACS 等系统间接口报文的时间戳、语言标记、数据结构一致性，
    生成「接口性格诊断报告」，识别夜间高峰期的人格分裂现象，输出责任排查顺序供信息科参考。
    """
    pass


@cli.group()
def diagnose():
    """诊断接口命令组"""
    pass


@diagnose.command('single')
@click.argument('interface_id', default='UNKNOWN')
@click.option('--file', '-f', type=click.Path(exists=True), required=True, help='接口日志文件路径')
@click.option('--format', '-t', type=click.Choice(['HL7', 'JSON', 'XML', 'AUTO']), default='AUTO', help='消息格式')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
def diagnose_single(interface_id: str, file: str, format: str, verbose: bool):
    """诊断单个接口文件

    使用示例:
      python -m src.cli.commands diagnose single HIS --file data/logs/his.log
    """
    console.print(f"[cyan]读取文件: {file}[/cyan]")
    messages = _load_messages_from_file(file, format)

    if not messages:
        console.print("[red]错误: 无法加载消息[/red]")
        return

    engine = DiagnosisEngine()
    result = engine.diagnose_interface(interface_id, messages)

    _display_diagnosis_result(result, verbose)


@diagnose.command('batch')
@click.option('--input-dir', '-i', type=click.Path(exists=True), required=True, help='接口日志目录')
@click.option('--pattern', '-p', default='*', help='文件匹配模式')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
def diagnose_batch(input_dir: str, pattern: str, verbose: bool):
    """批量诊断目录下所有接口日志

    使用示例:
      python -m src.cli.commands diagnose batch --input-dir data/logs
    """
    console.print(f"[cyan]批量诊断目录: {input_dir}[/cyan]")

    input_path = Path(input_dir)
    files = list(input_path.glob(pattern))

    if not files:
        console.print("[yellow]未找到匹配的文件[/yellow]")
        return

    console.print(f"[cyan]找到 {len(files)} 个文件[/cyan]")

    engine = DiagnosisEngine()
    results = []

    for file in files:
        if file.is_file():
            interface_id = file.stem
            messages = _load_messages_from_file(str(file), 'AUTO')
            if messages:
                result = engine.diagnose_interface(interface_id, messages)
                results.append(result)
                console.print(f"  [green]✓[/green] {interface_id}: {result.total_anomalies} 异常, 分数 {result.anomaly_score:.2f}")

    # 显示汇总表格
    if results:
        table = Table(title="批量诊断结果汇总")
        table.add_column("接口", style="cyan")
        table.add_column("总异常", style="yellow")
        table.add_column("异常分数", style="red")
        table.add_column("严重度", style="magenta")

        for r in results:
            table.add_row(
                r.interface_id,
                str(r.total_anomalies),
                f"{r.anomaly_score:.2f}",
                _score_to_severity(r.anomaly_score)
            )

        console.print(table)


@diagnose.command('cross')
@click.option('--input-dir', '-i', type=click.Path(exists=True), required=True, help='接口日志目录')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
def diagnose_cross(input_dir: str, verbose: bool):
    """诊断跨接口人格分裂

    使用示例:
      python -m src.cli.commands diagnose cross --input-dir data/logs
    """
    console.print(f"[cyan]跨接口人格分裂诊断: {input_dir}[/cyan]")

    input_path = Path(input_dir)
    files = list(input_path.glob('*'))

    interfaces = {}
    for file in files:
        if file.is_file():
            interface_id = file.stem
            messages = _load_messages_from_file(str(file), 'AUTO')
            if messages:
                interfaces[interface_id] = messages

    if not interfaces:
        console.print("[red]错误: 未找到有效的接口日志文件[/red]")
        return

    engine = DiagnosisEngine()
    cross_result = engine.diagnose_cross_interface(interfaces)

    _display_cross_diagnosis_result(cross_result, verbose)


def _display_cross_diagnosis_result(result, verbose: bool):
    """显示跨接口诊断结果"""
    console.print(Panel.fit(
        f"[bold cyan]跨接口人格分裂诊断结果[/bold cyan]\n\n"
        f"总接口数: {result.total_interfaces}\n"
        f"异常接口: {result.interfaces_with_anomalies}\n"
        f"跨接口异常: {len(result.cross_interface_anomalies)}\n"
        f"人格切换: {len(result.personality_shifts)} 次"
    ))

    # 显示跨接口异常
    if result.cross_interface_anomalies:
        console.print("\n[bold yellow]跨接口异常:[/bold yellow]")
        for anomaly in result.cross_interface_anomalies:
            console.print(f"  • {anomaly.get('description', '')}")
            console.print(f"    受影响接口: {', '.join(anomaly.get('affected_interfaces', []))}")

    # 显示人格切换
    if result.personality_shifts:
        console.print("\n[bold yellow]人格切换事件:[/bold yellow]")
        for shift in result.personality_shifts[:5]:
            console.print(f"  • {shift.get('description', '')}")

    # 显示可疑方
    if result.suspected_culprits:
        table = Table(title="责任排查顺序")
        table.add_column("排名", style="cyan")
        table.add_column("系统", style="yellow")
        table.add_column("严重度", style="red")
        table.add_column("出现次数", style="magenta")

        for i, suspect in enumerate(result.suspected_culprits[:5], 1):
            table.add_row(
                str(i),
                suspect.get('system', 'UNKNOWN'),
                f"{suspect.get('severity', 0):.2f}",
                str(suspect.get('occurrences', 0))
            )

        console.print(table)

    # 显示建议
    if result.recommendations:
        console.print("\n[bold]建议:[/bold]")
        for rec in result.recommendations:
            console.print(f"  • {rec}")


@cli.command()
@click.argument('interface_id', default='UNKNOWN')
@click.option('--file', '-f', type=click.Path(exists=True), help='接口日志文件路径')
@click.option('--format', '-t', type=click.Choice(['HL7', 'JSON', 'XML', 'AUTO']), default='AUTO', help='消息格式')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
def diagnose(interface_id: str, file: Optional[str], format: str, verbose: bool):
    """诊断指定接口

    使用示例:
      python -m src.cli.commands diagnose HIS --file data/logs/his.log
      python -m src.cli.commands diagnose LIS --file data/logs/lis.json --format JSON
    """
    if not file:
        console.print("[yellow]警告: 未指定文件，将使用示例数据[/yellow]")
        messages = _generate_sample_messages()
    else:
        console.print(f"[cyan]读取文件: {file}[/cyan]")
        messages = _load_messages_from_file(file, format)

    if not messages:
        console.print("[red]错误: 无法加载消息[/red]")
        return

    engine = DiagnosisEngine()
    result = engine.diagnose_interface(interface_id, messages)

    _display_diagnosis_result(result, verbose)


@cli.command()
@click.option('--input-dir', '-i', type=click.Path(exists=True), required=True, help='接口日志目录')
@click.option('--output', '-o', type=click.Path(), help='输出报告路径')
@click.option('--format', '-t', type=click.Choice(['console', 'json', 'html']), default='console', help='报告格式')
def report(input_dir: str, output: Optional[str], format: str):
    """生成诊断报告

    使用示例:
      python -m src.cli.commands report --input-dir data/logs --output report.json --format json
    """
    console.print(f"[cyan]扫描目录: {input_dir}[/cyan]")

    # 扫描目录获取所有文件
    input_path = Path(input_dir)
    files = list(input_path.glob('*'))

    interfaces = {}
    for file in files:
        if file.is_file():
            interface_id = file.stem
            messages = _load_messages_from_file(str(file), 'AUTO')
            if messages:
                interfaces[interface_id] = messages

    if not interfaces:
        console.print("[red]错误: 未找到有效的接口日志文件[/red]")
        return

    engine = DiagnosisEngine()
    report_data = engine.generate_diagnosis_report(interfaces)

    if format == 'console':
        _display_report(report_data)
    elif format == 'json':
        import json
        report_json = json.dumps(report_data, indent=2, ensure_ascii=False)
        if output:
            Path(output).write_text(report_json, encoding='utf-8')
            console.print(f"[green]报告已保存到: {output}[/green]")
        else:
            console.print(report_json)
    elif format == 'html':
        console.print("[yellow]HTML 格式暂未实现[/yellow]")


@cli.command()
@click.argument('interface_id', default='UNKNOWN')
@click.option('--count', '-n', default=10, help='生成消息数量')
@click.option('--night-shift', '-s', is_flag=True, help='生成夜间班数据')
def simulate(interface_id: str, count: int, night_shift: bool):
    """生成模拟接口日志

    使用示例:
      python -m src.cli.commands simulate HIS --count 20 --night-shift
    """
    console.print(f"[cyan]生成 {count} 条模拟消息...[/cyan]")

    simulator = InterfaceSimulator()

    if night_shift:
        messages = simulator.generate_night_shift(count)
    else:
        messages = simulator.generate_batch(count, interface_id)

    console.print(f"[green]成功生成 {len(messages)} 条消息[/green]")

    # 显示前几条消息的摘要
    for i, msg in enumerate(messages[:3]):
        console.print(f"  [{i+1}] {msg[:80]}...")


@cli.command()
@click.option('--host', '-h', default='127.0.0.1', help='服务器地址')
@click.option('--port', '-p', default=8000, help='服务器端口')
def server(host: str, port: int):
    """启动 Web 服务

    使用示例:
      python -m src.cli.commands server --host 0.0.0.0 --port 8080
    """
    import uvicorn
    from src.web.app import app

    console.print(f"[cyan]启动 Web 服务: http://{host}:{port}[/cyan]")
    uvicorn.run(app, host=host, port=port)


@cli.command()
def config():
    """查看/修改配置

    使用示例:
      python -m src.cli.commands config
    """
    console.print(Panel.fit(
        "[bold cyan]接口人格诊断器配置[/bold cyan]\n\n"
        "版本: 1.0.0\n"
        "支持格式: HL7 v2.x, JSON, XML\n"
        "检测维度: 语言切换、时间戳异常、数据结构不一致、时段分析\n\n"
        "[yellow]使用 --help 查看完整命令帮助[/yellow]"
    ))


def _load_messages_from_file(file_path: str, format: str) -> list:
    """从文件加载消息"""
    try:
        content = Path(file_path).read_text(encoding='utf-8')
        factory = ParserFactory()

        # 根据格式检测
        if format == 'AUTO':
            detected_format = factory.detect_format(content)
        else:
            detected_format = format

        messages = []
        # 分割多条消息（按行或其他方式）
        lines = content.split('\n')

        current_msg = []
        for line in lines:
            if not line.strip():
                continue

            # HL7 消息以 MSH| 开头
            if line.startswith('MSH|') and current_msg:
                # 保存前一条消息
                msg_content = '\n'.join(current_msg)
                if msg_content.strip():
                    try:
                        parsed = factory.parse(msg_content)
                        messages.append(parsed)
                    except:
                        pass
                current_msg = [line]
            else:
                current_msg.append(line)

        # 处理最后一条消息
        if current_msg:
            msg_content = '\n'.join(current_msg)
            if msg_content.strip():
                try:
                    parsed = factory.parse(msg_content)
                    messages.append(parsed)
                except:
                    pass

        return messages

    except Exception as e:
        console.print(f"[red]加载文件失败: {e}[/red]")
        return []


def _generate_sample_messages() -> list:
    """生成示例消息"""
    simulator = InterfaceSimulator()
    return simulator.generate_batch(5, "SAMPLE")


def _display_diagnosis_result(result, verbose: bool):
    """显示诊断结果"""
    console.print(Panel.fit(
        f"[bold cyan]接口人格诊断结果: {result.interface_id}[/bold cyan]\n\n"
        f"总异常数: {result.total_anomalies}\n"
        f"异常分数: {result.anomaly_score:.2f} ({_score_to_severity(result.anomaly_score)})\n"
        f"语言切换: {result.language_report.total_switches if result.language_report else 0} 次\n"
        f"时间异常: {result.timestamp_report.total_anomalies if result.timestamp_report else 0} 次\n"
        f"结构异常: {result.structure_report.total_inconsistencies if result.structure_report else 0} 处"
    ))

    if verbose and result.suspected_culprits:
        table = Table(title="可疑系统排名")
        table.add_column("排名", style="cyan")
        table.add_column("系统", style="yellow")
        table.add_column("严重度", style="red")

        for i, suspect in enumerate(result.suspected_culprits[:5], 1):
            table.add_row(
                str(i),
                suspect.get('system', 'UNKNOWN'),
                f"{suspect.get('severity', 0):.2f}"
            )

        console.print(table)

    if result.recommendations:
        console.print("\n[bold]建议:[/bold]")
        for rec in result.recommendations:
            console.print(f"  • {rec}")


def _display_report(report_data: dict):
    """显示报告"""
    summary = report_data.get('summary', {})

    console.print(Panel.fit(
        f"[bold cyan]接口人格诊断综合报告[/bold cyan]\n\n"
        f"总接口数: {summary.get('total_interfaces', 0)}\n"
        f"异常接口: {summary.get('interfaces_with_anomalies', 0)}\n"
        f"跨接口异常: {summary.get('total_cross_anomalies', 0)}\n"
        f"人格切换: {summary.get('personality_shift_count', 0)} 次"
    ))

    # 显示跨接口异常
    cross_anomalies = report_data.get('cross_interface_anomalies', [])
    if cross_anomalies:
        console.print("\n[bold yellow]跨接口异常:[/bold yellow]")
        for anomaly in cross_anomalies:
            console.print(f"  • {anomaly.get('description', '')}")
            console.print(f"    受影响接口: {', '.join(anomaly.get('affected_interfaces', []))}")

    # 显示可疑方
    suspects = report_data.get('suspected_culprits', [])
    if suspects:
        table = Table(title="责任排查顺序")
        table.add_column("系统", style="cyan")
        table.add_column("严重度", style="red")
        table.add_column("异常类型", style="yellow")

        for suspect in suspects[:5]:
            table.add_row(
                suspect.get('system', 'UNKNOWN'),
                f"{suspect.get('severity', 0):.2f}",
                ', '.join(suspect.get('anomaly_types', []))
            )

        console.print(table)


def _score_to_severity(score: float) -> str:
    """分数转严重度"""
    if score < 0.2:
        return "正常"
    elif score < 0.4:
        return "轻微异常"
    elif score < 0.6:
        return "中度异常"
    elif score < 0.8:
        return "严重异常"
    else:
        return "极度异常"


if __name__ == '__main__':
    cli()