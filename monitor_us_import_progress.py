#!/usr/bin/env python3
"""
监控美股K线数据导入进度
"""

import sys
import os
from pathlib import Path
import time

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager


def monitor_progress():
    """监控导入进度"""
    db_manager = DatabaseManager()
    
    print("监控美股K线数据导入进度...")
    print("=" * 60)
    
    # 预期总记录数：517只股票 * 1000条记录 = 517,000条
    expected_total = 517 * 1000
    
    while True:
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取总记录数
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us")
                total_records = cursor.fetchone()[0]
                
                # 获取不同股票的数量
                cursor.execute("SELECT COUNT(DISTINCT symbol) FROM kline_data_daily_us")
                unique_stocks = cursor.fetchone()[0]
                
                # 计算进度百分比
                progress_percent = (total_records / expected_total) * 100 if expected_total > 0 else 0
                
                # 获取最新的几条记录
                cursor.execute("""
                    SELECT symbol, trade_date, close 
                    FROM kline_data_daily_us 
                    ORDER BY created_at DESC 
                    LIMIT 5
                """)
                latest_records = cursor.fetchall()
                
                print(f"\r当前进度: {total_records:,} 条记录 ({progress_percent:.1f}%)，{unique_stocks} 只股票", end="", flush=True)
                
                if total_records > 0:
                    print(f"\n最新导入的记录:")
                    for record in latest_records:
                        print(f"  {record[0]} - {record[1]} - 收盘价: ${record[2]}")
                
                # 如果记录数接近预期，可能已经完成
                if total_records >= expected_total * 0.95:  # 95%完成
                    print(f"\n🎉 导入可能已完成！总记录数: {total_records:,}")
                    break
                
                time.sleep(15)  # 每15秒检查一次
                
        except KeyboardInterrupt:
            print(f"\n监控已停止。当前记录数: {total_records:,}")
            break
        except Exception as e:
            print(f"\n监控出错: {e}")
            time.sleep(5)


if __name__ == "__main__":
    monitor_progress()
