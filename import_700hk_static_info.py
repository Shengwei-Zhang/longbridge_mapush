#!/usr/bin/env python3
"""
导入 700.HK 静态信息脚本
专门用于导入腾讯控股 (700.HK) 的静态信息到 stocks_static_info 表
"""

import sys
import os
import json
from pathlib import Path
from typing import List, Dict, Any
import logging

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from src.database.manager import DatabaseManager
from src.database.models import StockInfo
from src.longport_client import build_lp_client

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Stock700HKImporter:
    """700.HK 静态信息导入器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.lp_client = build_lp_client()
        self.symbol = "700.HK"
        
    def get_700hk_static_info(self) -> Dict[str, Any]:
        """获取 700.HK 的静态信息"""
        logger.info(f"开始获取 {self.symbol} 的静态信息...")
        
        try:
            # 使用 LongPort 客户端获取静态信息
            response = self.lp_client.get_static_info([self.symbol])
            
            if not response:
                logger.error(f"未获取到 {self.symbol} 的静态信息")
                return None
                
            if len(response) == 0:
                logger.error(f"获取到的 {self.symbol} 静态信息为空")
                return None
                
            info = response[0]
            logger.info(f"成功获取到 {self.symbol} 的静态信息")
            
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
                'symbol': str(info.get('symbol')) if info.get('symbol') is not None else self.symbol,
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
            
            return static_data
            
        except Exception as e:
            logger.error(f"获取 {self.symbol} 静态信息失败: {e}")
            return None
    
    def insert_to_database(self, static_info: Dict[str, Any]) -> bool:
        """插入数据到数据库"""
        logger.info(f"开始插入 {self.symbol} 的静态信息到数据库...")
        
        try:
            # 创建 StockInfo 对象
            stock_info = StockInfo.from_dict(static_info)
            
            # 验证数据
            errors = stock_info.validate()
            if errors:
                logger.error(f"数据验证失败: {errors}")
                return False
            
            # 使用数据库管理器的批量插入方法
            success_count, fail_count = self.db_manager.insert_stocks_batch([stock_info])
            
            if success_count > 0:
                logger.info(f"✅ 成功插入 {self.symbol} 的静态信息")
                return True
            else:
                logger.error(f"❌ 插入 {self.symbol} 的静态信息失败")
                return False
                
        except Exception as e:
            logger.error(f"插入数据库失败: {e}")
            return False
    
    def check_existing_data(self) -> bool:
        """检查数据库中是否已存在 700.HK 的数据"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM stocks_static_info WHERE symbol = ?", (self.symbol,))
                count = cursor.fetchone()[0]
                
                if count > 0:
                    logger.info(f"数据库中已存在 {self.symbol} 的数据")
                    return True
                else:
                    logger.info(f"数据库中不存在 {self.symbol} 的数据")
                    return False
                    
        except Exception as e:
            logger.error(f"检查现有数据失败: {e}")
            return False
    
    def display_stock_info(self, static_info: Dict[str, Any]):
        """显示股票信息"""
        print(f"\n📊 {self.symbol} 静态信息:")
        print("-" * 60)
        print(f"股票代码: {static_info.get('symbol', 'N/A')}")
        print(f"中文名称: {static_info.get('name_cn', 'N/A')}")
        print(f"英文名称: {static_info.get('name_en', 'N/A')}")
        print(f"港文名称: {static_info.get('name_hk', 'N/A')}")
        print(f"交易所: {static_info.get('exchange', 'N/A')}")
        print(f"货币: {static_info.get('currency', 'N/A')}")
        print(f"每手股数: {static_info.get('lot_size', 'N/A')}")
        print(f"总股本: {static_info.get('total_shares', 'N/A')}")
        print(f"流通股本: {static_info.get('circulating_shares', 'N/A')}")
        print(f"港股股本: {static_info.get('hk_shares', 'N/A')}")
        print(f"每股收益: {static_info.get('eps', 'N/A')}")
        print(f"每股收益TTM: {static_info.get('eps_ttm', 'N/A')}")
        print(f"每股净资产: {static_info.get('bps', 'N/A')}")
        print(f"股息收益率: {static_info.get('dividend_yield', 'N/A')}")
        print(f"衍生品: {static_info.get('stock_derivatives', 'N/A')}")
        print(f"板块: {static_info.get('board', 'N/A')}")
        print("-" * 60)
    
    def run(self):
        """运行导入流程"""
        try:
            logger.info(f"开始导入 {self.symbol} 的静态信息...")
            
            # 1. 检查现有数据
            if self.check_existing_data():
                logger.info(f"数据库中已存在 {self.symbol} 的数据，将进行更新")
            
            # 2. 获取静态信息
            static_info = self.get_700hk_static_info()
            if not static_info:
                logger.error(f"未获取到 {self.symbol} 的静态信息")
                return False
            
            # 3. 显示获取到的信息
            self.display_stock_info(static_info)
            
            # 4. 插入数据库
            success = self.insert_to_database(static_info)
            if success:
                logger.info(f"✅ {self.symbol} 静态信息导入完成！")
                return True
            else:
                logger.error(f"❌ {self.symbol} 静态信息导入失败")
                return False
                
        except Exception as e:
            logger.error(f"导入过程失败: {e}")
            return False


def main():
    """主函数"""
    print("开始导入 700.HK (腾讯控股) 的静态信息...")
    
    importer = Stock700HKImporter()
    success = importer.run()
    
    if success:
        print("✅ 导入完成！")
        return 0
    else:
        print("❌ 导入失败！")
        return 1


if __name__ == "__main__":
    exit(main())
