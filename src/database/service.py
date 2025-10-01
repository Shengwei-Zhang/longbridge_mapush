# src/database/service.py
"""
数据库服务层
提供高级的数据库操作接口，集成到股票筛选系统
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from .manager import DatabaseManager
from .models import StockInfo, StockInfoFilter, TradeDataHK, TradeDataUS

logger = logging.getLogger(__name__)


class StockDataService:
    """股票数据服务"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def sync_stock_data(self, quotes_data: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        同步股票行情数据到数据库
        从LongPort API获取的quotes数据同步到stocks_info表，并将交易数据写入对应的交易表
        
        Args:
            quotes_data: 从LongPort API获取的行情数据列表
            
        Returns:
            Tuple[int, int]: (成功数量, 失败数量)
        """
        stocks = []
        hk_trade_data = []
        us_trade_data = []
        
        for quote in quotes_data:
            try:
                # 从行情数据创建StockInfo对象
                stock = self._quote_to_stock_info(quote)
                if stock:
                    stocks.append(stock)
                
                # 创建交易数据对象
                trade_data = self._quote_to_trade_data(quote)
                if trade_data:
                    symbol = quote.get('symbol', '')
                    if symbol.endswith('.HK'):
                        hk_trade_data.append(trade_data)
                    elif symbol.endswith('.US'):
                        us_trade_data.append(trade_data)
                        
            except Exception as e:
                logger.error(f"转换行情数据失败: {e}")
                continue
        
        if not stocks:
            logger.warning("没有有效的股票数据需要同步")
            return 0, 0
        
        # 批量插入/更新股票基本信息
        success_count, fail_count = self.db_manager.insert_stocks_batch(stocks)
        logger.info(f"股票基本信息同步完成: 成功 {success_count} 条，失败 {fail_count} 条")
        
        # 批量插入港股交易数据
        if hk_trade_data:
            hk_success, hk_fail = self.db_manager.insert_trade_data_hk_batch(hk_trade_data)
            logger.info(f"港股交易数据同步完成: 成功 {hk_success} 条，失败 {hk_fail} 条")
        
        # 批量插入美股交易数据
        if us_trade_data:
            us_success, us_fail = self.db_manager.insert_trade_data_us_batch(us_trade_data)
            logger.info(f"美股交易数据同步完成: 成功 {us_success} 条，失败 {us_fail} 条")
        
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
    
    def _quote_to_trade_data(self, quote: Dict[str, Any]) -> Optional[TradeDataHK | TradeDataUS]:
        """
        将行情数据转换为交易数据对象
        
        Args:
            quote: 行情数据字典
            
        Returns:
            TradeDataHK或TradeDataUS对象或None
        """
        try:
            symbol = quote.get('symbol') or quote.get('code')
            if not symbol:
                logger.warning("行情数据缺少股票代码")
                return None
            
            # 获取API返回的时间戳和交易状态
            api_timestamp = quote.get('timestamp')
            api_trade_status = quote.get('trade_status')
            
            # 处理时间戳和交易日期
            if api_timestamp:
                # 使用API返回的时间戳
                if hasattr(api_timestamp, 'timestamp'):
                    # 如果是datetime对象
                    timestamp_ms = int(api_timestamp.timestamp() * 1000)
                    trade_date = self._get_trade_date_from_timestamp(api_timestamp, symbol)
                else:
                    # 如果是其他格式，使用当前时间
                    timestamp_ms = int(datetime.now().timestamp() * 1000)
                    trade_date = datetime.now().strftime('%Y-%m-%d')
            else:
                # 如果没有时间戳，使用当前时间
                timestamp_ms = int(datetime.now().timestamp() * 1000)
                trade_date = datetime.now().strftime('%Y-%m-%d')
            
            # 处理交易状态
            if api_trade_status:
                # 如果API返回了交易状态，尝试转换为数字
                if hasattr(api_trade_status, 'value'):
                    trade_status = api_trade_status.value
                elif hasattr(api_trade_status, 'name'):
                    # 根据状态名称映射
                    status_map = {
                        'Normal': 1,
                        'Halted': 2,
                        'Delisted': 3,
                        'Fuse': 4,
                        'PrepareList': 5,
                        'CodeMoved': 6,
                        'ToBeOpened': 7,
                        'SplitStockHalts': 8,
                        'Expired': 9,
                        'WarrantPrepareList': 10,
                        'SuspendTrade': 11,
                    }
                    trade_status = status_map.get(api_trade_status.name, 1)
                else:
                    trade_status = 1
            else:
                trade_status = 1
            
            # 创建基础交易数据
            trade_data_dict = {
                'symbol': symbol,
                'last_done': str(quote.get('last_done', '')),
                'prev_close': str(quote.get('prev_close', '')),
                'open': str(quote.get('open', '')),
                'high': str(quote.get('high', '')),
                'low': str(quote.get('low', '')),
                'timestamp': timestamp_ms,
                'volume': int(quote.get('volume', 0)),
                'turnover': str(quote.get('turnover', '')),
                'trade_status': trade_status,
                'trade_date': trade_date
            }
            
            # 根据股票代码后缀创建对应的交易数据对象
            if symbol.endswith('.HK'):
                return TradeDataHK(**trade_data_dict)
            elif symbol.endswith('.US'):
                return TradeDataUS(**trade_data_dict)
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return None
                
        except Exception as e:
            logger.error(f"转换交易数据失败: {e}")
            return None
    
    def _get_trade_date_from_timestamp(self, timestamp, symbol: str) -> str:
        """
        根据时间戳和股票代码获取正确的交易日期
        
        Args:
            timestamp: 时间戳对象
            symbol: 股票代码
            
        Returns:
            交易日期字符串 (YYYY-MM-DD)
        """
        try:
            from zoneinfo import ZoneInfo
            
            if symbol.endswith('.HK'):
                # 港股使用香港时区 (UTC+8)
                hk_tz = ZoneInfo('Asia/Hong_Kong')
                if hasattr(timestamp, 'astimezone'):
                    hk_time = timestamp.astimezone(hk_tz)
                else:
                    # 如果是datetime对象但没有时区信息，假设是UTC
                    if timestamp.tzinfo is None:
                        timestamp = timestamp.replace(tzinfo=ZoneInfo('UTC'))
                    hk_time = timestamp.astimezone(hk_tz)
                return hk_time.strftime('%Y-%m-%d')
                
            elif symbol.endswith('.US'):
                # 美股使用美国东部时区 (UTC-5 或 UTC-4，取决于夏令时)
                us_tz = ZoneInfo('US/Eastern')
                if hasattr(timestamp, 'astimezone'):
                    us_time = timestamp.astimezone(us_tz)
                else:
                    # 如果是datetime对象但没有时区信息，假设是UTC
                    if timestamp.tzinfo is None:
                        timestamp = timestamp.replace(tzinfo=ZoneInfo('UTC'))
                    us_time = timestamp.astimezone(us_tz)
                return us_time.strftime('%Y-%m-%d')
            else:
                # 其他情况使用UTC
                if hasattr(timestamp, 'astimezone'):
                    utc_time = timestamp.astimezone(ZoneInfo('UTC'))
                else:
                    if timestamp.tzinfo is None:
                        timestamp = timestamp.replace(tzinfo=ZoneInfo('UTC'))
                    utc_time = timestamp
                return utc_time.strftime('%Y-%m-%d')
                
        except ImportError:
            # 如果没有zoneinfo库，使用简单的方法
            logger.warning("zoneinfo库未安装，使用UTC时间")
            return timestamp.strftime('%Y-%m-%d')
        except Exception as e:
            logger.error(f"获取交易日期失败: {e}")
            return timestamp.strftime('%Y-%m-%d')
    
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
    
    def update_stock_static_info(self, static_info_data: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        更新股票静态信息到数据库
        
        Args:
            static_info_data: 从LongPort API获取的静态信息数据列表
            
        Returns:
            Tuple[int, int]: (成功数量, 失败数量)
        """
        success_count = 0
        fail_count = 0
        
        for static_info in static_info_data:
            try:
                # 从静态信息数据创建StockInfo对象
                stock = self._static_info_to_stock_info(static_info)
                if stock:
                    # 更新股票信息
                    if self.db_manager.update_stock(stock):
                        success_count += 1
                    else:
                        fail_count += 1
                else:
                    fail_count += 1
                    
            except Exception as e:
                logger.error(f"更新股票静态信息失败: {e}")
                fail_count += 1
        
        logger.info(f"股票静态信息更新完成: 成功 {success_count} 条，失败 {fail_count} 条")
        return success_count, fail_count
    
    def _static_info_to_stock_info(self, static_info: Dict[str, Any]) -> Optional[StockInfo]:
        """
        将静态信息数据转换为StockInfo对象
        
        Args:
            static_info: 静态信息数据字典
            
        Returns:
            StockInfo对象或None
        """
        try:
            symbol = static_info.get('symbol')
            if not symbol:
                logger.warning("静态信息缺少symbol字段")
                return None
            
            # 处理名称字段
            name_cn = static_info.get('name_cn', '')
            name_en = static_info.get('name_en', '')
            name_hk = static_info.get('name_hk', '')
            
            # 选择最合适的名称
            name = name_cn or name_en or name_hk or ''
            
            # 处理交易所信息
            exchange = static_info.get('exchange', '')
            if exchange:
                # 根据交易所确定市场
                if exchange.upper() in ['HKEX', 'HK']:
                    market = 'HK'
                elif exchange.upper() in ['NASDAQ', 'NYSE', 'AMEX']:
                    market = 'US'
                else:
                    market = exchange.upper()
            else:
                # 根据symbol后缀判断市场
                if symbol.endswith('.HK'):
                    market = 'HK'
                elif symbol.endswith('.US'):
                    market = 'US'
                else:
                    market = 'UNKNOWN'
            
            # 处理货币
            currency = static_info.get('currency', '')
            if not currency:
                if market == 'HK':
                    currency = 'HKD'
                elif market == 'US':
                    currency = 'USD'
            
            
            # 处理数值字段
            lot_size = static_info.get('lot_size', 0)
            total_shares = static_info.get('total_shares', 0)
            circulating_shares = static_info.get('circulating_shares', 0)
            hk_shares = static_info.get('hk_shares', 0)
            
            # 处理财务指标字段
            eps = static_info.get('eps')
            eps_ttm = static_info.get('eps_ttm')
            bps = static_info.get('bps')
            dividend_yield = static_info.get('dividend_yield')
            
            # 处理板块信息
            board = static_info.get('board')
            if board and hasattr(board, 'name'):
                board = board.name
            elif board and hasattr(board, 'value'):
                board = board.value
            else:
                board = str(board) if board else ''
            
            # 处理衍生品信息
            stock_derivatives = static_info.get('stock_derivatives', [])
            if stock_derivatives:
                # 如果是枚举类型列表，转换为字符串列表
                if isinstance(stock_derivatives, list):
                    derivatives_list = []
                    for item in stock_derivatives:
                        if hasattr(item, 'name'):
                            derivatives_list.append(item.name)
                        elif hasattr(item, 'value'):
                            derivatives_list.append(item.value)
                        else:
                            derivatives_list.append(str(item))
                    stock_derivatives = derivatives_list
                else:
                    stock_derivatives = [str(stock_derivatives)]
            else:
                stock_derivatives = []
            
            stock_info = StockInfo(
                symbol=symbol,
                name_cn=name_cn,
                name_en=name_en,
                name_hk=name_hk,
                exchange=exchange,
                currency=currency,
                lot_size=int(lot_size) if lot_size else None,
                total_shares=int(total_shares) if total_shares else None,
                circulating_shares=int(circulating_shares) if circulating_shares else None,
                hk_shares=int(hk_shares) if hk_shares else None,
                eps=str(eps) if eps is not None else None,
                eps_ttm=str(eps_ttm) if eps_ttm is not None else None,
                bps=str(bps) if bps is not None else None,
                dividend_yield=str(dividend_yield) if dividend_yield is not None else None,
                stock_derivatives=stock_derivatives,
                board=board
            )
            
            return stock_info
            
        except Exception as e:
            logger.error(f"转换静态信息为StockInfo失败: {e}")
            return None


# 全局服务实例
stock_service = StockDataService()


def get_stock_service() -> StockDataService:
    """获取股票数据服务实例"""
    return stock_service
