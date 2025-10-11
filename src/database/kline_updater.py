#!/usr/bin/env python3
"""
K线数据更新器
用于更新港股和美股K线数据到最新日期
"""

import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import time
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.database.models import KlineDataDailyHK, KlineDataDailyUS, StockInfoFilter
from src.longport_client import build_lp_client
from longport.openapi import Period, AdjustType

# 设置日志
logger = logging.getLogger(__name__)


class KlineDataUpdater:
    """K线数据更新器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        
    def get_hk_stocks(self) -> List[str]:
        """获取所有港股代码"""
        try:
            # 创建过滤器，只获取港股
            filter_obj = StockInfoFilter()
            stocks = self.db_manager.get_stocks(filter_obj)
            
            # 过滤港股（以.HK结尾的股票）
            hk_stocks = []
            for stock in stocks:
                if stock.symbol and stock.symbol.endswith('.HK'):
                    hk_stocks.append(stock.symbol)
            
            logger.info(f"找到 {len(hk_stocks)} 只港股")
            return hk_stocks
            
        except Exception as e:
            logger.error(f"获取港股列表失败: {e}")
            return []
    
    def get_us_stocks(self) -> List[str]:
        """获取所有美股代码"""
        try:
            # 创建过滤器，只获取美股
            filter_obj = StockInfoFilter()
            stocks = self.db_manager.get_stocks(filter_obj)
            
            # 过滤美股（以.US结尾的股票）
            us_stocks = []
            for stock in stocks:
                if stock.symbol and stock.symbol.endswith('.US'):
                    us_stocks.append(stock.symbol)
            
            logger.info(f"找到 {len(us_stocks)} 只美股")
            return us_stocks
            
        except Exception as e:
            logger.error(f"获取美股列表失败: {e}")
            return []
    
    def get_candlesticks_data(self, symbol: str, count: int = 30, start_date: str = None) -> List[Dict[str, Any]]:
        """获取单只股票的K线数据"""
        try:
            # 使用longport的candlesticks方法
            resp = self.lp_client.qc.candlesticks(symbol, Period.Day, count, AdjustType.ForwardAdjust)
            
            rows: List[Dict[str, Any]] = []
            for candle in resp:
                # 处理K线数据对象
                timestamp = getattr(candle, 'timestamp', None)
                open_price = getattr(candle, 'open', None)
                high = getattr(candle, 'high', None)
                low = getattr(candle, 'low', None)
                close = getattr(candle, 'close', None)
                volume = getattr(candle, 'volume', None)
                turnover = getattr(candle, 'turnover', None)
                trade_session = getattr(candle, 'trade_session', None)
                
                # 将时间戳转换为日期格式
                trade_date = None
                date_str = None
                if timestamp:
                    try:
                        # 检查timestamp的类型
                        if isinstance(timestamp, datetime):
                            dt = timestamp
                        elif isinstance(timestamp, (int, float)):
                            # 如果是毫秒时间戳
                            if timestamp > 1e10:  # 毫秒时间戳
                                dt = datetime.fromtimestamp(timestamp / 1000)
                            else:  # 秒时间戳
                                dt = datetime.fromtimestamp(timestamp)
                        else:
                            logger.warning(f"未知的时间戳类型: {type(timestamp)} - {timestamp}")
                            continue
                        
                        trade_date = dt.strftime("%Y-%m-%d")
                        date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except (ValueError, OSError) as e:
                        logger.warning(f"时间戳转换失败: {timestamp} - {e}")
                        continue
                
                # 如果指定了开始日期，只处理该日期之后的数据
                if start_date and trade_date <= start_date:
                    continue
                
                rows.append({
                    "symbol": symbol,
                    "trade_date": trade_date,
                    "date": date_str,
                    "timestamp": timestamp,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close,
                    "volume": volume,
                    "turnover": turnover,
                    "trade_session": trade_session,
                })
            
            return rows
            
        except Exception as e:
            logger.error(f"获取K线数据失败 {symbol}: {e}")
            return []
    
    def convert_to_kline_daily_hk(self, data: Dict[str, Any]) -> KlineDataDailyHK:
        """将API数据转换为KlineDataDailyHK对象"""
        # 处理价格字段（可能是Decimal类型）
        def safe_float(value):
            if value is None:
                return 0.0
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0.0
        
        # 处理成交量字段
        def safe_int(value):
            if value is None:
                return 0
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        
        # 处理trade_session字段（可能是枚举类型）
        def safe_trade_session(value):
            if value is None:
                return None
            try:
                # 如果是枚举类型，获取其值
                if hasattr(value, 'value'):
                    return value.value
                else:
                    return int(value)
            except (ValueError, TypeError):
                return None
        
        return KlineDataDailyHK(
            symbol=data["symbol"],
            trade_date=data["trade_date"],
            date=data["date"],
            open=safe_float(data["open"]),
            high=safe_float(data["high"]),
            low=safe_float(data["low"]),
            close=safe_float(data["close"]),
            volume=safe_int(data["volume"]),
            turnover=safe_float(data["turnover"]) if data["turnover"] is not None else None,
            trade_session=safe_trade_session(data["trade_session"]),
        )
    
    def convert_to_kline_daily_us(self, data: Dict[str, Any]) -> KlineDataDailyUS:
        """将API数据转换为KlineDataDailyUS对象"""
        # 处理价格字段（可能是Decimal类型）
        def safe_float(value):
            if value is None:
                return 0.0
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0.0
        
        # 处理成交量字段
        def safe_int(value):
            if value is None:
                return 0
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        
        # 处理trade_session字段（可能是枚举类型）
        def safe_trade_session(value):
            if value is None:
                return None
            try:
                # 如果是枚举类型，获取其值
                if hasattr(value, 'value'):
                    return value.value
                else:
                    return int(value)
            except (ValueError, TypeError):
                return None
        
        return KlineDataDailyUS(
            symbol=data["symbol"],
            trade_date=data["trade_date"],
            date=data["date"],
            open=safe_float(data["open"]),
            high=safe_float(data["high"]),
            low=safe_float(data["low"]),
            close=safe_float(data["close"]),
            volume=safe_int(data["volume"]),
            turnover=safe_float(data["turnover"]) if data["turnover"] is not None else None,
            trade_session=safe_trade_session(data["trade_session"]),
        )
    
    def get_latest_trade_date(self, symbol: str, market: str) -> Optional[str]:
        """获取数据库中某只股票的最新交易日期"""
        try:
            if market == 'hk':
                latest_data = self.db_manager.get_latest_kline_data_daily_hk(symbol)
            elif market == 'us':
                latest_data = self.db_manager.get_latest_kline_data_daily_us(symbol)
            else:
                return None
            
            if latest_data and latest_data.trade_date:
                return latest_data.trade_date
            
            return None
            
        except Exception as e:
            logger.error(f"获取最新交易日期失败 {symbol}: {e}")
            return None
    
    def get_existing_trade_dates(self, symbol: str, market: str) -> set:
        """获取数据库中某只股票的所有交易日期"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                if market == 'hk':
                    table_name = 'kline_data_daily_hk'
                elif market == 'us':
                    table_name = 'kline_data_daily_us'
                else:
                    return set()
                
                cursor.execute(f"SELECT trade_date FROM {table_name} WHERE symbol = ?", (symbol,))
                dates = {row[0] for row in cursor.fetchall()}
                return dates
                
        except Exception as e:
            logger.error(f"获取交易日期失败 {symbol}: {e}")
            return set()
    
    def update_single_stock_hk(self, symbol: str, days: int = 30) -> Tuple[int, int]:
        """更新单只港股的K线数据"""
        logger.info(f"开始更新 {symbol} 的港股K线数据...")
        
        try:
            # 获取数据库中该股票的最新日期
            latest_data = self.db_manager.get_latest_kline_data_daily_hk(symbol)
            start_date = None
            
            if latest_data and latest_data.trade_date:
                start_date = latest_data.trade_date
                logger.info(f"{symbol} 数据库中最新日期: {start_date}")
            else:
                logger.info(f"{symbol} 数据库中无K线数据，将获取最近{days}天的数据")
            
            # 获取最新的K线数据
            kline_data = self.get_candlesticks_data(symbol, days, start_date)
            
            if not kline_data:
                logger.warning(f"{symbol} 没有获取到K线数据")
                return 0, 0
            
            # 转换为KlineDataDailyHK对象并检查重复
            kline_objects = []
            existing_dates = set()
            
            # 获取数据库中已存在的日期
            existing_dates = self.get_existing_trade_dates(symbol, 'hk')
            logger.info(f"{symbol} 数据库中已存在 {len(existing_dates)} 个交易日期")
            
            for data in kline_data:
                try:
                    kline_obj = self.convert_to_kline_daily_hk(data)
                    
                    # 检查是否已存在该日期的数据
                    if kline_obj.trade_date in existing_dates:
                        logger.info(f"{symbol} 跳过已存在的日期: {kline_obj.trade_date}")
                        continue
                    
                    kline_objects.append(kline_obj)
                except Exception as e:
                    logger.warning(f"转换港股K线数据失败 {symbol}: {e}")
                    continue
            
            if not kline_objects:
                logger.warning(f"{symbol} 没有有效的港股K线数据")
                return 0, 0
            
            # 批量插入数据库
            success_count, fail_count = self.db_manager.insert_kline_data_daily_hk_batch(kline_objects)
            
            logger.info(f"{symbol} 港股K线数据更新完成: 成功 {success_count} 条，失败 {fail_count} 条")
            return success_count, fail_count
            
        except Exception as e:
            logger.error(f"更新 {symbol} 港股K线数据失败: {e}")
            return 0, 1
    
    def update_single_stock_us(self, symbol: str, days: int = 30) -> Tuple[int, int]:
        """更新单只美股的K线数据"""
        logger.info(f"开始更新 {symbol} 的美股K线数据...")
        
        try:
            # 获取数据库中该股票的最新日期
            latest_data = self.db_manager.get_latest_kline_data_daily_us(symbol)
            start_date = None
            
            if latest_data and latest_data.trade_date:
                start_date = latest_data.trade_date
                logger.info(f"{symbol} 数据库中最新日期: {start_date}")
            else:
                logger.info(f"{symbol} 数据库中无K线数据，将获取最近{days}天的数据")
            
            # 获取最新的K线数据
            kline_data = self.get_candlesticks_data(symbol, days, start_date)
            
            if not kline_data:
                logger.warning(f"{symbol} 没有获取到K线数据")
                return 0, 0
            
            # 转换为KlineDataDailyUS对象并检查重复
            kline_objects = []
            existing_dates = set()
            
            # 获取数据库中已存在的日期
            existing_dates = self.get_existing_trade_dates(symbol, 'us')
            logger.info(f"{symbol} 数据库中已存在 {len(existing_dates)} 个交易日期")
            
            for data in kline_data:
                try:
                    kline_obj = self.convert_to_kline_daily_us(data)
                    
                    # 检查是否已存在该日期的数据
                    if kline_obj.trade_date in existing_dates:
                        logger.info(f"{symbol} 跳过已存在的日期: {kline_obj.trade_date}")
                        continue
                    
                    kline_objects.append(kline_obj)
                except Exception as e:
                    logger.warning(f"转换美股K线数据失败 {symbol}: {e}")
                    continue
            
            if not kline_objects:
                logger.warning(f"{symbol} 没有有效的美股K线数据")
                return 0, 0
            
            # 批量插入数据库
            success_count, fail_count = self.db_manager.insert_kline_data_daily_us_batch(kline_objects)
            
            logger.info(f"{symbol} 美股K线数据更新完成: 成功 {success_count} 条，失败 {fail_count} 条")
            return success_count, fail_count
            
        except Exception as e:
            logger.error(f"更新 {symbol} 美股K线数据失败: {e}")
            return 0, 1
    
    def update_hk_kline_data(self, days: int = 30, delay: float = 0.5) -> Tuple[int, int]:
        """更新所有港股的K线数据"""
        logger.info("开始更新所有港股的K线数据...")
        
        # 获取所有港股代码
        hk_stocks = self.get_hk_stocks()
        
        if not hk_stocks:
            logger.error("没有找到港股代码")
            return 0, 0
        
        # 处理所有港股
        logger.info(f"将处理 {len(hk_stocks)} 只港股")
        
        total_success = 0
        total_fail = 0
        
        for i, symbol in enumerate(hk_stocks, 1):
            logger.info(f"进度: {i}/{len(hk_stocks)} - 处理 {symbol}")
            
            try:
                success, fail = self.update_single_stock_hk(symbol, days)
                total_success += success
                total_fail += fail
                
                # 添加延迟避免API限制
                if i < len(hk_stocks):  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时出现异常: {e}")
                total_fail += 1
                continue
        
        logger.info(f"所有港股K线数据更新完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
        return total_success, total_fail
    
    def update_us_kline_data(self, days: int = 30, delay: float = 0.5) -> Tuple[int, int]:
        """更新所有美股的K线数据"""
        logger.info("开始更新所有美股的K线数据...")
        
        # 获取所有美股代码
        us_stocks = self.get_us_stocks()
        
        if not us_stocks:
            logger.error("没有找到美股代码")
            return 0, 0
        
        # 处理所有美股
        logger.info(f"将处理 {len(us_stocks)} 只美股")
        
        total_success = 0
        total_fail = 0
        
        for i, symbol in enumerate(us_stocks, 1):
            logger.info(f"进度: {i}/{len(us_stocks)} - 处理 {symbol}")
            
            try:
                success, fail = self.update_single_stock_us(symbol, days)
                total_success += success
                total_fail += fail
                
                # 添加延迟避免API限制
                if i < len(us_stocks):  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时出现异常: {e}")
                total_fail += 1
                continue
        
        logger.info(f"所有美股K线数据更新完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
        return total_success, total_fail
