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
                "sql": list(INDEXES.values())
            },
            {
                "version": 3,
                "description": "添加时间戳字段",
                "sql": [
                    "ALTER TABLE stock_info ADD COLUMN created_at TEXT DEFAULT CURRENT_TIMESTAMP",
                    "ALTER TABLE stock_info ADD COLUMN updated_at TEXT DEFAULT CURRENT_TIMESTAMP"
                ]
            },
            {
                "version": 4,
                "description": "创建成交数据表",
                "sql": self._get_trade_data_schema()
            },
            {
                "version": 5,
                "description": "创建港股和美股成交数据表",
                "sql": self._get_hk_us_trade_data_schema()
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
