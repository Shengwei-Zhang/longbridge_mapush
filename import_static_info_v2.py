#!/usr/bin/env python3
"""
导入股票静态信息脚本 v2
从 CSV 文件中读取股票代码，获取基础信息并插入到 stocks_static_info 表
"""

import sys
import os
import pandas as pd
import json
from pathlib import Path
from typing import List, Set, Dict, Any
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.longport_client import build_lp_client

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class StaticInfoImporter:
    """股票静态信息导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        self.symbols = set()
        
    def read_csv_files(self) -> Set[str]:
        """读取 CSV 文件并提取股票代码"""
        logger.info("开始读取 CSV 文件...")
        
        # 读取港股文件
        hk_file = project_root / "datacsv" / "hk_indices_clean.csv"
        if hk_file.exists():
            df_hk = pd.read_csv(hk_file)
            if 'Symbol' in df_hk.columns:
                hk_symbols = df_hk['Symbol'].tolist()
                # 确保港股代码有 .HK 后缀
                hk_symbols = [symbol if symbol.endswith('.HK') else f"{symbol}.HK" for symbol in hk_symbols]
                self.symbols.update(hk_symbols)
                logger.info(f"从港股文件读取到 {len(hk_symbols)} 个股票代码")
        
        # 读取纳斯达克100文件
        nasdaq_file = project_root / "datacsv" / "nadaq100.csv"
        if nasdaq_file.exists():
            df_nasdaq = pd.read_csv(nasdaq_file)
            if 'Symbol' in df_nasdaq.columns:
                nasdaq_symbols = df_nasdaq['Symbol'].tolist()
            else:
                # 如果没有列名，直接读取第一列
                nasdaq_symbols = df_nasdaq.iloc[:, 0].tolist()
            
            # 确保美股代码有 .US 后缀
            nasdaq_symbols = [symbol if symbol.endswith('.US') else f"{symbol}.US" for symbol in nasdaq_symbols]
            self.symbols.update(nasdaq_symbols)
            logger.info(f"从纳斯达克文件读取到 {len(nasdaq_symbols)} 个股票代码")
        
        # 读取 S&P 500 文件 (制表符分隔)
        sp500_file = project_root / "datacsv" / "sp500.xlsx"
        if sp500_file.exists():
            try:
                df_sp500 = pd.read_csv(sp500_file, sep='\t')
                if 'Symbol' in df_sp500.columns:
                    sp500_symbols = df_sp500['Symbol'].tolist()
                    # 确保美股代码有 .US 后缀
                    sp500_symbols = [symbol if symbol.endswith('.US') else f"{symbol}.US" for symbol in sp500_symbols]
                    self.symbols.update(sp500_symbols)
                    logger.info(f"从S&P500文件读取到 {len(sp500_symbols)} 个股票代码")
                else:
                    logger.warning("S&P500文件中未找到Symbol列")
            except Exception as e:
                logger.error(f"读取S&P500文件失败: {e}")
        
        logger.info(f"总共提取到 {len(self.symbols)} 个唯一股票代码")
        return self.symbols
    
    def get_static_info(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """获取股票静态信息"""
        logger.info(f"开始获取 {len(symbols)} 个股票的静态信息...")
        
        static_infos = []
        batch_size = 50  # 批量处理
        
        for i in range(0, len(symbols), batch_size):
            batch_symbols = symbols[i:i + batch_size]
            logger.info(f"处理批次 {i//batch_size + 1}/{(len(symbols) + batch_size - 1)//batch_size}")
            
            try:
                # 使用 LongPort 客户端的 get_static_info 方法
                response = self.lp_client.get_static_info(batch_symbols)
                
                if response:
                    for info in response:
                        # 处理数据类型转换
                        def convert_value(value):
                            if value is None:
                                return None
                            elif hasattr(value, '__class__') and 'Decimal' in str(value.__class__):
                                return float(value)
                            elif hasattr(value, '__class__') and 'SecurityBoard' in str(value.__class__):
                                return str(value)
                            else:
                                return value
                        
                        static_data = {
                            'symbol': str(info.get('symbol')) if info.get('symbol') is not None else None,
                            'name_cn': str(info.get('name_cn')) if info.get('name_cn') is not None else None,
                            'name_en': str(info.get('name_en')) if info.get('name_en') is not None else None,
                            'name_hk': str(info.get('name_hk')) if info.get('name_hk') is not None else None,
                            'exchange': str(info.get('exchange')) if info.get('exchange') is not None else None,
                            'currency': str(info.get('currency')) if info.get('currency') is not None else None,
                            'lot_size': convert_value(info.get('lot_size')),
                            'total_shares': convert_value(info.get('total_shares')),
                            'circulating_shares': convert_value(info.get('circulating_shares')),
                            'hk_shares': convert_value(info.get('hk_shares')),
                            'eps': str(info.get('eps')) if info.get('eps') is not None else None,
                            'eps_ttm': str(info.get('eps_ttm')) if info.get('eps_ttm') is not None else None,
                            'bps': str(info.get('bps')) if info.get('bps') is not None else None,
                            'dividend_yield': str(info.get('dividend_yield')) if info.get('dividend_yield') is not None else None,
                            'stock_derivatives': json.dumps([str(x) for x in info.get('stock_derivatives', [])]) if info.get('stock_derivatives') else None,
                            'board': str(info.get('board')) if info.get('board') is not None else None
                        }
                        static_infos.append(static_data)
                
                logger.info(f"批次 {i//batch_size + 1} 获取到 {len(response)} 条信息")
                
            except Exception as e:
                logger.error(f"获取批次 {i//batch_size + 1} 静态信息失败: {e}")
                continue
        
        logger.info(f"总共获取到 {len(static_infos)} 条静态信息")
        return static_infos
    
    def insert_to_database(self, static_infos: List[Dict[str, Any]]) -> bool:
        """插入数据到数据库"""
        logger.info(f"开始插入 {len(static_infos)} 条记录到数据库...")
        
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 清空现有数据（可选）
                cursor.execute("DELETE FROM stocks_static_info")
                logger.info("已清空 stocks_static_info 表")
                
                # 插入新数据
                insert_sql = """
                INSERT INTO stocks_static_info (
                    symbol, name_cn, name_en, name_hk, exchange, currency,
                    lot_size, total_shares, circulating_shares, hk_shares,
                    eps, eps_ttm, bps, dividend_yield, stock_derivatives, board
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                for info in static_infos:
                    cursor.execute(insert_sql, (
                        info['symbol'],
                        info['name_cn'],
                        info['name_en'],
                        info['name_hk'],
                        info['exchange'],
                        info['currency'],
                        info['lot_size'],
                        info['total_shares'],
                        info['circulating_shares'],
                        info['hk_shares'],
                        info['eps'],
                        info['eps_ttm'],
                        info['bps'],
                        info['dividend_yield'],
                        info['stock_derivatives'],
                        info['board']
                    ))
                
                conn.commit()
                logger.info(f"成功插入 {len(static_infos)} 条记录")
                return True
                
        except Exception as e:
            logger.error(f"插入数据库失败: {e}")
            return False
    
    def run(self):
        """运行导入流程"""
        try:
            # 1. 读取 CSV 文件
            symbols = self.read_csv_files()
            if not symbols:
                logger.error("未读取到任何股票代码")
                return False
            
            # 2. 转换为列表并排序
            symbols_list = sorted(list(symbols))
            logger.info(f"准备获取 {len(symbols_list)} 个股票的静态信息")
            
            # 3. 获取静态信息
            static_infos = self.get_static_info(symbols_list)
            if not static_infos:
                logger.error("未获取到任何静态信息")
                return False
            
            # 4. 插入数据库
            success = self.insert_to_database(static_infos)
            if success:
                logger.info("✅ 股票静态信息导入完成！")
                return True
            else:
                logger.error("❌ 数据库插入失败")
                return False
                
        except Exception as e:
            logger.error(f"导入过程失败: {e}")
            return False


def main():
    """主函数"""
    print("开始导入股票静态信息...")
    
    importer = StaticInfoImporter()
    success = importer.run()
    
    if success:
        print("✅ 导入完成！")
        return 0
    else:
        print("❌ 导入失败！")
        return 1


if __name__ == "__main__":
    exit(main())
