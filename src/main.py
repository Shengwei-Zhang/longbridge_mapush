# src/main.py
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cli import process_args
from src.runner import run


if __name__ == "__main__":
    result = process_args()
    if result[0] is not None:  # 如果是运行命令
        test_symbols, sync_to_db = result
        run(test_symbols=test_symbols, sync_to_db=sync_to_db)
