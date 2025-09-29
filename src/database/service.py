# src/database/service.py
"""
数据库服务层
提供高级的数据库操作接口，集成到股票筛选系统
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from .manager import DatabaseManager
from .models import StockInfo, StockInfoFilter

logger = logging.getLogger(__name__)


class StockDataService:
    """股票数据服务"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def sync_stock_data(self, quotes_data: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        同步股票行情数据到数据库
        从LongPort API获取的quotes数据同步到stock_info表
        
        Args:
            quotes_data: 从LongPort API获取的行情数据列表
            
        Returns:
            Tuple[int, int]: (成功数量, 失败数量)
        """
        stocks = []
        
        for quote in quotes_data:
            try:
                # 从行情数据创建StockInfo对象
                stock = self._quote_to_stock_info(quote)
                if stock:
                    stocks.append(stock)
            except Exception as e:
                logger.error(f"转换行情数据失败: {e}")
                continue
        
        if not stocks:
            logger.warning("没有有效的股票数据需要同步")
            return 0, 0
        
        # 批量插入/更新
        success_count, fail_count = self.db_manager.insert_stocks_batch(stocks)
        logger.info(f"股票数据同步完成: 成功 {success_count} 条，失败 {fail_count} 条")
        
        return success_count, fail_count
    
    def _quote_to_stock_info(self, quote: Dict[str, Any]) -> Optional[StockInfo]:
        """
        将行情数据转换为StockInfo对象
        
        Args:
            quote: 行情数据字典
            
        Returns:
            StockInfo对象或None
        """
        try:
            symbol = quote.get('symbol') or quote.get('code')
            if not symbol:
                logger.warning("行情数据缺少股票代码")
                return None
            
            # 提取基本信息
            stock = StockInfo(
                symbol=symbol,
                name_cn=quote.get('name_cn'),
                name_en=quote.get('name_en'),
                name_hk=quote.get('name_hk'),
                exchange=quote.get('exchange'),
                currency=quote.get('currency'),
                lot_size=quote.get('lot_size'),
                total_shares=quote.get('total_shares'),
                circulating_shares=quote.get('circulating_shares'),
                hk_shares=quote.get('hk_shares'),
                eps=quote.get('eps'),
                eps_ttm=quote.get('eps_ttm'),
                bps=quote.get('bps'),
                dividend_yield=quote.get('dividend_yield'),
                board=quote.get('board')
            )
            
            # 处理衍生品信息
            derivatives = quote.get('stock_derivatives')
            if derivatives:
                if isinstance(derivatives, list):
                    stock.stock_derivatives = derivatives
                elif isinstance(derivatives, str):
                    try:
                        import json
                        stock.stock_derivatives = json.loads(derivatives)
                    except json.JSONDecodeError:
                        stock.stock_derivatives = None
            
            return stock
            
        except Exception as e:
            logger.error(f"转换行情数据失败: {e}")
            return None
    
    def get_stocks_by_symbols(self, symbols: List[str]) -> List[StockInfo]:
        """
        根据股票代码列表获取股票信息
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            股票信息列表
        """
        stocks = []
        
        for symbol in symbols:
            stock = self.db_manager.get_stock(symbol)
            if stock:
                stocks.append(stock)
        
        return stocks
    
    def get_stocks_by_exchange(self, exchange: str) -> List[StockInfo]:
        """
        根据交易所获取股票列表
        
        Args:
            exchange: 交易所代码
            
        Returns:
            股票信息列表
        """
        filter_obj = StockInfoFilter()
        filter_obj.exchange = exchange
        
        return self.db_manager.get_stocks(filter_obj)
    
    def get_stocks_by_board(self, board: str) -> List[StockInfo]:
        """
        根据板块获取股票列表
        
        Args:
            board: 板块名称
            
        Returns:
            股票信息列表
        """
        filter_obj = StockInfoFilter()
        filter_obj.board = board
        
        return self.db_manager.get_stocks(filter_obj)
    
    def search_stocks(self, 
                     exchange: Optional[str] = None,
                     currency: Optional[str] = None,
                     board: Optional[str] = None,
                     has_derivatives: Optional[bool] = None,
                     limit: Optional[int] = None) -> List[StockInfo]:
        """
        搜索股票
        
        Args:
            exchange: 交易所过滤
            currency: 货币过滤
            board: 板块过滤
            has_derivatives: 是否有衍生品
            limit: 限制返回数量
            
        Returns:
            股票信息列表
        """
        filter_obj = StockInfoFilter()
        filter_obj.exchange = exchange
        filter_obj.currency = currency
        filter_obj.board = board
        filter_obj.has_derivatives = has_derivatives
        filter_obj.limit = limit
        
        return self.db_manager.get_stocks(filter_obj)
    
    def get_stock_statistics(self) -> Dict[str, Any]:
        """
        获取股票统计信息
        
        Returns:
            统计信息字典
        """
        try:
            # 总股票数
            total_count = self.db_manager.get_stock_count()
            
            # 按交易所统计
            exchange_stats = {}
            exchanges = ['HK', 'US', 'CN', 'SG']
            for exchange in exchanges:
                filter_obj = StockInfoFilter()
                filter_obj.exchange = exchange
                count = self.db_manager.get_stock_count(filter_obj)
                if count > 0:
                    exchange_stats[exchange] = count
            
            # 按货币统计
            currency_stats = {}
            currencies = ['HKD', 'USD', 'CNY', 'SGD']
            for currency in currencies:
                filter_obj = StockInfoFilter()
                filter_obj.currency = currency
                count = self.db_manager.get_stock_count(filter_obj)
                if count > 0:
                    currency_stats[currency] = count
            
            # 有衍生品的股票数
            filter_obj = StockInfoFilter()
            filter_obj.has_derivatives = True
            derivatives_count = self.db_manager.get_stock_count(filter_obj)
            
            return {
                'total_stocks': total_count,
                'by_exchange': exchange_stats,
                'by_currency': currency_stats,
                'with_derivatives': derivatives_count,
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}
    
    def backup_database(self, backup_name: Optional[str] = None) -> bool:
        """
        备份数据库
        
        Args:
            backup_name: 备份文件名（可选）
            
        Returns:
            是否成功
        """
        return self.db_manager.backup_database(backup_name)
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        获取数据库信息
        
        Returns:
            数据库信息字典
        """
        return self.db_manager.get_database_info()


# 全局服务实例
stock_service = StockDataService()


def get_stock_service() -> StockDataService:
    """获取股票数据服务实例"""
    return stock_service
