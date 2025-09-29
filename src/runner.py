# src/runner.py
import src.config as config
from src.universe import get_symbols_list
from src.longport_client import get_quotes_data
from src.screener import filter_stocks, output_results


def run(test_symbols=None):
    """主运行函数"""
    # 1) 获取股票列表
    symbols = get_symbols_list(test_symbols)
    
    # 2) 检查是否仅打印符号列表
    if getattr(config, "PRINT_SYMBOLS_ONLY", False):
        return
    
    # 3) 获取行情数据
    quotes = get_quotes_data(symbols)
    
    # 4) 筛选股票
    rows = filter_stocks(quotes)
    
    # 5) 输出结果
    output_results(rows)
