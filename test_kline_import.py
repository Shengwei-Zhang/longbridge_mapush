#!/usr/bin/env python3
"""
测试K线数据导入功能
使用LongPort的candlesticks方法获取K线数据并导入到数据库
"""
import sys
from pathlib import Path
from datetime import datetime
import time

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.longport_client import build_lp_client
from src.database.kline_service import get_kline_service
from src.database.manager import DatabaseManager
from src.database.models import KlineData, KlineDataDaily
from src.database.migrations import initialize_database


def test_candlesticks_api():
    """测试LongPort candlesticks API"""
    print("=" * 60)
    print("测试 LongPort candlesticks API")
    print("=" * 60)
    
    try:
        # 构建LongPort客户端
        client = build_lp_client()
        qc = client.qc
        
        print("✅ LongPort客户端初始化成功")
        
        # 检查是否有candlesticks方法
        if not hasattr(qc, 'candlesticks'):
            print("❌ QuoteContext没有candlesticks方法")
            return False
        
        print("✅ 找到candlesticks方法")
        
        # 导入Period和AdjustType
        try:
            from longport.openapi import Period, AdjustType
            print("✅ 成功导入Period和AdjustType")
        except ImportError as e:
            print(f"❌ 导入Period和AdjustType失败: {e}")
            return False
        
        # 调用candlesticks方法
        print("📊 正在获取700.HK的K线数据...")
        print("参数: symbol='700.HK', period=Period.Day, count=1000, adjust=AdjustType.NoAdjust")
        
        try:
            candlesticks = qc.candlesticks("700.HK", Period.Day, 1000, AdjustType.NoAdjust)
            print(f"✅ 成功获取K线数据，共 {len(candlesticks)} 条")
            
            # 显示前几条数据
            if candlesticks:
                print("\n📈 前5条K线数据:")
                for i, candle in enumerate(candlesticks[:5]):
                    # 处理时间戳，可能是datetime对象或整数
                    if hasattr(candle.timestamp, 'timestamp'):
                        # 如果是datetime对象
                        timestamp_ms = int(candle.timestamp.timestamp() * 1000)
                        time_str = candle.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        # 如果是整数时间戳
                        timestamp_ms = int(candle.timestamp)
                        time_str = datetime.fromtimestamp(timestamp_ms/1000).strftime('%Y-%m-%d %H:%M:%S')
                    
                    print(f"  {i+1}. 时间: {time_str}")
                    print(f"     开盘: {candle.open}, 最高: {candle.high}, 最低: {candle.low}, 收盘: {candle.close}")
                    print(f"     成交量: {candle.volume}, 成交额: {candle.turnover}")
                    print(f"     交易时段: {candle.trade_session}")
                    print()
            
            return candlesticks
            
        except Exception as e:
            print(f"❌ 调用candlesticks方法失败: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        print(f"❌ 初始化LongPort客户端失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_kline_data_import(candlesticks_data):
    """测试K线数据导入到数据库"""
    print("=" * 60)
    print("测试K线数据导入到数据库")
    print("=" * 60)
    
    if not candlesticks_data:
        print("❌ 没有K线数据可导入")
        return False
    
    try:
        # 初始化数据库
        if not initialize_database():
            print("❌ 数据库初始化失败")
            return False
        
        print("✅ 数据库初始化成功")
        
        # 获取K线数据服务
        kline_service = get_kline_service()
        print("✅ K线数据服务初始化成功")
        
        # 转换数据格式
        print("🔄 正在转换数据格式...")
        api_data = [{
            "symbol": "700.HK",
            "candlesticks": []
        }]
        
        for candle in candlesticks_data:
            # 处理时间戳
            if hasattr(candle.timestamp, 'timestamp'):
                # 如果是datetime对象
                timestamp_ms = int(candle.timestamp.timestamp() * 1000)
            else:
                # 如果是整数时间戳
                timestamp_ms = int(candle.timestamp)
            
            candle_dict = {
                "timestamp": timestamp_ms,
                "open": float(candle.open),
                "high": float(candle.high),
                "low": float(candle.low),
                "close": float(candle.close),
                "volume": int(candle.volume),
                "turnover": float(candle.turnover) if candle.turnover else None,
                "trade_session": int(candle.trade_session) if candle.trade_session else None
            }
            api_data[0]["candlesticks"].append(candle_dict)
        
        print(f"✅ 数据格式转换完成，共 {len(api_data[0]['candlesticks'])} 条K线数据")
        
        # 导入K线数据
        print("📥 正在导入K线数据到数据库...")
        success_count, fail_count = kline_service.import_kline_data_from_api(api_data, period="1d")
        print(f"✅ K线数据导入完成: 成功 {success_count} 条，失败 {fail_count} 条")
        
        # 导入日K线数据
        print("📥 正在导入日K线数据到数据库...")
        success_count, fail_count = kline_service.import_daily_kline_data_from_api(api_data)
        print(f"✅ 日K线数据导入完成: 成功 {success_count} 条，失败 {fail_count} 条")
        
        return True
        
    except Exception as e:
        print(f"❌ K线数据导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_kline_data_query():
    """测试K线数据查询"""
    print("=" * 60)
    print("测试K线数据查询")
    print("=" * 60)
    
    try:
        kline_service = get_kline_service()
        
        # 查询K线数据
        print("🔍 查询700.HK的K线数据...")
        kline_data = kline_service.get_kline_data_for_symbol("700.HK", period="1d", days=30)
        print(f"✅ 查询到 {len(kline_data)} 条K线数据")
        
        if kline_data:
            print("\n📊 最近5条K线数据:")
            for i, data in enumerate(kline_data[-5:]):
                date_str = datetime.fromtimestamp(data.timestamp/1000).strftime('%Y-%m-%d')
                print(f"  {i+1}. {date_str}: 开盘={data.open}, 最高={data.high}, 最低={data.low}, 收盘={data.close}, 成交量={data.volume}")
        
        # 查询日K线数据
        print("\n🔍 查询700.HK的日K线数据...")
        daily_data = kline_service.get_daily_kline_data_for_symbol("700.HK", days=30)
        print(f"✅ 查询到 {len(daily_data)} 条日K线数据")
        
        if daily_data:
            print("\n📊 最近5条日K线数据:")
            for i, data in enumerate(daily_data[-5:]):
                print(f"  {i+1}. {data.trade_date}: 开盘={data.open}, 最高={data.high}, 最低={data.low}, 收盘={data.close}, 成交量={data.volume}")
        
        return True
        
    except Exception as e:
        print(f"❌ K线数据查询失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_technical_indicators():
    """测试技术指标计算"""
    print("=" * 60)
    print("测试技术指标计算")
    print("=" * 60)
    
    try:
        kline_service = get_kline_service()
        
        # 获取K线数据
        kline_data = kline_service.get_kline_data_for_symbol("700.HK", period="1d", days=30)
        
        if not kline_data:
            print("❌ 没有K线数据可计算技术指标")
            return False
        
        print(f"📊 获取到 {len(kline_data)} 条K线数据")
        
        # 计算技术指标
        print("🧮 正在计算技术指标...")
        indicators = kline_service.calculate_technical_indicators(kline_data)
        print(f"✅ 技术指标计算完成，共 {len(indicators)} 条")
        
        if indicators:
            print("\n📈 最近5条技术指标数据:")
            for i, indicator in enumerate(indicators[-5:]):
                date_str = datetime.fromtimestamp(indicator["timestamp"]/1000).strftime('%Y-%m-%d')
                print(f"  {i+1}. {date_str}:")
                print(f"     收盘: {indicator['close']}")
                print(f"     MA5: {indicator.get('ma5', 'N/A')}")
                print(f"     MA10: {indicator.get('ma10', 'N/A')}")
                print(f"     MA20: {indicator.get('ma20', 'N/A')}")
                print(f"     涨跌幅: {indicator.get('change_rate', 'N/A')}%")
                print(f"     成交量比: {indicator.get('volume_ratio', 'N/A')}")
                print()
        
        return True
        
    except Exception as e:
        print(f"❌ 技术指标计算失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_database_statistics():
    """测试数据库统计信息"""
    print("=" * 60)
    print("测试数据库统计信息")
    print("=" * 60)
    
    try:
        kline_service = get_kline_service()
        
        # 获取统计信息
        stats = kline_service.get_kline_statistics()
        
        print("📊 K线数据统计:")
        print(f"  K线数据总数: {stats.get('kline_data_count', 0)}")
        print(f"  日K线数据总数: {stats.get('daily_kline_count', 0)}")
        print(f"  股票数量: {stats.get('symbol_count', 0)}")
        print(f"  最新数据时间: {stats.get('latest_date', 'N/A')}")
        
        print("\n📈 时间周期分布:")
        for period_stat in stats.get('period_statistics', []):
            print(f"  {period_stat['period']}: {period_stat['count']} 条")
        
        return True
        
    except Exception as e:
        print(f"❌ 获取统计信息失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("🚀 K线数据导入测试")
    print("=" * 60)
    
    # 测试步骤
    candlesticks_data = None
    
    # 步骤1: 获取K线数据
    print(f"\n🔄 执行步骤: 获取K线数据")
    try:
        candlesticks_data = test_candlesticks_api()
        results = [("获取K线数据", candlesticks_data is not False)]
    except Exception as e:
        print(f"❌ 步骤 获取K线数据 执行失败: {e}")
        results = [("获取K线数据", False)]
        return 1
    
    # 步骤2: 导入K线数据
    if candlesticks_data:
        print(f"\n🔄 执行步骤: 导入K线数据")
        try:
            result = test_kline_data_import(candlesticks_data)
            results.append(("导入K线数据", result))
        except Exception as e:
            print(f"❌ 步骤 导入K线数据 执行失败: {e}")
            results.append(("导入K线数据", False))
    else:
        print(f"\n🔄 跳过步骤: 导入K线数据 (没有数据)")
        results.append(("导入K线数据", False))
    
    # 步骤3-5: 其他测试
    other_steps = [
        ("查询K线数据", test_kline_data_query),
        ("计算技术指标", test_technical_indicators),
        ("数据库统计", test_database_statistics)
    ]
    
    for step_name, step_func in other_steps:
        print(f"\n🔄 执行步骤: {step_name}")
        try:
            result = step_func()
            results.append((step_name, result))
        except Exception as e:
            print(f"❌ 步骤 {step_name} 执行失败: {e}")
            results.append((step_name, False))
    
    # 显示测试结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    for step_name, success in results:
        status = "✅ 成功" if success else "❌ 失败"
        print(f"  {step_name}: {status}")
    
    success_count = sum(1 for _, success in results if success)
    total_count = len(results)
    
    print(f"\n📊 总体结果: {success_count}/{total_count} 个步骤成功")
    
    if success_count == total_count:
        print("🎉 所有测试通过！K线数据功能正常工作")
        return 0
    else:
        print("⚠️  部分测试失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
