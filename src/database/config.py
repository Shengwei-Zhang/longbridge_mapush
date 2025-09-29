# src/database/config.py
import os
from pathlib import Path
from typing import Optional

# 数据库配置
DATABASE_DIR = Path(__file__).resolve().parent.parent.parent  # 项目根目录
DATABASE_PATH = DATABASE_DIR / "stocks.db"
DATABASE_BACKUP_DIR = DATABASE_DIR / "backups"

# 确保备份目录存在
DATABASE_BACKUP_DIR.mkdir(exist_ok=True)

# 数据库连接配置
DATABASE_CONFIG = {
    "path": str(DATABASE_PATH),
    "timeout": 30.0,  # 连接超时时间（秒）
    "check_same_thread": False,  # 允许多线程访问
    "isolation_level": None,  # 自动提交模式
}

# 表配置
TABLES = {
    "stock_info": {
        "name": "stock_info",
        "columns": {
            "symbol": "TEXT PRIMARY KEY NOT NULL",
            "name_cn": "TEXT",
            "name_en": "TEXT", 
            "name_hk": "TEXT",
            "exchange": "TEXT",
            "currency": "TEXT",
            "lot_size": "INTEGER",
            "total_shares": "INTEGER",
            "circulating_shares": "INTEGER",
            "hk_shares": "INTEGER",
            "eps": "TEXT",
            "eps_ttm": "TEXT",
            "bps": "TEXT",
            "dividend_yield": "TEXT",
            "stock_derivatives": "TEXT",  # JSON字符串格式
            "board": "TEXT"
        }
    }
}

# 索引配置
INDEXES = {
    "stock_info_exchange": "CREATE INDEX IF NOT EXISTS idx_stock_info_exchange ON stock_info(exchange)",
    "stock_info_board": "CREATE INDEX IF NOT EXISTS idx_stock_info_board ON stock_info(board)",
    "stock_info_currency": "CREATE INDEX IF NOT EXISTS idx_stock_info_currency ON stock_info(currency)"
}

# 备份配置
BACKUP_CONFIG = {
    "max_backups": 10,  # 保留的最大备份文件数
    "backup_prefix": "stocks_backup_",
    "backup_suffix": ".db"
}

def get_database_path() -> str:
    """获取数据库文件路径"""
    return str(DATABASE_PATH)

def get_backup_path(backup_name: Optional[str] = None) -> str:
    """获取备份文件路径"""
    if backup_name is None:
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{BACKUP_CONFIG['backup_prefix']}{timestamp}{BACKUP_CONFIG['backup_suffix']}"
    
    return str(DATABASE_BACKUP_DIR / backup_name)
