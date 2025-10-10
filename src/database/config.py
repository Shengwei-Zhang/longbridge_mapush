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
    "foreign_keys": True,  # 启用外键约束
}

# 表配置
TABLES = {
    "stock_info": {
        "name": "stocks_static_info",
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
    },
    "kline_data": {
        "name": "kline_data",
        "columns": {
            "symbol": "TEXT NOT NULL",
            "period": "TEXT NOT NULL",  # 时间周期：1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1M
            "timestamp": "INTEGER NOT NULL",
            "date": "TEXT NOT NULL",  # 日期格式：YYYY-MM-DD HH:MM:SS
            "open": "REAL NOT NULL",
            "high": "REAL NOT NULL", 
            "low": "REAL NOT NULL",
            "close": "REAL NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "REAL",
            "trade_session": "INTEGER",
            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "PRIMARY KEY": "(symbol, period, timestamp)"
        }
    },
    "kline_data_daily": {
        "name": "kline_data_daily", 
        "columns": {
            "symbol": "TEXT NOT NULL",
            "trade_date": "TEXT NOT NULL",  # YYYY-MM-DD格式
            "date": "TEXT NOT NULL",  # 日期格式：YYYY-MM-DD HH:MM:SS
            "open": "REAL NOT NULL",
            "high": "REAL NOT NULL",
            "low": "REAL NOT NULL", 
            "close": "REAL NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "REAL",
            "trade_session": "INTEGER",
            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "PRIMARY KEY": "(symbol, trade_date)"
        }
    },
    "kline_data_daily_hk": {
        "name": "kline_data_daily_hk", 
        "columns": {
            "symbol": "TEXT NOT NULL",
            "trade_date": "TEXT NOT NULL",  # YYYY-MM-DD格式
            "date": "TEXT NOT NULL",  # 日期格式：YYYY-MM-DD HH:MM:SS
            "open": "REAL NOT NULL",
            "high": "REAL NOT NULL",
            "low": "REAL NOT NULL", 
            "close": "REAL NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "REAL",
            "trade_session": "INTEGER",
            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "PRIMARY KEY": "(symbol, trade_date)"
        }
    },
    "kline_data_daily_us": {
        "name": "kline_data_daily_us", 
        "columns": {
            "symbol": "TEXT NOT NULL",
            "trade_date": "TEXT NOT NULL",  # YYYY-MM-DD格式
            "date": "TEXT NOT NULL",  # 日期格式：YYYY-MM-DD HH:MM:SS
            "open": "REAL NOT NULL",
            "high": "REAL NOT NULL",
            "low": "REAL NOT NULL", 
            "close": "REAL NOT NULL",
            "volume": "INTEGER NOT NULL",
            "turnover": "REAL",
            "trade_session": "INTEGER",
            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "PRIMARY KEY": "(symbol, trade_date)"
        }
    }
}

# 索引配置
INDEXES = {
    "stock_info_exchange": "CREATE INDEX IF NOT EXISTS idx_stock_info_exchange ON stocks_static_info(exchange)",
    "stock_info_board": "CREATE INDEX IF NOT EXISTS idx_stock_info_board ON stocks_static_info(board)",
    "stock_info_currency": "CREATE INDEX IF NOT EXISTS idx_stock_info_currency ON stocks_static_info(currency)",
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
    "trade_data_us_timestamp": "CREATE INDEX IF NOT EXISTS idx_trade_data_us_timestamp ON trade_data_us(timestamp)",
    # K线数据索引
    "kline_data_symbol": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol ON kline_data(symbol)",
    "kline_data_period": "CREATE INDEX IF NOT EXISTS idx_kline_data_period ON kline_data(period)",
    "kline_data_timestamp": "CREATE INDEX IF NOT EXISTS idx_kline_data_timestamp ON kline_data(timestamp)",
    "kline_data_date": "CREATE INDEX IF NOT EXISTS idx_kline_data_date ON kline_data(date)",
    "kline_data_symbol_period": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period ON kline_data(symbol, period)",
    "kline_data_symbol_timestamp": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_timestamp ON kline_data(symbol, timestamp)",
    "kline_data_symbol_date": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_date ON kline_data(symbol, date)",
    "kline_data_period_timestamp": "CREATE INDEX IF NOT EXISTS idx_kline_data_period_timestamp ON kline_data(period, timestamp)",
    "kline_data_period_date": "CREATE INDEX IF NOT EXISTS idx_kline_data_period_date ON kline_data(period, date)",
    "kline_data_symbol_period_timestamp": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period_timestamp ON kline_data(symbol, period, timestamp)",
    "kline_data_symbol_period_date": "CREATE INDEX IF NOT EXISTS idx_kline_data_symbol_period_date ON kline_data(symbol, period, date)",
    # 日K线数据索引
    "kline_daily_symbol": "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol ON kline_data_daily(symbol)",
    "kline_daily_trade_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_trade_date ON kline_data_daily(trade_date)",
    "kline_daily_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_date ON kline_data_daily(date)",
    "kline_daily_symbol_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol_date ON kline_data_daily(symbol, trade_date)",
    "kline_daily_symbol_date_new": "CREATE INDEX IF NOT EXISTS idx_kline_daily_symbol_date_new ON kline_data_daily(symbol, date)",
    # 港股日K线数据索引
    "kline_daily_hk_symbol": "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol ON kline_data_daily_hk(symbol)",
    "kline_daily_hk_trade_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_trade_date ON kline_data_daily_hk(trade_date)",
    "kline_daily_hk_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_date ON kline_data_daily_hk(date)",
    "kline_daily_hk_symbol_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol_date ON kline_data_daily_hk(symbol, trade_date)",
    "kline_daily_hk_symbol_date_new": "CREATE INDEX IF NOT EXISTS idx_kline_daily_hk_symbol_date_new ON kline_data_daily_hk(symbol, date)",
    # 美股日K线数据索引
    "kline_daily_us_symbol": "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol ON kline_data_daily_us(symbol)",
    "kline_daily_us_trade_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_trade_date ON kline_data_daily_us(trade_date)",
    "kline_daily_us_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_date ON kline_data_daily_us(date)",
    "kline_daily_us_symbol_date": "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol_date ON kline_data_daily_us(symbol, trade_date)",
    "kline_daily_us_symbol_date_new": "CREATE INDEX IF NOT EXISTS idx_kline_daily_us_symbol_date_new ON kline_data_daily_us(symbol, date)"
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
