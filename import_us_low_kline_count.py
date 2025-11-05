#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股K线数据数量低于1020个的股票导入脚本
专门用于导入K线数据数量不足的股票，补充完整的历史数据
- 筛选K线数据少于1020条的股票
- 使用history_candlesticks_by_offset方法获取历史数据
- 导入2010-06-01到数据库中每只股票最早时间的数据
- 智能检测现有数据，避免重复导入
- 支持前复权数据导入
- 优化的批量导入逻辑，提高导入效率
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
        logging.FileHandler('us_low_kline_count_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class USLowKlineCountImporter:
    """美股K线数据数量不足股票导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        
    def get_us_stocks_with_low_kline_count(self, max_count: int = 1020) -> List[Dict[str, Any]]:
        """获取K线数据数量低于指定数量的美股股票"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 查询K线数据数量低于指定数量的美股股票
                # 严格筛选：只选择美股（.US结尾且属于美股交易所）
                sql = """
                SELECT 
                    s.symbol,
                    s.name_en,
                    s.exchange,
                    COUNT(k.trade_date) as kline_count,
                    MIN(k.trade_date) as earliest_date,
                    MAX(k.trade_date) as latest_date
                FROM stocks_static_info s
                LEFT JOIN kline_data_daily_us k ON s.symbol = k.symbol
                WHERE s.symbol LIKE '%.US'
                AND s.symbol NOT LIKE '%.HK'
                AND s.exchange IN ('NASDAQ', 'NYSE', 'AMEX')
                AND (s.exchange IS NOT NULL AND s.exchange != '')
                GROUP BY s.symbol, s.name_en, s.exchange
                HAVING COUNT(k.trade_date) < ?
                ORDER BY kline_count ASC, s.symbol
                """
                
                cursor.execute(sql, (max_count + 1,))
                rows = cursor.fetchall()
                
                stocks = []
                for row in rows:
                    stocks.append({
                        'symbol': row['symbol'],
                        'name_en': row['name_en'],
                        'exchange': row['exchange'],
                        'kline_count': row['kline_count'],
                        'earliest_date': row['earliest_date'],
                        'latest_date': row['latest_date']
                    })
                
                logger.info(f"找到 {len(stocks)} 只K线数据数量低于 {max_count + 1} 的美股")
                return stocks
                
        except Exception as e:
            logger.error(f"获取K线数据数量不足的美股失败: {e}")
            return []
    
    def get_kline_count_for_symbol(self, symbol: str) -> int:
        """获取指定股票的K线数据数量（仅美股）"""
        # 验证是否为美股
        if not symbol.endswith('.US'):
            logger.warning(f"{symbol} 不是美股代码，跳过")
            return 0
            
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT COUNT(*) as count 
                    FROM kline_data_daily_us 
                    WHERE symbol = ?
                """, (symbol,))
                
                result = cursor.fetchone()
                return result['count'] if result else 0
                
        except Exception as e:
            logger.error(f"获取 {symbol} K线数据数量失败: {e}")
            return 0
    
    def get_existing_trade_dates(self, symbol: str) -> set:
        """获取指定股票已存在的交易日期（仅美股）"""
        # 验证是否为美股
        if not symbol.endswith('.US'):
            logger.warning(f"{symbol} 不是美股代码，跳过")
            return set()
            
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT trade_date 
                    FROM kline_data_daily_us 
                    WHERE symbol = ?
                """, (symbol,))
                
                dates = set()
                for row in cursor.fetchall():
                    dates.add(row['trade_date'])
                
                return dates
                
        except Exception as e:
            logger.error(f"获取 {symbol} 已存在交易日期失败: {e}")
            return set()
    
    def get_earliest_trade_date(self, symbol: str) -> Optional[str]:
        """获取数据库中某只股票的最早交易日期（仅美股）"""
        # 验证是否为美股
        if not symbol.endswith('.US'):
            logger.warning(f"{symbol} 不是美股代码，跳过")
            return None
            
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT MIN(trade_date) FROM kline_data_daily_us WHERE symbol = ?", (symbol,))
                result = cursor.fetchone()
                if result and result[0]:
                    return result[0]
                return None
                
        except Exception as e:
            logger.error(f"获取最早交易日期失败 {symbol}: {e}")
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
                return rows
            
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
                    "timestamp": timestamp,
                    "trade_date": trade_date,
                    "date": date_str,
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
            logger.error(f"获取 {symbol} 历史K线数据失败: {e}")
            return []
    
    def convert_to_kline_daily_us(self, data: Dict[str, Any]) -> KlineDataDailyUS:
        """将原始数据转换为KlineDataDailyUS对象"""
        # 处理decimal.Decimal类型，转换为float
        def safe_float(value):
            if value is None:
                return None
            if hasattr(value, '__class__') and 'Decimal' in str(value.__class__):
                return float(value)
            return float(value) if value is not None else None
        
        def safe_int(value):
            if value is None:
                return None
            if hasattr(value, '__class__') and 'Decimal' in str(value.__class__):
                return int(float(value))
            return int(value) if value is not None else None
        
        return KlineDataDailyUS(
            symbol=data["symbol"],
            trade_date=data["trade_date"],
            date=data["date"],
            open=safe_float(data["open"]),
            high=safe_float(data["high"]),
            low=safe_float(data["low"]),
            close=safe_float(data["close"]),
            volume=safe_int(data["volume"]),
            turnover=safe_float(data["turnover"]),
            trade_session=safe_int(data["trade_session"])
        )
    
    def import_single_stock_history(self, symbol: str, start_date: str = "2010-06-01") -> Tuple[int, int]:
        """导入单只股票的历史K线数据（仅美股）"""
        # 验证是否为美股
        if not symbol.endswith('.US'):
            logger.error(f"{symbol} 不是美股代码，跳过导入")
            return 0, 1
            
        logger.info(f"开始导入美股 {symbol} 的历史K线数据...")
        
        try:
            # 获取数据库中该股票的最早日期
            earliest_date = self.get_earliest_trade_date(symbol)
            
            if earliest_date:
                logger.info(f"{symbol} 数据库中最早日期: {earliest_date}")
                # 从2010-06-01到最早日期的前一天
                end_date = (datetime.strptime(earliest_date, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
            else:
                logger.info(f"{symbol} 数据库中无K线数据，将从 {start_date} 开始导入到当前日期")
                end_date = date.today().strftime("%Y-%m-%d")
            
            logger.info(f"{symbol} 导入日期范围: {start_date} 到 {end_date}")
            
            # 获取数据库中已存在的日期
            existing_dates = self.get_existing_trade_dates(symbol)
            logger.info(f"{symbol} 数据库中已存在 {len(existing_dates)} 个交易日期")
            
            # 转换日期字符串为datetime对象
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            
            # 从结束日期开始向前查询
            current_date = end_dt
            total_success = 0
            total_fail = 0
            
            # 优化：使用更大的批次大小提高效率
            batch_size = 1000
            consecutive_empty = 0  # 连续空结果计数器
            
            while current_date >= start_dt:
                # 防止无限循环：如果连续多次没有数据，提前结束
                if consecutive_empty >= 3:
                    logger.info(f"{symbol} 连续多次未获取到数据，可能已达到历史最早日期，结束导入")
                    break
                
                logger.info(f"{symbol} 查询日期: {current_date.strftime('%Y-%m-%d')}")
                
                # 获取历史K线数据
                kline_data = self.get_history_candlesticks_by_offset(symbol, current_date, batch_size)
                
                if not kline_data:
                    logger.warning(f"{symbol} 在 {current_date.strftime('%Y-%m-%d')} 没有获取到K线数据")
                    consecutive_empty += 1
                    current_date -= timedelta(days=batch_size)  # 向前跳转
                    continue
                
                consecutive_empty = 0  # 重置计数器
                
                # 转换为KlineDataDailyUS对象并检查重复
                kline_objects = []
                new_dates_count = 0
                for data in kline_data:
                    try:
                        kline_obj = self.convert_to_kline_daily_us(data)
                        
                        # 检查是否已存在该日期的数据
                        if kline_obj.trade_date in existing_dates:
                            continue
                        
                        # 检查日期是否在目标范围内
                        trade_dt = datetime.strptime(kline_obj.trade_date, "%Y-%m-%d")
                        if trade_dt < start_dt or trade_dt > end_dt:
                            continue
                        
                        kline_objects.append(kline_obj)
                        existing_dates.add(kline_obj.trade_date)  # 更新已存在日期集合
                        new_dates_count += 1
                    except Exception as e:
                        logger.warning(f"转换K线数据失败 {symbol}: {e}")
                        continue
                
                if kline_objects:
                    # 批量插入数据库
                    success_count, fail_count = self.db_manager.insert_kline_data_daily_us_batch(kline_objects)
                    total_success += success_count
                    total_fail += fail_count
                    logger.info(f"{symbol} 批量插入: 成功 {success_count} 条，失败 {fail_count} 条，新增日期 {new_dates_count} 个")
                else:
                    logger.debug(f"{symbol} 本次查询到的数据都已存在，跳过插入")
                
                # 更新current_date为获取数据中的最早日期的前一天
                if kline_data:
                    # 获取所有有效的交易日期
                    valid_dates = [data["trade_date"] for data in kline_data if data.get("trade_date")]
                    if valid_dates:
                        earliest_trade_date = min(valid_dates)
                        earliest_dt = datetime.strptime(earliest_trade_date, "%Y-%m-%d")
                        current_date = earliest_dt - timedelta(days=1)
                    else:
                        # 如果没有有效日期，向前跳转
                        current_date -= timedelta(days=batch_size)
                else:
                    current_date -= timedelta(days=batch_size)
                
                # 添加延迟避免API限制
                time.sleep(0.5)
            
            logger.info(f"{symbol} 历史K线数据导入完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
            return total_success, total_fail
            
        except Exception as e:
            logger.error(f"导入 {symbol} 历史K线数据失败: {e}")
            return 0, 1
    
    def import_all_low_kline_count_stocks(self, max_count: int = 1020, start_date: str = "2010-06-01", 
                                        max_stocks: int = None) -> Dict[str, Any]:
        """导入所有K线数据数量不足的股票"""
        logger.info("开始导入K线数据数量不足的美股...")
        
        # 获取需要导入的股票列表
        stocks = self.get_us_stocks_with_low_kline_count(max_count)
        
        if not stocks:
            logger.info("没有找到需要导入的股票")
            return {"total_stocks": 0, "total_success": 0, "total_fail": 0, "details": []}
        
        # 限制处理的股票数量
        if max_stocks and len(stocks) > max_stocks:
            stocks = stocks[:max_stocks]
            logger.info(f"限制处理前 {max_stocks} 只股票")
        
        total_success = 0
        total_fail = 0
        details = []
        
        for i, stock in enumerate(stocks, 1):
            symbol = stock['symbol']
            current_count = stock['kline_count']
            
            logger.info(f"处理第 {i}/{len(stocks)} 只股票: {symbol} (当前K线数量: {current_count})")
            
            try:
                success, fail = self.import_single_stock_history(symbol, start_date)
                total_success += success
                total_fail += fail
                
                # 获取导入后的K线数量
                new_count = self.get_kline_count_for_symbol(symbol)
                
                details.append({
                    'symbol': symbol,
                    'name_en': stock['name_en'],
                    'exchange': stock['exchange'],
                    'old_count': current_count,
                    'new_count': new_count,
                    'imported': success,
                    'failed': fail
                })
                
                logger.info(f"{symbol} 完成: 原数量 {current_count} -> 新数量 {new_count}, 导入 {success} 条")
                
            except Exception as e:
                logger.error(f"处理 {symbol} 失败: {e}")
                total_fail += 1
                details.append({
                    'symbol': symbol,
                    'name_en': stock['name_en'],
                    'exchange': stock['exchange'],
                    'old_count': current_count,
                    'new_count': current_count,
                    'imported': 0,
                    'failed': 1,
                    'error': str(e)
                })
            
            # 添加延迟避免请求过于频繁
            time.sleep(0.5)
        
        result = {
            "total_stocks": len(stocks),
            "total_success": total_success,
            "total_fail": total_fail,
            "details": details
        }
        
        logger.info(f"导入完成: 处理 {len(stocks)} 只股票，成功 {total_success} 条，失败 {total_fail} 条")
        return result


def main():
    """主函数"""
    print("美股K线数据数量不足股票导入工具")
    print("=" * 60)
    
    importer = USLowKlineCountImporter()
    
    # 询问用户参数
    print("\n请设置导入参数:")
    print("说明：脚本将导入K线数据数量不足的股票，补充完整的历史数据")
    print("导入范围：2010-06-01 到数据库中每只股票最早时间的数据")
    print("\n选择导入条件:")
    print("1. 导入K线数据少于1020条的股票 (推荐)")
    print("2. 导入K线数据少于500条的股票")
    print("3. 自定义阈值")
    
    choice = input("请选择 (1-3，默认1): ").strip()
    
    if choice == "2":
        threshold = 500
    elif choice == "3":
        threshold = input("请输入K线数据数量阈值: ").strip()
        threshold = int(threshold) if threshold else 1020
    else:
        threshold = 1020
    
    start_date = input("开始日期 (默认2010-06-01): ").strip()
    start_date = start_date if start_date else "2010-06-01"
    
    max_stocks = input("最大处理股票数量 (默认全部，留空): ").strip()
    max_stocks = int(max_stocks) if max_stocks else None
    
    # 显示将要处理的股票
    stocks = importer.get_us_stocks_with_low_kline_count(threshold)
    if not stocks:
        print("没有找到需要导入的股票")
        return 0
    
    print(f"\n找到 {len(stocks)} 只K线数据数量低于 {threshold + 1} 的美股:")
    for i, stock in enumerate(stocks[:10], 1):  # 只显示前10只
        print(f"  {i}. {stock['symbol']} - {stock['name_en']} (K线数量: {stock['kline_count']})")
    
    if len(stocks) > 10:
        print(f"  ... 还有 {len(stocks) - 10} 只股票")
    
    if max_stocks and len(stocks) > max_stocks:
        print(f"\n将只处理前 {max_stocks} 只股票")
    
    # 确认操作
    confirm = input(f"\n确认开始导入？(y/N): ").strip().lower()
    if confirm != 'y':
        print("用户取消操作")
        return 0
    
    # 开始导入
    result = importer.import_all_low_kline_count_stocks(
        max_count=threshold,
        start_date=start_date,
        max_stocks=max_stocks
    )
    
    # 显示结果
    print("\n" + "=" * 60)
    print("导入结果汇总:")
    print(f"处理股票数量: {result['total_stocks']}")
    print(f"成功导入: {result['total_success']} 条")
    print(f"导入失败: {result['total_fail']} 条")
    
    print("\n详细结果:")
    for detail in result['details']:
        status = "✅" if detail['failed'] == 0 else "❌"
        print(f"  {status} {detail['symbol']}: {detail['old_count']} -> {detail['new_count']} "
              f"(导入 {detail['imported']} 条)")
        if 'error' in detail:
            print(f"    错误: {detail['error']}")
    
    return 0


if __name__ == "__main__":
    exit(main())
