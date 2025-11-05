# src/notifiers/market_drop_notifier.py
from typing import List
from .telegram import send_market_drop_alerts


def notify_market_drops() -> List[str]:
    """检查并推送市值分组跌幅预警
    推送所有触发预警的股票
    """
    try:
        msgs = send_market_drop_alerts()
        if not msgs:
            # 简要总结：无符合条件
            print("跌幅预警：无符合条件的股票")
        return msgs
    except Exception as e:
        print(f"跌幅预警检查失败: {e}")
        return []


