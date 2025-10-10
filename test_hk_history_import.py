#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港股历史K线数据导入测试脚本
测试单只股票的历史数据导入功能
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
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


def test_single_stock():
    """测试单只股票的历史数据导入"""
    importer = HKHistoryKlineImporter()
    
    # 测试腾讯控股(700.HK)
    test_symbol = "700.HK"
    
    logger.info(f"开始测试 {test_symbol} 的历史K线数据导入...")
    
    # 显示统计信息
    logger.info("=== 港股K线数据最早日期统计 ===")
    importer.print_stocks_earliest_dates_summary()
    
    # 获取该股票在数据库中的最早日期
    earliest_date = importer.get_earliest_date_for_symbol(test_symbol)
    if earliest_date:
        logger.info(f"{test_symbol} 在数据库中的最早日期: {earliest_date}")
    else:
        logger.info(f"{test_symbol} 在数据库中没有K线数据")
    
    # 导入单只股票的历史数据（不指定end_date，让系统自动获取该股票的最早日期）
    success, fail = importer.import_single_stock_history(
        test_symbol, 
        start_date="2004-06-01"
    )
    
    logger.info(f"{test_symbol} 历史K线数据导入完成: 成功 {success} 条，失败 {fail} 条")


def main():
    """主函数"""
    test_single_stock()


if __name__ == "__main__":
    main()
