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
    },
    "trade_data": {
        "name": "trade_data",
        "columns": {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "symbol": "TEXT NOT NULL",
            "last_done": "TEXT",
            "prev_close": "TEXT",
            "open": "TEXT",
            "high": "TEXT",
            "low": "TEXT",
            "timestamp": "INTEGER NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "TEXT",
            "trade_status": "INTEGER NOT NULL",
            "trade_date": "TEXT NOT NULL"
        }
    },
    "trade_data_hk": {
        "name": "trade_data_hk",
        "columns": {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "symbol": "TEXT NOT NULL",
            "last_done": "TEXT",
            "prev_close": "TEXT",
            "open": "TEXT",
            "high": "TEXT",
            "low": "TEXT",
            "timestamp": "INTEGER NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "TEXT",
            "trade_status": "INTEGER NOT NULL",
            "trade_date": "TEXT NOT NULL"
        }
    },
    "trade_data_us": {
        "name": "trade_data_us",
        "columns": {
            "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
            "symbol": "TEXT NOT NULL",
            "last_done": "TEXT",
            "prev_close": "TEXT",
            "open": "TEXT",
            "high": "TEXT",
            "low": "TEXT",
            "timestamp": "INTEGER NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "TEXT",
            "trade_status": "INTEGER NOT NULL",
            "trade_date": "TEXT NOT NULL"
        }
    }
}

# 索引配置
INDEXES = {
    "stock_info_exchange": "CREATE INDEX IF NOT EXISTS idx_stock_info_exchange ON stock_info(exchange)",
    "stock_info_board": "CREATE INDEX IF NOT EXISTS idx_stock_info_board ON stock_info(board)",
    "stock_info_currency": "CREATE INDEX IF NOT EXISTS idx_stock_info_currency ON stock_info(currency)",
    "trade_data_symbol": "CREATE INDEX IF NOT EXISTS idx_trade_data_symbol ON trade_data(symbol)",
    "trade_data_trade_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_trade_date ON trade_data(trade_date)",
    "trade_data_symbol_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_symbol_date ON trade_data(symbol, trade_date)",
    "trade_data_timestamp": "CREATE INDEX IF NOT EXISTS idx_trade_data_timestamp ON trade_data(timestamp)",
    "trade_data_hk_symbol": "CREATE INDEX IF NOT EXISTS idx_trade_data_hk_symbol ON trade_data_hk(symbol)",
    "trade_data_hk_trade_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_hk_trade_date ON trade_data_hk(trade_date)",
    "trade_data_hk_symbol_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_hk_symbol_date ON trade_data_hk(symbol, trade_date)",
    "trade_data_hk_timestamp": "CREATE INDEX IF NOT EXISTS idx_trade_data_hk_timestamp ON trade_data_hk(timestamp)",
    "trade_data_us_symbol": "CREATE INDEX IF NOT EXISTS idx_trade_data_us_symbol ON trade_data_us(symbol)",
    "trade_data_us_trade_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_us_trade_date ON trade_data_us(trade_date)",
    "trade_data_us_symbol_date": "CREATE INDEX IF NOT EXISTS idx_trade_data_us_symbol_date ON trade_data_us(symbol, trade_date)",
    "trade_data_us_timestamp": "CREATE INDEX IF NOT EXISTS idx_trade_data_us_timestamp ON trade_data_us(timestamp)"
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
