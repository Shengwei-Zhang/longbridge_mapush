# src/notifiers/market_drop_notifier.py
from typing import List, Optional
from .telegram import send_market_drop_alerts


def notify_market_drops(limit: Optional[int] = None) -> List[str]:
    """检查并推送市值分组跌幅预警"""
    try:
        msgs = send_market_drop_alerts(limit=limit or 20)
        if not msgs:
            # 简要总结：无符合条件
            print("跌幅预警：无符合条件的股票")
        return msgs
    except Exception as e:
        print(f"跌幅预警检查失败: {e}")
        return []


