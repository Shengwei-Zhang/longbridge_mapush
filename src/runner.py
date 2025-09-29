# src/runner.py
import src.config as config
from src.universe import get_symbols_list
from src.longport_client import get_quotes_data
from src.screener import filter_stocks, output_results
from src.database.service import get_stock_service
from src.database.migrations import initialize_database
import logging

logger = logging.getLogger(__name__)


def run(test_symbols=None, sync_to_db=True):
    """
    主运行函数
    
    Args:
        test_symbols: 是否使用测试股票列表
        sync_to_db: 是否同步数据到数据库
    """
    # 1) 获取股票列表
    symbols = get_symbols_list(test_symbols)
    
    # 2) 检查是否仅打印符号列表
    if getattr(config, "PRINT_SYMBOLS_ONLY", False):
        return
    
    # 3) 获取行情数据
    quotes = get_quotes_data(symbols)
    
    # 4) 同步数据到数据库（如果启用）
    if sync_to_db:
        try:
            # 确保数据库已初始化
            if not initialize_database():
                logger.warning("数据库初始化失败，跳过数据同步")
            else:
                # 同步股票数据到数据库
                stock_service = get_stock_service()
                success_count, fail_count = stock_service.sync_stock_data(quotes)
                logger.info(f"数据同步完成: 成功 {success_count} 条，失败 {fail_count} 条")
        except Exception as e:
            logger.error(f"数据同步失败: {e}")
    
    # 5) 筛选股票
    rows = filter_stocks(quotes)
    
    # 6) 输出结果
    output_results(rows)
