#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查港股K线数据最早日期统计脚本
显示每只股票在数据库中的最早日期分布情况
"""

import sys
import os
from pathlib import Path
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from import_hk_history_kline import HKHistoryKlineImporter

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_earliest_dates():
    """检查所有股票的最早日期"""
    importer = HKHistoryKlineImporter()
    
    logger.info("=== 港股K线数据最早日期统计 ===")
    importer.print_stocks_earliest_dates_summary()
    
    # 获取详细统计信息
    stock_dates = importer.get_all_stocks_earliest_dates()
    
    if not stock_dates:
        logger.info("数据库中没有港股K线数据")
        return
    
    # 按日期分组统计
    date_groups = {}
    for symbol, info in stock_dates.items():
        earliest_date = info['earliest_date']
        if earliest_date not in date_groups:
            date_groups[earliest_date] = []
        date_groups[earliest_date].append((symbol, info['record_count']))
    
    # 显示详细统计
    logger.info("\n=== 详细统计信息 ===")
    for date in sorted(date_groups.keys()):
        stocks = date_groups[date]
        total_records = sum(count for _, count in stocks)
        logger.info(f"{date}: {len(stocks)} 只股票，共 {total_records} 条记录")
        
        # 显示前10只股票
        for i, (symbol, count) in enumerate(stocks[:10]):
            logger.info(f"  {symbol}: {count} 条记录")
        
        if len(stocks) > 10:
            logger.info(f"  ... 还有 {len(stocks) - 10} 只股票")
    
    # 显示需要导入历史数据的股票
    logger.info("\n=== 需要导入历史数据的股票 ===")
    need_import = []
    for symbol, info in stock_dates.items():
        earliest_date = info['earliest_date']
        # 如果最早日期晚于2020年，说明可能需要导入更多历史数据
        if earliest_date > "2020-01-01":
            need_import.append((symbol, earliest_date, info['record_count']))
    
    if need_import:
        logger.info(f"发现 {len(need_import)} 只股票可能需要导入更多历史数据：")
        for symbol, earliest_date, count in sorted(need_import, key=lambda x: x[1]):
            logger.info(f"  {symbol}: 最早日期 {earliest_date}，现有 {count} 条记录")
    else:
        logger.info("所有股票的历史数据都比较完整")


def check_single_stock(symbol: str):
    """检查单只股票的最早日期"""
    importer = HKHistoryKlineImporter()
    
    logger.info(f"=== 检查 {symbol} 的最早日期 ===")
    
    earliest_date = importer.get_earliest_date_for_symbol(symbol)
    if earliest_date:
        logger.info(f"{symbol} 在数据库中的最早日期: {earliest_date}")
        
        # 获取该股票的所有日期范围
        existing_dates = importer.get_existing_trade_dates(symbol)
        if existing_dates:
            sorted_dates = sorted(existing_dates)
            logger.info(f"数据范围: {sorted_dates[0]} 到 {sorted_dates[-1]}")
            logger.info(f"总记录数: {len(existing_dates)}")
            
            # 计算需要导入的历史数据天数
            from datetime import datetime
            earliest_dt = datetime.strptime(earliest_date, "%Y-%m-%d")
            start_dt = datetime(2004, 6, 1)
            days_diff = (earliest_dt - start_dt).days
            
            if days_diff > 0:
                logger.info(f"需要导入的历史数据天数: {days_diff} 天")
                logger.info(f"建议导入日期范围: 2004-06-01 到 {earliest_date}")
            else:
                logger.info("该股票的历史数据已经比较完整")
    else:
        logger.info(f"{symbol} 在数据库中没有K线数据")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='检查港股K线数据最早日期统计')
    parser.add_argument('--symbol', '-s', type=str, help='指定股票代码（如：700.HK）')
    parser.add_argument('--all', '-a', action='store_true', help='显示所有股票的统计信息')
    
    args = parser.parse_args()
    
    if args.symbol:
        check_single_stock(args.symbol)
    else:
        check_earliest_dates()


if __name__ == "__main__":
    main()
