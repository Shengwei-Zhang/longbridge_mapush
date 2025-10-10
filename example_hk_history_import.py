#!/usr/bin/env python3
"""
港股历史K线数据导入示例
演示如何使用HKHistoryKlineImporter类
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from import_hk_history_kline import HKHistoryKlineImporter


def example_import_single_stock():
    """示例：导入单只股票的历史数据"""
    print("=== 示例1：导入单只股票的历史数据 ===")
    
    # 创建导入器
    importer = HKHistoryKlineImporter()
    
    # 获取数据库中的最早日期
    earliest_date = importer.get_earliest_date_in_db()
    print(f"数据库中最早日期的港股K线数据: {earliest_date}")
    
    # 导入腾讯控股(700.HK)的历史数据
    symbol = "700.HK"
    print(f"开始导入 {symbol} 的历史K线数据...")
    
    success, fail = importer.import_single_stock_history(
        symbol, 
        start_date="2004-06-01",
        end_date=earliest_date
    )
    
    print(f"{symbol} 历史K线数据导入完成: 成功 {success} 条，失败 {fail} 条")


def example_import_multiple_stocks():
    """示例：导入多只股票的历史数据"""
    print("\n=== 示例2：导入多只股票的历史数据 ===")
    
    # 创建导入器
    importer = HKHistoryKlineImporter()
    
    # 获取港股列表
    hk_stocks = importer.get_hk_stocks()
    print(f"找到 {len(hk_stocks)} 只港股")
    
    # 选择前3只股票进行测试
    test_stocks = hk_stocks[:3]
    print(f"测试股票: {test_stocks}")
    
    total_success = 0
    total_fail = 0
    
    for symbol in test_stocks:
        print(f"\n处理 {symbol}...")
        success, fail = importer.import_single_stock_history(
            symbol, 
            start_date="2004-06-01"
        )
        total_success += success
        total_fail += fail
        print(f"{symbol} 完成: 成功 {success} 条，失败 {fail} 条")
    
    print(f"\n总计: 成功 {total_success} 条，失败 {total_fail} 条")


def example_check_existing_data():
    """示例：检查现有数据"""
    print("\n=== 示例3：检查现有数据 ===")
    
    # 创建导入器
    importer = HKHistoryKlineImporter()
    
    # 获取数据库中的最早日期
    earliest_date = importer.get_earliest_date_in_db()
    print(f"数据库中最早日期的港股K线数据: {earliest_date}")
    
    # 检查腾讯控股的现有数据
    symbol = "700.HK"
    existing_dates = importer.get_existing_trade_dates(symbol)
    print(f"{symbol} 数据库中已存在 {len(existing_dates)} 个交易日期")
    
    if existing_dates:
        # 显示最早和最晚的日期
        sorted_dates = sorted(existing_dates)
        print(f"最早日期: {sorted_dates[0]}")
        print(f"最晚日期: {sorted_dates[-1]}")


def main():
    """主函数"""
    print("港股历史K线数据导入示例")
    print("=" * 50)
    
    try:
        # 示例1：导入单只股票
        example_import_single_stock()
        
        # 示例2：导入多只股票
        # example_import_multiple_stocks()
        
        # 示例3：检查现有数据
        example_check_existing_data()
        
    except Exception as e:
        print(f"运行示例时出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
