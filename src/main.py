# src/main.py
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cli import process_args, show_help
from src.runner import run, stocks_update, kline_update, notify_drops


if __name__ == "__main__":
    # 检查是否有命令行参数
    if len(sys.argv) == 1:
        # 没有参数时，只显示帮助信息
        show_help()
    else:
        # 有参数时，执行相应的命令
        result = process_args()
        if result is not None and result != (None, None):  # 如果是运行命令
            test_symbols, sync_to_db = result
            if test_symbols == 'stocks_update':
                # 执行股票信息更新
                stocks_update()
            elif test_symbols == 'k_update':
                # 执行K线数据更新
                kline_update(market=sync_to_db.get('market', 'all'), days=sync_to_db.get('days', 30))
            elif test_symbols == 'notify_drops':
                # 推送市值分组跌幅预警
                notify_drops(limit=sync_to_db.get('limit'))
            else:
                # 执行正常的股票筛选
                run(test_symbols=test_symbols, sync_to_db=sync_to_db)
