# src/database/examples.py
"""
数据库使用示例
展示如何使用数据库管理功能
"""
import json
from typing import List
from .service import get_stock_service
from .models import StockInfo, StockInfoFilter
from .manager import DatabaseManager
from .migrations import initialize_database


def example_basic_usage():
    """基本使用示例"""
    print("=== 基本使用示例 ===")
    
    # 1. 初始化数据库
    print("1. 初始化数据库...")
    if initialize_database():
        print("✅ 数据库初始化成功")
    else:
        print("❌ 数据库初始化失败")
        return
    
    # 2. 创建股票信息
    print("\n2. 创建股票信息...")
    stock = StockInfo(
        symbol="700.HK",
        name_cn="腾讯控股",
        name_en="Tencent Holdings",
        name_hk="騰訊控股",
        exchange="HK",
        currency="HKD",
        lot_size=100,
        total_shares=1000000000,
        circulating_shares=950000000,
        eps="12.5",
        eps_ttm="13.2",
        bps="45.8",
        dividend_yield="0.5",
        stock_derivatives=[1, 2],  # 期权和期货
        board="科技"
    )
    
    # 3. 插入股票信息
    db_manager = DatabaseManager()
    if db_manager.insert_stock(stock):
        print("✅ 股票信息插入成功")
    else:
        print("❌ 股票信息插入失败")
    
    # 4. 查询股票信息
    print("\n3. 查询股票信息...")
    retrieved_stock = db_manager.get_stock("700.HK")
    if retrieved_stock:
        print(f"✅ 找到股票: {retrieved_stock}")
    else:
        print("❌ 未找到股票")


def example_batch_operations():
    """批量操作示例"""
    print("\n=== 批量操作示例 ===")
    
    # 创建多个股票信息
    stocks = [
        StockInfo(
            symbol="AAPL.US",
            name_cn="苹果公司",
            name_en="Apple Inc.",
            exchange="US",
            currency="USD",
            lot_size=1,
            board="科技"
        ),
        StockInfo(
            symbol="TSLA.US",
            name_cn="特斯拉",
            name_en="Tesla Inc.",
            exchange="US",
            currency="USD",
            lot_size=1,
            board="汽车"
        ),
        StockInfo(
            symbol="BABA.US",
            name_cn="阿里巴巴",
            name_en="Alibaba Group",
            exchange="US",
            currency="USD",
            lot_size=1,
            board="电商"
        )
    ]
    
    # 批量插入
    db_manager = DatabaseManager()
    success_count, fail_count = db_manager.insert_stocks_batch(stocks)
    print(f"批量插入结果: 成功 {success_count} 条，失败 {fail_count} 条")


def example_filtering():
    """过滤查询示例"""
    print("\n=== 过滤查询示例 ===")
    
    db_manager = DatabaseManager()
    
    # 1. 按交易所过滤
    print("1. 按交易所过滤 (US):")
    filter_obj = StockInfoFilter()
    filter_obj.exchange = "US"
    us_stocks = db_manager.get_stocks(filter_obj)
    print(f"找到 {len(us_stocks)} 只美股")
    
    # 2. 按板块过滤
    print("\n2. 按板块过滤 (科技):")
    filter_obj = StockInfoFilter()
    filter_obj.board = "科技"
    tech_stocks = db_manager.get_stocks(filter_obj)
    print(f"找到 {len(tech_stocks)} 只科技股")
    
    # 3. 限制返回数量
    print("\n3. 限制返回数量 (前5只):")
    filter_obj = StockInfoFilter()
    filter_obj.limit = 5
    limited_stocks = db_manager.get_stocks(filter_obj)
    print(f"返回前 {len(limited_stocks)} 只股票")


def example_service_usage():
    """服务层使用示例"""
    print("\n=== 服务层使用示例 ===")
    
    stock_service = get_stock_service()
    
    # 1. 获取统计信息
    print("1. 获取统计信息:")
    stats = stock_service.get_stock_statistics()
    print(f"总股票数: {stats.get('total_stocks', 0)}")
    print(f"按交易所分布: {stats.get('by_exchange', {})}")
    print(f"按货币分布: {stats.get('by_currency', {})}")
    print(f"有衍生品的股票数: {stats.get('with_derivatives', 0)}")
    
    # 2. 搜索股票
    print("\n2. 搜索股票:")
    us_tech_stocks = stock_service.search_stocks(
        exchange="US",
        board="科技",
        limit=3
    )
    print(f"找到 {len(us_tech_stocks)} 只美股科技股")
    
    # 3. 获取数据库信息
    print("\n3. 数据库信息:")
    db_info = stock_service.get_database_info()
    print(f"数据库大小: {db_info.get('database_size_mb', 0)} MB")
    print(f"股票数量: {db_info.get('stock_count', 0)}")


def example_data_sync():
    """数据同步示例"""
    print("\n=== 数据同步示例 ===")
    
    # 模拟从API获取的行情数据
    quotes_data = [
        {
            "symbol": "700.HK",
            "name_cn": "腾讯控股",
            "name_en": "Tencent Holdings",
            "exchange": "HK",
            "currency": "HKD",
            "lot_size": 100,
            "last_done": 350.0,
            "change_rate": 2.5
        },
        {
            "symbol": "AAPL.US",
            "name_cn": "苹果公司",
            "name_en": "Apple Inc.",
            "exchange": "US",
            "currency": "USD",
            "lot_size": 1,
            "last_done": 150.0,
            "change_rate": -1.2
        }
    ]
    
    # 同步数据到数据库
    stock_service = get_stock_service()
    success_count, fail_count = stock_service.sync_stock_data(quotes_data)
    print(f"数据同步结果: 成功 {success_count} 条，失败 {fail_count} 条")


def example_backup_restore():
    """备份恢复示例"""
    print("\n=== 备份恢复示例 ===")
    
    db_manager = DatabaseManager()
    
    # 1. 备份数据库
    print("1. 备份数据库...")
    if db_manager.backup_database("example_backup"):
        print("✅ 备份成功")
    else:
        print("❌ 备份失败")
    
    # 2. 获取数据库信息
    print("\n2. 数据库信息:")
    db_info = db_manager.get_database_info()
    print(f"数据库大小: {db_info.get('database_size_mb', 0)} MB")
    print(f"股票数量: {db_info.get('stock_count', 0)}")


def run_all_examples():
    """运行所有示例"""
    print("🚀 开始运行数据库使用示例...\n")
    
    try:
        example_basic_usage()
        example_batch_operations()
        example_filtering()
        example_service_usage()
        example_data_sync()
        example_backup_restore()
        
        print("\n✅ 所有示例运行完成！")
        
    except Exception as e:
        print(f"\n❌ 示例运行失败: {e}")


if __name__ == "__main__":
    run_all_examples()
