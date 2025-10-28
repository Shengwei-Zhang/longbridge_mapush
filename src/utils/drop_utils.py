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
    # 计算涨跌幅：(当前价格 - 历史价格) / 历史价格 * 100
    # 当当前价格 < 历史价格时，结果为负数（下跌）
    # 当当前价格 > 历史价格时，结果为正数（上涨）
    return round((to_price - from_price) / from_price * 100.0, 2)


def calculate_daily_change_rate(current_close: float, prev_close: float) -> float:
    """计算日涨跌幅（当前收盘价相对于前一日收盘价）"""
    if prev_close is None or current_close is None or prev_close <= 0:
        return 0.0
    # 计算日涨跌幅：(当前收盘价 - 前一日收盘价) / 前一日收盘价 * 100
    # 当当前收盘价 < 前一日收盘价时，结果为负数（下跌）
    # 当当前收盘价 > 前一日收盘价时，结果为正数（上涨）
    return round((current_close - prev_close) / prev_close * 100.0, 2)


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
    
    # 特殊处理日涨跌幅：使用前一日收盘价对比当前收盘价
    if "daily" in windows:
        if len(trade_dates) >= 2:
            prev_date = trade_dates[-2]  # 前一个交易日
            prev_close = close_map.get(prev_date)
            if prev_close is not None and prev_close > 0:
                daily_change = calculate_daily_change_rate(latest_close, prev_close)
                result["daily"] = {
                    "drop": daily_change, 
                    "peak_price": latest_close, 
                    "peak_date": latest_date,
                    "prev_close": prev_close,
                    "prev_date": prev_date
                }
            else:
                result["daily"] = {"drop": 0.0, "peak_price": latest_close, "peak_date": latest_date}
        else:
            result["daily"] = {"drop": 0.0, "peak_price": latest_close, "peak_date": latest_date}
    
    # 计算其他周期内的最高收盘价跌幅（含当期）
    for period, (start_d, end_d) in windows.items():
        if period == "daily":
            continue  # 日涨跌幅已经在上面处理了
            
        # 找到窗口内的最高收盘价及其日期（若有相同最高收盘价，取最后一次出现的日期）
        max_close = 0.0
        peak_date: Optional[str] = None
        for d in trade_dates:
            if start_d <= d <= end_d:
                c = close_map.get(d) or 0.0
                if c > max_close or (c == max_close and c > 0 and (peak_date is not None)):
                    max_close = c
                    peak_date = d
        if max_close <= 0 or peak_date is None:
            result[period] = {"drop": 0.0, "peak_price": 0.0, "peak_date": ""}
            continue

        # 只有在最高收盘价之后才计算跌幅
        can_compute = end_d > peak_date

        if not can_compute:
            result[period] = {"drop": 0.0, "peak_price": max_close, "peak_date": peak_date}
            continue

        result[period] = {"drop": percent_drop(max_close, latest_close), "peak_price": max_close, "peak_date": peak_date}
    return result
