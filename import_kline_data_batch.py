#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量导入K线数据脚本
从stocks_static_info表提取港股和美股代码，获取K线数据并插入到对应的日K线表中
"""

import sys
import os
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Tuple
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.database.models import KlineDataDailyHK, KlineDataDailyUS
from src.longport_client import build_lp_client, LongPortAdapter
from longport.openapi import Period, AdjustType

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('kline_import.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class KlineDataImporter:
    """K线数据导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.client = build_lp_client()
        self.success_count = 0
        self.fail_count = 0
        self.total_count = 0
        
    def get_stock_symbols(self, limit: int = None, skip_imported: bool = True) -> Tuple[List[str], List[str]]:
        """
        从stocks_static_info表获取港股和美股代码列表
        
        Args:
            limit: 限制每个市场获取的股票数量，用于测试
            skip_imported: 是否跳过已经导入过的股票
        
        Returns:
            Tuple[List[str], List[str]]: (港股代码列表, 美股代码列表)
        """
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取港股代码 (SEHK交易所)
                if skip_imported:
                    hk_sql = """
                        SELECT s.symbol FROM stocks_static_info s
                        LEFT JOIN kline_data_daily_hk k ON s.symbol = k.symbol
                        WHERE s.exchange = 'SEHK' AND k.symbol IS NULL
                        ORDER BY s.symbol
                    """
                else:
                    hk_sql = """
                        SELECT symbol FROM stocks_static_info 
                        WHERE exchange = 'SEHK' 
                        ORDER BY symbol
                    """
                
                if limit:
                    hk_sql += f" LIMIT {limit}"
                cursor.execute(hk_sql)
                hk_symbols = [row[0] for row in cursor.fetchall()]
                
                # 获取美股代码 (NYSE, NASD, AMEX交易所)
                if skip_imported:
                    us_sql = """
                        SELECT s.symbol FROM stocks_static_info s
                        LEFT JOIN kline_data_daily_us k ON s.symbol = k.symbol
                        WHERE s.exchange IN ('NYSE', 'NASD', 'AMEX') AND k.symbol IS NULL
                        ORDER BY s.symbol
                    """
                else:
                    us_sql = """
                        SELECT symbol FROM stocks_static_info 
                        WHERE exchange IN ('NYSE', 'NASD', 'AMEX')
                        ORDER BY symbol
                    """
                
                if limit:
                    us_sql += f" LIMIT {limit}"
                cursor.execute(us_sql)
                us_symbols = [row[0] for row in cursor.fetchall()]
                
                logger.info(f"获取到港股代码: {len(hk_symbols)}个")
                logger.info(f"获取到美股代码: {len(us_symbols)}个")
                
                return hk_symbols, us_symbols
                
        except Exception as e:
            logger.error(f"获取股票代码失败: {e}")
            return [], []
    
    def convert_kline_data_to_model(self, symbol: str, kline_data: Dict[str, Any], is_hk: bool = True) -> KlineDataDailyHK | KlineDataDailyUS:
        """
        将API返回的K线数据转换为数据模型
        
        Args:
            symbol: 股票代码
            kline_data: API返回的K线数据
            is_hk: 是否为港股
            
        Returns:
            KlineDataDailyHK 或 KlineDataDailyUS 对象
        """
        # 转换时间戳为日期
        timestamp = kline_data.get('timestamp', 0)
        if timestamp:
            # 如果timestamp是datetime对象，直接使用
            if isinstance(timestamp, datetime):
                dt = timestamp
            else:
                # 如果是整数时间戳，转换为datetime
                dt = datetime.fromtimestamp(timestamp / 1000)
            trade_date = dt.strftime("%Y-%m-%d")
            date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            trade_date = datetime.now().strftime("%Y-%m-%d")
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 转换数值类型，处理Decimal类型
        def convert_to_float(value):
            if value is None:
                return None
            if hasattr(value, '__float__'):
                return float(value)
            return float(value) if value else 0.0
        
        def convert_to_int(value):
            if value is None:
                return 0
            if hasattr(value, '__int__'):
                return int(value)
            return int(value) if value else 0
        
        # 创建数据模型
        if is_hk:
            return KlineDataDailyHK(
                symbol=symbol,
                trade_date=trade_date,
                date=date_str,
                open=convert_to_float(kline_data.get('open', 0)),
                high=convert_to_float(kline_data.get('high', 0)),
                low=convert_to_float(kline_data.get('low', 0)),
                close=convert_to_float(kline_data.get('close', 0)),
                volume=convert_to_int(kline_data.get('volume', 0)),
                turnover=convert_to_float(kline_data.get('turnover')),
                trade_session=convert_to_int(kline_data.get('trade_session'))
            )
        else:
            return KlineDataDailyUS(
                symbol=symbol,
                trade_date=trade_date,
                date=date_str,
                open=convert_to_float(kline_data.get('open', 0)),
                high=convert_to_float(kline_data.get('high', 0)),
                low=convert_to_float(kline_data.get('low', 0)),
                close=convert_to_float(kline_data.get('close', 0)),
                volume=convert_to_int(kline_data.get('volume', 0)),
                turnover=convert_to_float(kline_data.get('turnover')),
                trade_session=convert_to_int(kline_data.get('trade_session'))
            )
    
    def import_kline_data_for_symbol(self, symbol: str, is_hk: bool = True) -> bool:
        """
        为单个股票代码导入K线数据
        
        Args:
            symbol: 股票代码
            is_hk: 是否为港股
            
        Returns:
            bool: 是否成功
        """
        try:
            logger.info(f"开始获取 {symbol} 的K线数据...")
            
            # 获取K线数据
            kline_data_list = self.client.get_candlesticks(
                symbol=symbol,
                period=Period.Day,
                count=1000,
                adjust_type=AdjustType.NoAdjust
            )
            
            if not kline_data_list:
                logger.warning(f"{symbol} 没有获取到K线数据")
                return False
            
            logger.info(f"{symbol} 获取到 {len(kline_data_list)} 条K线数据")
            
            # 转换数据并插入数据库
            success_count = 0
            for kline_data in kline_data_list:
                try:
                    # 转换为数据模型
                    model = self.convert_kline_data_to_model(symbol, kline_data, is_hk)
                    
                    # 验证数据
                    errors = model.validate()
                    if errors:
                        logger.warning(f"{symbol} 数据验证失败: {errors}")
                        continue
                    
                    # 插入数据库
                    if is_hk:
                        success = self.db_manager.insert_kline_data_daily_hk(model)
                    else:
                        success = self.db_manager.insert_kline_data_daily_us(model)
                    
                    if success:
                        success_count += 1
                    else:
                        logger.warning(f"{symbol} 插入数据失败")
                        
                except Exception as e:
                    logger.error(f"{symbol} 处理单条数据失败: {e}")
                    continue
            
            logger.info(f"{symbol} 成功插入 {success_count} 条数据")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"{symbol} 获取K线数据失败: {e}")
            return False
    
    def import_kline_data_batch(self, symbols: List[str], is_hk: bool = True, delay: float = 0.5) -> Tuple[int, int]:
        """
        批量导入K线数据
        
        Args:
            symbols: 股票代码列表
            is_hk: 是否为港股
            delay: 请求间隔（秒）
            
        Returns:
            Tuple[int, int]: (成功数量, 失败数量)
        """
        success_count = 0
        fail_count = 0
        total_count = len(symbols)
        start_time = time.time()
        
        logger.info(f"开始批量导入{'港股' if is_hk else '美股'}K线数据，共 {total_count} 个股票")
        print(f"\n{'='*60}")
        print(f"开始导入{'港股' if is_hk else '美股'}K线数据")
        print(f"总股票数量: {total_count}")
        print(f"请求间隔: {delay}秒")
        print(f"{'='*60}")
        
        for i, symbol in enumerate(symbols, 1):
            try:
                # 计算进度百分比
                progress = (i / total_count) * 100
                elapsed_time = time.time() - start_time
                
                # 估算剩余时间
                if i > 1:
                    avg_time_per_stock = elapsed_time / i
                    remaining_stocks = total_count - i
                    estimated_remaining_time = remaining_stocks * avg_time_per_stock
                    eta_str = f"预计剩余: {estimated_remaining_time/60:.1f}分钟"
                else:
                    eta_str = "预计剩余: 计算中..."
                
                # 打印进度信息
                print(f"\r进度: {i:4d}/{total_count} ({progress:5.1f}%) | {symbol:12s} | 成功: {success_count:4d} | 失败: {fail_count:4d} | {eta_str}", end="", flush=True)
                
                if self.import_kline_data_for_symbol(symbol, is_hk):
                    success_count += 1
                else:
                    fail_count += 1
                
                # 添加延迟避免请求过于频繁
                if i < total_count:  # 最后一个不需要延迟
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"处理 {symbol} 时发生异常: {e}")
                fail_count += 1
                continue
        
        # 完成后的统计信息
        total_time = time.time() - start_time
        print(f"\n\n{'='*60}")
        print(f"{'港股' if is_hk else '美股'}K线数据导入完成!")
        print(f"总耗时: {total_time/60:.2f} 分钟")
        print(f"成功: {success_count} 个")
        print(f"失败: {fail_count} 个")
        print(f"成功率: {success_count/(success_count+fail_count)*100:.2f}%")
        print(f"平均每股票耗时: {total_time/total_count:.2f} 秒")
        print(f"{'='*60}")
        
        logger.info(f"{'港股' if is_hk else '美股'}K线数据导入完成: 成功 {success_count} 个，失败 {fail_count} 个")
        return success_count, fail_count
    
    def run_import(self, delay: float = 0.5, limit: int = None):
        """
        运行导入流程
        
        Args:
            delay: 请求间隔（秒）
            limit: 限制每个市场获取的股票数量，用于测试
        """
        logger.info("开始K线数据导入流程")
        start_time = time.time()
        
        try:
            # 获取股票代码列表
            hk_symbols, us_symbols = self.get_stock_symbols(limit=limit)
            
            if not hk_symbols and not us_symbols:
                logger.error("没有找到任何股票代码")
                return
            
            total_success = 0
            total_fail = 0
            
            # 导入港股数据
            if hk_symbols:
                logger.info("=" * 50)
                logger.info("开始导入港股K线数据")
                logger.info("=" * 50)
                hk_success, hk_fail = self.import_kline_data_batch(hk_symbols, is_hk=True, delay=delay)
                total_success += hk_success
                total_fail += hk_fail
            
            # 导入美股数据
            if us_symbols:
                logger.info("=" * 50)
                logger.info("开始导入美股K线数据")
                logger.info("=" * 50)
                us_success, us_fail = self.import_kline_data_batch(us_symbols, is_hk=False, delay=delay)
                total_success += us_success
                total_fail += us_fail
            
            # 统计结果
            end_time = time.time()
            duration = end_time - start_time
            
            logger.info("=" * 50)
            logger.info("K线数据导入完成")
            logger.info("=" * 50)
            logger.info(f"总耗时: {duration:.2f} 秒")
            logger.info(f"总成功: {total_success} 个")
            logger.info(f"总失败: {total_fail} 个")
            logger.info(f"成功率: {total_success/(total_success+total_fail)*100:.2f}%")
            
        except Exception as e:
            logger.error(f"导入流程发生异常: {e}")
            raise


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='批量导入K线数据')
    parser.add_argument('--limit', type=int, help='限制每个市场获取的股票数量，用于测试')
    parser.add_argument('--delay', type=float, default=0.5, help='请求间隔（秒），默认0.5秒')
    
    args = parser.parse_args()
    
    try:
        # 创建导入器
        importer = KlineDataImporter()
        
        # 运行导入
        importer.run_import(delay=args.delay, limit=args.limit)
        
    except KeyboardInterrupt:
        logger.info("用户中断导入流程")
    except Exception as e:
        logger.error(f"导入流程失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
