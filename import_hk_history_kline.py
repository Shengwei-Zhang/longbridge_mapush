#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港股历史K线数据导入脚本
使用longport的history_candlesticks_by_offset方法导入2004-6-1至表中最早日期的历史数据
"""

import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta, date
import time
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.database.models import KlineDataDailyHK
from src.longport_client import build_lp_client
from longport.openapi import Period, AdjustType

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hk_history_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class HKHistoryKlineImporter:
    """港股历史K线数据导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        
    def get_earliest_date_in_db(self) -> Optional[str]:
        """获取数据库中港股K线数据的最早日期（全局最早）"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT MIN(trade_date) FROM kline_data_daily_hk")
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                return None
        except Exception as e:
            logger.error(f"获取数据库最早日期失败: {e}")
            return None
    
    def get_earliest_date_for_symbol(self, symbol: str) -> Optional[str]:
        """获取指定股票在数据库中的最早日期"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT MIN(trade_date) FROM kline_data_daily_hk WHERE symbol = ?", (symbol,))
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                return None
        except Exception as e:
            logger.error(f"获取股票 {symbol} 最早日期失败: {e}")
            return None
    
    def get_all_stocks_earliest_dates(self) -> Dict[str, str]:
        """获取所有股票的最早日期统计"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT symbol, MIN(trade_date) as earliest_date, COUNT(*) as record_count 
                    FROM kline_data_daily_hk 
                    GROUP BY symbol 
                    ORDER BY earliest_date
                """)
                results = cursor.fetchall()
                
                stock_dates = {}
                for symbol, earliest_date, count in results:
                    stock_dates[symbol] = {
                        'earliest_date': earliest_date,
                        'record_count': count
                    }
                
                return stock_dates
        except Exception as e:
            logger.error(f"获取所有股票最早日期失败: {e}")
            return {}
    
    def print_stocks_earliest_dates_summary(self):
        """打印所有股票最早日期的统计信息"""
        stock_dates = self.get_all_stocks_earliest_dates()
        
        if not stock_dates:
            logger.info("数据库中没有港股K线数据")
            return
        
        logger.info(f"数据库中共有 {len(stock_dates)} 只港股")
        
        # 按最早日期分组统计
        date_groups = {}
        for symbol, info in stock_dates.items():
            earliest_date = info['earliest_date']
            if earliest_date not in date_groups:
                date_groups[earliest_date] = []
            date_groups[earliest_date].append(symbol)
        
        logger.info("各股票的最早日期分布：")
        for date in sorted(date_groups.keys()):
            symbols = date_groups[date]
            logger.info(f"  {date}: {len(symbols)} 只股票")
            if len(symbols) <= 5:  # 如果股票数量不多，显示具体股票代码
                logger.info(f"    股票: {', '.join(symbols)}")
            else:  # 如果股票数量很多，只显示前几个
                logger.info(f"    股票: {', '.join(symbols[:5])} 等{len(symbols)}只")
        
        # 显示最早和最晚的日期
        all_dates = list(date_groups.keys())
        if all_dates:
            logger.info(f"最早日期: {min(all_dates)}")
            logger.info(f"最晚日期: {max(all_dates)}")
    
    def get_hk_stocks(self) -> List[str]:
        """获取所有港股代码"""
        try:
            # 创建过滤器，只获取港股
            from src.database.models import StockInfoFilter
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
    
    def get_history_candlesticks_by_offset(self, symbol: str, start_date: datetime, count: int = 1000) -> List[Dict[str, Any]]:
        """使用history_candlesticks_by_offset方法获取历史K线数据"""
        try:
            # 调用longport的history_candlesticks_by_offset方法
            # direction=False表示向历史方向查询
            resp = self.lp_client.qc.history_candlesticks_by_offset(
                symbol, 
                Period.Day, 
                AdjustType.ForwardAdjust, 
                False,  # direction=False，向历史方向查询
                count, 
                start_date
            )
            
            # 处理返回的K线数据
            rows: List[Dict[str, Any]] = []
            if hasattr(resp, 'candlesticks'):
                candlesticks = resp.candlesticks
            elif isinstance(resp, list):
                candlesticks = resp
            else:
                logger.warning(f"未知的响应格式: {type(resp)}")
                return []
            
            for candle in candlesticks:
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
            logger.error(f"获取历史K线数据失败 {symbol}: {e}")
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
    
    def get_existing_trade_dates(self, symbol: str) -> set:
        """获取数据库中某只股票的所有交易日期"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT trade_date FROM kline_data_daily_hk WHERE symbol = ?", (symbol,))
                dates = {row[0] for row in cursor.fetchall()}
                return dates
                
        except Exception as e:
            logger.error(f"获取交易日期失败 {symbol}: {e}")
            return set()
    
    def import_single_stock_history(self, symbol: str, start_date: str = "2004-06-01", end_date: str = None) -> Tuple[int, int]:
        """导入单只股票的历史K线数据"""
        logger.info(f"开始导入 {symbol} 的历史K线数据...")
        
        try:
            # 如果没有指定结束日期，使用该股票在数据库中的最早日期
            if end_date is None:
                end_date = self.get_earliest_date_for_symbol(symbol)
                if not end_date:
                    logger.info(f"{symbol} 在数据库中没有K线数据，将从 {start_date} 开始导入到当前日期")
                    # 如果没有历史数据，则导入到当前日期
                    from datetime import date
                    end_date = date.today().strftime("%Y-%m-%d")
                else:
                    logger.info(f"{symbol} 在数据库中的最早日期: {end_date}")
            
            logger.info(f"{symbol} 导入日期范围: {start_date} 到 {end_date}")
            
            # 获取数据库中已存在的日期
            existing_dates = self.get_existing_trade_dates(symbol)
            logger.info(f"{symbol} 数据库中已存在 {len(existing_dates)} 个交易日期")
            
            # 转换日期字符串为datetime对象
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            
            # 从结束日期开始向前查询
            current_date = end_dt - timedelta(days=1)
            total_success = 0
            total_fail = 0
            
            while current_date >= start_dt:
                logger.info(f"{symbol} 查询日期: {current_date.strftime('%Y-%m-%d')}")
                
                # 获取历史K线数据
                kline_data = self.get_history_candlesticks_by_offset(symbol, current_date, 1000)
                
                if not kline_data:
                    logger.warning(f"{symbol} 在 {current_date.strftime('%Y-%m-%d')} 没有获取到K线数据")
                    current_date -= timedelta(days=1000)  # 向前跳转1000天
                    continue
                
                # 转换为KlineDataDailyHK对象并检查重复
                kline_objects = []
                for data in kline_data:
                    try:
                        kline_obj = self.convert_to_kline_daily_hk(data)
                        
                        # 检查是否已存在该日期的数据
                        if kline_obj.trade_date in existing_dates:
                            continue
                        
                        # 检查日期是否在目标范围内
                        trade_dt = datetime.strptime(kline_obj.trade_date, "%Y-%m-%d")
                        if trade_dt < start_dt or trade_dt >= end_dt:
                            continue
                        
                        kline_objects.append(kline_obj)
                    except Exception as e:
                        logger.warning(f"转换K线数据失败 {symbol}: {e}")
                        continue
                
                if kline_objects:
                    # 批量插入数据库
                    success_count, fail_count = self.db_manager.insert_kline_data_daily_hk_batch(kline_objects)
                    total_success += success_count
                    total_fail += fail_count
                    logger.info(f"{symbol} 批量插入: 成功 {success_count} 条，失败 {fail_count} 条")
                
                # 更新current_date为获取数据中的最早日期的前一天
                if kline_data:
                    earliest_trade_date = min(data["trade_date"] for data in kline_data if data["trade_date"])
                    earliest_dt = datetime.strptime(earliest_trade_date, "%Y-%m-%d")
                    current_date = earliest_dt - timedelta(days=1)
                else:
                    current_date -= timedelta(days=1000)  # 向前跳转1000天
                
                # 添加延迟避免API限制
                time.sleep(0.5)
            
            logger.info(f"{symbol} 历史K线数据导入完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
            return total_success, total_fail
            
        except Exception as e:
            logger.error(f"导入 {symbol} 历史K线数据失败: {e}")
            return 0, 1
    
    def import_all_hk_history(self, start_date: str = "2004-06-01", delay: float = 1.0) -> Tuple[int, int]:
        """导入所有港股的历史K线数据"""
        logger.info("开始导入所有港股的历史K线数据...")
        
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
                success, fail = self.import_single_stock_history(symbol, start_date)
                total_success += success
                total_fail += fail
                
                # 添加延迟避免API限制
                if i < len(hk_stocks):  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时出现异常: {e}")
                total_fail += 1
                continue
        
        logger.info(f"所有港股历史K线数据导入完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
        return total_success, total_fail


def main():
    """主函数"""
    importer = HKHistoryKlineImporter()
    
    # 显示所有股票的最早日期统计信息
    logger.info("=== 港股K线数据最早日期统计 ===")
    importer.print_stocks_earliest_dates_summary()
    
    # 获取数据库中的全局最早日期
    earliest_date = importer.get_earliest_date_in_db()
    if earliest_date:
        logger.info(f"数据库中全局最早日期的港股K线数据: {earliest_date}")
    else:
        logger.warning("数据库中没有港股K线数据")
    
    # 导入所有港股的历史K线数据
    # 从2004-6-1开始到每只股票各自的最早日期
    logger.info("=== 开始导入历史K线数据 ===")
    success, fail = importer.import_all_hk_history("2004-06-01")
    
    logger.info(f"历史K线数据导入完成: 成功 {success} 条，失败 {fail} 条")


if __name__ == "__main__":
    main()
