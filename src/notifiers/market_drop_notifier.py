# src/notifiers/market_drop_notifier.py
from typing import List, Optional
from .telegram import send_market_drop_alerts


def notify_market_drops(limit: Optional[int] = None) -> List[str]:
    """检查并推送市值分组跌幅预警"""
    try:
        msgs = send_market_drop_alerts(limit=limit or 20)
        if msgs:
            print(f"\n----------- 跌幅预警推送 -----------")
            print(f"已推送 {len(msgs)} 条跌幅预警")
            print("---------------------------------")
        else:
            print("\n----------- 跌幅预警检查 -----------")
            print("当前无符合跌幅阈值的股票")
            print("---------------------------------")
        return msgs
    except Exception as e:
        print(f"跌幅预警检查失败: {e}")
        return []


