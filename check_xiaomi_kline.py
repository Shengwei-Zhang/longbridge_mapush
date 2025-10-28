#!/usr/bin/env python3
"""
检查小米10月23日K线数据
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.database.manager import DatabaseManager
from src.utils.drop_utils import latest_drops_for_symbol, calculate_daily_change_rate

def check_xiaomi_kline_data():
    """检查小米10月23日K线数据"""
    symbol = "1810.HK"
    target_date = "2025-10-23"
    
    print(f"=== 检查小米股票 ({symbol}) K线数据 ===")
    
    try:
        db = DatabaseManager()
        
        # 1. 查询指定日期的K线数据
        print(f"\n1. 查询 {target_date} 的K线数据:")
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT trade_date, open, high, low, close, volume, turnover
                FROM kline_data_daily_hk 
                WHERE symbol = ? AND trade_date = ?
            """, (symbol, target_date))
            
            result = cursor.fetchone()
            
            if result:
                trade_date, open_price, high, low, close, volume, turnover = result
                print(f"   交易日期: {trade_date}")
                print(f"   开盘价: {open_price}")
                print(f"   最高价: {high}")
                print(f"   最低价: {low}")
                print(f"   收盘价: {close}")
                print(f"   成交量: {volume:,}")
                print(f"   成交额: {turnover:,}")
            else:
                print(f"   未找到 {target_date} 的K线数据")
                return
        
        # 2. 查询前后几天的数据对比
        print(f"\n2. 查询前后几天的收盘价对比:")
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT trade_date, close
                FROM kline_data_daily_hk 
                WHERE symbol = ? 
                AND trade_date BETWEEN '2025-10-20' AND '2025-10-25'
                ORDER BY trade_date
            """, (symbol,))
            
            results = cursor.fetchall()
            
            for trade_date, close_price in results:
                print(f"   {trade_date}: {close_price}")
        
        # 3. 计算日涨跌幅
        print(f"\n3. 计算日涨跌幅:")
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT trade_date, close
                FROM kline_data_daily_hk 
                WHERE symbol = ? 
                ORDER BY trade_date DESC 
                LIMIT 2
            """, (symbol,))
            
            results = cursor.fetchall()
            
            if len(results) >= 2:
                current_date, current_close = results[0]
                prev_date, prev_close = results[1]
                
                print(f"   当前日期: {current_date}, 收盘价: {current_close}")
                print(f"   前一日期: {prev_date}, 收盘价: {prev_close}")
                
                # 手动计算日涨跌幅
                manual_change = calculate_daily_change_rate(current_close, prev_close)
                print(f"   手动计算日涨跌幅: {manual_change}%")
                
                # 判断涨跌
                if manual_change > 0:
                    print(f"   结果: 上涨 {manual_change}%")
                elif manual_change < 0:
                    print(f"   结果: 下跌 {abs(manual_change)}%")
                else:
                    print(f"   结果: 平盘")
            else:
                print("   数据不足，无法计算日涨跌幅")
        
        # 4. 使用函数计算各周期跌幅
        print(f"\n4. 使用函数计算各周期跌幅:")
        drops_info = latest_drops_for_symbol(db, symbol, "hk")
        if drops_info:
            for period, info in drops_info.items():
                drop = info.get('drop', 0)
                peak_price = info.get('peak_price', 0)
                peak_date = info.get('peak_date', '')
                
                if period == "daily":
                    prev_close = info.get('prev_close', 0)
                    prev_date = info.get('prev_date', '')
                    print(f"   {period}: {drop}% (当前: {peak_price}, 前一日: {prev_close} on {prev_date})")
                else:
                    print(f"   {period}: {drop}% (当前: {peak_price}, 峰值: {peak_price} on {peak_date})")
        else:
            print("   无法获取跌幅信息")
            
    except Exception as e:
        print(f"检查失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_xiaomi_kline_data()
