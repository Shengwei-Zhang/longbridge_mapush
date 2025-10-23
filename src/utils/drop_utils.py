# src/utils/drop_utils.py
"""
跌幅分析工具模块
"""
import logging
from typing import List, Optional, Dict, Tuple, Any
from datetime import datetime, timedelta

from ..database.manager import DatabaseManager
from ..database.models import KlineDataDaily

logger = logging.getLogger(__name__)


def percent_drop(from_price: float, to_price: float) -> float:
    """计算跌幅百分比"""
    if from_price is None or to_price is None or from_price <= 0:
        return 0.0
    return round((from_price - to_price) / from_price * 100.0, 2)


def compute_current_period_windows(trade_dates: List[str]) -> Dict[str, Tuple[str, str]]:
    """计算当前各周期窗口"""
    # 返回滚动交易日窗口：1, 5, 30, 120, 180, 360 个交易日
    if not trade_dates:
        return {}
    n = len(trade_dates)
    end_d = trade_dates[-1]

    def start_for(last_n: int) -> str:
        if n <= 0:
            return end_d
        idx = max(0, n - last_n)
        return trade_dates[idx]

    return {
        "daily": (start_for(1), end_d),          # 近1交易日
        "weekly": (start_for(5), end_d),         # 近5交易日
        "monthly": (start_for(30), end_d),       # 近30交易日
        "quarterly": (start_for(120), end_d),    # 近120交易日
        "half_year": (start_for(180), end_d),    # 近180交易日
        "yearly": (start_for(360), end_d),       # 近360交易日
    }


def get_historical_high(db: DatabaseManager, symbol: str, market: str) -> Tuple[float, str]:
    """获取历史最高价格和对应日期"""
    from ..database.models import KlineDataDailyFilter
    filt = KlineDataDailyFilter(symbol=symbol, start_date=None, end_date=None, order_by="trade_date ASC")
    rows: List[KlineDataDaily]
    if market == "hk":
        rows = db.get_kline_data_daily_hk_list(filt)  # type: ignore[arg-type]
    else:
        rows = db.get_kline_data_daily_us_list(filt)  # type: ignore[arg-type]
    
    if not rows:
        return 0.0, ""
    
    # 找到最高价格和对应日期
    max_price = 0.0
    max_date = ""
    for row in rows:
        if row.high > max_price:
            max_price = row.high
            max_date = row.trade_date
    
    return max_price, max_date


def latest_drops_for_symbol(db: DatabaseManager, symbol: str, market: str) -> Optional[Dict[str, Dict[str, Any]]]:
    """计算股票各周期跌幅"""
    from ..database.models import KlineDataDailyFilter
    filt = KlineDataDailyFilter(symbol=symbol, start_date=None, end_date=None, order_by="trade_date ASC")
    rows: List[KlineDataDaily]
    if market == "hk":
        rows = db.get_kline_data_daily_hk_list(filt)  # type: ignore[arg-type]
    else:
        rows = db.get_kline_data_daily_us_list(filt)  # type: ignore[arg-type]
    if not rows:
        return None
    trade_dates = [r.trade_date for r in rows]
    windows = compute_current_period_windows(trade_dates)
    close_map = {r.trade_date: r.close for r in rows}
    high_map = {r.trade_date: r.high for r in rows}
    latest_date = trade_dates[-1]
    latest_close = close_map.get(latest_date)
    if latest_close is None:
        return None
    result: Dict[str, Dict[str, Any]] = {}
    # 计算每个周期内的最高价（含当期）
    for period, (start_d, end_d) in windows.items():
        # 找到窗口内的最高价及其日期（若有相同最高价，取最后一次出现的日期）
        max_high = 0.0
        peak_date: Optional[str] = None
        for d in trade_dates:
            if start_d <= d <= end_d:
                h = high_map.get(d) or 0.0
                if h > max_high or (h == max_high and h > 0 and (peak_date is not None)):
                    max_high = h
                    peak_date = d
        if max_high <= 0 or peak_date is None:
            result[period] = {"drop": 0.0, "peak_price": 0.0, "peak_date": ""}
            continue

        # 只有在最高价之后才计算跌幅：
        # - 对于日周期，允许同一交易日（收盘视为在当日最高价之后）
        # - 其他周期，需要严格在最高价日期之后才计算
        if period == "daily":
            can_compute = end_d >= peak_date
        else:
            can_compute = end_d > peak_date

        if not can_compute:
            result[period] = {"drop": 0.0, "peak_price": max_high, "peak_date": peak_date}
            continue

        result[period] = {"drop": percent_drop(max_high, latest_close), "peak_price": max_high, "peak_date": peak_date}
    return result
