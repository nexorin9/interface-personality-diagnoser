"""接口人格诊断器 - CLI 入口"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cli.commands import cli


def main():
    """主入口函数"""
    cli()


if __name__ == '__main__':
    main()