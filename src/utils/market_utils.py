# src/utils/market_utils.py
"""
市值计算和分析工具模块
"""
from dataclasses import dataclass
from typing import Optional
from ..database.manager import DatabaseManager


@dataclass
class DropThresholds:
    daily: float
    weekly: float
    monthly: float
    quarterly: float
    half_year: float
    yearly: float


def classify_market_cap_hk(market_cap_hkd: float) -> Optional[str]:
    """港股市值分类"""
    if market_cap_hkd >= 3000e8:  # 3000亿港币
        return "mega"  # 巨型股
    if 1000e8 <= market_cap_hkd < 3000e8:  # 1000-3000亿港币
        return "large"  # 大盘股
    if 500e8 <= market_cap_hkd < 1000e8:  # 500-1000亿港币
        return "mid"  # 中盘股
    return None


def classify_market_cap_us(market_cap_usd: float) -> Optional[str]:
    """美股市值分类"""
    if market_cap_usd >= 2000e8:  # 2000亿美金
        return "mega"  # 巨型股
    if 1000e8 <= market_cap_usd < 2000e8:  # 1000-2000亿美金
        return "large"  # 大盘股
    if 500e8 <= market_cap_usd < 1000e8:  # 500-1000亿美金
        return "mid"  # 中盘股
    return None


def thresholds_for_class(size_class: str) -> DropThresholds:
    """根据市值分类获取跌幅阈值"""
    if size_class == "mega":
        return DropThresholds(daily=3.0, weekly=7.0, monthly=15.0, quarterly=20.0, half_year=25.0, yearly=30.0)
    if size_class == "large":
        return DropThresholds(daily=5.0, weekly=10.0, monthly=20.0, quarterly=25.0, half_year=30.0, yearly=40.0)
    if size_class == "mid":
        return DropThresholds(daily=7.0, weekly=15.0, monthly=25.0, quarterly=50.0, half_year=60.0, yearly=70.0)
    return DropThresholds(daily=999, weekly=999, monthly=999, quarterly=999, half_year=999, yearly=999)


def latest_market_cap(db: DatabaseManager, symbol: str, market: str) -> Optional[tuple[float, Optional[str]]]:
    """获取最新市值"""
    # Use latest close and total_shares
    stock = db.get_stock(symbol)
    if not stock or not stock.total_shares or stock.total_shares <= 0:
        return None
    # latest close
    latest = db.get_latest_kline_data_daily_hk(symbol) if market == "hk" else db.get_latest_kline_data_daily_us(symbol)
    if not latest:
        return None
    close = latest.close
    if close is None or close <= 0:
        return None
    market_cap = close * float(stock.total_shares)
    currency = stock.currency or ("HKD" if market == "hk" else "USD")
    return market_cap, currency
