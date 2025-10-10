# src/main.py
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cli import process_args
from src.runner import run, stocks_update, kline_update


if __name__ == "__main__":
    result = process_args()
    if result is not None and result != (None, None):  # 如果是运行命令
        test_symbols, sync_to_db = result
        if test_symbols == 'stocks_update':
            # 执行股票信息更新
            stocks_update()
        elif test_symbols == 'k_update':
            # 执行K线数据更新
            kline_update(market=sync_to_db.get('market', 'all'), days=sync_to_db.get('days', 30))
        else:
            # 执行正常的股票筛选
            run(test_symbols=test_symbols, sync_to_db=sync_to_db)
