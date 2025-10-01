#!/usr/bin/env python3
"""
导入K线数据脚本
从 stocks_static_info 表提取股票代码，获取K线数据并插入到相应的表中
"""

import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
import time
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.longport_client import build_lp_client, get_candlesticks_data
from longport.openapi import Period, AdjustType

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class KlineDataImporter:
    """K线数据导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        self.hk_symbols = []
        self.us_symbols = []
        
    def extract_stock_codes(self) -> Tuple[List[str], List[str]]:
        """从 stocks_static_info 表提取港股和美股代码"""
        logger.info("开始提取股票代码...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 提取港股代码
                cursor.execute("SELECT symbol FROM stocks_static_info WHERE symbol LIKE '%.HK' ORDER BY symbol")
                self.hk_symbols = [row[0] for row in cursor.fetchall()]
                logger.info(f"提取到 {len(self.hk_symbols)} 个港股代码")
                
                # 提取美股代码
                cursor.execute("SELECT symbol FROM stocks_static_info WHERE symbol LIKE '%.US' ORDER BY symbol")
                self.us_symbols = [row[0] for row in cursor.fetchall()]
                logger.info(f"提取到 {len(self.us_symbols)} 个美股代码")
                
                return self.hk_symbols, self.us_symbols
                
        except Exception as e:
            logger.error(f"提取股票代码失败: {e}")
            return [], []
    
    def get_candlesticks_for_symbol(self, symbol: str, count: int = 1000) -> List[Dict[str, Any]]:
        """获取单个股票的K线数据"""
        try:
            # 使用 longport 的 candlesticks 方法
            kline_data = get_candlesticks_data(symbol, Period.Day, count, AdjustType.NoAdjust)
            
            if not kline_data:
                logger.warning(f"未获取到 {symbol} 的K线数据")
                return []
            
            # 转换数据格式
            formatted_data = []
            for item in kline_data:
                # 将时间戳转换为日期字符串
                timestamp = item.get('timestamp', 0)
                if timestamp:
                    # 时间戳是毫秒，转换为秒
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    trade_date = dt.strftime('%Y-%m-%d')
                else:
                    trade_date = None
                
                formatted_item = {
                    'symbol': symbol,
                    'trade_date': trade_date,
                    'open': item.get('open'),
                    'high': item.get('high'),
                    'low': item.get('low'),
                    'close': item.get('close'),
                    'volume': item.get('volume'),
                    'turnover': item.get('turnover'),
                    'trade_session': item.get('trade_session')
                }
                formatted_data.append(formatted_item)
            
            logger.info(f"获取到 {symbol} 的 {len(formatted_data)} 条K线数据")
            return formatted_data
            
        except Exception as e:
            logger.error(f"获取 {symbol} K线数据失败: {e}")
            return []
    
    def insert_kline_data(self, kline_data: List[Dict[str, Any]], table_name: str) -> bool:
        """插入K线数据到指定表"""
        if not kline_data:
            return True
        
        logger.info(f"开始插入 {len(kline_data)} 条数据到 {table_name} 表...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 优化数据库设置
                cursor.execute("PRAGMA journal_mode = WAL")
                cursor.execute("PRAGMA synchronous = NORMAL")
                cursor.execute("PRAGMA cache_size = 10000")
                
                # 临时禁用外键约束以提升性能
                cursor.execute("PRAGMA foreign_keys = OFF")
                
                # 批量插入数据
                batch_size = 1000
                for i in range(0, len(kline_data), batch_size):
                    batch_data = kline_data[i:i + batch_size]
                    
                    cursor.execute("BEGIN TRANSACTION")
                    cursor.executemany(f"""
                        INSERT OR REPLACE INTO {table_name} (
                            symbol, trade_date, open, high, low, close, 
                            volume, turnover, trade_session
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, [
                        (
                            item['symbol'],
                            item['trade_date'],
                            item['open'],
                            item['high'],
                            item['low'],
                            item['close'],
                            item['volume'],
                            item['turnover'],
                            item['trade_session']
                        ) for item in batch_data
                    ])
                    cursor.execute("COMMIT")
                    
                    if (i + batch_size) % 5000 == 0:
                        logger.info(f"已插入 {i + batch_size} 条记录")
                
                # 重新启用外键约束
                cursor.execute("PRAGMA foreign_keys = ON")
                
                logger.info(f"成功插入 {len(kline_data)} 条数据到 {table_name} 表")
                return True
                
        except Exception as e:
            logger.error(f"插入数据到 {table_name} 表失败: {e}")
            return False
    
    def import_hk_data(self) -> bool:
        """导入港股K线数据"""
        logger.info("开始导入港股K线数据...")
        
        total_success = 0
        total_failed = 0
        
        for i, symbol in enumerate(self.hk_symbols, 1):
            logger.info(f"处理港股 {i}/{len(self.hk_symbols)}: {symbol}")
            
            # 获取K线数据
            kline_data = self.get_candlesticks_for_symbol(symbol, 1000)
            
            if kline_data:
                # 插入数据
                if self.insert_kline_data(kline_data, "stocks_daily_hk"):
                    total_success += 1
                else:
                    total_failed += 1
            else:
                total_failed += 1
            
            # 添加延迟避免API限制
            time.sleep(0.1)
        
        logger.info(f"港股数据导入完成: 成功 {total_success}, 失败 {total_failed}")
        return total_failed == 0
    
    def import_us_data(self) -> bool:
        """导入美股K线数据"""
        logger.info("开始导入美股K线数据...")
        
        total_success = 0
        total_failed = 0
        
        for i, symbol in enumerate(self.us_symbols, 1):
            logger.info(f"处理美股 {i}/{len(self.us_symbols)}: {symbol}")
            
            # 获取K线数据
            kline_data = self.get_candlesticks_for_symbol(symbol, 1000)
            
            if kline_data:
                # 插入数据
                if self.insert_kline_data(kline_data, "stocks_daily_us"):
                    total_success += 1
                else:
                    total_failed += 1
            else:
                total_failed += 1
            
            # 添加延迟避免API限制
            time.sleep(0.1)
        
        logger.info(f"美股数据导入完成: 成功 {total_success}, 失败 {total_failed}")
        return total_failed == 0
    
    def run(self):
        """运行导入流程"""
        try:
            # 1. 提取股票代码
            hk_symbols, us_symbols = self.extract_stock_codes()
            if not hk_symbols and not us_symbols:
                logger.error("未提取到任何股票代码")
                return False
            
            # 2. 导入港股数据
            if hk_symbols:
                hk_success = self.import_hk_data()
            else:
                hk_success = True
                logger.info("没有港股代码，跳过港股数据导入")
            
            # 3. 导入美股数据
            if us_symbols:
                us_success = self.import_us_data()
            else:
                us_success = True
                logger.info("没有美股代码，跳过美股数据导入")
            
            # 4. 验证数据完整性
            self.validate_data_integrity()
            
            if hk_success and us_success:
                logger.info("✅ 所有K线数据导入完成！")
                return True
            else:
                logger.error("❌ 部分数据导入失败")
                return False
                
        except Exception as e:
            logger.error(f"导入过程失败: {e}")
            return False
    
    def validate_data_integrity(self):
        """验证数据完整性"""
        logger.info("验证数据完整性...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查港股数据
                cursor.execute("SELECT COUNT(*) FROM stocks_daily_hk")
                hk_count = cursor.fetchone()[0]
                logger.info(f"港股K线数据: {hk_count} 条")
                
                # 检查美股数据
                cursor.execute("SELECT COUNT(*) FROM stocks_daily_us")
                us_count = cursor.fetchone()[0]
                logger.info(f"美股K线数据: {us_count} 条")
                
                # 检查孤立数据
                cursor.execute("""
                    SELECT COUNT(*) FROM stocks_daily_hk k
                    LEFT JOIN stocks_static_info s ON k.symbol = s.symbol
                    WHERE s.symbol IS NULL
                """)
                hk_orphans = cursor.fetchone()[0]
                
                cursor.execute("""
                    SELECT COUNT(*) FROM stocks_daily_us k
                    LEFT JOIN stocks_static_info s ON k.symbol = s.symbol
                    WHERE s.symbol IS NULL
                """)
                us_orphans = cursor.fetchone()[0]
                
                if hk_orphans == 0 and us_orphans == 0:
                    logger.info("✅ 数据完整性验证通过")
                else:
                    logger.warning(f"⚠️ 发现孤立数据: 港股 {hk_orphans} 条, 美股 {us_orphans} 条")
                
        except Exception as e:
            logger.error(f"验证数据完整性失败: {e}")


def main():
    """主函数"""
    print("开始导入K线数据...")
    
    importer = KlineDataImporter()
    success = importer.run()
    
    if success:
        print("✅ 导入完成！")
        return 0
    else:
        print("❌ 导入失败！")
        return 1


if __name__ == "__main__":
    exit(main())
