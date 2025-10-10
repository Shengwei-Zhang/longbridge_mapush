#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股K线数据统计分析脚本
分析kline_data_daily_us表的数据情况
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any, List, Tuple
from datetime import datetime, timedelta
import logging
from collections import defaultdict

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class USKlineDataAnalyzer:
    """美股K线数据分析器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def get_basic_statistics(self) -> Dict[str, Any]:
        """获取基本统计信息"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 总记录数
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us")
                total_count = cursor.fetchone()[0]
                
                # 股票数量
                cursor.execute("SELECT COUNT(DISTINCT symbol) FROM kline_data_daily_us")
                stock_count = cursor.fetchone()[0]
                
                # 日期范围
                cursor.execute("SELECT MIN(trade_date), MAX(trade_date) FROM kline_data_daily_us")
                min_date, max_date = cursor.fetchone()
                
                # 价格统计
                cursor.execute("""
                    SELECT 
                        MIN(open) as min_open, MAX(open) as max_open,
                        MIN(high) as min_high, MAX(high) as max_high,
                        MIN(low) as min_low, MAX(low) as max_low,
                        MIN(close) as min_close, MAX(close) as max_close,
                        AVG(volume) as avg_volume, MAX(volume) as max_volume,
                        AVG(turnover) as avg_turnover, MAX(turnover) as max_turnover
                    FROM kline_data_daily_us
                """)
                price_stats = cursor.fetchone()
                
                return {
                    'total_count': total_count,
                    'stock_count': stock_count,
                    'min_date': min_date,
                    'max_date': max_date,
                    'price_stats': price_stats
                }
                
        except Exception as e:
            logger.error(f"获取基本统计信息失败: {e}")
            return {}
    
    def get_stock_statistics(self) -> List[Dict[str, Any]]:
        """获取每只股票的统计信息"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = """
                SELECT 
                    symbol,
                    COUNT(*) as record_count,
                    MIN(trade_date) as earliest_date,
                    MAX(trade_date) as latest_date,
                    AVG(volume) as avg_volume,
                    MAX(volume) as max_volume,
                    AVG(turnover) as avg_turnover,
                    MAX(turnover) as max_turnover,
                    AVG(close) as avg_close,
                    MIN(close) as min_close,
                    MAX(close) as max_close
                FROM kline_data_daily_us
                GROUP BY symbol
                ORDER BY max_turnover DESC
                """
                
                cursor.execute(sql)
                results = cursor.fetchall()
                
                stocks = []
                for row in results:
                    stocks.append({
                        'symbol': row[0],
                        'record_count': row[1],
                        'earliest_date': row[2],
                        'latest_date': row[3],
                        'avg_volume': row[4],
                        'max_volume': row[5],
                        'avg_turnover': row[6],
                        'max_turnover': row[7],
                        'avg_close': row[8],
                        'min_close': row[9],
                        'max_close': row[10]
                    })
                
                return stocks
                
        except Exception as e:
            logger.error(f"获取股票统计信息失败: {e}")
            return []
    
    def get_date_distribution(self) -> Dict[str, int]:
        """获取日期分布统计"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 按年份统计
                cursor.execute("""
                    SELECT 
                        substr(trade_date, 1, 4) as year,
                        COUNT(*) as count
                    FROM kline_data_daily_us
                    GROUP BY substr(trade_date, 1, 4)
                    ORDER BY year
                """)
                year_stats = dict(cursor.fetchall())
                
                # 按月份统计（最近一年）
                cursor.execute("""
                    SELECT 
                        substr(trade_date, 1, 7) as month,
                        COUNT(*) as count
                    FROM kline_data_daily_us
                    WHERE trade_date >= date('now', '-1 year')
                    GROUP BY substr(trade_date, 1, 7)
                    ORDER BY month
                """)
                month_stats = dict(cursor.fetchall())
                
                return {
                    'year_distribution': year_stats,
                    'month_distribution': month_stats
                }
                
        except Exception as e:
            logger.error(f"获取日期分布统计失败: {e}")
            return {}
    
    def get_top_stocks_by_turnover(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取成交额最高的股票"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = """
                SELECT 
                    symbol,
                    MAX(turnover) as max_turnover,
                    AVG(turnover) as avg_turnover,
                    COUNT(*) as record_count,
                    MAX(trade_date) as latest_date
                FROM kline_data_daily_us
                WHERE turnover IS NOT NULL AND turnover > 0
                GROUP BY symbol
                ORDER BY max_turnover DESC
                LIMIT ?
                """
                
                cursor.execute(sql, (limit,))
                results = cursor.fetchall()
                
                top_stocks = []
                for row in results:
                    top_stocks.append({
                        'symbol': row[0],
                        'max_turnover': row[1],
                        'avg_turnover': row[2],
                        'record_count': row[3],
                        'latest_date': row[4]
                    })
                
                return top_stocks
                
        except Exception as e:
            logger.error(f"获取成交额最高股票失败: {e}")
            return []
    
    def get_data_quality_check(self) -> Dict[str, Any]:
        """数据质量检查"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查空值
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE symbol IS NULL")
                null_symbols = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE trade_date IS NULL")
                null_dates = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE open IS NULL")
                null_opens = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE close IS NULL")
                null_closes = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE volume IS NULL")
                null_volumes = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE turnover IS NULL")
                null_turnovers = cursor.fetchone()[0]
                
                # 检查重复数据
                cursor.execute("""
                    SELECT COUNT(*) - COUNT(DISTINCT symbol, trade_date) as duplicates
                    FROM kline_data_daily_us
                """)
                duplicates = cursor.fetchone()[0]
                
                # 检查异常价格
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE open <= 0 OR close <= 0")
                invalid_prices = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM kline_data_daily_us WHERE high < low")
                invalid_high_low = cursor.fetchone()[0]
                
                return {
                    'null_symbols': null_symbols,
                    'null_dates': null_dates,
                    'null_opens': null_opens,
                    'null_closes': null_closes,
                    'null_volumes': null_volumes,
                    'null_turnovers': null_turnovers,
                    'duplicates': duplicates,
                    'invalid_prices': invalid_prices,
                    'invalid_high_low': invalid_high_low
                }
                
        except Exception as e:
            logger.error(f"数据质量检查失败: {e}")
            return {}
    
    def display_basic_statistics(self, stats: Dict[str, Any]):
        """显示基本统计信息"""
        print("\n📊 美股K线数据基本统计:")
        print("=" * 60)
        print(f"总记录数: {stats.get('total_count', 'N/A'):,}")
        print(f"股票数量: {stats.get('stock_count', 'N/A'):,}")
        print(f"最早日期: {stats.get('min_date', 'N/A')}")
        print(f"最晚日期: {stats.get('max_date', 'N/A')}")
        
        price_stats = stats.get('price_stats')
        if price_stats:
            print(f"\n价格统计:")
            print(f"  开盘价: {price_stats[0]:.2f} - {price_stats[1]:.2f}")
            print(f"  最高价: {price_stats[2]:.2f} - {price_stats[3]:.2f}")
            print(f"  最低价: {price_stats[4]:.2f} - {price_stats[5]:.2f}")
            print(f"  收盘价: {price_stats[6]:.2f} - {price_stats[7]:.2f}")
            print(f"  平均成交量: {price_stats[8]:,.0f}")
            print(f"  最大成交量: {price_stats[9]:,}")
            print(f"  平均成交额: {price_stats[10]:,.0f}")
            print(f"  最大成交额: {price_stats[11]:,}")
        print("=" * 60)
    
    def display_top_stocks(self, top_stocks: List[Dict[str, Any]]):
        """显示成交额最高的股票"""
        print(f"\n🏆 成交额最高的前{len(top_stocks)}只股票:")
        print("-" * 80)
        print(f"{'排名':<4} {'股票代码':<12} {'最大成交额':<15} {'平均成交额':<15} {'记录数':<8} {'最新日期'}")
        print("-" * 80)
        
        for i, stock in enumerate(top_stocks, 1):
            print(f"{i:<4} {stock['symbol']:<12} {stock['max_turnover']:>12,.0f} {stock['avg_turnover']:>12,.0f} {stock['record_count']:>6} {stock['latest_date']}")
        print("-" * 80)
    
    def display_date_distribution(self, date_dist: Dict[str, Any]):
        """显示日期分布统计"""
        print("\n📅 日期分布统计:")
        print("-" * 40)
        
        year_dist = date_dist.get('year_distribution', {})
        if year_dist:
            print("按年份分布:")
            for year, count in sorted(year_dist.items()):
                print(f"  {year}: {count:,} 条记录")
        
        month_dist = date_dist.get('month_distribution', {})
        if month_dist:
            print(f"\n最近12个月分布:")
            for month, count in sorted(month_dist.items()):
                print(f"  {month}: {count:,} 条记录")
        print("-" * 40)
    
    def display_data_quality(self, quality: Dict[str, Any]):
        """显示数据质量检查结果"""
        print("\n🔍 数据质量检查:")
        print("-" * 40)
        
        total_records = quality.get('total_count', 0)
        if total_records == 0:
            print("无法获取总记录数，跳过质量检查")
            return
        
        print(f"空值检查:")
        print(f"  空股票代码: {quality.get('null_symbols', 0)}")
        print(f"  空交易日期: {quality.get('null_dates', 0)}")
        print(f"  空开盘价: {quality.get('null_opens', 0)}")
        print(f"  空收盘价: {quality.get('null_closes', 0)}")
        print(f"  空成交量: {quality.get('null_volumes', 0)}")
        print(f"  空成交额: {quality.get('null_turnovers', 0)}")
        
        print(f"\n数据完整性检查:")
        print(f"  重复记录: {quality.get('duplicates', 0)}")
        print(f"  无效价格: {quality.get('invalid_prices', 0)}")
        print(f"  最高价<最低价: {quality.get('invalid_high_low', 0)}")
        print("-" * 40)
    
    def run_analysis(self):
        """运行完整分析"""
        print("开始分析美股K线数据...")
        
        # 基本统计
        basic_stats = self.get_basic_statistics()
        if basic_stats:
            self.display_basic_statistics(basic_stats)
        
        # 成交额最高的股票
        top_stocks = self.get_top_stocks_by_turnover(20)
        if top_stocks:
            self.display_top_stocks(top_stocks)
        
        # 日期分布
        date_dist = self.get_date_distribution()
        if date_dist:
            self.display_date_distribution(date_dist)
        
        # 数据质量检查
        quality = self.get_data_quality_check()
        if quality:
            # 添加总记录数到质量检查结果中
            quality['total_count'] = basic_stats.get('total_count', 0)
            self.display_data_quality(quality)
        
        print("\n✅ 分析完成！")


def main():
    """主函数"""
    analyzer = USKlineDataAnalyzer()
    analyzer.run_analysis()


if __name__ == "__main__":
    main()
