#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K线数据清理脚本
用于清理现有的不复权K线数据，为重新导入前复权数据做准备
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('clear_kline_data.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class KlineDataCleaner:
    """K线数据清理器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def get_data_statistics(self) -> Dict[str, Any]:
        """获取当前K线数据统计信息"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 港股数据统计
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_hk")
                hk_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT symbol) FROM kline_data_daily_hk")
                hk_stocks = cursor.fetchone()[0]
                
                cursor.execute("SELECT MIN(trade_date), MAX(trade_date) FROM kline_data_daily_hk")
                hk_dates = cursor.fetchone()
                
                # 美股数据统计
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us")
                us_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT symbol) FROM kline_data_daily_us")
                us_stocks = cursor.fetchone()[0]
                
                cursor.execute("SELECT MIN(trade_date), MAX(trade_date) FROM kline_data_daily_us")
                us_dates = cursor.fetchone()
                
                return {
                    'hk': {
                        'count': hk_count,
                        'stocks': hk_stocks,
                        'earliest_date': hk_dates[0],
                        'latest_date': hk_dates[1]
                    },
                    'us': {
                        'count': us_count,
                        'stocks': us_stocks,
                        'earliest_date': us_dates[0],
                        'latest_date': us_dates[1]
                    }
                }
                
        except Exception as e:
            logger.error(f"获取数据统计失败: {e}")
            return {}
    
    def display_statistics(self, stats: Dict[str, Any]):
        """显示数据统计信息"""
        print("\n📊 当前K线数据统计:")
        print("-" * 70)
        
        if 'hk' in stats:
            hk = stats['hk']
            print(f"港股数据:")
            print(f"  记录数: {hk['count']:,}")
            print(f"  股票数: {hk['stocks']}")
            print(f"  日期范围: {hk['earliest_date']} 至 {hk['latest_date']}")
        
        if 'us' in stats:
            us = stats['us']
            print(f"美股数据:")
            print(f"  记录数: {us['count']:,}")
            print(f"  股票数: {us['stocks']}")
            print(f"  日期范围: {us['earliest_date']} 至 {us['latest_date']}")
        
        print("-" * 70)
    
    def clear_hk_data(self) -> bool:
        """清理港股K线数据"""
        try:
            logger.info("开始清理港股K线数据...")
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取清理前的记录数
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_hk")
                before_count = cursor.fetchone()[0]
                
                # 清理数据
                cursor.execute("DELETE FROM kline_data_daily_hk")
                deleted_count = cursor.rowcount
                
                # 提交事务
                conn.commit()
                
                logger.info(f"港股K线数据清理完成: 删除了 {deleted_count} 条记录")
                return True
                
        except Exception as e:
            logger.error(f"清理港股K线数据失败: {e}")
            return False
    
    def clear_us_data(self) -> bool:
        """清理美股K线数据"""
        try:
            logger.info("开始清理美股K线数据...")
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取清理前的记录数
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us")
                before_count = cursor.fetchone()[0]
                
                # 清理数据
                cursor.execute("DELETE FROM kline_data_daily_us")
                deleted_count = cursor.rowcount
                
                # 提交事务
                conn.commit()
                
                logger.info(f"美股K线数据清理完成: 删除了 {deleted_count} 条记录")
                return True
                
        except Exception as e:
            logger.error(f"清理美股K线数据失败: {e}")
            return False
    
    def clear_all_data(self) -> bool:
        """清理所有K线数据"""
        logger.info("开始清理所有K线数据...")
        
        hk_success = self.clear_hk_data()
        us_success = self.clear_us_data()
        
        if hk_success and us_success:
            logger.info("✅ 所有K线数据清理完成！")
            return True
        else:
            logger.error("❌ K线数据清理失败！")
            return False
    
    def backup_data(self) -> bool:
        """备份现有数据到备份表"""
        try:
            logger.info("开始备份现有K线数据...")
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建备份表（如果不存在）
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS kline_data_daily_hk_backup AS 
                    SELECT * FROM kline_data_daily_hk WHERE 1=0
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS kline_data_daily_us_backup AS 
                    SELECT * FROM kline_data_daily_us WHERE 1=0
                """)
                
                # 备份港股数据
                cursor.execute("INSERT INTO kline_data_daily_hk_backup SELECT * FROM kline_data_daily_hk")
                hk_backup_count = cursor.rowcount
                
                # 备份美股数据
                cursor.execute("INSERT INTO kline_data_daily_us_backup SELECT * FROM kline_data_daily_us")
                us_backup_count = cursor.rowcount
                
                # 提交事务
                conn.commit()
                
                logger.info(f"数据备份完成: 港股 {hk_backup_count} 条，美股 {us_backup_count} 条")
                return True
                
        except Exception as e:
            logger.error(f"数据备份失败: {e}")
            return False
    
    def run(self, backup: bool = True, clear_hk: bool = True, clear_us: bool = True):
        """运行清理流程"""
        try:
            # 显示清理前的统计信息
            logger.info("=== 清理前数据统计 ===")
            stats = self.get_data_statistics()
            self.display_statistics(stats)
            
            # 确认操作
            if stats.get('hk', {}).get('count', 0) > 0 or stats.get('us', {}).get('count', 0) > 0:
                print(f"\n⚠️  警告: 即将清理所有K线数据！")
                if backup:
                    print(f"📦 将先备份数据到备份表")
                print(f"🗑️  将清理: {'港股' if clear_hk else ''} {'美股' if clear_us else ''}")
                
                confirm = input("\n确认继续？(y/N): ").strip().lower()
                if confirm != 'y':
                    logger.info("用户取消操作")
                    return False
            
            # 备份数据
            if backup:
                if not self.backup_data():
                    logger.error("备份失败，停止清理操作")
                    return False
            
            # 清理数据
            success = True
            if clear_hk and clear_us:
                success = self.clear_all_data()
            elif clear_hk:
                success = self.clear_hk_data()
            elif clear_us:
                success = self.clear_us_data()
            
            if success:
                # 显示清理后的统计信息
                logger.info("=== 清理后数据统计 ===")
                stats_after = self.get_data_statistics()
                self.display_statistics(stats_after)
                
                logger.info("✅ K线数据清理完成！现在可以重新导入前复权数据了。")
                return True
            else:
                logger.error("❌ K线数据清理失败！")
                return False
                
        except Exception as e:
            logger.error(f"清理过程失败: {e}")
            return False


def main():
    """主函数"""
    print("K线数据清理工具")
    print("=" * 50)
    
    cleaner = KlineDataCleaner()
    
    # 询问用户操作选项
    print("\n请选择操作:")
    print("1. 只清理港股数据")
    print("2. 只清理美股数据") 
    print("3. 清理所有数据")
    print("4. 只显示统计信息")
    
    choice = input("\n请输入选择 (1-4): ").strip()
    
    if choice == '1':
        success = cleaner.run(backup=True, clear_hk=True, clear_us=False)
    elif choice == '2':
        success = cleaner.run(backup=True, clear_hk=False, clear_us=True)
    elif choice == '3':
        success = cleaner.run(backup=True, clear_hk=True, clear_us=True)
    elif choice == '4':
        stats = cleaner.get_data_statistics()
        cleaner.display_statistics(stats)
        return 0
    else:
        print("无效选择")
        return 1
    
    if success:
        print("✅ 操作完成！")
        return 0
    else:
        print("❌ 操作失败！")
        return 1


if __name__ == "__main__":
    exit(main())
