# src/database/kline_service.py
"""
K线数据服务层
提供K线数据的业务逻辑处理
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import time

from .manager import DatabaseManager
from .models import KlineData, KlineDataDaily, KlineDataFilter, KlineDataDailyFilter
from ..utils.time_utils import timestamp_to_datetime_str

logger = logging.getLogger(__name__)


class KlineDataService:
    """K线数据服务"""
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db_manager = db_manager or DatabaseManager()
    
    def import_kline_data_from_api(self, api_data: List[Dict[str, Any]], period: str = "1d") -> Tuple[int, int]:
        """
        从API数据导入K线数据
        
        Args:
            api_data: API返回的K线数据列表
            period: 时间周期，默认为日线
            
        Returns:
            (成功数量, 失败数量)
        """
        kline_data_list = []
        
        for item in api_data:
            try:
                # 解析API数据
                symbol = item.get("symbol")
                candlesticks = item.get("candlesticks", [])
                
                if not symbol or not candlesticks:
                    continue
                
                for candle in candlesticks:
                    try:
                        # 创建K线数据对象
                        timestamp = int(candle.get("timestamp", 0))
                        kline_data = KlineData(
                            symbol=symbol,
                            period=period,
                            timestamp=timestamp,
                            date=timestamp_to_datetime_str(timestamp),
                            open=float(candle.get("open", 0)),
                            high=float(candle.get("high", 0)),
                            low=float(candle.get("low", 0)),
                            close=float(candle.get("close", 0)),
                            volume=int(candle.get("volume", 0)),
                            turnover=float(candle.get("turnover", 0)) if candle.get("turnover") else None,
                            trade_session=int(candle.get("trade_session", 0)) if candle.get("trade_session") else None
                        )
                        
                        kline_data_list.append(kline_data)
                        
                    except (ValueError, TypeError) as e:
                        logger.warning(f"解析K线数据失败: {symbol} - {e}")
                        continue
                        
            except Exception as e:
                logger.error(f"处理API数据失败: {e}")
                continue
        
        # 批量插入数据库
        if kline_data_list:
            return self.db_manager.insert_kline_data_batch(kline_data_list)
        
        return 0, 0
    
    def import_daily_kline_data_from_api(self, api_data: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        从API数据导入日K线数据
        
        Args:
            api_data: API返回的K线数据列表
            
        Returns:
            (成功数量, 失败数量)
        """
        kline_daily_list = []
        
        for item in api_data:
            try:
                # 解析API数据
                symbol = item.get("symbol")
                candlesticks = item.get("candlesticks", [])
                
                if not symbol or not candlesticks:
                    continue
                
                for candle in candlesticks:
                    try:
                        # 将时间戳转换为日期
                        timestamp = int(candle.get("timestamp", 0))
                        trade_date = datetime.fromtimestamp(timestamp / 1000).strftime("%Y-%m-%d")
                        
                        # 创建日K线数据对象
                        kline_daily = KlineDataDaily(
                            symbol=symbol,
                            trade_date=trade_date,
                            date=timestamp_to_datetime_str(timestamp),
                            open=float(candle.get("open", 0)),
                            high=float(candle.get("high", 0)),
                            low=float(candle.get("low", 0)),
                            close=float(candle.get("close", 0)),
                            volume=int(candle.get("volume", 0)),
                            turnover=float(candle.get("turnover", 0)) if candle.get("turnover") else None,
                            trade_session=int(candle.get("trade_session", 0)) if candle.get("trade_session") else None
                        )
                        
                        kline_daily_list.append(kline_daily)
                        
                    except (ValueError, TypeError) as e:
                        logger.warning(f"解析日K线数据失败: {symbol} - {e}")
                        continue
                        
            except Exception as e:
                logger.error(f"处理API数据失败: {e}")
                continue
        
        # 批量插入数据库
        if kline_daily_list:
            return self.db_manager.insert_kline_daily_data_batch(kline_daily_list)
        
        return 0, 0
    
    def get_kline_data_for_symbol(self, symbol: str, period: str = "1d", 
                                 days: int = 30) -> List[KlineData]:
        """
        获取指定股票的K线数据
        
        Args:
            symbol: 股票代码
            period: 时间周期
            days: 获取天数
            
        Returns:
            K线数据列表
        """
        # 计算时间范围
        end_time = int(time.time() * 1000)
        start_time = end_time - (days * 24 * 60 * 60 * 1000)
        
        filter_obj = KlineDataFilter(
            symbol=symbol,
            period=period,
            start_timestamp=start_time,
            end_timestamp=end_time,
            order_by="timestamp ASC"
        )
        
        return self.db_manager.get_kline_data_list(filter_obj)
    
    def get_daily_kline_data_for_symbol(self, symbol: str, days: int = 30) -> List[KlineDataDaily]:
        """
        获取指定股票的日K线数据
        
        Args:
            symbol: 股票代码
            days: 获取天数
            
        Returns:
            日K线数据列表
        """
        # 计算日期范围
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        filter_obj = KlineDataDailyFilter(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            order_by="trade_date ASC"
        )
        
        return self.db_manager.get_kline_daily_data_list(filter_obj)
    
    def get_latest_kline_data(self, symbol: str, period: str = "1d") -> Optional[KlineData]:
        """获取最新的K线数据"""
        return self.db_manager.get_latest_kline_data(symbol, period)
    
    def get_latest_daily_kline_data(self, symbol: str) -> Optional[KlineDataDaily]:
        """获取最新的日K线数据"""
        return self.db_manager.get_latest_kline_daily_data(symbol)
    
    def calculate_technical_indicators(self, kline_data_list: List[KlineData]) -> List[Dict[str, Any]]:
        """
        计算技术指标
        
        Args:
            kline_data_list: K线数据列表
            
        Returns:
            包含技术指标的数据列表
        """
        if not kline_data_list:
            return []
        
        # 按时间排序
        sorted_data = sorted(kline_data_list, key=lambda x: x.timestamp)
        
        result = []
        
        for i, data in enumerate(sorted_data):
            indicators = {
                "symbol": data.symbol,
                "period": data.period,
                "timestamp": data.timestamp,
                "open": data.open,
                "high": data.high,
                "low": data.low,
                "close": data.close,
                "volume": data.volume,
                "turnover": data.turnover,
                "trade_session": data.trade_session
            }
            
            # 计算移动平均线
            if i >= 4:  # 5日均线
                ma5 = sum([d.close for d in sorted_data[i-4:i+1]]) / 5
                indicators["ma5"] = round(ma5, 2)
            
            if i >= 9:  # 10日均线
                ma10 = sum([d.close for d in sorted_data[i-9:i+1]]) / 10
                indicators["ma10"] = round(ma10, 2)
            
            if i >= 19:  # 20日均线
                ma20 = sum([d.close for d in sorted_data[i-19:i+1]]) / 20
                indicators["ma20"] = round(ma20, 2)
            
            # 计算涨跌幅
            if i > 0:
                prev_close = sorted_data[i-1].close
                change_rate = ((data.close - prev_close) / prev_close) * 100
                indicators["change_rate"] = round(change_rate, 2)
            
            # 计算成交量比
            if i > 0:
                prev_volume = sorted_data[i-1].volume
                if prev_volume > 0:
                    volume_ratio = data.volume / prev_volume
                    indicators["volume_ratio"] = round(volume_ratio, 2)
            
            result.append(indicators)
        
        return result
    
    def get_kline_statistics(self) -> Dict[str, Any]:
        """获取K线数据统计信息"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 统计K线数据
                cursor.execute("SELECT COUNT(*) as count FROM kline_data")
                kline_count = cursor.fetchone()["count"]
                
                # 统计日K线数据
                cursor.execute("SELECT COUNT(*) as count FROM kline_data_daily")
                daily_count = cursor.fetchone()["count"]
                
                # 统计股票数量
                cursor.execute("SELECT COUNT(DISTINCT symbol) as count FROM kline_data")
                symbol_count = cursor.fetchone()["count"]
                
                # 统计时间周期分布
                cursor.execute("""
                    SELECT period, COUNT(*) as count 
                    FROM kline_data 
                    GROUP BY period 
                    ORDER BY count DESC
                """)
                period_stats = [dict(row) for row in cursor.fetchall()]
                
                # 统计最新数据时间
                cursor.execute("""
                    SELECT MAX(timestamp) as latest_timestamp 
                    FROM kline_data
                """)
                latest_result = cursor.fetchone()
                latest_timestamp = latest_result["latest_timestamp"] if latest_result["latest_timestamp"] else 0
                
                return {
                    "kline_data_count": kline_count,
                    "daily_kline_count": daily_count,
                    "symbol_count": symbol_count,
                    "period_statistics": period_stats,
                    "latest_timestamp": latest_timestamp,
                    "latest_date": datetime.fromtimestamp(latest_timestamp / 1000).strftime("%Y-%m-%d %H:%M:%S") if latest_timestamp else None
                }
                
        except Exception as e:
            logger.error(f"获取K线数据统计失败: {e}")
            return {}


def get_kline_service() -> KlineDataService:
    """获取K线数据服务实例"""
    return KlineDataService()
