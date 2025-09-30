# src/database/manager.py
import sqlite3
import json
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from contextlib import contextmanager
from datetime import datetime
import logging

from .config import DATABASE_CONFIG, TABLES, INDEXES, get_backup_path, BACKUP_CONFIG
from .models import StockInfo, StockInfoFilter, TradeData, TradeDataFilter, TradeDataHK, TradeDataUS, TradeDataHKFilter, TradeDataUSFilter

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseManager:
    """SQLite数据库管理器"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DATABASE_CONFIG["path"]
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """确保数据库文件存在"""
        db_file = Path(self.db_path)
        if not db_file.parent.exists():
            db_file.parent.mkdir(parents=True, exist_ok=True)
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = None
        try:
            conn = sqlite3.connect(
                self.db_path,
                timeout=DATABASE_CONFIG["timeout"],
                check_same_thread=DATABASE_CONFIG["check_same_thread"],
                isolation_level=DATABASE_CONFIG["isolation_level"]
            )
            conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"数据库操作失败: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def initialize_database(self) -> bool:
        """初始化数据库，创建表和索引"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建stock_info表
                stock_table_config = TABLES["stock_info"]
                stock_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in stock_table_config["columns"].items()
                ])
                
                create_stock_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {stock_table_config["name"]} (
                    {stock_columns_sql},
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
                
                cursor.execute(create_stock_table_sql)
                logger.info("创建stock_info表成功")
                
                # 创建trade_data表
                trade_table_config = TABLES["trade_data"]
                trade_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in trade_table_config["columns"].items()
                ])
                
                create_trade_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {trade_table_config["name"]} (
                    {trade_columns_sql},
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
                
                cursor.execute(create_trade_table_sql)
                logger.info("创建trade_data表成功")
                
                # 创建trade_data_hk表
                hk_table_config = TABLES["trade_data_hk"]
                hk_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in hk_table_config["columns"].items()
                ])
                
                create_hk_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {hk_table_config["name"]} (
                    {hk_columns_sql},
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
                
                cursor.execute(create_hk_table_sql)
                logger.info("创建trade_data_hk表成功")
                
                # 创建trade_data_us表
                us_table_config = TABLES["trade_data_us"]
                us_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in us_table_config["columns"].items()
                ])
                
                create_us_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {us_table_config["name"]} (
                    {us_columns_sql},
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
                
                cursor.execute(create_us_table_sql)
                logger.info("创建trade_data_us表成功")
                
                # 创建索引
                for index_name, index_sql in INDEXES.items():
                    cursor.execute(index_sql)
                    logger.info(f"创建索引 {index_name} 成功")
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"初始化数据库失败: {e}")
            return False
    
    def insert_stock(self, stock: StockInfo) -> bool:
        """插入单条股票信息"""
        try:
            # 验证数据
            errors = stock.validate()
            if errors:
                logger.error(f"数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否已存在
                cursor.execute("SELECT symbol FROM stock_info WHERE symbol = ?", (stock.symbol,))
                if cursor.fetchone():
                    logger.warning(f"股票 {stock.symbol} 已存在，将更新")
                    return self.update_stock(stock)
                
                # 插入新记录
                columns = [
                    'symbol', 'name_cn', 'name_en', 'name_hk', 'exchange', 'currency',
                    'lot_size', 'total_shares', 'circulating_shares', 'hk_shares',
                    'eps', 'eps_ttm', 'bps', 'dividend_yield', 'stock_derivatives', 'board'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT INTO stock_info ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                values = stock.to_sql_values()
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功插入股票信息: {stock.symbol}")
                return True
                
        except Exception as e:
            logger.error(f"插入股票信息失败: {e}")
            return False
    
    def insert_stocks_batch(self, stocks: List[StockInfo]) -> Tuple[int, int]:
        """批量插入股票信息，返回成功和失败的数量"""
        success_count = 0
        fail_count = 0
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                columns = [
                    'symbol', 'name_cn', 'name_en', 'name_hk', 'exchange', 'currency',
                    'lot_size', 'total_shares', 'circulating_shares', 'hk_shares',
                    'eps', 'eps_ttm', 'bps', 'dividend_yield', 'stock_derivatives', 'board'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT OR REPLACE INTO stock_info ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                for stock in stocks:
                    try:
                        # 验证数据
                        errors = stock.validate()
                        if errors:
                            logger.warning(f"股票 {stock.symbol} 数据验证失败: {errors}")
                            fail_count += 1
                            continue
                        
                        values = stock.to_sql_values()
                        cursor.execute(sql, values)
                        success_count += 1
                        
                    except Exception as e:
                        logger.error(f"插入股票 {stock.symbol} 失败: {e}")
                        fail_count += 1
                
                conn.commit()
                logger.info(f"批量插入完成: 成功 {success_count} 条，失败 {fail_count} 条")
                
        except Exception as e:
            logger.error(f"批量插入失败: {e}")
            fail_count += len(stocks)
            success_count = 0
        
        return success_count, fail_count
    
    def update_stock(self, stock: StockInfo) -> bool:
        """更新股票信息"""
        try:
            # 验证数据
            errors = stock.validate()
            if errors:
                logger.error(f"数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否存在
                cursor.execute("SELECT symbol FROM stock_info WHERE symbol = ?", (stock.symbol,))
                if not cursor.fetchone():
                    logger.warning(f"股票 {stock.symbol} 不存在，将插入")
                    return self.insert_stock(stock)
                
                # 更新记录
                columns = [
                    'name_cn', 'name_en', 'name_hk', 'exchange', 'currency',
                    'lot_size', 'total_shares', 'circulating_shares', 'hk_shares',
                    'eps', 'eps_ttm', 'bps', 'dividend_yield', 'stock_derivatives', 'board'
                ]
                
                set_clause = ", ".join([f"{col} = ?" for col in columns])
                sql = f"""
                UPDATE stock_info 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE symbol = ?
                """
                
                values = list(stock.to_sql_values()[1:])  # 跳过symbol
                values.append(stock.symbol)  # 添加WHERE条件的symbol
                
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功更新股票信息: {stock.symbol}")
                return True
                
        except Exception as e:
            logger.error(f"更新股票信息失败: {e}")
            return False
    
    def get_stock(self, symbol: str) -> Optional[StockInfo]:
        """根据股票代码获取股票信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = "SELECT * FROM stock_info WHERE symbol = ?"
                cursor.execute(sql, (symbol,))
                row = cursor.fetchone()
                
                if row:
                    return StockInfo.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取股票信息失败: {e}")
            return None
    
    def get_stocks(self, filter_obj: Optional[StockInfoFilter] = None) -> List[StockInfo]:
        """根据过滤条件获取股票列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    filter_obj = StockInfoFilter()
                
                where_clause, params = filter_obj.to_sql_where()
                limit_clause = filter_obj.to_sql_limit()
                
                sql = f"SELECT * FROM stock_info WHERE {where_clause} ORDER BY symbol{limit_clause}"
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                
                return [StockInfo.from_dict(dict(row)) for row in rows]
                
        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")
            return []
    
    def delete_stock(self, symbol: str) -> bool:
        """删除股票信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM stock_info WHERE symbol = ?", (symbol,))
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"成功删除股票信息: {symbol}")
                    return True
                else:
                    logger.warning(f"股票 {symbol} 不存在")
                    return False
                    
        except Exception as e:
            logger.error(f"删除股票信息失败: {e}")
            return False
    
    def get_stock_count(self, filter_obj: Optional[StockInfoFilter] = None) -> int:
        """获取股票数量"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    sql = "SELECT COUNT(*) FROM stock_info"
                    cursor.execute(sql)
                else:
                    where_clause, params = filter_obj.to_sql_where()
                    sql = f"SELECT COUNT(*) FROM stock_info WHERE {where_clause}"
                    cursor.execute(sql, params)
                
                return cursor.fetchone()[0]
                
        except Exception as e:
            logger.error(f"获取股票数量失败: {e}")
            return 0
    
    def backup_database(self, backup_name: Optional[str] = None) -> bool:
        """备份数据库"""
        try:
            backup_path = get_backup_path(backup_name)
            shutil.copy2(self.db_path, backup_path)
            logger.info(f"数据库备份成功: {backup_path}")
            
            # 清理旧备份
            self._cleanup_old_backups()
            return True
            
        except Exception as e:
            logger.error(f"数据库备份失败: {e}")
            return False
    
    def _cleanup_old_backups(self):
        """清理旧的备份文件"""
        try:
            backup_dir = Path(get_backup_path()).parent
            backup_files = list(backup_dir.glob(f"{BACKUP_CONFIG['backup_prefix']}*{BACKUP_CONFIG['backup_suffix']}"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            # 删除超出限制的备份文件
            for backup_file in backup_files[BACKUP_CONFIG['max_backups']:]:
                backup_file.unlink()
                logger.info(f"删除旧备份文件: {backup_file}")
                
        except Exception as e:
            logger.error(f"清理旧备份失败: {e}")
    
    def restore_database(self, backup_path: str) -> bool:
        """从备份恢复数据库"""
        try:
            if not Path(backup_path).exists():
                logger.error(f"备份文件不存在: {backup_path}")
                return False
            
            # 先备份当前数据库
            self.backup_database()
            
            # 恢复数据库
            shutil.copy2(backup_path, self.db_path)
            logger.info(f"数据库恢复成功: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"数据库恢复失败: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取表信息
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                # 获取stock_info表统计信息
                cursor.execute("SELECT COUNT(*) FROM stock_info")
                stock_count = cursor.fetchone()[0]
                
                # 获取数据库文件大小
                db_size = Path(self.db_path).stat().st_size if Path(self.db_path).exists() else 0
                
                # 获取trade_data表统计信息
                cursor.execute("SELECT COUNT(*) FROM trade_data")
                trade_count = cursor.fetchone()[0]
                
                # 获取trade_data_hk表统计信息
                cursor.execute("SELECT COUNT(*) FROM trade_data_hk")
                trade_hk_count = cursor.fetchone()[0]
                
                # 获取trade_data_us表统计信息
                cursor.execute("SELECT COUNT(*) FROM trade_data_us")
                trade_us_count = cursor.fetchone()[0]
                
                return {
                    "database_path": self.db_path,
                    "database_size_bytes": db_size,
                    "database_size_mb": round(db_size / (1024 * 1024), 2),
                    "tables": tables,
                    "stock_count": stock_count,
                    "trade_count": trade_count,
                    "trade_hk_count": trade_hk_count,
                    "trade_us_count": trade_us_count,
                    "last_updated": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"获取数据库信息失败: {e}")
            return {}
    
    # ==================== 成交数据操作方法 ====================
    
    def insert_trade_data(self, trade_data: TradeData) -> bool:
        """插入单条成交数据"""
        try:
            # 验证数据
            errors = trade_data.validate()
            if errors:
                logger.error(f"成交数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否已存在相同symbol和trade_date的记录
                cursor.execute(
                    "SELECT id FROM trade_data WHERE symbol = ? AND trade_date = ?", 
                    (trade_data.symbol, trade_data.trade_date)
                )
                if cursor.fetchone():
                    logger.warning(f"股票 {trade_data.symbol} 在 {trade_data.trade_date} 的成交数据已存在，将更新")
                    return self.update_trade_data(trade_data)
                
                # 插入新记录
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT INTO trade_data ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                values = trade_data.to_sql_values()
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功插入成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"插入成交数据失败: {e}")
            return False
    
    def insert_trade_data_batch(self, trade_data_list: List[TradeData]) -> Tuple[int, int]:
        """批量插入成交数据，返回成功和失败的数量"""
        success_count = 0
        fail_count = 0
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT OR REPLACE INTO trade_data ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                for trade_data in trade_data_list:
                    try:
                        # 验证数据
                        errors = trade_data.validate()
                        if errors:
                            logger.warning(f"成交数据 {trade_data.symbol} 验证失败: {errors}")
                            fail_count += 1
                            continue
                        
                        values = trade_data.to_sql_values()
                        cursor.execute(sql, values)
                        success_count += 1
                        
                    except Exception as e:
                        logger.error(f"插入成交数据 {trade_data.symbol} 失败: {e}")
                        fail_count += 1
                
                conn.commit()
                logger.info(f"批量插入成交数据完成: 成功 {success_count} 条，失败 {fail_count} 条")
                
        except Exception as e:
            logger.error(f"批量插入成交数据失败: {e}")
            fail_count += len(trade_data_list)
            success_count = 0
        
        return success_count, fail_count
    
    def update_trade_data(self, trade_data: TradeData) -> bool:
        """更新成交数据"""
        try:
            # 验证数据
            errors = trade_data.validate()
            if errors:
                logger.error(f"成交数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否存在
                cursor.execute(
                    "SELECT id FROM trade_data WHERE symbol = ? AND trade_date = ?", 
                    (trade_data.symbol, trade_data.trade_date)
                )
                if not cursor.fetchone():
                    logger.warning(f"成交数据 {trade_data.symbol} - {trade_data.trade_date} 不存在，将插入")
                    return self.insert_trade_data(trade_data)
                
                # 更新记录
                columns = [
                    'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status'
                ]
                
                set_clause = ", ".join([f"{col} = ?" for col in columns])
                sql = f"""
                UPDATE trade_data 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE symbol = ? AND trade_date = ?
                """
                
                # 获取更新值，跳过symbol和trade_date
                sql_values = trade_data.to_sql_values()
                values = [
                    sql_values[1],  # last_done
                    sql_values[2],  # prev_close
                    sql_values[3],  # open
                    sql_values[4],  # high
                    sql_values[5],  # low
                    sql_values[6],  # timestamp
                    sql_values[7],  # volume
                    sql_values[8],  # turnover
                    sql_values[9],  # trade_status
                    trade_data.symbol,  # WHERE条件
                    trade_data.trade_date  # WHERE条件
                ]
                
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功更新成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"更新成交数据失败: {e}")
            return False
    
    def get_trade_data(self, symbol: str, trade_date: str) -> Optional[TradeData]:
        """根据股票代码和交易日期获取成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = "SELECT * FROM trade_data WHERE symbol = ? AND trade_date = ?"
                cursor.execute(sql, (symbol, trade_date))
                row = cursor.fetchone()
                
                if row:
                    return TradeData.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取成交数据失败: {e}")
            return None
    
    def get_trade_data_list(self, filter_obj: Optional[TradeDataFilter] = None) -> List[TradeData]:
        """根据过滤条件获取成交数据列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    filter_obj = TradeDataFilter()
                
                where_clause, params = filter_obj.to_sql_where()
                limit_clause = filter_obj.to_sql_limit()
                
                sql = f"SELECT * FROM trade_data WHERE {where_clause} ORDER BY trade_date DESC, symbol{limit_clause}"
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                
                return [TradeData.from_dict(dict(row)) for row in rows]
                
        except Exception as e:
            logger.error(f"获取成交数据列表失败: {e}")
            return []
    
    def delete_trade_data(self, symbol: str, trade_date: str) -> bool:
        """删除成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM trade_data WHERE symbol = ? AND trade_date = ?", (symbol, trade_date))
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"成功删除成交数据: {symbol} - {trade_date}")
                    return True
                else:
                    logger.warning(f"成交数据 {symbol} - {trade_date} 不存在")
                    return False
                    
        except Exception as e:
            logger.error(f"删除成交数据失败: {e}")
            return False
    
    def get_trade_data_count(self, filter_obj: Optional[TradeDataFilter] = None) -> int:
        """获取成交数据数量"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    sql = "SELECT COUNT(*) FROM trade_data"
                    cursor.execute(sql)
                else:
                    where_clause, params = filter_obj.to_sql_where()
                    sql = f"SELECT COUNT(*) FROM trade_data WHERE {where_clause}"
                    cursor.execute(sql, params)
                
                return cursor.fetchone()[0]
                
        except Exception as e:
            logger.error(f"获取成交数据数量失败: {e}")
            return 0
    
    def get_latest_trade_data(self, symbol: str) -> Optional[TradeData]:
        """获取指定股票的最新成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = """
                SELECT * FROM trade_data 
                WHERE symbol = ? 
                ORDER BY trade_date DESC, timestamp DESC 
                LIMIT 1
                """
                cursor.execute(sql, (symbol,))
                row = cursor.fetchone()
                
                if row:
                    return TradeData.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取最新成交数据失败: {e}")
            return None
    
    # ==================== 港股成交数据操作方法 ====================
    
    def insert_trade_data_hk(self, trade_data: TradeDataHK) -> bool:
        """插入单条港股成交数据"""
        try:
            # 验证数据
            errors = trade_data.validate()
            if errors:
                logger.error(f"港股成交数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否已存在相同symbol和trade_date的记录
                cursor.execute(
                    "SELECT id FROM trade_data_hk WHERE symbol = ? AND trade_date = ?", 
                    (trade_data.symbol, trade_data.trade_date)
                )
                if cursor.fetchone():
                    logger.warning(f"港股 {trade_data.symbol} 在 {trade_data.trade_date} 的成交数据已存在，将更新")
                    return self._update_trade_data_hk(trade_data)
                
                # 插入新记录
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT INTO trade_data_hk ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                values = trade_data.to_sql_values()
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功插入港股成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"插入港股成交数据失败: {e}")
            return False
    
    def insert_trade_data_hk_batch(self, trade_data_list: List[TradeDataHK]) -> Tuple[int, int]:
        """批量插入港股成交数据，返回成功和失败的数量"""
        success_count = 0
        fail_count = 0
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT OR REPLACE INTO trade_data_hk ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                for trade_data in trade_data_list:
                    try:
                        # 验证数据
                        errors = trade_data.validate()
                        if errors:
                            logger.warning(f"港股成交数据 {trade_data.symbol} 验证失败: {errors}")
                            fail_count += 1
                            continue
                        
                        values = trade_data.to_sql_values()
                        cursor.execute(sql, values)
                        success_count += 1
                        
                    except Exception as e:
                        logger.error(f"插入港股成交数据 {trade_data.symbol} 失败: {e}")
                        fail_count += 1
                
                conn.commit()
                logger.info(f"批量插入港股成交数据完成: 成功 {success_count} 条，失败 {fail_count} 条")
                
        except Exception as e:
            logger.error(f"批量插入港股成交数据失败: {e}")
            fail_count += len(trade_data_list)
            success_count = 0
        
        return success_count, fail_count
    
    def get_trade_data_hk(self, symbol: str, trade_date: str) -> Optional[TradeDataHK]:
        """根据股票代码和交易日期获取港股成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = "SELECT * FROM trade_data_hk WHERE symbol = ? AND trade_date = ?"
                cursor.execute(sql, (symbol, trade_date))
                row = cursor.fetchone()
                
                if row:
                    return TradeDataHK.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取港股成交数据失败: {e}")
            return None
    
    def get_trade_data_hk_list(self, filter_obj: Optional[TradeDataHKFilter] = None) -> List[TradeDataHK]:
        """根据过滤条件获取港股成交数据列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    filter_obj = TradeDataHKFilter()
                
                where_clause, params = filter_obj.to_sql_where()
                limit_clause = filter_obj.to_sql_limit()
                
                sql = f"SELECT * FROM trade_data_hk WHERE {where_clause} ORDER BY trade_date DESC, symbol{limit_clause}"
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                
                return [TradeDataHK.from_dict(dict(row)) for row in rows]
                
        except Exception as e:
            logger.error(f"获取港股成交数据列表失败: {e}")
            return []
    
    def get_latest_trade_data_hk(self, symbol: str) -> Optional[TradeDataHK]:
        """获取指定港股的最新成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = """
                SELECT * FROM trade_data_hk 
                WHERE symbol = ? 
                ORDER BY trade_date DESC, timestamp DESC 
                LIMIT 1
                """
                cursor.execute(sql, (symbol,))
                row = cursor.fetchone()
                
                if row:
                    return TradeDataHK.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取最新港股成交数据失败: {e}")
            return None
    
    # ==================== 美股成交数据操作方法 ====================
    
    def insert_trade_data_us(self, trade_data: TradeDataUS) -> bool:
        """插入单条美股成交数据"""
        try:
            # 验证数据
            errors = trade_data.validate()
            if errors:
                logger.error(f"美股成交数据验证失败: {errors}")
                return False
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查是否已存在相同symbol和trade_date的记录
                cursor.execute(
                    "SELECT id FROM trade_data_us WHERE symbol = ? AND trade_date = ?", 
                    (trade_data.symbol, trade_data.trade_date)
                )
                if cursor.fetchone():
                    logger.warning(f"美股 {trade_data.symbol} 在 {trade_data.trade_date} 的成交数据已存在，将更新")
                    return self._update_trade_data_us(trade_data)
                
                # 插入新记录
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT INTO trade_data_us ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                values = trade_data.to_sql_values()
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功插入美股成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"插入美股成交数据失败: {e}")
            return False
    
    def insert_trade_data_us_batch(self, trade_data_list: List[TradeDataUS]) -> Tuple[int, int]:
        """批量插入美股成交数据，返回成功和失败的数量"""
        success_count = 0
        fail_count = 0
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                columns = [
                    'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
                ]
                
                placeholders = ", ".join(["?" for _ in columns])
                columns_str = ", ".join(columns)
                
                sql = f"""
                INSERT OR REPLACE INTO trade_data_us ({columns_str}, created_at, updated_at)
                VALUES ({placeholders}, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
                
                for trade_data in trade_data_list:
                    try:
                        # 验证数据
                        errors = trade_data.validate()
                        if errors:
                            logger.warning(f"美股成交数据 {trade_data.symbol} 验证失败: {errors}")
                            fail_count += 1
                            continue
                        
                        values = trade_data.to_sql_values()
                        cursor.execute(sql, values)
                        success_count += 1
                        
                    except Exception as e:
                        logger.error(f"插入美股成交数据 {trade_data.symbol} 失败: {e}")
                        fail_count += 1
                
                conn.commit()
                logger.info(f"批量插入美股成交数据完成: 成功 {success_count} 条，失败 {fail_count} 条")
                
        except Exception as e:
            logger.error(f"批量插入美股成交数据失败: {e}")
            fail_count += len(trade_data_list)
            success_count = 0
        
        return success_count, fail_count
    
    def get_trade_data_us(self, symbol: str, trade_date: str) -> Optional[TradeDataUS]:
        """根据股票代码和交易日期获取美股成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = "SELECT * FROM trade_data_us WHERE symbol = ? AND trade_date = ?"
                cursor.execute(sql, (symbol, trade_date))
                row = cursor.fetchone()
                
                if row:
                    return TradeDataUS.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取美股成交数据失败: {e}")
            return None
    
    def get_trade_data_us_list(self, filter_obj: Optional[TradeDataUSFilter] = None) -> List[TradeDataUS]:
        """根据过滤条件获取美股成交数据列表"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if filter_obj is None:
                    filter_obj = TradeDataUSFilter()
                
                where_clause, params = filter_obj.to_sql_where()
                limit_clause = filter_obj.to_sql_limit()
                
                sql = f"SELECT * FROM trade_data_us WHERE {where_clause} ORDER BY trade_date DESC, symbol{limit_clause}"
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                
                return [TradeDataUS.from_dict(dict(row)) for row in rows]
                
        except Exception as e:
            logger.error(f"获取美股成交数据列表失败: {e}")
            return []
    
    def get_latest_trade_data_us(self, symbol: str) -> Optional[TradeDataUS]:
        """获取指定美股的最新成交数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                sql = """
                SELECT * FROM trade_data_us 
                WHERE symbol = ? 
                ORDER BY trade_date DESC, timestamp DESC 
                LIMIT 1
                """
                cursor.execute(sql, (symbol,))
                row = cursor.fetchone()
                
                if row:
                    return TradeDataUS.from_dict(dict(row))
                return None
                
        except Exception as e:
            logger.error(f"获取最新美股成交数据失败: {e}")
            return None
    
    def _update_trade_data_hk(self, trade_data: TradeDataHK) -> bool:
        """更新港股成交数据（私有方法）"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 更新记录
                columns = [
                    'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status'
                ]
                
                set_clause = ", ".join([f"{col} = ?" for col in columns])
                sql = f"""
                UPDATE trade_data_hk 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE symbol = ? AND trade_date = ?
                """
                
                # 获取更新值，跳过symbol和trade_date
                sql_values = trade_data.to_sql_values()
                values = [
                    sql_values[1],  # last_done
                    sql_values[2],  # prev_close
                    sql_values[3],  # open
                    sql_values[4],  # high
                    sql_values[5],  # low
                    sql_values[6],  # timestamp
                    sql_values[7],  # volume
                    sql_values[8],  # turnover
                    sql_values[9],  # trade_status
                    trade_data.symbol,  # WHERE条件
                    trade_data.trade_date  # WHERE条件
                ]
                
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功更新港股成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"更新港股成交数据失败: {e}")
            return False
    
    def _update_trade_data_us(self, trade_data: TradeDataUS) -> bool:
        """更新美股成交数据（私有方法）"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 更新记录
                columns = [
                    'last_done', 'prev_close', 'open', 'high', 'low',
                    'timestamp', 'volume', 'turnover', 'trade_status'
                ]
                
                set_clause = ", ".join([f"{col} = ?" for col in columns])
                sql = f"""
                UPDATE trade_data_us 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE symbol = ? AND trade_date = ?
                """
                
                # 获取更新值，跳过symbol和trade_date
                sql_values = trade_data.to_sql_values()
                values = [
                    sql_values[1],  # last_done
                    sql_values[2],  # prev_close
                    sql_values[3],  # open
                    sql_values[4],  # high
                    sql_values[5],  # low
                    sql_values[6],  # timestamp
                    sql_values[7],  # volume
                    sql_values[8],  # turnover
                    sql_values[9],  # trade_status
                    trade_data.symbol,  # WHERE条件
                    trade_data.trade_date  # WHERE条件
                ]
                
                cursor.execute(sql, values)
                conn.commit()
                
                logger.info(f"成功更新美股成交数据: {trade_data.symbol} - {trade_data.trade_date}")
                return True
                
        except Exception as e:
            logger.error(f"更新美股成交数据失败: {e}")
            return False
