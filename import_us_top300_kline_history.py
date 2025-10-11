#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股成交额前300只股票历史K线数据导入脚本
导入从2010-06-01至今的所有K线数据，避免重复导入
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
from src.database.models import KlineDataDailyUS
from src.longport_client import build_lp_client
from longport.openapi import Period, AdjustType

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('us_top300_kline_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class USStockTop300KlineImporter:
    """美股成交额前300只股票历史K线数据导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        
    def get_us_stocks_top300_by_turnover(self) -> List[Dict[str, Any]]:
        """获取美股成交额前300只股票"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 查询美股成交额前300只股票
                # 使用最新日期的turnover进行排序
                sql = """
                SELECT 
                    s.symbol,
                    s.name_en,
                    s.exchange,
                    k.turnover,
                    k.trade_date,
                    k.close as last_done
                FROM stocks_static_info s
                INNER JOIN (
                    SELECT 
                        symbol,
                        turnover,
                        trade_date,
                        close,
                        ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) as rn
                    FROM kline_data_daily_us
                    WHERE trade_date IS NOT NULL 
                    AND turnover IS NOT NULL 
                    AND turnover > 0
                ) k ON s.symbol = k.symbol AND k.rn = 1
                WHERE s.symbol LIKE '%.US'
                AND s.exchange IN ('NYSE', 'NASD', 'AMEX')
                ORDER BY k.turnover DESC
                LIMIT 300
                """
                
                cursor.execute(sql)
                results = cursor.fetchall()
                
                stocks = []
                for row in results:
                    stocks.append({
                        'symbol': row[0],
                        'name_en': row[1],
                        'exchange': row[2],
                        'turnover': row[3],
                        'latest_trade_date': row[4],
                        'latest_price': row[5]
                    })
                
                logger.info(f"获取到美股成交额前300只股票: {len(stocks)}只")
                return stocks
                
        except Exception as e:
            logger.error(f"获取美股成交额前300只股票失败: {e}")
            return []
    
    def get_existing_trade_dates(self, symbol: str) -> set:
        """获取数据库中某只股票的所有交易日期"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT trade_date FROM kline_data_daily_us WHERE symbol = ?", (symbol,))
                dates = {row[0] for row in cursor.fetchall()}
                return dates
                
        except Exception as e:
            logger.error(f"获取交易日期失败 {symbol}: {e}")
            return set()
    
    def get_latest_trade_date(self, symbol: str) -> Optional[str]:
        """获取数据库中某只股票的最新交易日期"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT MAX(trade_date) FROM kline_data_daily_us WHERE symbol = ?", (symbol,))
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                return None
                
        except Exception as e:
            logger.error(f"获取最新交易日期失败 {symbol}: {e}")
            return None
    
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
    
    def import_single_stock_history(self, stock_info: Dict[str, Any], start_date: str = "2010-06-01") -> Tuple[int, int]:
        """导入单只股票的历史K线数据"""
        symbol = stock_info['symbol']
        logger.info(f"开始导入 {symbol} ({stock_info['name_en']}) 的历史K线数据...")
        
        try:
            # 获取数据库中该股票的最新日期
            latest_date = self.get_latest_trade_date(symbol)
            end_date = None
            
            if latest_date:
                end_date = latest_date
                logger.info(f"{symbol} 数据库中最新日期: {end_date}")
            else:
                logger.info(f"{symbol} 数据库中无K线数据，将从 {start_date} 开始导入到当前日期")
                # 如果没有历史数据，则导入到当前日期
                end_date = date.today().strftime("%Y-%m-%d")
            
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
                
                # 转换为KlineDataDailyUS对象并检查重复
                kline_objects = []
                for data in kline_data:
                    try:
                        kline_obj = self.convert_to_kline_daily_us(data)
                        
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
                    success_count, fail_count = self.db_manager.insert_kline_data_daily_us_batch(kline_objects)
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
    
    def import_all_top300_stocks(self, start_date: str = "2010-06-01", delay: float = 1.0) -> Tuple[int, int]:
        """导入所有美股成交额前300只股票的历史K线数据"""
        logger.info("开始导入美股成交额前300只股票的历史K线数据...")
        
        # 获取美股成交额前300只股票
        top300_stocks = self.get_us_stocks_top300_by_turnover()
        
        if not top300_stocks:
            logger.error("没有找到美股成交额前300只股票")
            return 0, 0
        
        # 显示前10只股票信息
        logger.info("美股成交额前10只股票:")
        for i, stock in enumerate(top300_stocks[:10], 1):
            logger.info(f"  {i}. {stock['symbol']} - {stock['name_en']} - 成交额: {stock['turnover']:,.0f}")
        
        # 处理所有股票
        logger.info(f"将处理 {len(top300_stocks)} 只美股")
        
        total_success = 0
        total_fail = 0
        
        for i, stock_info in enumerate(top300_stocks, 1):
            symbol = stock_info['symbol']
            logger.info(f"进度: {i}/{len(top300_stocks)} - 处理 {symbol} ({stock_info['name_en']})")
            
            try:
                success, fail = self.import_single_stock_history(stock_info, start_date)
                total_success += success
                total_fail += fail
                
                # 添加延迟避免API限制
                if i < len(top300_stocks):  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时出现异常: {e}")
                total_fail += 1
                continue
        
        logger.info(f"所有美股成交额前300只股票历史K线数据导入完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
        return total_success, total_fail
    
    def get_import_summary(self) -> Dict[str, Any]:
        """获取导入后的统计信息"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取总记录数
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us")
                total_count = cursor.fetchone()[0]
                
                # 获取股票数量
                cursor.execute("SELECT COUNT(DISTINCT symbol) FROM kline_data_daily_us")
                stock_count = cursor.fetchone()[0]
                
                # 获取最早和最晚日期
                cursor.execute("SELECT MIN(trade_date), MAX(trade_date) FROM kline_data_daily_us")
                earliest_date, latest_date = cursor.fetchone()
                
                # 获取价格统计
                cursor.execute("""
                    SELECT 
                        MIN(open) as min_open, MAX(open) as max_open,
                        MIN(high) as min_high, MAX(high) as max_high,
                        MIN(low) as min_low, MAX(low) as max_low,
                        MIN(close) as min_close, MAX(close) as max_close,
                        AVG(volume) as avg_volume, MAX(volume) as max_volume
                    FROM kline_data_daily_us
                """)
                price_stats = cursor.fetchone()
                
                return {
                    'total_count': total_count,
                    'stock_count': stock_count,
                    'earliest_date': earliest_date,
                    'latest_date': latest_date,
                    'price_stats': price_stats
                }
                
        except Exception as e:
            logger.error(f"获取导入统计失败: {e}")
            return {}
    
    def display_summary(self, summary: Dict[str, Any]):
        """显示导入后的统计信息"""
        print(f"\n📊 美股成交额前300只股票K线数据导入完成统计:")
        print("-" * 70)
        print(f"总记录数: {summary.get('total_count', 'N/A'):,}")
        print(f"股票数量: {summary.get('stock_count', 'N/A')}")
        print(f"最早日期: {summary.get('earliest_date', 'N/A')}")
        print(f"最晚日期: {summary.get('latest_date', 'N/A')}")
        
        price_stats = summary.get('price_stats')
        if price_stats:
            print(f"\n价格统计:")
            print(f"  开盘价: {price_stats[0]:.2f} - {price_stats[1]:.2f}")
            print(f"  最高价: {price_stats[2]:.2f} - {price_stats[3]:.2f}")
            print(f"  最低价: {price_stats[4]:.2f} - {price_stats[5]:.2f}")
            print(f"  收盘价: {price_stats[6]:.2f} - {price_stats[7]:.2f}")
            print(f"  平均成交量: {price_stats[8]:,.0f}")
            print(f"  最大成交量: {price_stats[9]:,}")
        print("-" * 70)
    
    def run(self, start_date: str = "2010-06-01"):
        """运行导入流程"""
        try:
            logger.info(f"开始导入美股成交额前300只股票的历史K线数据...")
            logger.info(f"导入日期范围: {start_date} 至今")
            
            # 导入K线数据
            success, fail = self.import_all_top300_stocks(start_date)
            
            if success > 0:
                logger.info(f"✅ 美股成交额前300只股票K线数据导入完成！")
                logger.info(f"成功导入: {success} 条记录")
                if fail > 0:
                    logger.warning(f"失败: {fail} 条记录")
                
                # 显示统计信息
                summary = self.get_import_summary()
                self.display_summary(summary)
                
                return True
            else:
                logger.error(f"❌ 美股成交额前300只股票K线数据导入失败")
                return False
                
        except Exception as e:
            logger.error(f"导入过程失败: {e}")
            return False


def main():
    """主函数"""
    print("开始导入美股成交额前300只股票的历史K线数据...")
    print("导入日期范围: 2010-06-01 至今")
    
    importer = USStockTop300KlineImporter()
    success = importer.run("2010-06-01")
    
    if success:
        print("✅ 导入完成！")
        return 0
    else:
        print("❌ 导入失败！")
        return 1


if __name__ == "__main__":
    exit(main())
