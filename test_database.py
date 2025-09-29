#!/usr/bin/env python3
"""
数据库功能测试脚本
用于验证数据库管理功能是否正常工作
"""
import sys
import os
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from database.migrations import initialize_database, get_database_status
from database.service import get_stock_service
from database.models import StockInfo


def test_database_initialization():
    """测试数据库初始化"""
    print("🧪 测试数据库初始化...")
    
    try:
        if initialize_database():
            print("✅ 数据库初始化成功")
            return True
        else:
            print("❌ 数据库初始化失败")
            return False
    except Exception as e:
        print(f"❌ 数据库初始化异常: {e}")
        return False


def test_database_status():
    """测试数据库状态获取"""
    print("\n🧪 测试数据库状态获取...")
    
    try:
        status = get_database_status()
        if "error" in status:
            print(f"❌ 获取状态失败: {status['error']}")
            return False
        
        print(f"✅ 数据库状态正常")
        print(f"   当前版本: {status['current_version']}")
        print(f"   最新版本: {status['total_migrations']}")
        print(f"   是否最新: {'是' if status['is_latest'] else '否'}")
        
        db_info = status.get('database_info', {})
        if db_info:
            print(f"   数据库大小: {db_info.get('database_size_mb', 0)} MB")
            print(f"   股票数量: {db_info.get('stock_count', 0)}")
        
        return True
    except Exception as e:
        print(f"❌ 获取状态异常: {e}")
        return False


def test_stock_operations():
    """测试股票操作"""
    print("\n🧪 测试股票操作...")
    
    try:
        stock_service = get_stock_service()
        
        # 创建测试股票
        test_stock = StockInfo(
            symbol="TEST.US",
            name_cn="测试股票",
            name_en="Test Stock",
            exchange="US",
            currency="USD",
            lot_size=1,
            board="测试"
        )
        
        # 插入股票
        if stock_service.db_manager.insert_stock(test_stock):
            print("✅ 股票插入成功")
        else:
            print("❌ 股票插入失败")
            return False
        
        # 查询股票
        retrieved_stock = stock_service.db_manager.get_stock("TEST.US")
        if retrieved_stock:
            print("✅ 股票查询成功")
            print(f"   股票代码: {retrieved_stock.symbol}")
            print(f"   中文名: {retrieved_stock.name_cn}")
        else:
            print("❌ 股票查询失败")
            return False
        
        # 删除测试股票
        if stock_service.db_manager.delete_stock("TEST.US"):
            print("✅ 股票删除成功")
        else:
            print("❌ 股票删除失败")
            return False
        
        return True
    except Exception as e:
        print(f"❌ 股票操作异常: {e}")
        return False


def test_data_sync():
    """测试数据同步"""
    print("\n🧪 测试数据同步...")
    
    try:
        stock_service = get_stock_service()
        
        # 模拟API数据
        quotes_data = [
            {
                "symbol": "SYNC.US",
                "name_cn": "同步测试",
                "name_en": "Sync Test",
                "exchange": "US",
                "currency": "USD",
                "lot_size": 1,
                "board": "测试"
            }
        ]
        
        # 同步数据
        success_count, fail_count = stock_service.sync_stock_data(quotes_data)
        
        if success_count > 0:
            print(f"✅ 数据同步成功: {success_count} 条")
        else:
            print(f"❌ 数据同步失败: {fail_count} 条")
            return False
        
        # 清理测试数据
        stock_service.db_manager.delete_stock("SYNC.US")
        
        return True
    except Exception as e:
        print(f"❌ 数据同步异常: {e}")
        return False


def test_backup_restore():
    """测试备份恢复"""
    print("\n🧪 测试备份恢复...")
    
    try:
        stock_service = get_stock_service()
        
        # 备份数据库
        if stock_service.backup_database("test_backup"):
            print("✅ 数据库备份成功")
        else:
            print("❌ 数据库备份失败")
            return False
        
        return True
    except Exception as e:
        print(f"❌ 备份恢复异常: {e}")
        return False


def main():
    """主测试函数"""
    print("🚀 开始数据库功能测试...\n")
    
    tests = [
        test_database_initialization,
        test_database_status,
        test_stock_operations,
        test_data_sync,
        test_backup_restore
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
    
    print(f"\n📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！数据库功能正常")
        return 0
    else:
        print("⚠️  部分测试失败，请检查数据库配置")
        return 1


if __name__ == "__main__":
    sys.exit(main())
