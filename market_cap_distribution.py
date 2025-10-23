#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港美股市值分布统计脚本
统计所有公司的市值分布情况，按市值区间分组
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import logging
from typing import Dict, List, Tuple, Optional
import json

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('market_cap_analysis.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MarketCapAnalyzer:
    """市值分析器"""
    
    def __init__(self, db_path: str = "stocks.db"):
        self.db_path = db_path
        self.currency_rates = {
            'HKD': 1.0,  # 港币基准
            'USD': 7.8,  # 美元兑港币汇率（近似）
            'CNY': 1.1,  # 人民币兑港币汇率（近似）
            'SGD': 5.8   # 新加坡元兑港币汇率（近似）
        }
        
    def get_market_cap_data(self) -> pd.DataFrame:
        """
        获取市值数据
        返回包含股票代码、名称、交易所、货币、总股本、最新股价、市值的DataFrame
        """
        logger.info("开始获取市值数据...")
        
        with sqlite3.connect(self.db_path) as conn:
            # 查询港股数据
            hk_query = """
            SELECT 
                s.symbol,
                COALESCE(s.name_cn, s.name_en, s.name_hk) as name,
                s.exchange,
                s.currency,
                s.total_shares,
                k.close as latest_price,
                k.trade_date,
                'HK' as market
            FROM stocks_static_info s
            LEFT JOIN (
                SELECT symbol, close, trade_date,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) as rn
                FROM kline_data_daily_hk
            ) k ON s.symbol = k.symbol AND k.rn = 1
            WHERE s.exchange = 'SEHK' 
            AND s.total_shares IS NOT NULL 
            AND s.total_shares > 0
            AND k.close IS NOT NULL
            AND k.close > 0
            """
            
            # 查询美股数据
            us_query = """
            SELECT 
                s.symbol,
                COALESCE(s.name_cn, s.name_en, s.name_hk) as name,
                s.exchange,
                s.currency,
                s.total_shares,
                k.close as latest_price,
                k.trade_date,
                'US' as market
            FROM stocks_static_info s
            LEFT JOIN (
                SELECT symbol, close, trade_date,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) as rn
                FROM kline_data_daily_us
            ) k ON s.symbol = k.symbol AND k.rn = 1
            WHERE s.exchange IN ('NYSE', 'NASD', 'AMEX')
            AND s.total_shares IS NOT NULL 
            AND s.total_shares > 0
            AND k.close IS NOT NULL
            AND k.close > 0
            """
            
            # 执行查询
            hk_df = pd.read_sql_query(hk_query, conn)
            us_df = pd.read_sql_query(us_query, conn)
            
            # 合并数据
            all_data = pd.concat([hk_df, us_df], ignore_index=True)
            
            logger.info(f"获取到 {len(all_data)} 只股票的数据")
            logger.info(f"港股: {len(hk_df)} 只，美股: {len(us_df)} 只")
            
            return all_data
    
    def calculate_market_cap(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算市值
        市值 = 股价 × 总股本 × 汇率
        """
        logger.info("开始计算市值...")
        
        # 复制数据框
        result_df = df.copy()
        
        # 转换股价为港币
        result_df['price_hkd'] = result_df.apply(
            lambda row: row['latest_price'] * self.currency_rates.get(row['currency'], 1.0), 
            axis=1
        )
        
        # 计算市值（港币）
        result_df['market_cap_hkd'] = result_df['price_hkd'] * result_df['total_shares']
        
        # 计算市值（亿美元）
        result_df['market_cap_usd_billion'] = result_df['market_cap_hkd'] / (7.8 * 1e8)
        
        # 添加市值区间标签
        result_df['market_cap_range'] = pd.cut(
            result_df['market_cap_usd_billion'],
            bins=[0, 1, 5, 10, 50, 100, 500, 1000, float('inf')],
            labels=['<1亿', '1-5亿', '5-10亿', '10-50亿', '50-100亿', '100-500亿', '500-1000亿', '>1000亿'],
            right=False
        )
        
        logger.info("市值计算完成")
        return result_df
    
    def analyze_distribution(self, df: pd.DataFrame) -> Dict:
        """
        分析市值分布
        """
        logger.info("开始分析市值分布...")
        
        analysis = {}
        
        # 总体统计
        analysis['total_stocks'] = len(df)
        analysis['total_market_cap'] = df['market_cap_usd_billion'].sum()
        analysis['median_market_cap'] = df['market_cap_usd_billion'].median()
        analysis['mean_market_cap'] = df['market_cap_usd_billion'].mean()
        
        # 按市场统计
        market_stats = df.groupby('market')['market_cap_usd_billion'].agg(['count', 'sum', 'median', 'mean']).round(2)
        analysis['by_market'] = market_stats.to_dict('index')
        
        # 按市值区间统计
        range_stats = df.groupby('market_cap_range').agg({
            'symbol': 'count',
            'market_cap_usd_billion': ['sum', 'mean']
        }).round(2)
        analysis['by_range'] = {
            'count': range_stats[('symbol', 'count')].to_dict(),
            'sum': range_stats[('market_cap_usd_billion', 'sum')].to_dict(),
            'mean': range_stats[('market_cap_usd_billion', 'mean')].to_dict()
        }
        
        # 按交易所统计
        exchange_stats = df.groupby('exchange')['market_cap_usd_billion'].agg(['count', 'sum', 'median', 'mean']).round(2)
        analysis['by_exchange'] = exchange_stats.to_dict('index')
        
        # 前10大市值股票
        top10 = df.nlargest(10, 'market_cap_usd_billion')[['symbol', 'name', 'market', 'market_cap_usd_billion']]
        analysis['top10'] = top10.to_dict('records')
        
        logger.info("市值分布分析完成")
        return analysis
    
    def generate_report(self, analysis: Dict, output_file: str = None) -> str:
        """
        生成分析报告
        """
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"market_cap_report_{timestamp}.txt"
        
        logger.info(f"生成分析报告: {output_file}")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("港美股市值分布分析报告\n")
            f.write("=" * 60 + "\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # 总体统计
            f.write("【总体统计】\n")
            f.write("-" * 30 + "\n")
            f.write(f"股票总数: {analysis['total_stocks']:,} 只\n")
            f.write(f"总市值: {analysis['total_market_cap']:,.2f} 亿美元\n")
            f.write(f"中位数市值: {analysis['median_market_cap']:,.2f} 亿美元\n")
            f.write(f"平均市值: {analysis['mean_market_cap']:,.2f} 亿美元\n\n")
            
            # 按市场统计
            f.write("【按市场统计】\n")
            f.write("-" * 30 + "\n")
            for market, stats in analysis['by_market'].items():
                f.write(f"{market}市场:\n")
                f.write(f"  股票数量: {stats['count']:,} 只\n")
                f.write(f"  总市值: {stats['sum']:,.2f} 亿美元\n")
                f.write(f"  中位数市值: {stats['median']:,.2f} 亿美元\n")
                f.write(f"  平均市值: {stats['mean']:,.2f} 亿美元\n\n")
            
            # 按市值区间统计
            f.write("【按市值区间统计】\n")
            f.write("-" * 30 + "\n")
            f.write(f"{'市值区间':<15} {'股票数量':<10} {'总市值(亿美元)':<15} {'平均市值(亿美元)':<15}\n")
            f.write("-" * 60 + "\n")
            
            for range_name in analysis['by_range']['count'].keys():
                count = analysis['by_range']['count'][range_name]
                total_cap = analysis['by_range']['sum'][range_name]
                avg_cap = analysis['by_range']['mean'][range_name]
                f.write(f"{range_name:<15} {count:<10,} {total_cap:<15,.2f} {avg_cap:<15,.2f}\n")
            
            f.write("\n")
            
            # 前10大市值股票
            f.write("【前10大市值股票】\n")
            f.write("-" * 30 + "\n")
            f.write(f"{'排名':<4} {'股票代码':<12} {'股票名称':<20} {'市场':<4} {'市值(亿美元)':<15}\n")
            f.write("-" * 70 + "\n")
            
            for i, stock in enumerate(analysis['top10'], 1):
                f.write(f"{i:<4} {stock['symbol']:<12} {stock['name'][:18]:<20} {stock['market']:<4} {stock['market_cap_usd_billion']:<15,.2f}\n")
            
            f.write("\n")
            f.write("=" * 60 + "\n")
        
        logger.info(f"报告已保存到: {output_file}")
        return output_file
    
    def create_visualizations(self, df: pd.DataFrame, output_dir: str = "charts"):
        """
        创建可视化图表
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info("开始创建可视化图表...")
        
        # 设置图表样式
        plt.style.use('seaborn-v0_8')
        
        # 1. 市值分布直方图
        plt.figure(figsize=(12, 8))
        plt.hist(df['market_cap_usd_billion'], bins=50, alpha=0.7, edgecolor='black')
        plt.xlabel('市值 (亿美元)')
        plt.ylabel('股票数量')
        plt.title('港美股市值分布直方图')
        plt.yscale('log')
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(f"{output_dir}/market_cap_histogram.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. 按市场分组的市值分布
        plt.figure(figsize=(12, 8))
        for market in df['market'].unique():
            market_data = df[df['market'] == market]['market_cap_usd_billion']
            plt.hist(market_data, bins=30, alpha=0.6, label=f'{market}市场', density=True)
        plt.xlabel('市值 (亿美元)')
        plt.ylabel('密度')
        plt.title('按市场分组的市值分布')
        plt.legend()
        plt.yscale('log')
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(f"{output_dir}/market_cap_by_market.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. 市值区间分布饼图
        plt.figure(figsize=(10, 8))
        range_counts = df['market_cap_range'].value_counts()
        plt.pie(range_counts.values, labels=range_counts.index, autopct='%1.1f%%', startangle=90)
        plt.title('市值区间分布')
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig(f"{output_dir}/market_cap_range_pie.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        # 4. 按交易所的市值分布箱线图
        plt.figure(figsize=(12, 8))
        df.boxplot(column='market_cap_usd_billion', by='exchange', figsize=(12, 8))
        plt.title('按交易所的市值分布')
        plt.xlabel('交易所')
        plt.ylabel('市值 (亿美元)')
        plt.yscale('log')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(f"{output_dir}/market_cap_by_exchange_boxplot.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        # 5. 市值区间分布柱状图
        plt.figure(figsize=(12, 8))
        range_counts = df['market_cap_range'].value_counts().sort_index()
        bars = plt.bar(range(len(range_counts)), range_counts.values)
        plt.xlabel('市值区间')
        plt.ylabel('股票数量')
        plt.title('市值区间分布')
        plt.xticks(range(len(range_counts)), range_counts.index, rotation=45)
        
        # 在柱子上显示数值
        for bar, count in zip(bars, range_counts.values):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                    str(count), ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig(f"{output_dir}/market_cap_range_bar.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"图表已保存到: {output_dir}/")
    
    def export_to_csv(self, df: pd.DataFrame, output_file: str = None) -> str:
        """
        导出数据到CSV文件
        """
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"market_cap_data_{timestamp}.csv"
        
        logger.info(f"导出数据到CSV: {output_file}")
        
        # 选择要导出的列
        export_df = df[['symbol', 'name', 'market', 'exchange', 'currency', 
                       'total_shares', 'latest_price', 'price_hkd', 
                       'market_cap_hkd', 'market_cap_usd_billion', 'market_cap_range']].copy()
        
        # 重命名列
        export_df.columns = ['股票代码', '股票名称', '市场', '交易所', '货币', 
                           '总股本', '最新股价', '股价(港币)', '市值(港币)', 
                           '市值(亿美元)', '市值区间']
        
        export_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        logger.info(f"数据已导出到: {output_file}")
        return output_file
    
    def run_analysis(self):
        """
        运行完整的市值分析
        """
        logger.info("开始运行市值分析...")
        
        try:
            # 1. 获取数据
            df = self.get_market_cap_data()
            if df.empty:
                logger.error("没有获取到有效数据")
                return
            
            # 2. 计算市值
            df = self.calculate_market_cap(df)
            
            # 3. 分析分布
            analysis = self.analyze_distribution(df)
            
            # 4. 生成报告
            report_file = self.generate_report(analysis)
            
            # 5. 创建可视化
            self.create_visualizations(df)
            
            # 6. 导出数据
            csv_file = self.export_to_csv(df)
            
            logger.info("市值分析完成！")
            logger.info(f"报告文件: {report_file}")
            logger.info(f"数据文件: {csv_file}")
            logger.info("图表文件: charts/")
            
            return {
                'data': df,
                'analysis': analysis,
                'report_file': report_file,
                'csv_file': csv_file
            }
            
        except Exception as e:
            logger.error(f"分析过程中出现错误: {e}")
            raise


def main():
    """主函数"""
    analyzer = MarketCapAnalyzer()
    result = analyzer.run_analysis()
    
    if result:
        print("\n" + "="*60)
        print("市值分析完成！")
        print("="*60)
        print(f"总股票数: {result['analysis']['total_stocks']:,} 只")
        print(f"总市值: {result['analysis']['total_market_cap']:,.2f} 亿美元")
        print(f"中位数市值: {result['analysis']['median_market_cap']:,.2f} 亿美元")
        print(f"报告文件: {result['report_file']}")
        print(f"数据文件: {result['csv_file']}")
        print("图表文件: charts/")


if __name__ == "__main__":
    main()
