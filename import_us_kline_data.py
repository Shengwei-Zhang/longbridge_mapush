#!/usr/bin/env python3
"""
导入美股K线数据脚本
使用longport的candlesticks方法获取所有美股的1000个交易日K线数据，并存储到kline_data_daily_us表中
"""

import sys
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import time
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.database.models import KlineDataDailyUS, StockInfoFilter
from src.longport_client import build_lp_client
from longport.openapi import Period, AdjustType

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class USKlineDataImporter:
    """美股K线数据导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        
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
    
    def get_candlesticks_data(self, symbol: str, count: int = 1000) -> List[Dict[str, Any]]:
        """获取单只股票的K线数据"""
        try:
            # 使用longport的candlesticks方法
            resp = self.lp_client.qc.candlesticks(symbol, Period.Day, count, AdjustType.NoAdjust)
            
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
    
    def import_single_stock(self, symbol: str, count: int = 1000) -> tuple[int, int]:
        """导入单只股票的K线数据"""
        logger.info(f"开始导入 {symbol} 的K线数据...")
        
        try:
            # 获取K线数据
            kline_data = self.get_candlesticks_data(symbol, count)
            
            if not kline_data:
                logger.warning(f"{symbol} 没有获取到K线数据")
                return 0, 0
            
            # 转换为KlineDataDailyUS对象
            kline_objects = []
            for data in kline_data:
                try:
                    kline_obj = self.convert_to_kline_daily_us(data)
                    kline_objects.append(kline_obj)
                except Exception as e:
                    logger.warning(f"转换K线数据失败 {symbol}: {e}")
                    continue
            
            if not kline_objects:
                logger.warning(f"{symbol} 没有有效的K线数据")
                return 0, 0
            
            # 批量插入数据库
            success_count, fail_count = self.db_manager.insert_kline_data_daily_us_batch(kline_objects)
            
            logger.info(f"{symbol} 导入完成: 成功 {success_count} 条，失败 {fail_count} 条")
            return success_count, fail_count
            
        except Exception as e:
            logger.error(f"导入 {symbol} K线数据失败: {e}")
            return 0, 1
    
    def import_all_us_stocks(self, count: int = 1000, delay: float = 0.5) -> tuple[int, int]:
        """导入所有美股的K线数据"""
        logger.info("开始导入所有美股的K线数据...")
        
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
                success, fail = self.import_single_stock(symbol, count)
                total_success += success
                total_fail += fail
                
                # 添加延迟避免API限制
                if i < len(us_stocks):  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时出现异常: {e}")
                total_fail += 1
                continue
        
        logger.info(f"所有美股K线数据导入完成: 总计成功 {total_success} 条，失败 {total_fail} 条")
        return total_success, total_fail


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("美股K线数据导入程序")
    logger.info("=" * 60)
    
    try:
        importer = USKlineDataImporter()
        
        # 导入所有美股的1000个交易日K线数据
        success_count, fail_count = importer.import_all_us_stocks(count=1000, delay=0.5)
        
        logger.info("=" * 60)
        logger.info("导入结果汇总")
        logger.info("=" * 60)
        logger.info(f"成功导入: {success_count} 条K线数据")
        logger.info(f"导入失败: {fail_count} 条K线数据")
        
        if success_count > 0:
            logger.info("🎉 美股K线数据导入成功！")
        else:
            logger.error("❌ 没有成功导入任何K线数据")
            
    except Exception as e:
        logger.error(f"程序执行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
