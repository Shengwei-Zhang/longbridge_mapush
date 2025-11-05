# src/notifiers/telegram.py
import requests
from typing import List, Dict, Any
from .. import config
from ..database.manager import DatabaseManager
from ..utils import DropThresholds

def send_telegram_message(message: str) -> bool:
    token = (config.TELEGRAM_BOT_TOKEN or "").strip()
    chat_id = (str(config.TELEGRAM_CHAT_ID or "")).strip()
    if not token or ":" not in token:
        print("配置错误：TELEGRAM_BOT_TOKEN 不是有效的完整 token（缺少冒号）")
        return False
    if not chat_id:
        print("配置错误：TELEGRAM_CHAT_ID 为空")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown", "disable_web_page_preview": True}
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code == 200 and r.json().get("ok"):
            # 成功不输出详情，保持命令行简洁
            return True
        # 常见报错提示
        if r.status_code == 404:
            print("发送失败：404 Not Found —— 通常是 bot token 错误或为空。")
        elif r.status_code == 401:
            print("发送失败：401 Unauthorized —— token 无效。")
        elif r.status_code == 400 and "chat not found" in r.text.lower():
            print("发送失败：400 chat not found —— chat_id 不正确，或 bot 不在该群/频道。")
        else:
            print(f"发送失败，HTTP {r.status_code}: {r.text}")
        return False
    except Exception as e:
        print(f"发送 Telegram 消息时发生网络错误: {e}")
        return False


def build_drop_alert_message(symbol: str, name: str, size_class: str, currency: str, market_cap: float, 
                           drops_info: Dict[str, Dict[str, Any]], latest_price: float, latest_date: str, 
                           th: DropThresholds) -> str:
    """构建跌幅预警消息"""
    size_map = {"mega": "巨型股", "large": "大盘股", "mid": "中盘股"}
    
    # 简化市值表达，用亿为单位
    if currency == "HKD":
        market_cap_yi = market_cap / 1e8  # 港币：亿港币
        market_cap_str = f"{market_cap_yi:.2f}亿港币"
    else:  # USD
        market_cap_yi = market_cap / 1e8  # 美元：亿美金
        market_cap_str = f"{market_cap_yi:.2f}亿美金"
    
    # 构造显示文本（使用 Markdown）。无法设置红色字体，改用粗体+红点强调。
    parts = [
        f"{symbol} {name or ''} ({size_map.get(size_class, size_class)})",
        f"市值: {market_cap_str}",
        f"最新价格: {latest_price:.2f} ({latest_date})",
    ]
    # 构建周期跌幅并标注触发
    d = drops_info
    def fmt_drop(label: str, key: str, threshold: float) -> str:
        val = float(d.get(key, {}).get("drop", 0.0) or 0.0)
        # 正确显示正负号
        if val > 0:
            text = f"{label} +{val:.2f}%"
        elif val < 0:
            text = f"{label} {val:.2f}%"  # val已经是负数，不需要再加负号
        else:
            text = f"{label} {val:.2f}%"
        
        # 检查是否触发阈值：跌幅为负数，所以使用 <= 比较
        if val <= -threshold:
            return f"*🔴{text}*"
        return text

    drops_line = " | ".join([
        fmt_drop("近1日", "daily", th.daily),
        fmt_drop("近5日", "weekly", th.weekly),
        fmt_drop("近30日", "monthly", th.monthly),
        fmt_drop("近120日", "quarterly", th.quarterly),
        fmt_drop("近180日", "half_year", th.half_year),
        fmt_drop("近360日", "yearly", th.yearly),
    ])
    parts.append(f"跌幅: {drops_line}")

    # 只显示最大周期（优先级：近360日→近180日→近120日→近30日→近5日→近1日）的峰值价与日期
    peak_priority = [
        ("近360日", "yearly"),
        ("近180日", "half_year"),
        ("近120日", "quarterly"),
        ("近30日", "monthly"),
        ("近5日", "weekly"),
        ("近1日", "daily"),
    ]
    peak_text = ""
    for label, key in peak_priority:
        info = d.get(key, {})
        p = float(info.get("peak_price", 0.0) or 0.0)
        dt = str(info.get("peak_date", "") or "")
        if p > 0 and dt:
            peak_text = f"{label}峰值: {p:.2f}({dt})"
            break
    if peak_text:
        parts.append(peak_text)
    return "\n".join(parts)


