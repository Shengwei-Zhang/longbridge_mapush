# src/database/migrations.py
"""
数据库迁移脚本
用于数据库版本管理和结构变更
"""
import sqlite3
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from .config import DATABASE_CONFIG, TABLES, INDEXES
from .manager import DatabaseManager

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """数据库迁移管理器"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.version_table = "schema_version"
    
    def get_current_version(self) -> int:
        """获取当前数据库版本"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查版本表是否存在
                cursor.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name=?
                """, (self.version_table,))
                
                if not cursor.fetchone():
                    return 0
                
                # 获取当前版本
                cursor.execute(f"SELECT version FROM {self.version_table} ORDER BY version DESC LIMIT 1")
                result = cursor.fetchone()
                return result[0] if result else 0
                
        except Exception as e:
            logger.error(f"获取数据库版本失败: {e}")
            return 0
    
    def set_version(self, version: int, description: str = ""):
        """设置数据库版本"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建版本表（如果不存在）
                cursor.execute(f"""
                    CREATE TABLE IF NOT EXISTS {self.version_table} (
                        version INTEGER PRIMARY KEY,
                        description TEXT,
                        applied_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # 插入版本记录
                cursor.execute(f"""
                    INSERT OR REPLACE INTO {self.version_table} 
                    (version, description, applied_at) 
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                """, (version, description))
                
                conn.commit()
                logger.info(f"数据库版本更新为: {version} - {description}")
                
        except Exception as e:
            logger.error(f"设置数据库版本失败: {e}")
    
    def migrate_to_latest(self) -> bool:
        """迁移到最新版本"""
        current_version = self.get_current_version()
        target_version = len(self.get_migrations())
        
        if current_version >= target_version:
            logger.info(f"数据库已是最新版本: {current_version}")
            return True
        
        logger.info(f"开始数据库迁移: {current_version} -> {target_version}")
        
        try:
            migrations = self.get_migrations()
            for version in range(current_version + 1, target_version + 1):
                if version <= len(migrations):
                    migration = migrations[version - 1]
                    logger.info(f"执行迁移 {version}: {migration['description']}")
                    
                    if self._execute_migration(migration):
                        self.set_version(version, migration['description'])
                    else:
                        logger.error(f"迁移 {version} 执行失败")
                        return False
            
            logger.info("数据库迁移完成")
            return True
            
        except Exception as e:
            logger.error(f"数据库迁移失败: {e}")
            return False
    
    def _execute_migration(self, migration: Dict[str, Any]) -> bool:
        """执行单个迁移"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 执行SQL语句
                if 'sql' in migration:
                    if isinstance(migration['sql'], list):
                        for sql in migration['sql']:
                            cursor.execute(sql)
                    else:
                        cursor.execute(migration['sql'])
                
                # 执行Python函数
                if 'function' in migration:
                    migration['function'](self.db_manager)
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"执行迁移失败: {e}")
            return False
    
    def get_migrations(self) -> List[Dict[str, Any]]:
        """获取所有迁移定义"""
        return [
            {
                "version": 1,
                "description": "初始化数据库结构",
                "sql": self._get_initial_schema()
            },
            {
                "version": 2,
                "description": "添加索引优化查询性能",
                "function": self._create_indexes_for_existing_tables
            },
            {
                "version": 3,
                "description": "添加时间戳字段",
                "function": self._add_timestamp_columns
            },
            {
                "version": 4,
                "description": "添加K线数据表",
                "sql": [
                    """CREATE TABLE IF NOT EXISTS kline_data (
                        symbol TEXT NOT NULL,
                        period TEXT NOT NULL,
                        timestamp INTEGER NOT NULL,
                        open REAL NOT NULL,
                        high REAL NOT NULL,
                        low REAL NOT NULL,
                        close REAL NOT NULL,
                        volume INTEGER NOT NULL,
                        turnover REAL,
                        trade_session INTEGER,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (symbol, period, timestamp)
                    )""",
                    """CREATE TABLE IF NOT EXISTS kline_data_daily (
                        symbol TEXT NOT NULL,
                        trade_date TEXT NOT NULL,
                        open REAL NOT NULL,
                        high REAL NOT NULL,
                        low REAL NOT NULL,
                        close REAL NOT NULL,
                        volume INTEGER NOT NULL,
                        turnover REAL,
                        trade_session INTEGER,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (symbol, trade_date)
                    )"""
                ]
            },
            {
                "version": 5,
                "description": "添加K线数据索引",
                "sql": [
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol ON kline_data(symbol)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_period ON kline_data(period)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_timestamp ON kline_data(timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period ON kline_data(symbol, period)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_timestamp ON kline_data(symbol, timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_period_timestamp ON kline_data(period, timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period_timestamp ON kline_data(symbol, period, timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol ON kline_data_daily(symbol)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_trade_date ON kline_data_daily(trade_date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol_date ON kline_data_daily(symbol, trade_date)"
                ]
            },
            {
                "version": 6,
                "description": "创建成交数据表",
                "sql": self._get_trade_data_schema()
            },
            {
                "version": 7,
                "description": "创建港股和美股成交数据表",
                "sql": self._get_hk_us_trade_data_schema()
            },
            {
                "version": 9,
                "description": "添加上市时间和退市时间字段",
                "sql": [
                    "ALTER TABLE stocks_static_info ADD COLUMN list_time TEXT",
                    "ALTER TABLE stocks_static_info ADD COLUMN delisting_time TEXT"
                ]
            },
            {
                "version": 10,
                "description": "删除上市时间和退市时间字段",
                "function": self._remove_list_delisting_time_columns
            },
            {
                "version": 11,
                "description": "删除 created_at 字段",
                "function": self._remove_created_at_column
            },
            {
                "version": 12,
                "description": "为K线数据表添加date列",
                "function": self._add_date_column_to_kline_tables
            },
            {
                "version": 13,
                "description": "创建港股和美股日K线数据表",
                "function": self._create_hk_us_kline_tables
            },
            {
                "version": 14,
                "description": "创建stocks_static_info表",
                "function": self._create_stocks_static_info_table
            }
        ]
    
    def _get_initial_schema(self) -> List[str]:
        """获取初始数据库结构SQL"""
        table_config = TABLES["stock_info"]
        columns_sql = ", ".join([
            f"{col} {definition}" 
            for col, definition in table_config["columns"].items()
        ])
        
        return [f"""
            CREATE TABLE IF NOT EXISTS {table_config["name"]} (
                {columns_sql}
            )
        """]
    
    def _remove_list_delisting_time_columns(self, db_manager):
        """删除 list_time 和 delisting_time 列"""
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 1. 创建新表（不包含要删除的列）
                table_config = TABLES["stock_info"]
                columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in table_config["columns"].items()
                ])
                
                create_new_table_sql = f"""
                CREATE TABLE stocks_static_info_new (
                    {columns_sql}
                )
                """
                cursor.execute(create_new_table_sql)
                
                # 2. 复制数据到新表（排除要删除的列）
                copy_data_sql = """
                INSERT INTO stocks_static_info_new (
                    symbol, name_cn, name_en, name_hk, exchange, currency,
                    lot_size, total_shares, circulating_shares, hk_shares,
                    eps, eps_ttm, bps, dividend_yield, stock_derivatives, board,
                    created_at, updated_at
                )
                SELECT 
                    symbol, name_cn, name_en, name_hk, exchange, currency,
                    lot_size, total_shares, circulating_shares, hk_shares,
                    eps, eps_ttm, bps, dividend_yield, stock_derivatives, board,
                    created_at, updated_at
                FROM stocks_static_info
                """
                cursor.execute(copy_data_sql)
                
                # 3. 删除旧表
                cursor.execute("DROP TABLE stocks_static_info")
                
                # 4. 重命名新表
                cursor.execute("ALTER TABLE stocks_static_info_new RENAME TO stocks_static_info")
                
                # 5. 重新创建索引
                for index_sql in INDEXES.values():
                    if "stocks_static_info" in index_sql:
                        cursor.execute(index_sql)
                
                conn.commit()
                logger.info("成功删除 list_time 和 delisting_time 列")
                
        except Exception as e:
            logger.error(f"删除列失败: {e}")
            raise
    
    def _remove_created_at_column(self, db_manager):
        """删除 created_at 列"""
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 1. 创建新表（不包含 created_at 列）
                table_config = TABLES["stock_info"]
                columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in table_config["columns"].items()
                ])
                
                create_new_table_sql = f"""
                CREATE TABLE stocks_static_info_new (
                    {columns_sql},
                    updated_at TEXT
                )
                """
                cursor.execute(create_new_table_sql)
                
                # 2. 复制数据到新表（排除 created_at 列）
                copy_data_sql = """
                INSERT INTO stocks_static_info_new (
                    symbol, name_cn, name_en, name_hk, exchange, currency,
                    lot_size, total_shares, circulating_shares, hk_shares,
                    eps, eps_ttm, bps, dividend_yield, stock_derivatives, board,
                    updated_at
                )
                SELECT 
                    symbol, name_cn, name_en, name_hk, exchange, currency,
                    lot_size, total_shares, circulating_shares, hk_shares,
                    eps, eps_ttm, bps, dividend_yield, stock_derivatives, board,
                    updated_at
                FROM stocks_static_info
                """
                cursor.execute(copy_data_sql)
                
                # 3. 删除旧表
                cursor.execute("DROP TABLE stocks_static_info")
                
                # 4. 重命名新表
                cursor.execute("ALTER TABLE stocks_static_info_new RENAME TO stocks_static_info")
                
                # 5. 重新创建索引
                for index_sql in INDEXES.values():
                    if "stocks_static_info" in index_sql:
                        cursor.execute(index_sql)
                
                conn.commit()
                logger.info("成功删除 created_at 列")
                
        except Exception as e:
            logger.error(f"删除 created_at 列失败: {e}")
            raise
    
    def _add_date_column_to_kline_tables(self, db_manager):
        """为K线数据表添加date列"""
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查kline_data表是否存在date列
                cursor.execute("PRAGMA table_info(kline_data)")
                kline_columns = [row[1] for row in cursor.fetchall()]
                
                if 'date' not in kline_columns:
                    # 为kline_data表添加date列
                    cursor.execute("ALTER TABLE kline_data ADD COLUMN date TEXT")
                    logger.info("为kline_data表添加date列")
                    
                    # 更新现有数据，将timestamp转换为date格式
                    cursor.execute("""
                        UPDATE kline_data 
                        SET date = datetime(timestamp/1000, 'unixepoch', 'localtime')
                        WHERE date IS NULL OR date = ''
                    """)
                    logger.info("更新kline_data表的date列数据")
                
                # 检查kline_data_daily表是否存在date列
                cursor.execute("PRAGMA table_info(kline_data_daily)")
                daily_columns = [row[1] for row in cursor.fetchall()]
                
                if 'date' not in daily_columns:
                    # 为kline_data_daily表添加date列
                    cursor.execute("ALTER TABLE kline_data_daily ADD COLUMN date TEXT")
                    logger.info("为kline_data_daily表添加date列")
                    
                    # 更新现有数据，将trade_date转换为date格式
                    cursor.execute("""
                        UPDATE kline_data_daily 
                        SET date = trade_date || ' 00:00:00'
                        WHERE date IS NULL OR date = ''
                    """)
                    logger.info("更新kline_data_daily表的date列数据")
                
                # 添加新的索引
                new_indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_date ON kline_data(date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_date ON kline_data(symbol, date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_period_date ON kline_data(period, date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period_date ON kline_data(symbol, period, date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_date ON kline_data_daily(date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol_date_new ON kline_data_daily(symbol, date)"
                ]
                
                for index_sql in new_indexes:
                    cursor.execute(index_sql)
                
                logger.info("添加date列相关索引")
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"添加date列失败: {e}")
            return False
    
    def _create_hk_us_kline_tables(self, db_manager):
        """创建港股和美股日K线数据表"""
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建港股日K线数据表
                hk_table_config = TABLES["kline_data_daily_hk"]
                hk_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in hk_table_config["columns"].items()
                    if col != "PRIMARY KEY"
                ])
                
                # 添加主键约束
                primary_key = hk_table_config["columns"].get("PRIMARY KEY", "")
                if primary_key:
                    hk_columns_sql += f", {primary_key}"
                
                create_hk_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {hk_table_config["name"]} (
                    {hk_columns_sql}
                )
                """
                cursor.execute(create_hk_table_sql)
                logger.info("创建港股日K线数据表")
                
                # 创建美股日K线数据表
                us_table_config = TABLES["kline_data_daily_us"]
                us_columns_sql = ", ".join([
                    f"{col} {definition}" 
                    for col, definition in us_table_config["columns"].items()
                    if col != "PRIMARY KEY"
                ])
                
                # 添加主键约束
                primary_key = us_table_config["columns"].get("PRIMARY KEY", "")
                if primary_key:
                    us_columns_sql += f", {primary_key}"
                
                create_us_table_sql = f"""
                CREATE TABLE IF NOT EXISTS {us_table_config["name"]} (
                    {us_columns_sql}
                )
                """
                cursor.execute(create_us_table_sql)
                logger.info("创建美股日K线数据表")
                
                # 创建索引
                hk_indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol ON kline_data_daily_hk(symbol)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_trade_date ON kline_data_daily_hk(trade_date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_date ON kline_data_daily_hk(date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol_date ON kline_data_daily_hk(symbol, trade_date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol_date_new ON kline_data_daily_hk(symbol, date)"
                ]
                
                us_indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol ON kline_data_daily_us(symbol)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_trade_date ON kline_data_daily_us(trade_date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_date ON kline_data_daily_us(date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol_date ON kline_data_daily_us(symbol, trade_date)",
                    "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol_date_new ON kline_data_daily_us(symbol, date)"
                ]
                
                for index_sql in hk_indexes + us_indexes:
                    cursor.execute(index_sql)
                
                logger.info("创建港股和美股日K线数据表索引")
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"创建港股和美股日K线数据表失败: {e}")
            return False
    
    def _get_trade_data_schema(self) -> List[str]:
        """获取成交数据表结构SQL"""
        table_config = TABLES["trade_data"]
        columns_sql = ", ".join([
            f"{col} {definition}" 
            for col, definition in table_config["columns"].items()
        ])
        
        return [f"""
            CREATE TABLE IF NOT EXISTS {table_config["name"]} (
                {columns_sql},
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """]
    
    def _get_hk_us_trade_data_schema(self) -> List[str]:
        """获取港股和美股成交数据表结构SQL"""
        schemas = []
        
        # 港股表
        hk_table_config = TABLES["trade_data_hk"]
        hk_columns_sql = ", ".join([
            f"{col} {definition}" 
            for col, definition in hk_table_config["columns"].items()
        ])
        
        schemas.append(f"""
            CREATE TABLE IF NOT EXISTS {hk_table_config["name"]} (
                {hk_columns_sql},
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 美股表
        us_table_config = TABLES["trade_data_us"]
        us_columns_sql = ", ".join([
            f"{col} {definition}" 
            for col, definition in us_table_config["columns"].items()
        ])
        
        schemas.append(f"""
            CREATE TABLE IF NOT EXISTS {us_table_config["name"]} (
                {us_columns_sql},
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        return schemas
    
    def reset_database(self) -> bool:
        """重置数据库（删除所有表和数据）"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 删除所有表
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                
                for table in tables:
                    table_name = table[0]
                    if table_name != 'sqlite_sequence':  # 保留SQLite系统表
                        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
                        logger.info(f"删除表: {table_name}")
                
                conn.commit()
                logger.info("数据库重置完成")
                return True
                
        except Exception as e:
            logger.error(f"重置数据库失败: {e}")
            return False

    def _create_stocks_static_info_table(self, db_manager):
        """创建stocks_static_info表"""
        try:
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建stocks_static_info表
                create_table_sql = """
                CREATE TABLE IF NOT EXISTS stocks_static_info (
                    symbol TEXT PRIMARY KEY NOT NULL,
                    name_cn TEXT,
                    name_en TEXT,
                    name_hk TEXT,
                    exchange TEXT,
                    currency TEXT CHECK(currency IN ('CNY', 'USD', 'SGD', 'HKD')),
                    lot_size INTEGER,
                    total_shares INTEGER,
                    circulating_shares INTEGER,
                    hk_shares INTEGER,
                    eps TEXT,
                    eps_ttm TEXT,
                    bps TEXT,
                    dividend_yield TEXT,
                    stock_derivatives TEXT,  -- JSON数组格式存储衍生品类型
                    board TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
                
                cursor.execute(create_table_sql)
                
                # 创建索引
                indexes = [
                    "CREATE INDEX IF NOT EXISTS idx_stocks_static_info_exchange ON stocks_static_info(exchange)",
                    "CREATE INDEX IF NOT EXISTS idx_stocks_static_info_currency ON stocks_static_info(currency)",
                    "CREATE INDEX IF NOT EXISTS idx_stocks_static_info_board ON stocks_static_info(board)",
                    "CREATE INDEX IF NOT EXISTS idx_stocks_static_info_name_cn ON stocks_static_info(name_cn)",
                    "CREATE INDEX IF NOT EXISTS idx_stocks_static_info_name_en ON stocks_static_info(name_en)"
                ]
                
                for index_sql in indexes:
                    cursor.execute(index_sql)
                
                logger.info("stocks_static_info表创建成功")
                return True
                
        except Exception as e:
            logger.error(f"创建stocks_static_info表失败: {e}")
            return False
    
    def _create_indexes_for_existing_tables(self, db_manager=None) -> bool:
        """为存在的表创建索引"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取所有存在的表
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                existing_tables = [row[0] for row in cursor.fetchall()]
                
                # 只为存在的表创建索引
                for index_name, index_sql in INDEXES.items():
                    try:
                        # 检查索引SQL中引用的表是否存在
                        table_name = None
                        for table in existing_tables:
                            if table in index_sql:
                                table_name = table
                                break
                        
                        if table_name:
                            cursor.execute(index_sql)
                            logger.info(f"成功创建索引: {index_name}")
                        else:
                            logger.info(f"跳过索引 {index_name}，因为引用的表不存在")
                            
                    except Exception as e:
                        logger.warning(f"创建索引 {index_name} 失败: {e}")
                        continue
                
                conn.commit()
                logger.info("索引创建完成")
                return True
                
        except Exception as e:
            logger.error(f"创建索引失败: {e}")
            return False
    
    def _add_timestamp_columns(self, db_manager=None) -> bool:
        """添加时间戳字段（如果不存在）"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # 检查created_at列是否存在
                cursor.execute("PRAGMA table_info(stocks_static_info)")
                columns = [row[1] for row in cursor.fetchall()]
                
                if 'created_at' not in columns:
                    cursor.execute("ALTER TABLE stocks_static_info ADD COLUMN created_at TEXT DEFAULT CURRENT_TIMESTAMP")
                    logger.info("成功添加created_at列")
                else:
                    logger.info("created_at列已存在，跳过")
                
                if 'updated_at' not in columns:
                    cursor.execute("ALTER TABLE stocks_static_info ADD COLUMN updated_at TEXT DEFAULT CURRENT_TIMESTAMP")
                    logger.info("成功添加updated_at列")
                else:
                    logger.info("updated_at列已存在，跳过")
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"添加时间戳字段失败: {e}")
            return False


def initialize_database() -> bool:
    """初始化数据库的便捷函数"""
    try:
        db_manager = DatabaseManager()
        migration = DatabaseMigration(db_manager)
        
        # 执行迁移到最新版本
        return migration.migrate_to_latest()
        
    except Exception as e:
        logger.error(f"初始化数据库失败: {e}")
        return False


def reset_database() -> bool:
    """重置数据库的便捷函数"""
    try:
        db_manager = DatabaseManager()
        migration = DatabaseMigration(db_manager)
        
        # 重置数据库
        if migration.reset_database():
            # 重新初始化
            return migration.migrate_to_latest()
        return False
        
    except Exception as e:
        logger.error(f"重置数据库失败: {e}")
        return False


def get_database_status() -> Dict[str, Any]:
    """获取数据库状态信息"""
    try:
        db_manager = DatabaseManager()
        migration = DatabaseMigration(db_manager)
        
        current_version = migration.get_current_version()
        total_migrations = len(migration.get_migrations())
        
        db_info = db_manager.get_database_info()
        
        return {
            "current_version": current_version,
            "total_migrations": total_migrations,
            "is_latest": current_version >= total_migrations,
            "database_info": db_info,
            "last_check": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取数据库状态失败: {e}")
        return {
            "error": str(e),
            "last_check": datetime.now().isoformat()
        }

