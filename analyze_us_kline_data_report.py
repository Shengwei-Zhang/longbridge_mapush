#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股日K线数据统计分析脚本
分析kline_data_daily_us表中每只股票的：
1. 重复数据情况
2. 交易周期覆盖范围
3. 交易天数统计
4. 生成类似港股分析报告的CSV文件
"""

import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict
import sys
import os

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from database.manager import DatabaseManager
from database.config import DATABASE_PATH

def analyze_us_kline_data():
    """分析美股日K线数据"""
    
    print("=" * 80)
    print("美股日K线数据统计分析")
    print("=" * 80)
    
    # 连接数据库
    db_manager = DatabaseManager()
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. 获取所有股票代码
            print("\n1. 获取股票列表...")
            cursor.execute("SELECT DISTINCT symbol FROM kline_data_daily_us ORDER BY symbol")
            symbols = [row[0] for row in cursor.fetchall()]
            print(f"   共找到 {len(symbols)} 只股票")
            
            if not symbols:
                print("   没有找到任何美股数据")
                return
            
            # 2. 统计每只股票的数据情况
            print("\n2. 分析每只股票的数据...")
            
            results = []
            duplicate_summary = defaultdict(int)
            
            for i, symbol in enumerate(symbols, 1):
                print(f"   处理 {i}/{len(symbols)}: {symbol}")
                
                # 获取该股票的所有数据
                cursor.execute("""
                    SELECT trade_date, date, open, high, low, close, volume, turnover
                    FROM kline_data_daily_us 
                    WHERE symbol = ? 
                    ORDER BY trade_date
                """, (symbol,))
                
                rows = cursor.fetchall()
                
                if not rows:
                    continue
                
                # 转换为DataFrame便于分析
                df = pd.DataFrame(rows, columns=[
                    'trade_date', 'date', 'open', 'high', 'low', 'close', 'volume', 'turnover'
                ])
                
                # 检查重复数据
                duplicate_count = len(df) - len(df.drop_duplicates(subset=['trade_date']))
                duplicate_summary[duplicate_count] += 1
                
                # 获取日期范围
                min_date = df['trade_date'].min()
                max_date = df['trade_date'].max()
                
                # 计算交易天数
                total_days = len(df)
                
                # 计算日期跨度
                try:
                    min_dt = datetime.strptime(min_date, '%Y-%m-%d')
                    max_dt = datetime.strptime(max_date, '%Y-%m-%d')
                    date_span = (max_dt - min_dt).days + 1
                except:
                    date_span = 0
                
                # 检查数据连续性（找出缺失的日期）
                missing_dates = []
                if len(df) > 1:
                    try:
                        # 美股交易日历：周一到周五，排除节假日
                        date_range = pd.date_range(start=min_date, end=max_date, freq='D')
                        # 过滤掉周末
                        weekdays = date_range[date_range.weekday < 5]
                        existing_dates = set(pd.to_datetime(df['trade_date']))
                        missing_dates = [d.strftime('%Y-%m-%d') for d in weekdays if d not in existing_dates]
                    except:
                        missing_dates = []
                
                # 统计成交量信息
                total_volume = df['volume'].sum()
                avg_volume = df['volume'].mean()
                
                # 统计成交额信息
                total_turnover = df['turnover'].sum() if df['turnover'].notna().any() else 0
                avg_turnover = df['turnover'].mean() if df['turnover'].notna().any() else 0
                max_turnover = df['turnover'].max() if df['turnover'].notna().any() else 0
                
                # 统计价格信息
                price_stats = {
                    'min_price': df[['open', 'high', 'low', 'close']].min().min(),
                    'max_price': df[['open', 'high', 'low', 'close']].max().max(),
                    'avg_close': df['close'].mean()
                }
                
                results.append({
                    'symbol': symbol,
                    'total_days': total_days,
                    'duplicate_count': duplicate_count,
                    'min_date': min_date,
                    'max_date': max_date,
                    'date_span': date_span,
                    'missing_days': len(missing_dates),
                    'total_volume': total_volume,
                    'avg_volume': avg_volume,
                    'total_turnover': total_turnover,
                    'avg_turnover': avg_turnover,
                    'max_turnover': max_turnover,
                    'min_price': price_stats['min_price'],
                    'max_price': price_stats['max_price'],
                    'avg_close': price_stats['avg_close'],
                    'missing_dates': missing_dates[:10] if missing_dates else []  # 只显示前10个缺失日期
                })
            
            # 3. 生成统计报告
            print("\n3. 生成统计报告...")
            
            if not results:
                print("   没有找到任何数据")
                return
            
            # 转换为DataFrame
            df_results = pd.DataFrame(results)
            
            # 总体统计
            print("\n" + "=" * 80)
            print("总体统计")
            print("=" * 80)
            print(f"股票总数: {len(df_results)}")
            print(f"总交易天数: {df_results['total_days'].sum():,}")
            print(f"平均每只股票交易天数: {df_results['total_days'].mean():.1f}")
            print(f"最多交易天数: {df_results['total_days'].max()}")
            print(f"最少交易天数: {df_results['total_days'].min()}")
            
            # 重复数据统计
            print(f"\n重复数据统计:")
            print(f"  无重复数据的股票: {duplicate_summary[0]} 只")
            for dup_count in sorted(duplicate_summary.keys()):
                if dup_count > 0:
                    print(f"  {dup_count} 条重复数据的股票: {duplicate_summary[dup_count]} 只")
            
            # 日期覆盖统计
            print(f"\n日期覆盖统计:")
            print(f"  最早交易日期: {df_results['min_date'].min()}")
            print(f"  最晚交易日期: {df_results['max_date'].max()}")
            print(f"  平均日期跨度: {df_results['date_span'].mean():.1f} 天")
            print(f"  最长日期跨度: {df_results['date_span'].max()} 天")
            print(f"  最短日期跨度: {df_results['date_span'].min()} 天")
            
            # 缺失数据统计
            stocks_with_missing = df_results[df_results['missing_days'] > 0]
            print(f"\n缺失数据统计:")
            print(f"  有缺失日期的股票: {len(stocks_with_missing)} 只")
            if len(stocks_with_missing) > 0:
                print(f"  平均缺失天数: {stocks_with_missing['missing_days'].mean():.1f} 天")
                print(f"  最多缺失天数: {stocks_with_missing['missing_days'].max()} 天")
            
            # 成交额统计
            print(f"\n成交额统计:")
            print(f"  平均成交额: ${df_results['avg_turnover'].mean():,.2f}")
            print(f"  最大成交额: ${df_results['max_turnover'].max():,.2f}")
            print(f"  总成交额: ${df_results['total_turnover'].sum():,.2f}")
            
            # 4. 详细报告 - 按成交额排序
            print("\n" + "=" * 80)
            print("详细报告 - 按最大成交额排序 (前20只)")
            print("=" * 80)
            
            top_stocks = df_results.nlargest(20, 'max_turnover')
            print(f"{'股票代码':<12} {'交易天数':<8} {'重复数':<6} {'开始日期':<12} {'结束日期':<12} {'最大成交额':<15} {'平均成交额':<15}")
            print("-" * 100)
            
            for _, row in top_stocks.iterrows():
                print(f"{row['symbol']:<12} {row['total_days']:<8} {row['duplicate_count']:<6} "
                      f"{row['min_date']:<12} {row['max_date']:<12} "
                      f"${row['max_turnover']:>12,.0f} ${row['avg_turnover']:>12,.0f}")
            
            # 5. 重复数据详情
            stocks_with_duplicates = df_results[df_results['duplicate_count'] > 0]
            if len(stocks_with_duplicates) > 0:
                print("\n" + "=" * 80)
                print("重复数据详情")
                print("=" * 80)
                print(f"{'股票代码':<12} {'重复数量':<8} {'交易天数':<8} {'开始日期':<12} {'结束日期':<12}")
                print("-" * 60)
                
                for _, row in stocks_with_duplicates.iterrows():
                    print(f"{row['symbol']:<12} {row['duplicate_count']:<8} {row['total_days']:<8} "
                          f"{row['min_date']:<12} {row['max_date']:<12}")
            
            # 6. 缺失数据详情
            if len(stocks_with_missing) > 0:
                print("\n" + "=" * 80)
                print("缺失数据详情 (前10只)")
                print("=" * 80)
                
                top_missing = stocks_with_missing.nlargest(10, 'missing_days')
                for _, row in top_missing.iterrows():
                    print(f"\n股票: {row['symbol']}")
                    print(f"  交易天数: {row['total_days']}, 缺失天数: {row['missing_days']}")
                    print(f"  日期范围: {row['min_date']} 到 {row['max_date']}")
                    if row['missing_dates']:
                        print(f"  部分缺失日期: {', '.join(row['missing_dates'])}")
            
            # 7. 保存详细报告到文件
            report_file = f"us_kline_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            # 准备CSV数据，包含所有字段
            csv_data = []
            for _, row in df_results.iterrows():
                csv_data.append({
                    'symbol': row['symbol'],
                    'total_days': row['total_days'],
                    'duplicate_count': row['duplicate_count'],
                    'min_date': row['min_date'],
                    'max_date': row['max_date'],
                    'date_span': row['date_span'],
                    'missing_days': row['missing_days'],
                    'total_volume': row['total_volume'],
                    'avg_volume': row['avg_volume'],
                    'total_turnover': row['total_turnover'],
                    'avg_turnover': row['avg_turnover'],
                    'max_turnover': row['max_turnover'],
                    'min_price': row['min_price'],
                    'max_price': row['max_price'],
                    'avg_close': row['avg_close'],
                    'missing_dates': str(row['missing_dates'])  # 转换为字符串
                })
            
            # 保存为CSV文件
            df_csv = pd.DataFrame(csv_data)
            df_csv.to_csv(report_file, index=False, encoding='utf-8-sig')
            print(f"\n详细报告已保存到: {report_file}")
            
            # 8. 数据质量评估
            print("\n" + "=" * 80)
            print("数据质量评估")
            print("=" * 80)
            
            # 计算数据完整性
            total_possible_days = df_results['date_span'].sum()
            total_actual_days = df_results['total_days'].sum()
            completeness = (total_actual_days / total_possible_days * 100) if total_possible_days > 0 else 0
            
            print(f"数据完整性: {completeness:.2f}%")
            print(f"重复数据率: {(df_results['duplicate_count'].sum() / total_actual_days * 100):.2f}%")
            
            # 数据质量分级
            excellent = len(df_results[(df_results['duplicate_count'] == 0) & (df_results['missing_days'] == 0)])
            good = len(df_results[(df_results['duplicate_count'] <= 5) & (df_results['missing_days'] <= 10)])
            fair = len(df_results[(df_results['duplicate_count'] <= 20) & (df_results['missing_days'] <= 50)])
            poor = len(df_results) - excellent - good - fair
            
            print(f"\n数据质量分级:")
            print(f"  优秀 (无重复无缺失): {excellent} 只")
            print(f"  良好 (重复≤5, 缺失≤10): {good} 只")
            print(f"  一般 (重复≤20, 缺失≤50): {fair} 只")
            print(f"  较差: {poor} 只")
            
            # 9. 成交额排名
            print("\n" + "=" * 80)
            print("成交额排名 (前10只)")
            print("=" * 80)
            
            top_turnover = df_results.nlargest(10, 'max_turnover')
            print(f"{'排名':<4} {'股票代码':<12} {'最大成交额':<15} {'平均成交额':<15} {'交易天数':<8}")
            print("-" * 60)
            
            for i, (_, row) in enumerate(top_turnover.iterrows(), 1):
                print(f"{i:<4} {row['symbol']:<12} ${row['max_turnover']:>12,.0f} ${row['avg_turnover']:>12,.0f} {row['total_days']:>6}")
            
    except Exception as e:
        print(f"分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # DatabaseManager使用上下文管理器，不需要手动关闭
        pass

if __name__ == "__main__":
    analyze_us_kline_data()