def get_stock_market_analysis(symbol: str) -> Dict[str, Any]:
    """获取单个股票的市值分析信息"""
    from ..utils import classify_market_cap_hk, classify_market_cap_us, thresholds_for_class, latest_market_cap, latest_drops_for_symbol
    
    try:
        db = DatabaseManager()
        market = "hk" if symbol.endswith(".HK") else ("us" if symbol.endswith(".US") else None)
        if market is None:
            return None
            
        # 获取市值信息
        cap_info = latest_market_cap(db, symbol, market)
        if not cap_info:
            return None
        market_cap, currency = cap_info
        
        # 市值分类
        size_class = classify_market_cap_hk(market_cap) if market == "hk" else classify_market_cap_us(market_cap)
        if size_class is None:
            return None
            
        # 获取跌幅信息
        drops_info = latest_drops_for_symbol(db, symbol, market)
        if not drops_info:
            return None
            
        # 获取阈值
        th = thresholds_for_class(size_class)
        
        # 获取最新价格和日期
        latest = db.get_latest_kline_data_daily_hk(symbol) if market == "hk" else db.get_latest_kline_data_daily_us(symbol)
        if not latest:
            return None
            
        # 获取股票信息
        stock = db.get_stock(symbol)
        
        return {
            "symbol": symbol,
            "name": stock.name_cn or stock.name_en or "" if stock else "",
            "size_class": size_class,
            "currency": currency or "",
            "market_cap": market_cap,
            "drops_info": drops_info,
            "latest_price": latest.close,
            "latest_date": latest.trade_date,
            "thresholds": th
        }
        
    except Exception as e:
        print(f"分析 {symbol} 失败: {e}")
        return None


def send_market_drop_alerts() -> List[str]:
    """发送市场跌幅预警消息（分批推送）
    推送所有触发预警的股票，每批次10只
    """
    import time
    
    try:
        # 使用筛选器获取触发预警的股票
        from ..filters import market_drop_filter
        
        db = DatabaseManager()
        stocks = db.get_stocks()
        alerts = []
        
        # 先收集所有触发预警的股票（不要提前break）
        for stock in stocks:
            # 构建股票数据用于筛选
            stock_data = {
                'symbol': stock.symbol,
                'name_cn': stock.name_cn,
                'name_en': stock.name_en
            }
            
            # 使用筛选器检查是否触发预警
            if market_drop_filter(stock_data):
                # 获取详细分析信息
                analysis = get_stock_market_analysis(stock.symbol)
                if analysis:
                    alerts.append(analysis)
        
        # 按市场类型和市值排序：
        # 1. 先推送美股，再推送港股
        # 2. 美股和港股内部都按市值降序排序
        def get_sort_key(analysis: Dict[str, Any]) -> tuple:
            """获取排序键：返回 (市场权重, -市值)"""
            symbol = analysis.get("symbol", "")
            market_cap = analysis.get("market_cap", 0.0)
            
            # 判断市场类型：美股权重0（排前面），港股权重1（排后面）
            market_weight = 1 if symbol.endswith(".HK") else 0
            
            # 市值降序：使用负值，这样市值大的排在前面
            # 返回元组：(市场权重, -市值)，先按市场权重排序，再按市值降序
            return (market_weight, -market_cap)
        
        # 按市场类型和市值排序
        alerts.sort(key=get_sort_key)
        
        if not alerts:
            # 无符合项时不输出详情，由上层统一打印简要总结
            return []
        
        # 按10只股票一组进行分批推送
        batch_size = 10
        total_batches = (len(alerts) + batch_size - 1) // batch_size
        
        # 不输出批次和详情，仅在结尾输出简要总结
        
        sent_messages = []
        
        for i in range(0, len(alerts), batch_size):
            batch_alerts = alerts[i:i + batch_size]
            batch_num = i // batch_size + 1
            
            # 构建批次消息
            message = build_batch_drop_alert_message(batch_alerts, batch_num, total_batches)
            
            # 发送消息
            if send_telegram_message(message):
                sent_messages.append(message)
            else:
                # 保留失败提示，便于排查
                print(f"第 {batch_num} 批跌幅预警发送失败")
            
            # 如果不是最后一批，添加延迟避免请求过于频繁
            if batch_num < total_batches:
                time.sleep(2)
        
        # 输出一次性简要总结
        print(f"跌幅预警：发现 {len(alerts)} 只，已发送 {len(sent_messages)} 批")
        return sent_messages
        
    except Exception as e:
        print(f"发送跌幅预警失败: {e}")
        return []


