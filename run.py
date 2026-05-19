"""CLI 运行脚本 - 快速运行接口诊断"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.cli.commands import cli


if __name__ == '__main__':
    cli()