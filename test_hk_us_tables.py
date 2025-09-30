#!/usr/bin/env python3
"""
港股和美股成交数据表功能测试脚本
测试新增的trade_data_hk和trade_data_us表的各种操作
"""

import sys
import os
from datetime import datetime, timedelta

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database.manager import DatabaseManager
from database.models import TradeDataHK, TradeDataUS, TradeDataHKFilter, TradeDataUSFilter
from database.migrations import DatabaseMigration


def test_hk_us_tables():
    """测试港股和美股成交数据表的各种操作"""
    print("=" * 60)
    print("港股和美股成交数据表功能测试")
    print("=" * 60)
    
    # 初始化数据库管理器
    db_manager = DatabaseManager()
    
    # 执行数据库迁移
    migration = DatabaseMigration(db_manager)
    print("执行数据库迁移...")
    if migration.migrate_to_latest():
        print("✓ 数据库迁移成功")
    else:
        print("✗ 数据库迁移失败")
        return
    
    # 测试港股数据
    print("\n" + "=" * 40)
    print("港股成交数据测试")
    print("=" * 40)
    
    hk_test_data = [
        TradeDataHK(
            symbol="00700.HK",
            last_done="350.00",
            prev_close="345.00",
            open="346.00",
            high="352.00",
            low="344.00",
            timestamp=int(datetime.now().timestamp() * 1000),
            volume=1000000,
            turnover="350000000.00",
            trade_status=1,
            trade_date="2024-01-15"
        ),
        TradeDataHK(
            symbol="09988.HK",
            last_done="120.50",
            prev_close="118.00",
            open="119.00",
            high="122.00",
            low="117.50",
            timestamp=int(datetime.now().timestamp() * 1000),
            volume=2000000,
            turnover="241000000.00",
            trade_status=1,
            trade_date="2024-01-15"
        )
    ]
    
    print("1. 测试插入港股成交数据...")
    success = db_manager.insert_trade_data_hk(hk_test_data[0])
    print(f"插入结果: {'✓ 成功' if success else '✗ 失败'}")
    
    print("2. 测试批量插入港股成交数据...")
    success_count, fail_count = db_manager.insert_trade_data_hk_batch(hk_test_data[1:])
    print(f"批量插入结果: 成功 {success_count} 条，失败 {fail_count} 条")
    
    print("3. 测试查询港股成交数据...")
    hk_data = db_manager.get_trade_data_hk("00700.HK", "2024-01-15")
    if hk_data:
        print(f"✓ 查询成功: {hk_data}")
    else:
        print("✗ 查询失败")
    
    print("4. 测试查询最新港股成交数据...")
    latest_hk = db_manager.get_latest_trade_data_hk("00700.HK")
    if latest_hk:
        print(f"✓ 查询成功: {latest_hk}")
    else:
        print("✗ 查询失败")
    
    print("5. 测试按条件查询港股成交数据...")
    hk_filter = TradeDataHKFilter()
    hk_filter.symbol = "00700.HK"
    hk_filter.limit = 10
    
    hk_list = db_manager.get_trade_data_hk_list(hk_filter)
    print(f"✓ 查询到 {len(hk_list)} 条港股记录")
    for trade in hk_list:
        print(f"  - {trade.symbol} {trade.trade_date}: 价格={trade.last_done}, 成交量={trade.volume}")
    
    # 测试美股数据
    print("\n" + "=" * 40)
    print("美股成交数据测试")
    print("=" * 40)
    
    us_test_data = [
        TradeDataUS(
            symbol="AAPL",
            last_done="180.50",
            prev_close="178.00",
            open="179.00",
            high="182.00",
            low="177.50",
            timestamp=int(datetime.now().timestamp() * 1000),
            volume=50000000,
            turnover="9025000000.00",
            trade_status=1,
            trade_date="2024-01-15"
        ),
        TradeDataUS(
            symbol="MSFT",
            last_done="380.25",
            prev_close="375.00",
            open="376.00",
            high="385.00",
            low="374.50",
            timestamp=int(datetime.now().timestamp() * 1000),
            volume=30000000,
            turnover="11407500000.00",
            trade_status=1,
            trade_date="2024-01-15"
        )
    ]
    
    print("1. 测试插入美股成交数据...")
    success = db_manager.insert_trade_data_us(us_test_data[0])
    print(f"插入结果: {'✓ 成功' if success else '✗ 失败'}")
    
    print("2. 测试批量插入美股成交数据...")
    success_count, fail_count = db_manager.insert_trade_data_us_batch(us_test_data[1:])
    print(f"批量插入结果: 成功 {success_count} 条，失败 {fail_count} 条")
    
    print("3. 测试查询美股成交数据...")
    us_data = db_manager.get_trade_data_us("AAPL", "2024-01-15")
    if us_data:
        print(f"✓ 查询成功: {us_data}")
    else:
        print("✗ 查询失败")
    
    print("4. 测试查询最新美股成交数据...")
    latest_us = db_manager.get_latest_trade_data_us("AAPL")
    if latest_us:
        print(f"✓ 查询成功: {latest_us}")
    else:
        print("✗ 查询失败")
    
    print("5. 测试按条件查询美股成交数据...")
    us_filter = TradeDataUSFilter()
    us_filter.symbol = "AAPL"
    us_filter.limit = 10
    
    us_list = db_manager.get_trade_data_us_list(us_filter)
    print(f"✓ 查询到 {len(us_list)} 条美股记录")
    for trade in us_list:
        print(f"  - {trade.symbol} {trade.trade_date}: 价格={trade.last_done}, 成交量={trade.volume}")
    
    # 测试数据库信息
    print("\n" + "=" * 40)
    print("数据库信息测试")
    print("=" * 40)
    
    db_info = db_manager.get_database_info()
    print(f"✓ 数据库信息:")
    print(f"  - 数据库路径: {db_info.get('database_path', 'N/A')}")
    print(f"  - 数据库大小: {db_info.get('database_size_mb', 0)} MB")
    print(f"  - 股票数量: {db_info.get('stock_count', 0)}")
    print(f"  - 通用成交数据数量: {db_info.get('trade_count', 0)}")
    print(f"  - 港股成交数据数量: {db_info.get('trade_hk_count', 0)}")
    print(f"  - 美股成交数据数量: {db_info.get('trade_us_count', 0)}")
    print(f"  - 表列表: {db_info.get('tables', [])}")
    
    print("\n" + "=" * 60)
    print("港股和美股成交数据表功能测试完成")
    print("=" * 60)


