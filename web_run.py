"""Web 服务运行脚本 - 启动接口人格诊断看板"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from src.web.app import app


if __name__ == '__main__':
    print("启动 Web 服务: http://127.0.0.1:8000")
    print("访问 http://127.0.0.1:8000/index 查看诊断看板")
    uvicorn.run(app, host='127.0.0.1', port=8000)