#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试K线数据导入功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.longport_client import build_lp_client
from longport.openapi import Period, AdjustType


def test_get_stock_symbols():
    """测试获取股票代码"""
    print("测试获取股票代码...")
    
    db_manager = DatabaseManager()
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # 获取港股代码 (SEHK交易所)
            cursor.execute("""
                SELECT symbol FROM stocks_static_info 
                WHERE exchange = 'SEHK' 
                ORDER BY symbol
                LIMIT 5
            """)
            hk_symbols = [row[0] for row in cursor.fetchall()]
            
            # 获取美股代码 (NYSE, NASD, AMEX交易所)
            cursor.execute("""
                SELECT symbol FROM stocks_static_info 
                WHERE exchange IN ('NYSE', 'NASD', 'AMEX')
                ORDER BY symbol
                LIMIT 5
            """)
            us_symbols = [row[0] for row in cursor.fetchall()]
            
            print(f"港股代码示例: {hk_symbols}")
            print(f"美股代码示例: {us_symbols}")
            
            return hk_symbols, us_symbols
            
    except Exception as e:
        print(f"获取股票代码失败: {e}")
        return [], []


def test_get_kline_data():
    """测试获取K线数据"""
    print("\n测试获取K线数据...")
    
    try:
        client = build_lp_client()
        
        # 测试港股
        print("测试港股 700.HK...")
        hk_data = client.get_candlesticks(
            symbol="700.HK",
            period=Period.Day,
            count=5,
            adjust_type=AdjustType.NoAdjust
        )
        
        if hk_data:
            print(f"港股数据获取成功，共 {len(hk_data)} 条")
            print("第一条数据:", hk_data[0])
        else:
            print("港股数据获取失败")
        
        # 测试美股
        print("\n测试美股 AAPL.US...")
        us_data = client.get_candlesticks(
            symbol="AAPL.US",
            period=Period.Day,
            count=5,
            adjust_type=AdjustType.NoAdjust
        )
        
        if us_data:
            print(f"美股数据获取成功，共 {len(us_data)} 条")
            print("第一条数据:", us_data[0])
        else:
            print("美股数据获取失败")
            
    except Exception as e:
        print(f"获取K线数据失败: {e}")


def test_database_insert():
    """测试数据库插入"""
    print("\n测试数据库插入...")
    
    try:
        from src.database.models import KlineDataDailyHK, KlineDataDailyUS
        from datetime import datetime
        
        db_manager = DatabaseManager()
        
        # 测试港股数据插入
        hk_data = KlineDataDailyHK(
            symbol="700.HK",
            trade_date="2024-01-01",
            date="2024-01-01 16:00:00",
            open=100.0,
            high=105.0,
            low=98.0,
            close=102.0,
            volume=1000000,
            turnover=102000000.0,
            trade_session=1
        )
        
        success = db_manager.insert_kline_data_daily_hk(hk_data)
        print(f"港股数据插入: {'成功' if success else '失败'}")
        
        # 测试美股数据插入
        us_data = KlineDataDailyUS(
            symbol="AAPL.US",
            trade_date="2024-01-01",
            date="2024-01-01 21:00:00",
            open=200.0,
            high=205.0,
            low=198.0,
            close=202.0,
            volume=50000000,
            turnover=10100000000.0,
            trade_session=1
        )
        
        success = db_manager.insert_kline_data_daily_us(us_data)
        print(f"美股数据插入: {'成功' if success else '失败'}")
        
    except Exception as e:
        print(f"数据库插入测试失败: {e}")


def main():
    """主函数"""
    print("开始测试K线数据导入功能...")
    
    # 测试获取股票代码
    hk_symbols, us_symbols = test_get_stock_symbols()
    
    # 测试获取K线数据
    test_get_kline_data()
    
    # 测试数据库插入
    test_database_insert()
    
    print("\n测试完成！")


if __name__ == "__main__":
    main()