def build_batch_drop_alert_message(alerts: List[Dict[str, Any]], batch_num: int, total_batches: int) -> str:
    """构建批次跌幅预警消息"""
    if not alerts:
        return "📉 *跌幅预警*\n\n（无符合条件的标的）"
    
    parts = [f"📉 *跌幅预警* (第 {batch_num}/{total_batches} 批)\n"]
    parts.append(f"本批次发现 {len(alerts)} 只股票触发跌幅预警：\n")
    
    for alert in alerts:
        symbol = alert["symbol"]
        name = alert["name"]
        size_class = alert["size_class"]
        currency = alert["currency"]
        market_cap = alert["market_cap"]
        drops_info = alert["drops_info"]
        latest_price = alert["latest_price"]
        latest_date = alert["latest_date"]
        th = alert["thresholds"]
        
        size_map = {"mega": "巨型股", "large": "大盘股", "mid": "中盘股"}
        
        # 简化市值表达，用亿为单位
        if currency == "HKD":
            market_cap_yi = market_cap / 1e8  # 港币：亿港币
            market_cap_str = f"{market_cap_yi:.2f}亿港币"
        else:  # USD
            market_cap_yi = market_cap / 1e8  # 美元：亿美金
            market_cap_str = f"{market_cap_yi:.2f}亿美金"
        
        # 构造显示文本
        parts.append(f"*{symbol} {name or ''} ({size_map.get(size_class, size_class)})*")
        parts.append(f"市值: {market_cap_str}")
        parts.append(f"最新价格: {latest_price:.2f} ({latest_date})")
        
        # 构建周期跌幅并标注触发
        d = drops_info
        def fmt_drop(label: str, key: str, threshold: float) -> str:
            val = float(d.get(key, {}).get("drop", 0.0) or 0.0)
            # 正确显示正负号
            if val > 0:
                text = f"{label} +{val:.2f}%"
            elif val < 0:
                text = f"{label} {val:.2f}%"  # val已经是负数，不需要再加负号
            else:
                text = f"{label} {val:.2f}%"
            
            # 检查是否触发阈值：跌幅为负数，所以使用 <= 比较
            if val <= -threshold:
                return f"*🔴{text}*"
            return text

        drops_line = " | ".join([
            fmt_drop("近1日", "daily", th.daily),
            fmt_drop("近5日", "weekly", th.weekly),
            fmt_drop("近30日", "monthly", th.monthly),
            fmt_drop("近120日", "quarterly", th.quarterly),
            fmt_drop("近180日", "half_year", th.half_year),
            fmt_drop("近360日", "yearly", th.yearly),
        ])
        parts.append(f"跌幅: {drops_line}")

        # 只显示最大周期（优先级：近360日→近180日→近120日→近30日→近5日→近1日）的峰值价与日期
        peak_priority = [
            ("近360日", "yearly"),
            ("近180日", "half_year"),
            ("近120日", "quarterly"),
            ("近30日", "monthly"),
            ("近5日", "weekly"),
            ("近1日", "daily"),
        ]
        peak_text = ""
        for label, key in peak_priority:
            info = d.get(key, {})
            p = float(info.get("peak_price", 0.0) or 0.0)
            dt = str(info.get("peak_date", "") or "")
            if p > 0 and dt:
                peak_text = f"{label}峰值: {p:.2f}({dt})"
                break
        if peak_text:
            parts.append(peak_text)
        
        parts.append("")  # 空行分隔
    
    return "\n".join(parts)
