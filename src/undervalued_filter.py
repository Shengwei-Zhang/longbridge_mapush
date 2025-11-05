# src/undervalued_filter.py
"""
低估股票筛选器
根据历史价格和盈利能力筛选低估股票
"""

import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta

from .database.manager import DatabaseManager
from .database.models import StockInfo

logger = logging.getLogger(__name__)


class UndervaluedStockFilter:
    """低估股票筛选器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def get_historical_high_price(self, symbol: str) -> Optional[float]:
        """
        获取股票的历史最高价格
        
        Args:
            symbol: 股票代码
            
        Returns:
            历史最高价格，如果获取失败返回None
        """
        try:
            # 根据股票代码确定使用哪个K线表
            if symbol.endswith('.HK'):
                table_name = 'kline_data_daily_hk'
            elif symbol.endswith('.US'):
                table_name = 'kline_data_daily_us'
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return None
            
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = f"""
                SELECT MAX(high) as max_high
                FROM {table_name}
                WHERE symbol = ? 
                AND high IS NOT NULL
                """
                
                cursor.execute(sql, (symbol,))
                result = cursor.fetchone()
                
                if result and result[0] is not None:
                    return float(result[0])
                else:
                    logger.warning(f"未找到 {symbol} 的历史价格数据")
                    return None
                    
        except Exception as e:
            logger.error(f"获取 {symbol} 历史最高价格失败: {e}")
            return None
    
    def get_stock_static_info(self, symbol: str) -> Optional[StockInfo]:
        """
        获取股票静态信息
        
        Args:
            symbol: 股票代码
            
        Returns:
            StockInfo对象，如果获取失败返回None
        """
        try:
            return self.db_manager.get_stock(symbol)
        except Exception as e:
            logger.error(f"获取 {symbol} 静态信息失败: {e}")
            return None
    
    def calculate_undervalued_ratio(self, current_price: float, historical_high: float) -> float:
        """
        计算低估比例
        
        Args:
            current_price: 当前价格
            historical_high: 历史最高价格
            
        Returns:
            低估比例（百分比），负数表示低估
        """
        if historical_high <= 0:
            return 0
        
        return ((current_price - historical_high) / historical_high) * 100
    
    def is_profitable(self, stock_info: StockInfo) -> bool:
        """
        判断股票是否盈利
        
        Args:
            stock_info: 股票静态信息
            
        Returns:
            是否盈利
        """
        try:
            # 优先使用eps_ttm（滚动每股收益）
            eps_value = None
            if stock_info.eps_ttm:
                eps_value = float(stock_info.eps_ttm)
            elif stock_info.eps:
                eps_value = float(stock_info.eps)
            
            # 如果每股收益为正，则认为盈利
            if eps_value is not None:
                return eps_value > 0
            
            # 如果没有每股收益数据，检查每股净资产
            if stock_info.bps:
                bps_value = float(stock_info.bps)
                return bps_value > 0
            
            return False
            
        except (ValueError, TypeError) as e:
            logger.warning(f"解析财务数据失败: {e}")
            return False
    
    def get_all_close_prices(self, symbol: str, days: int = 1000) -> List[Tuple[str, float]]:
        """
        获取股票的收盘价格数据（最近N天，不足N天则获取所有数据）
        
        Args:
            symbol: 股票代码
            days: 获取最近N天的数据，默认1000天。如果数据不足N天，则返回所有数据
            
        Returns:
            包含(日期, 收盘价)元组的列表，按日期升序排列
        """
        try:
            # 根据股票代码确定使用哪个K线表
            if symbol.endswith('.HK'):
                table_name = 'kline_data_daily_hk'
            elif symbol.endswith('.US'):
                table_name = 'kline_data_daily_us'
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return []
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 首先获取最新交易日期，用于计算起始日期
                sql_latest = f"""
                SELECT MAX(trade_date) as latest_date
                FROM {table_name}
                WHERE symbol = ? 
                AND close IS NOT NULL
                """
                cursor.execute(sql_latest, (symbol,))
                latest_result = cursor.fetchone()
                
                if not latest_result or not latest_result[0]:
                    logger.warning(f"未找到 {symbol} 的交易日期数据")
                    return []
                
                latest_date_str = latest_result[0]
                try:
                    # 解析最新日期
                    latest_date = datetime.strptime(latest_date_str, '%Y-%m-%d')
                    # 计算起始日期（往前推days天）
                    start_date = latest_date - timedelta(days=days)
                    start_date_str = start_date.strftime('%Y-%m-%d')
                except (ValueError, TypeError) as e:
                    logger.error(f"解析日期失败: {latest_date_str}, 错误: {e}")
                    # 如果日期解析失败，使用所有数据
                    start_date_str = None
                
                # 查询数据：如果能够计算起始日期，则限制日期范围；否则获取所有数据
                if start_date_str:
                    # 先查询总数据量，判断是否足够1000天
                    sql_count = f"""
                    SELECT COUNT(*) as total_count
                    FROM {table_name}
                    WHERE symbol = ? 
                    AND close IS NOT NULL
                    AND trade_date >= ?
                    """
                    cursor.execute(sql_count, (symbol, start_date_str))
                    count_result = cursor.fetchone()
                    total_count = count_result[0] if count_result else 0
                    
                    # 如果数据量足够，使用限制日期范围的查询
                    if total_count >= days:
                        sql = f"""
                        SELECT trade_date, close
                        FROM {table_name}
                        WHERE symbol = ? 
                        AND close IS NOT NULL
                        AND trade_date >= ?
                        ORDER BY trade_date ASC
                        """
                        cursor.execute(sql, (symbol, start_date_str))
                    else:
                        # 数据不足1000天，获取所有数据
                        # 先查询所有数据的总量
                        sql_all_count = f"""
                        SELECT COUNT(*) as all_count
                        FROM {table_name}
                        WHERE symbol = ? 
                        AND close IS NOT NULL
                        """
                        cursor.execute(sql_all_count, (symbol,))
                        all_count_result = cursor.fetchone()
                        all_count = all_count_result[0] if all_count_result else 0
                        
                        sql = f"""
                        SELECT trade_date, close
                        FROM {table_name}
                        WHERE symbol = ? 
                        AND close IS NOT NULL
                        ORDER BY trade_date ASC
                        """
                        cursor.execute(sql, (symbol,))
                        logger.info(f"{symbol} 数据不足{days}天（从{start_date_str}开始仅{total_count}条），获取所有历史数据（共{all_count}条）")
                else:
                    # 日期解析失败，获取所有数据
                    sql = f"""
                    SELECT trade_date, close
                    FROM {table_name}
                    WHERE symbol = ? 
                    AND close IS NOT NULL
                    ORDER BY trade_date ASC
                    """
                    cursor.execute(sql, (symbol,))
                
                results = cursor.fetchall()
                
                if results:
                    return [(row[0], float(row[1])) for row in results]
                else:
                    logger.warning(f"未找到 {symbol} 的收盘价格数据")
                    return []
                    
        except Exception as e:
            logger.error(f"获取 {symbol} 收盘价格数据失败: {e}")
            return []
    
    def find_historical_high_and_peak_zone(self, close_prices: List[Tuple[str, float]]) -> Tuple[Optional[float], Optional[float], Optional[List[Tuple[str, float]]], Optional[str]]:
        """
        找到历史最高价和最高价区间
        
        Args:
            close_prices: 包含(日期, 收盘价)元组的列表
            
        Returns:
            (历史最高价, 最高价区间的均价, 最高价区间的数据, 最高价区间结束日期)
        """
        if not close_prices:
            return None, None, None, None
        
        # 找到历史最高价
        max_price = max(close_prices, key=lambda x: x[1])
        historical_high = max_price[1]
        
        # 计算最高价下5%的阈值
        threshold = historical_high * 0.95
        
        # 找到所有在最高价下5%范围内的数据点
        peak_zone_data = [(date, price) for date, price in close_prices if price >= threshold]
        
        if not peak_zone_data:
            return historical_high, None, None, None
        
        # 计算最高价区间的均价
        peak_zone_avg = sum(price for _, price in peak_zone_data) / len(peak_zone_data)
        
        # 找到最高价区间的结束日期（最晚的日期）
        peak_zone_end_date = max(peak_zone_data, key=lambda x: x[0])[0]
        
        return historical_high, peak_zone_avg, peak_zone_data, peak_zone_end_date
    
    def calculate_low_price_range(self, peak_zone_avg: float) -> Tuple[float, float]:
        """
        计算低价区间（最高均价的70%-80%）
        
        Args:
            peak_zone_avg: 最高价区间的均价
            
        Returns:
            (低价区间下限, 低价区间上限)
        """
        low_range_min = peak_zone_avg * 0.2
        low_range_max = peak_zone_avg * 0.3
        
        return low_range_min, low_range_max
    
    def is_in_low_price_range(self, current_price: float, low_range_min: float, low_range_max: float) -> bool:
        """
        判断当前价格是否在低价区间内
        
        Args:
            current_price: 当前价格
            low_range_min: 低价区间下限
            low_range_max: 低价区间上限
            
        Returns:
            是否在低价区间内
        """
        return low_range_min <= current_price <= low_range_max

    def calculate_low_price_range_days(self, symbol: str, low_range_min: float, low_range_max: float, peak_zone_end_date: str) -> int:
        """
        计算股票处于低价区间的总天数（只考虑高价区间之后的收盘价）
        
        Args:
            symbol: 股票代码
            low_range_min: 低价区间下限
            low_range_max: 低价区间上限
            peak_zone_end_date: 高价区间结束日期（YYYY-MM-DD格式）
            
        Returns:
            高价区间之后处于低价区间的总天数
        """
        try:
            # 根据股票代码确定使用哪个K线表
            if symbol.endswith('.HK'):
                table_name = 'kline_data_daily_hk'
            elif symbol.endswith('.US'):
                table_name = 'kline_data_daily_us'
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return 0
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 查询高价区间结束日期之后的所有收盘价数据
                sql = f"""
                SELECT COUNT(*) as low_price_days
                FROM {table_name}
                WHERE symbol = ? 
                AND close IS NOT NULL
                AND trade_date > ?
                AND close >= ?
                AND close <= ?
                """
                
                cursor.execute(sql, (symbol, peak_zone_end_date, low_range_min, low_range_max))
                result = cursor.fetchone()
                
                if result and result[0] is not None:
                    return int(result[0])
                else:
                    logger.warning(f"未找到 {symbol} 高价区间之后的低价区间天数数据")
                    return 0
                    
        except Exception as e:
            logger.error(f"计算 {symbol} 低价区间天数失败: {e}")
            return 0

    def get_current_price_from_database(self, symbol: str) -> Optional[float]:
        """
        从数据库获取股票当前价格（最新K线数据的收盘价）
        
        Args:
            symbol: 股票代码
            
        Returns:
            当前价格，如果获取失败返回None
        """
        try:
            # 根据股票代码确定使用哪个K线表
            if symbol.endswith('.HK'):
                table_name = 'kline_data_daily_hk'
            elif symbol.endswith('.US'):
                table_name = 'kline_data_daily_us'
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return None
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = f"""
                SELECT close
                FROM {table_name}
                WHERE symbol = ? 
                AND close IS NOT NULL
                ORDER BY trade_date DESC 
                LIMIT 1
                """
                
                cursor.execute(sql, (symbol,))
                result = cursor.fetchone()
                
                if result and result[0] is not None:
                    return float(result[0])
                else:
                    logger.warning(f"未找到 {symbol} 的当前价格数据")
                    return None
                    
        except Exception as e:
            logger.error(f"获取 {symbol} 当前价格失败: {e}")
            return None
    
    def get_change_rate_from_database(self, symbol: str) -> Optional[float]:
        """
        从数据库计算涨跌幅（当前收盘价相对于前一日收盘价）
        
        Args:
            symbol: 股票代码
            
        Returns:
            涨跌幅（百分比），如果获取失败返回None
        """
        try:
            # 根据股票代码确定使用哪个K线表
            if symbol.endswith('.HK'):
                table_name = 'kline_data_daily_hk'
            elif symbol.endswith('.US'):
                table_name = 'kline_data_daily_us'
            else:
                logger.warning(f"不支持的股票代码格式: {symbol}")
                return None
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取最新的两个收盘价
                sql = f"""
                SELECT close
                FROM {table_name}
                WHERE symbol = ? 
                AND close IS NOT NULL
                ORDER BY trade_date DESC
                LIMIT 2
                """
                
                cursor.execute(sql, (symbol,))
                results = cursor.fetchall()
                
                if len(results) >= 2:
                    current_close = float(results[0][0])
                    prev_close = float(results[1][0])
                    
                    if prev_close > 0:
                        change_rate = ((current_close - prev_close) / prev_close) * 100
                        return round(change_rate, 2)
                    else:
                        logger.warning(f"{symbol} 前一日收盘价为0，无法计算涨跌幅")
                        return None
                else:
                    logger.warning(f"{symbol} 数据不足，无法计算涨跌幅")
                    return None
                    
        except Exception as e:
            logger.error(f"计算 {symbol} 涨跌幅失败: {e}")
            return None
    
    def filter_undervalued_stocks_from_database(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """
        直接从数据库筛选低价区间股票（新逻辑）
        
        Args:
            symbols: 股票代码列表
            
        Returns:
            筛选后的股票列表
        """
        undervalued_stocks = []
        
        for symbol in symbols:
            try:
                # 获取当前价格（从数据库K线数据）
                current_price = self.get_current_price_from_database(symbol)
                if not current_price:
                    continue
                
                # 获取收盘价格数据（最近1000天，不足则获取所有）
                close_prices = self.get_all_close_prices(symbol, days=1000)
                if not close_prices:
                    continue
                
                # 找到历史最高价和最高价区间
                historical_high, peak_zone_avg, peak_zone_data, peak_zone_end_date = self.find_historical_high_and_peak_zone(close_prices)
                if not historical_high or not peak_zone_avg or not peak_zone_end_date:
                    continue
                
                # 计算低价区间
                low_range_min, low_range_max = self.calculate_low_price_range(peak_zone_avg)
                
                # 判断当前价格是否在低价区间内
                if self.is_in_low_price_range(current_price, low_range_min, low_range_max):
                    # 获取静态信息
                    stock_info = self.get_stock_static_info(symbol)
                    if stock_info and self.is_profitable(stock_info):
                        # 计算当前价格相对于历史最高价的比例
                        undervalued_ratio = self.calculate_undervalued_ratio(current_price, historical_high)
                        
                        # 计算涨跌幅
                        change_rate = self.get_change_rate_from_database(symbol)
                        if change_rate is None:
                            change_rate = 0.0  # 如果无法计算涨跌幅，设为0
                        
                        # 计算高价区间之后处于低价区间的总天数
                        low_price_range_days = self.calculate_low_price_range_days(symbol, low_range_min, low_range_max, peak_zone_end_date)
                        
                        # 创建股票数据字典
                        stock_data = {
                            'symbol': symbol,
                            'last_done': current_price,
                            'last_price': current_price,
                            'change_rate': change_rate,
                            'undervalued_ratio': round(undervalued_ratio, 2),
                            'historical_high': historical_high,
                            'peak_zone_avg': round(peak_zone_avg, 2),
                            'low_range_min': round(low_range_min, 2),
                            'low_range_max': round(low_range_max, 2),
                            'peak_zone_days': len(peak_zone_data),
                            'low_price_range_days': low_price_range_days,
                            'eps_ttm': stock_info.eps_ttm,
                            'eps': stock_info.eps,
                            'bps': stock_info.bps,
                            'name_cn': stock_info.name_cn,
                            'name_en': stock_info.name_en,
                            'exchange': stock_info.exchange,
                            'currency': stock_info.currency
                        }
                        
                        undervalued_stocks.append(stock_data)
                        logger.info(f"发现低价区间股票: {symbol}, 当前价格: {current_price:.2f}, 低价区间: [{low_range_min:.2f}, {low_range_max:.2f}], 高价区间后低价区间天数: {low_price_range_days}")
                
            except Exception as e:
                logger.error(f"处理股票 {symbol} 时出错: {e}")
                continue
        
        logger.info(f"共筛选出 {len(undervalued_stocks)} 只低价区间股票")
        return undervalued_stocks

    def filter_undervalued_stocks(self, quotes: List[Dict[str, Any]], 
                                 undervalued_threshold: float = -20.0) -> List[Dict[str, Any]]:
        """
        筛选低估股票（基于行情数据）
        
        Args:
            quotes: 行情数据列表
            undervalued_threshold: 低估阈值（百分比），默认-20%
            
        Returns:
            筛选后的股票列表
        """
        undervalued_stocks = []
        
        for quote in quotes:
            try:
                symbol = quote.get('symbol')
                current_price = quote.get('last_done') or quote.get('last_price')
                
                if not symbol or not current_price:
                    continue
                
                # 获取历史最高价格
                historical_high = self.get_historical_high_price(symbol)
                if not historical_high:
                    continue
                
                # 计算低估比例
                undervalued_ratio = self.calculate_undervalued_ratio(current_price, historical_high)
                
                # 检查是否低于阈值
                if undervalued_ratio <= undervalued_threshold:
                    # 获取静态信息
                    stock_info = self.get_stock_static_info(symbol)
                    if stock_info and self.is_profitable(stock_info):
                        # 添加分析信息到quote中
                        quote['undervalued_ratio'] = round(undervalued_ratio, 2)
                        quote['historical_high'] = historical_high
                        quote['eps_ttm'] = stock_info.eps_ttm
                        quote['eps'] = stock_info.eps
                        quote['bps'] = stock_info.bps
                        quote['name_cn'] = stock_info.name_cn
                        quote['name_en'] = stock_info.name_en
                        
                        undervalued_stocks.append(quote)
                        logger.info(f"发现低估股票: {symbol}, 低估比例: {undervalued_ratio:.2f}%")
                
            except Exception as e:
                logger.error(f"处理股票 {quote.get('symbol', 'Unknown')} 时出错: {e}")
                continue
        
        logger.info(f"共筛选出 {len(undervalued_stocks)} 只低估股票")
        return undervalued_stocks


def undervalued_filter(quote: Dict[str, Any]) -> bool:
    """
    低估股票筛选器函数
    
    Args:
        quote: 行情数据
        
    Returns:
        是否通过筛选
    """
    # 这个函数会被screener.py调用，但实际的筛选逻辑在filter_undervalued_stocks中
    # 这里返回True，让所有股票都通过，然后在screener.py中进行专门的筛选
    return True
