# src/universe.py
from __future__ import annotations
from typing import List
import src.config as config


def get_symbols_from_database() -> List[str]:
    """从 stocks_info 表中获取所有股票代码"""
    try:
        from src.database.manager import DatabaseManager
        from src.database.models import StockInfoFilter
        
        db_manager = DatabaseManager()
        filter_obj = StockInfoFilter()  # 获取所有股票
        stocks = db_manager.get_stocks(filter_obj)
        
        symbols = [stock.symbol for stock in stocks if stock.symbol]
        print(f"[Database] 从 stocks_info 表获取到 {len(symbols)} 个股票代码")
        return symbols
        
    except Exception as e:
        print(f"[Database] 从数据库获取股票代码失败: {e}")
        return []


def get_symbols_list(test_symbols=None):
    """获取股票符号列表"""
    # 只有在明确指定 test_symbols=True 时才使用测试符号
    if test_symbols is True:
        symbols = getattr(config, "FALLBACK_SYMBOLS", [])
        print(f"[Config] 使用测试符号模式，将请求 {len(symbols)} 个 FALLBACK_SYMBOLS: {symbols}")
    else:
        # 默认情况（包括 test_symbols=None 和 test_symbols=False）都从数据库获取
        symbols = get_symbols_from_database()
        
        # 如果数据库中没有数据，提示用户需要先更新股票信息
        if not symbols:
            print("[Warning] 数据库中无股票数据，请先运行 'python -m src.main stocks_update' 更新股票信息")
            print("[Warning] 或使用测试模式: 'python -m src.main --TEST_SYMBOLS=True'")

    # 如果所有方法都失败（symbols为空），则使用FALLBACK_SYMBOLS兜底
    if not symbols:
        print("[Warning] 所有方法都失败，使用 config.FALLBACK_SYMBOLS 兜底")
        symbols = getattr(config, "FALLBACK_SYMBOLS", [])
    
    return symbols