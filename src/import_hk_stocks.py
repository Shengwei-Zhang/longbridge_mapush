#!/usr/bin/env python3
"""
港股指数成分股导入脚本
从恒生指数和恒生科技指数CSV文件读取股票代码，通过LongPort static_info获取详细信息，导入数据库
"""
import sys
import csv
import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Set
from tqdm import tqdm

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.universe import _normalize_symbols
from src.longport_client import build_lp_client
from src.database.service import get_stock_service
from src.database.models import StockInfo
from src.database.migrations import initialize_database

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HKStockImporter:
    """港股信息导入器"""
    
    def __init__(self):
        self.stock_service = get_stock_service()
        self.lp_client = None
        self.processed_count = 0
        self.success_count = 0
        self.fail_count = 0
    
    def initialize(self):
        """初始化"""
        logger.info("初始化港股信息导入器...")
        
        # 初始化数据库
        if not initialize_database():
            logger.error("数据库初始化失败")
            return False
        
        # 初始化LongPort客户端
        try:
            self.lp_client = build_lp_client()
            logger.info("LongPort客户端初始化成功")
        except Exception as e:
            logger.error(f"LongPort客户端初始化失败: {e}")
            return False
        
        return True
    
    def get_symbols_from_csv(self, csv_file: str) -> Set[str]:
        """从CSV文件获取股票代码"""
        all_symbols = set()
        
        logger.info(f"读取CSV文件: {csv_file}")
        
        try:
            with open(csv_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                # 尝试不同的列名
                symbol_columns = ['Symbol', 'symbol', 'ticker', 'code']
                symbol_col = None
                
                for col in symbol_columns:
                    if col in reader.fieldnames:
                        symbol_col = col
                        break
                
                if not symbol_col:
                    logger.warning(f"未找到股票代码列，使用第一列: {csv_file}")
                    symbol_col = reader.fieldnames[0] if reader.fieldnames else None
                
                if not symbol_col:
                    logger.error(f"CSV文件没有有效列: {csv_file}")
                    return all_symbols
                
                symbols = []
                for row in reader:
                    symbol = row.get(symbol_col, '').strip()
                    if symbol:
                        symbols.append(symbol)
                
                logger.info(f"从 {csv_file} 读取到 {len(symbols)} 个股票代码")
                all_symbols.update(symbols)
                
        except Exception as e:
            logger.error(f"读取CSV文件失败 {csv_file}: {e}")
        
        # 去重和标准化
        normalized_symbols = _normalize_symbols(all_symbols)
        logger.info(f"去重后共有 {len(normalized_symbols)} 个唯一股票代码")
        
        return set(normalized_symbols)
    
    def get_static_info_batch(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """批量获取股票静态信息"""
        if not symbols:
            return []
        
        try:
            # 使用LongPort的static_info方法
            if hasattr(self.lp_client.qc, 'static_info'):
                resp = self.lp_client.qc.static_info(symbols)
            else:
                logger.error("LongPort客户端不支持static_info方法")
                return []
            
            # 处理响应
            if not isinstance(resp, list):
                resp = [resp]
            
            results = []
            for item in resp:
                try:
                    # 提取静态信息 - 根据实际测试的SecurityStaticInfo对象
                    static_data = {
                        'symbol': getattr(item, 'symbol', None),
                        'name_cn': getattr(item, 'name_cn', None),
                        'name_en': getattr(item, 'name_en', None),
                        'name_hk': getattr(item, 'name_hk', None),
                        'exchange': getattr(item, 'exchange', None),
                        'currency': getattr(item, 'currency', None),
                        'lot_size': getattr(item, 'lot_size', None),
                        'total_shares': getattr(item, 'total_shares', None),
                        'circulating_shares': getattr(item, 'circulating_shares', None),
                        'hk_shares': getattr(item, 'hk_shares', None),
                        'eps': getattr(item, 'eps', None),
                        'eps_ttm': getattr(item, 'eps_ttm', None),
                        'bps': getattr(item, 'bps', None),
                        'dividend_yield': getattr(item, 'dividend_yield', None),
                        'stock_derivatives': getattr(item, 'stock_derivatives', None),
                        'board': getattr(item, 'board', None),
                    }
                    
                    # 特殊处理stock_derivatives字段（在转换为字符串之前）
                    if static_data.get('stock_derivatives') is not None:
                        try:
                            # 尝试转换为可序列化的格式
                            if hasattr(static_data['stock_derivatives'], '__iter__'):
                                # 如果是可迭代对象，转换为列表
                                derivatives_list = list(static_data['stock_derivatives'])
                                # 将DerivativeType对象转换为字符串
                                static_data['stock_derivatives'] = [str(d) for d in derivatives_list]
                            else:
                                # 如果是单个值，转换为列表
                                static_data['stock_derivatives'] = [str(static_data['stock_derivatives'])]
                        except Exception:
                            # 如果转换失败，设为None
                            static_data['stock_derivatives'] = None
                    
                    # 处理其他特殊字段，确保所有字段都是可序列化的
                    for key, value in static_data.items():
                        if value is not None and key != 'stock_derivatives':  # stock_derivatives已经处理过了
                            try:
                                # 对于数值字段，保持原类型
                                if key in ['lot_size', 'total_shares', 'circulating_shares', 'hk_shares']:
                                    if isinstance(value, (int, float)):
                                        static_data[key] = value
                                    else:
                                        static_data[key] = None
                                else:
                                    # 其他字段转换为字符串
                                    static_data[key] = str(value)
                            except Exception:
                                # 如果转换失败，设为None
                                static_data[key] = None
                    
                    # 只保留非None的字段
                    static_data = {k: v for k, v in static_data.items() if v is not None}
                    results.append(static_data)
                    
                except Exception as e:
                    logger.warning(f"处理静态信息失败: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"获取静态信息失败: {e}")
            return []
    
    def delete_old_hk_data(self):
        """删除旧的港股数据"""
        logger.info("删除旧的港股数据...")
        
        try:
            # 删除所有以.HK结尾的股票
            with self.stock_service.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM stock_info WHERE symbol LIKE '%.HK'")
                deleted_count = cursor.rowcount
                conn.commit()
                logger.info(f"删除了 {deleted_count} 条旧的港股数据")
                return True
        except Exception as e:
            logger.error(f"删除旧数据失败: {e}")
            return False
    
    def import_symbols(self, symbols: Set[str], batch_size: int = 30) -> Dict[str, int]:
        """导入股票信息"""
        logger.info(f"开始导入 {len(symbols)} 个港股的信息...")
        
        symbols_list = list(symbols)
        total_batches = (len(symbols_list) + batch_size - 1) // batch_size
        
        with tqdm(total=len(symbols_list), desc="导入港股信息") as pbar:
            for i in range(0, len(symbols_list), batch_size):
                batch = symbols_list[i:i + batch_size]
                batch_num = i // batch_size + 1
                
                logger.info(f"处理批次 {batch_num}/{total_batches}: {len(batch)} 个股票")
                
                try:
                    # 获取静态信息
                    static_infos = self.get_static_info_batch(batch)
                    
                    if not static_infos:
                        logger.warning(f"批次 {batch_num} 未获取到任何信息")
                        self.fail_count += len(batch)
                        pbar.update(len(batch))
                        continue
                    
                    # 转换为StockInfo对象并批量插入
                    stocks = []
                    for info in static_infos:
                        try:
                            stock = StockInfo(**info)
                            stocks.append(stock)
                        except Exception as e:
                            logger.warning(f"创建StockInfo对象失败 {info.get('symbol', 'unknown')}: {e}")
                            continue
                    
                    if stocks:
                        success, fail = self.stock_service.db_manager.insert_stocks_batch(stocks)
                        self.success_count += success
                        self.fail_count += fail
                        logger.info(f"批次 {batch_num} 完成: 成功 {success} 条，失败 {fail} 条")
                    
                    self.processed_count += len(batch)
                    pbar.update(len(batch))
                    
                    # 限速
                    time.sleep(0.2)
                    
                except Exception as e:
                    logger.error(f"批次 {batch_num} 处理失败: {e}")
                    self.fail_count += len(batch)
                    pbar.update(len(batch))
                    continue
        
        return {
            'processed': self.processed_count,
            'success': self.success_count,
            'failed': self.fail_count
        }
    
    def get_import_summary(self) -> Dict[str, Any]:
        """获取导入摘要"""
        db_info = self.stock_service.get_database_info()
        stats = self.stock_service.get_stock_statistics()
        
        return {
            'database_info': db_info,
            'statistics': stats,
            'import_results': {
                'processed': self.processed_count,
                'success': self.success_count,
                'failed': self.fail_count
            }
        }


def main():
    """主函数"""
    print("🚀 开始导入港股指数成分股信息...")
    
    # 创建导入器
    importer = HKStockImporter()
    
    # 初始化
    if not importer.initialize():
        print("❌ 初始化失败")
        return 1
    
    # 获取CSV文件路径
    csv_file = str(Path(__file__).parent / "data" / "hk_indices_clean.csv")
    
    # 检查文件是否存在
    if not Path(csv_file).exists():
        print(f"❌ 未找到CSV文件: {csv_file}")
        return 1
    
    print(f"📁 找到CSV文件: {csv_file}")
    
    # 获取股票代码
    symbols = importer.get_symbols_from_csv(csv_file)
    if not symbols:
        print("❌ 未获取到任何股票代码")
        return 1
    
    print(f"📊 准备导入 {len(symbols)} 个港股的信息")
    
    # 确认是否继续
    confirm = input("是否继续导入？这将删除所有旧的港股数据 (y/N): ")
    if confirm.lower() != 'y':
        print("操作已取消")
        return 0
    
    # 删除旧数据
    if not importer.delete_old_hk_data():
        print("❌ 删除旧数据失败")
        return 1
    
    # 开始导入
    results = importer.import_symbols(symbols, batch_size=20)
    
    # 显示结果
    print("\n📈 导入完成！")
    print(f"处理总数: {results['processed']}")
    print(f"成功导入: {results['success']}")
    print(f"导入失败: {results['failed']}")
    
    # 显示数据库统计
    summary = importer.get_import_summary()
    db_info = summary['database_info']
    stats = summary['statistics']
    
    print(f"\n📊 数据库统计:")
    print(f"数据库大小: {db_info.get('database_size_mb', 0)} MB")
    print(f"总股票数: {stats.get('total_stocks', 0)}")
    print(f"按交易所分布: {stats.get('by_exchange', {})}")
    print(f"按货币分布: {stats.get('by_currency', {})}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
