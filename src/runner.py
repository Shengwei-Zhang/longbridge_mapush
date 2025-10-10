# src/runner.py
import src.config as config
from src.universe import get_symbols_list, get_symbols_from_database
from src.longport_client import get_quotes_data, get_static_info_data
from src.screener import filter_stocks, output_results
from src.database.service import get_stock_service
from src.database.migrations import initialize_database
from src.database.kline_updater import KlineDataUpdater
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


def stocks_update():
    """
    更新股票基本信息
    从stocks_info表读取所有股票代码，使用LongPort的static_info方法更新基本信息
    """
    try:
        # 1) 确保数据库已初始化
        if not initialize_database():
            logger.error("数据库初始化失败，无法更新股票信息")
            return
        
        # 2) 从数据库获取所有股票代码
        symbols = get_symbols_from_database()
        if not symbols:
            logger.warning("数据库中无股票数据，无法更新股票信息")
            return
        
        logger.info(f"从数据库获取到 {len(symbols)} 个股票代码，开始更新静态信息")
        
        # 3) 获取静态信息数据
        static_info_data = get_static_info_data(symbols)
        if not static_info_data:
            logger.warning("未能获取到任何静态信息数据")
            return
        
        # 4) 更新股票信息到数据库
        stock_service = get_stock_service()
        success_count, fail_count = stock_service.update_stock_static_info(static_info_data)
        
        logger.info(f"股票静态信息更新完成: 成功 {success_count} 条，失败 {fail_count} 条")
        
    except Exception as e:
        logger.error(f"更新股票静态信息失败: {e}")
        import traceback
        logger.error(f"错误详情: {traceback.format_exc()}")


def kline_update(market='all', days=30):
    """
    更新K线数据到最新日期
    
    Args:
        market: 要更新的市场 ('hk': 港股, 'us': 美股, 'all': 全部)
        days: 更新最近N天的数据
    """
    try:
        # 1) 确保数据库已初始化
        if not initialize_database():
            logger.error("数据库初始化失败，无法更新K线数据")
            return
        
        logger.info(f"开始更新K线数据 - 市场: {market}, 天数: {days}")
        
        # 2) 创建K线数据更新器
        updater = KlineDataUpdater()
        
        # 3) 根据市场选择更新相应的数据
        if market in ['hk', 'all']:
            logger.info("开始更新港股K线数据...")
            hk_success, hk_fail = updater.update_hk_kline_data(days=days)
            logger.info(f"港股K线数据更新完成: 成功 {hk_success} 条，失败 {hk_fail} 条")
        
        if market in ['us', 'all']:
            logger.info("开始更新美股K线数据...")
            us_success, us_fail = updater.update_us_kline_data(days=days)
            logger.info(f"美股K线数据更新完成: 成功 {us_success} 条，失败 {us_fail} 条")
        
        logger.info("K线数据更新完成！")
        
    except Exception as e:
        logger.error(f"更新K线数据失败: {e}")
        import traceback
        logger.error(f"错误详情: {traceback.format_exc()}")
