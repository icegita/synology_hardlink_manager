"""
Startup script for Synology Hardlink Manager
Place this file in the project root directory (same level as pyproject.toml)
"""

import sys
from pathlib import Path

# 将 src 目录添加到 Python 路径
project_root = Path(__file__).parent
src_path = project_root / 'src'
sys.path.insert(0, str(src_path))

# 导入并运行主程序
from hardlink_manager.main import main

if __name__ == '__main__':
    main()