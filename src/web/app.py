"""Web 应用 - FastAPI 诊断看板"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.parser.parser_factory import ParserFactory
from src.diagnostics.diagnosis_engine import DiagnosisEngine
from src.data_simulator.simulator import InterfaceSimulator
from typing import Dict, List, Any
import json


app = FastAPI(
    title="接口人格诊断器",
    description="医院信息系统接口消息分析工具 - 诊断看板",
    version="1.0.0"
)

# 确保 data 目录存在
data_dir = project_root / "interface-personality-diagnoser" / "data"
data_dir.mkdir(exist_ok=True)


@app.get("/")
async def root():
    """根路径重定向到看板"""
    return RedirectResponse(url="/index")


@app.get("/index")
async def index():
    """诊断看板页面"""
    html_path = project_root / "interface-personality-diagnoser" / "templates" / "index.html"

    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding='utf-8'))
    else:
        # 返回默认页面
        return HTMLResponse(content=_get_default_html())


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy", "version": "1.0.0"}


@app.post("/api/diagnose")
async def diagnose_interface(data: Dict[str, Any]):
    """诊断接口

    Request body:
    {
        "interface_id": "HIS",
        "messages": [...messages...]
    }
    """
    try:
        interface_id = data.get("interface_id", "UNKNOWN")
        messages = data.get("messages", [])

        if not messages:
            raise HTTPException(status_code=400, detail="消息列表为空")

        engine = DiagnosisEngine()
        result = engine.diagnose_interface(interface_id, messages)

        return {
            "interface_id": result.interface_id,
            "total_anomalies": result.total_anomalies,
            "anomaly_score": result.anomaly_score,
            "severity": _score_to_severity(result.anomaly_score),
            "language_switches": result.language_report.total_switches if result.language_report else 0,
            "timestamp_anomalies": result.timestamp_report.total_anomalies if result.timestamp_report else 0,
            "structure_inconsistencies": result.structure_report.total_inconsistencies if result.structure_report else 0,
            "suspected_culprits": result.suspected_culprits[:5],
            "recommendations": result.recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload")
async def upload_interface_logs(file: UploadFile = File(...)):
    """上传接口日志文件

    上传并解析接口日志文件，自动检测格式
    """
    try:
        content = await file.read()
        text = content.decode('utf-8')

        factory = ParserFactory()
        messages = _parse_messages_from_text(text, factory)

        return {
            "filename": file.filename,
            "message_count": len(messages),
            "format_detected": factory.detect_format(text[:500])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/interfaces")
async def get_interfaces():
    """获取接口列表"""
    # 扫描 data 目录下的文件
    interfaces = []
    data_path = data_dir / "sample_logs"

    if data_path.exists():
        for file in data_path.glob("*"):
            if file.is_file():
                interfaces.append({
                    "name": file.stem,
                    "path": str(file),
                    "size": file.stat().st_size
                })

    return {"interfaces": interfaces}


@app.get("/api/interfaces/{interface_id}")
async def get_interface_detail(interface_id: str):
    """获取接口详情"""
    data_path = data_dir / "sample_logs" / f"{interface_id}.*"

    files = list(data_path.parent.glob(f"{interface_id}.*"))
    if not files:
        raise HTTPException(status_code=404, detail="接口不存在")

    file = files[0]
    content = file.read_text(encoding='utf-8')

    factory = ParserFactory()
    messages = _parse_messages_from_text(content, factory)

    engine = DiagnosisEngine()
    result = engine.diagnose_interface(interface_id, messages)

    return {
        "interface_id": interface_id,
        "file": str(file),
        "message_count": len(messages),
        "diagnosis": {
            "total_anomalies": result.total_anomalies,
            "anomaly_score": result.anomaly_score,
            "severity": _score_to_severity(result.anomaly_score)
        }
    }


@app.get("/api/timeline/{interface_id}")
async def get_interface_timeline(interface_id: str):
    """获取接口时间线数据"""
    data_path = data_dir / "sample_logs" / f"{interface_id}.*"

    files = list(data_path.parent.glob(f"{interface_id}.*"))
    if not files:
        raise HTTPException(status_code=404, detail="接口不存在")

    file = files[0]
    content = file.read_text(encoding='utf-8')

    factory = ParserFactory()
    messages = _parse_messages_from_text(content, factory)

    # 生成时间线数据
    timeline = []
    for i, msg in enumerate(messages):
        timeline.append({
            "index": i,
            "timestamp": msg.timestamp.isoformat() if msg.timestamp else None,
            "message_type": msg.message_type,
            "format": msg.format_type,
            "language": msg.language,
            "segments": list(msg.segments.keys()) if msg.segments else []
        })

    return {"timeline": timeline}


@app.get("/api/stats")
async def get_statistics():
    """获取统计数据"""
    # 生成模拟统计数据
    return {
        "total_interfaces": 3,
        "total_messages": 100,
        "average_anomaly_score": 0.35,
        "top_suspects": [
            {"system": "HIS", "score": 0.75},
            {"system": "LIS", "score": 0.45},
            {"system": "RIS", "score": 0.25}
        ]
    }


def _parse_messages_from_text(text: str, factory: ParserFactory) -> List:
    """从文本解析消息"""
    messages = []
    lines = text.split('\n')

    current_msg = []
    for line in lines:
        if not line.strip():
            continue

        if line.startswith('MSH|') and current_msg:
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

    if current_msg:
        msg_content = '\n'.join(current_msg)
        if msg_content.strip():
            try:
                parsed = factory.parse(msg_content)
                messages.append(parsed)
            except:
                pass

    return messages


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


def _get_default_html() -> str:
    """获取默认 HTML 页面"""
    return """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>接口人格诊断器</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        h1 { color: #333; }
        .card { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .metric { font-size: 2em; color: #2196F3; }
        .status { display: inline-block; padding: 5px 15px; border-radius: 4px; }
        .status-ok { background: #4CAF50; color: white; }
        .status-warning { background: #FF9800; color: white; }
        .status-error { background: #F44336; color: white; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #2196F3; color: white; }
    </style>
</head>
<body>
    <h1>接口人格诊断器</h1>
    <div class="card">
        <h2>系统状态</h2>
        <p>状态: <span class="status status-ok">正常运行</span></p>
        <p>版本: 1.0.0</p>
    </div>
    <div class="card">
        <h2>快速统计</h2>
        <p>接口数: <span class="metric" id="interface-count">-</span></p>
        <p>消息数: <span class="metric" id="message-count">-</span></p>
    </div>
    <div class="card">
        <h2>API 端点</h2>
        <table>
            <tr><th>方法</th><th>路径</th><th>描述</th></tr>
            <tr><td>GET</td><td>/health</td><td>健康检查</td></tr>
            <tr><td>POST</td><td>/api/diagnose</td><td>诊断接口</td></tr>
            <tr><td>POST</td><td>/api/upload</td><td>上传日志</td></tr>
            <tr><td>GET</td><td>/api/interfaces</td><td>获取接口列表</td></tr>
            <tr><td>GET</td><td>/api/stats</td><td>获取统计</td></tr>
        </table>
    </div>
    <script>
        fetch('/api/stats')
            .then(r => r.json())
            .then(d => {
                document.getElementById('interface-count').textContent = d.total_interfaces;
                document.getElementById('message-count').textContent = d.total_messages;
            });
    </script>
</body>
</html>
    """


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8000)