def test_data_validation():
    """测试数据验证功能"""
    print("\n" + "=" * 60)
    print("数据验证功能测试")
    print("=" * 60)
    
    # 测试港股数据验证
    print("港股数据验证测试:")
    hk_valid_data = TradeDataHK(
        symbol="00700.HK",
        last_done="350.00",
        prev_close="345.00",
        open="346.00",
        high="352.00",
        low="344.00",
        timestamp=int(datetime.now().timestamp() * 1000),
        volume=1000000,
        turnover="350000000.00",
        trade_status=1,
        trade_date="2024-01-15"
    )
    
    errors = hk_valid_data.validate()
    print(f"有效港股数据验证: {'✓ 通过' if not errors else f'✗ 失败: {errors}'}")
    
    # 测试美股数据验证
    print("美股数据验证测试:")
    us_valid_data = TradeDataUS(
        symbol="AAPL",
        last_done="180.50",
        prev_close="178.00",
        open="179.00",
        high="182.00",
        low="177.50",
        timestamp=int(datetime.now().timestamp() * 1000),
        volume=50000000,
        turnover="9025000000.00",
        trade_status=1,
        trade_date="2024-01-15"
    )
    
    errors = us_valid_data.validate()
    print(f"有效美股数据验证: {'✓ 通过' if not errors else f'✗ 失败: {errors}'}")
    
    # 测试无效数据
    print("无效数据验证测试:")
    invalid_hk_data = TradeDataHK(
        symbol="",  # 空的股票代码
        last_done="invalid_price",  # 无效价格
        prev_close="345.00",
        open="346.00",
        high="352.00",
        low="344.00",
        timestamp=0,  # 无效时间戳
        volume=-1000,  # 负成交量
        turnover="350000000.00",
        trade_status=-1,  # 负交易状态
        trade_date="2024-01-15"
    )
    
    errors = invalid_hk_data.validate()
    print(f"无效港股数据验证: {'✓ 正确识别错误' if errors else '✗ 未识别错误'}")
    if errors:
        print("  错误信息:")
        for error in errors:
            print(f"    - {error}")


if __name__ == "__main__":
    try:
        test_hk_us_tables()
        test_data_validation()
    except Exception as e:
        print(f"\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
