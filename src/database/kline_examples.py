#!/usr/bin/env python3
"""
K线数据使用示例
演示如何使用K线数据服务进行各种操作
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import time

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.database.kline_service import get_kline_service
from src.database.models import KlineData, KlineDataDaily, KlineDataFilter, KlineDataDailyFilter
from src.database.migrations import initialize_database


def example_import_kline_data():
    """示例：导入K线数据"""
    print("=" * 60)
    print("示例：导入K线数据")
    print("=" * 60)
    
    # 模拟API数据
    api_data = [
        {
            "symbol": "AAPL.US",
            "candlesticks": [
                {
                    "timestamp": int(time.time() * 1000),
                    "open": 180.0,
                    "high": 185.0,
                    "low": 178.0,
                    "close": 183.5,
                    "volume": 50000000,
                    "turnover": 9175000000.0,
                    "trade_session": 1
                },
                {
                    "timestamp": int((time.time() - 86400) * 1000),  # 昨天
                    "open": 178.5,
                    "high": 182.0,
                    "low": 177.0,
                    "close": 180.0,
                    "volume": 45000000,
                    "turnover": 8100000000.0,
                    "trade_session": 1
                }
            ]
        },
        {
            "symbol": "TSLA.US",
            "candlesticks": [
                {
                    "timestamp": int(time.time() * 1000),
                    "open": 250.0,
                    "high": 255.0,
                    "low": 248.0,
                    "close": 252.5,
                    "volume": 30000000,
                    "turnover": 7575000000.0,
                    "trade_session": 1
                }
            ]
        }
    ]
    
    # 获取服务实例
    kline_service = get_kline_service()
    
    # 导入K线数据
    success_count, fail_count = kline_service.import_kline_data_from_api(api_data, period="1d")
    print(f"导入结果: 成功 {success_count} 条，失败 {fail_count} 条")
    
    # 导入日K线数据
    success_count, fail_count = kline_service.import_daily_kline_data_from_api(api_data)
    print(f"导入日K线数据结果: 成功 {success_count} 条，失败 {fail_count} 条")


def example_query_kline_data():
    """示例：查询K线数据"""
    print("\n" + "=" * 60)
    print("示例：查询K线数据")
    print("=" * 60)
    
    kline_service = get_kline_service()
    
    # 查询AAPL的K线数据
    kline_data = kline_service.get_kline_data_for_symbol("AAPL.US", period="1d", days=7)
    print(f"AAPL最近7天的K线数据: {len(kline_data)} 条")
    
    for data in kline_data:
        print(f"  {datetime.fromtimestamp(data.timestamp/1000).strftime('%Y-%m-%d')}: "
              f"开盘={data.open}, 最高={data.high}, 最低={data.low}, 收盘={data.close}, 成交量={data.volume}")
    
    # 查询日K线数据
    daily_data = kline_service.get_daily_kline_data_for_symbol("AAPL.US", days=7)
    print(f"\nAAPL最近7天的日K线数据: {len(daily_data)} 条")
    
    for data in daily_data:
        print(f"  {data.trade_date}: "
              f"开盘={data.open}, 最高={data.high}, 最低={data.low}, 收盘={data.close}, 成交量={data.volume}")


def example_technical_indicators():
    """示例：计算技术指标"""
    print("\n" + "=" * 60)
    print("示例：计算技术指标")
    print("=" * 60)
    
    kline_service = get_kline_service()
    
    # 获取K线数据
    kline_data = kline_service.get_kline_data_for_symbol("AAPL.US", period="1d", days=30)
    
    if kline_data:
        # 计算技术指标
        indicators = kline_service.calculate_technical_indicators(kline_data)
        
        print(f"计算了 {len(indicators)} 条技术指标数据")
        
        # 显示最新的几条数据
        for indicator in indicators[-5:]:  # 显示最后5条
            date_str = datetime.fromtimestamp(indicator["timestamp"]/1000).strftime('%Y-%m-%d')
            print(f"  {date_str}: 收盘={indicator['close']}, "
                  f"MA5={indicator.get('ma5', 'N/A')}, "
                  f"MA10={indicator.get('ma10', 'N/A')}, "
                  f"MA20={indicator.get('ma20', 'N/A')}, "
                  f"涨跌幅={indicator.get('change_rate', 'N/A')}%")


def example_database_operations():
    """示例：数据库操作"""
    print("\n" + "=" * 60)
    print("示例：数据库操作")
    print("=" * 60)
    
    from src.database.manager import DatabaseManager
    from src.database.models import KlineData, KlineDataDaily
    
    db_manager = DatabaseManager()
    
    # 创建K线数据对象
    kline_data = KlineData(
        symbol="MSFT.US",
        period="1d",
        timestamp=int(time.time() * 1000),
        open=350.0,
        high=355.0,
        low=348.0,
        close=352.5,
        volume=25000000,
        turnover=8812500000.0,
        trade_session=1
    )
    
    # 插入K线数据
    success = db_manager.insert_kline_data(kline_data)
    print(f"插入K线数据: {'成功' if success else '失败'}")
    
    # 查询K线数据
    retrieved_data = db_manager.get_kline_data("MSFT.US", "1d", kline_data.timestamp)
    if retrieved_data:
        print(f"查询到K线数据: {retrieved_data}")
    
    # 创建日K线数据对象
    today = datetime.now().strftime("%Y-%m-%d")
    kline_daily = KlineDataDaily(
        symbol="MSFT.US",
        trade_date=today,
        open=350.0,
        high=355.0,
        low=348.0,
        close=352.5,
        volume=25000000,
        turnover=8812500000.0,
        trade_session=1
    )
    
    # 插入日K线数据
    success = db_manager.insert_kline_daily_data(kline_daily)
    print(f"插入日K线数据: {'成功' if success else '失败'}")
    
    # 查询日K线数据
    retrieved_daily = db_manager.get_kline_daily_data("MSFT.US", today)
    if retrieved_daily:
        print(f"查询到日K线数据: {retrieved_daily}")


def example_statistics():
    """示例：统计信息"""
    print("\n" + "=" * 60)
    print("示例：统计信息")
    print("=" * 60)
    
    kline_service = get_kline_service()
    
    # 获取统计信息
    stats = kline_service.get_kline_statistics()
    
    print("K线数据统计:")
    print(f"  K线数据总数: {stats.get('kline_data_count', 0)}")
    print(f"  日K线数据总数: {stats.get('daily_kline_count', 0)}")
    print(f"  股票数量: {stats.get('symbol_count', 0)}")
    print(f"  最新数据时间: {stats.get('latest_date', 'N/A')}")
    
    print("\n时间周期分布:")
    for period_stat in stats.get('period_statistics', []):
        print(f"  {period_stat['period']}: {period_stat['count']} 条")


def main():
    """主函数"""
    print("🚀 K线数据功能示例")
    
    # 跳过数据库迁移，直接使用现有数据库
    print("✅ 使用现有数据库结构")
    
    try:
        # 运行示例
        example_import_kline_data()
        example_query_kline_data()
        example_technical_indicators()
        example_database_operations()
        example_statistics()
        
        print("\n✅ 所有示例运行完成！")
        return 0
        
    except Exception as e:
        print(f"\n❌ 示例运行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
