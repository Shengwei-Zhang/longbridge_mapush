# src/screener.py
from typing import List, Dict, Any, Callable

# 类型别名
QuoteRow = Dict[str, Any]
FilterFunc = Callable[[QuoteRow], bool]


def _build_cli_filter(
    min_price=None, max_price=None,
    min_change=None, max_change=None,
    min_turnover=None, max_turnover=None,
) -> FilterFunc:
    """命令行风格的简单区间过滤器"""
    def _f(row: QuoteRow) -> bool:
        price = row.get("last_done") or row.get("last_price")
        change_rate = row.get("change_rate")
        turnover = row.get("turnover")

        if min_price is not None and (price is None or price < min_price):
            return False
        if max_price is not None and (price is None or price > max_price):
            return False
        if min_change is not None and (change_rate is None or change_rate < min_change):
            return False
        if max_change is not None and (change_rate is None or change_rate > max_change):
            return False
        if min_turnover is not None and (turnover is None or turnover < min_turnover):
            return False
        if max_turnover is not None and (turnover is None or turnover > max_turnover):
            return False
        return True
    return _f


def _build_expr_filter(expr: str or None) -> FilterFunc:
    """用表达式（如 'last_price > 50 and change_rate > -2'）过滤"""
    if not expr:
        return lambda row: True

    def _f(row: QuoteRow) -> bool:
        try:
            return bool(eval(expr, {}, row))
        except Exception:
            return False
    return _f


def _load_user_filter() -> FilterFunc:
    """从 filters.py 加载自定义过滤器"""
    try:
        from src.filters import user_filter
        return user_filter
    except ImportError:
        return lambda row: True


def screen_stocks(
    quotes: List[QuoteRow],
    cli_filter: FilterFunc,
    expr_filter: FilterFunc,
    user_filter: FilterFunc,
) -> List[QuoteRow]:
    """
    对已获取的行情 quotes 进行多层过滤。
    ⚠️ 不再调用 LongPort API，只处理传入的 quotes。
    """
    rows: List[QuoteRow] = []
    for q in quotes:
        try:
            if not cli_filter(q):
                continue
            if not expr_filter(q):
                continue
            if not user_filter(q):
                continue
            rows.append(q)
        except Exception:
            continue
    return rows


def _format_pretty(rows: List[QuoteRow]) -> str:
    """把筛选后的行情格式化成推送文本"""
    if not rows:
        return "📊 *低价区间股票筛选结果*\n\n（无符合条件的标的）"

    parts: List[str] = ["📊 *低价区间股票筛选结果* 📈\n"]
    parts.append("发现以下股票当前价格处于低价区间且具有盈利能力：\n")
    
    for r in rows:
        
        
        sym = r.get("symbol") or r.get("code")
        price = r.get("last_done") or r.get("last_price")
        change = r.get("change_rate")
        undervalued_ratio = r.get("undervalued_ratio", 0)
        historical_high = r.get("historical_high", 0)
        peak_zone_avg = r.get("peak_zone_avg", 0)
        low_range_min = r.get("low_range_min", 0)
        low_range_max = r.get("low_range_max", 0)
        peak_zone_days = r.get("peak_zone_days", 0)
        low_price_range_days = r.get("low_price_range_days", 0)
        eps_ttm = r.get("eps_ttm")
        eps = r.get("eps")
        bps = r.get("bps")
        name_cn = r.get("name_cn")
        name_en = r.get("name_en")
        
        # 选择显示名称
        display_name = name_cn or name_en or sym
        
        emoji = "📈" if (change or 0) >= 0 else "📉"
        parts.append(f"*{display_name} ({sym})*")
        parts.append(f"`  💰 当前价格: {price:.2f}`")
        parts.append(f"`  📊 涨跌幅: {change:+.2f}%` {emoji}")
        parts.append(f"`  🏔️ 历史最高: {historical_high:.2f}`")
        parts.append(f"`  📈 最高价区间均价: {peak_zone_avg:.2f}`")
        parts.append(f"`  📉 低价区间: [{low_range_min:.2f}, {low_range_max:.2f}]`")
        parts.append(f"`  📅 最高价区间天数: {peak_zone_days}天`")
        parts.append(f"`  📅 高价区间后低价区间天数: {low_price_range_days}天`")
        parts.append(f"`  📊 相对历史最高: {undervalued_ratio:.2f}%`")
        
        # 显示财务指标
        if eps_ttm:
            parts.append(f"`  💵 每股收益(TTM): {float(eps_ttm):.2f}`")
        elif eps:
            parts.append(f"`  💵 每股收益: {float(eps):.2f}`")
        
        if bps:
            parts.append(f"`  📋 每股净资产: {float(bps):.2f}`")
        
        parts.append("")  # 空行分隔

    return "\n".join(parts)


def filter_stocks(quotes):
    """筛选股票（基于行情数据）"""
    # 使用低估股票筛选器
    from .undervalued_filter import UndervaluedStockFilter
    
    filter_instance = UndervaluedStockFilter()
    undervalued_stocks = filter_instance.filter_undervalued_stocks(quotes, undervalued_threshold=-20.0)
    
    return undervalued_stocks


def filter_stocks_from_database(symbols):
    """从数据库筛选股票（新逻辑：低价区间筛选）"""
    # 使用低估股票筛选器
    from .undervalued_filter import UndervaluedStockFilter
    
    filter_instance = UndervaluedStockFilter()
    undervalued_stocks = filter_instance.filter_undervalued_stocks_from_database(symbols)
    
    return undervalued_stocks


def output_results(rows):
    """输出和推送结果"""
    import time
    
    if not rows:
        print("\n----------- 低价区间股票筛选结果 -----------")
        print("无符合条件的股票")
        print("---------------------------------")
        return
    
    # 按10只股票一组进行分批推送
    batch_size = 10
    total_batches = (len(rows) + batch_size - 1) // batch_size
    
    print(f"\n----------- 低价区间股票筛选结果 -----------")
    print(f"共发现 {len(rows)} 只股票，将分 {total_batches} 批推送")
    print("---------------------------------")
    
    # 启用Telegram推送
    try:
        from .notifiers.telegram import send_telegram_message
        
        for i in range(0, len(rows), batch_size):
            batch_rows = rows[i:i + batch_size]
            batch_num = i // batch_size + 1
            
            # 构建批次消息
            msg = _format_pretty_batch(batch_rows, batch_num, total_batches)
            
            print(f"\n----------- 第 {batch_num}/{total_batches} 批推送 -----------")
            print(msg)
            print("---------------------------------")
            
            # 发送消息
            ok = send_telegram_message(msg)
            print(f"第 {batch_num} 批 Telegram 发送{'成功' if ok else '失败'}")
            
            # 如果不是最后一批，添加延迟避免请求过于频繁
            if batch_num < total_batches:
                print("等待2秒后发送下一批...")
                time.sleep(2)
                
    except Exception as e:
        print(f"Telegram 推送失败: {e}")


def _format_pretty_batch(rows: List[QuoteRow], batch_num: int, total_batches: int) -> str:
    """把筛选后的行情格式化成推送文本（批次版本）"""
    if not rows:
        return "📊 *低价区间股票筛选结果*\n\n（无符合条件的标的）"

    parts: List[str] = [f"📊 *低价区间股票筛选结果* 📈 (第 {batch_num}/{total_batches} 批)\n"]
    parts.append(f"本批次发现 {len(rows)} 只股票当前价格处于低价区间且具有盈利能力：\n")
    
    for r in rows:
        sym = r.get("symbol") or r.get("code")
        price = r.get("last_done") or r.get("last_price")
        change = r.get("change_rate")
        undervalued_ratio = r.get("undervalued_ratio", 0)
        historical_high = r.get("historical_high", 0)
        peak_zone_avg = r.get("peak_zone_avg", 0)
        low_range_min = r.get("low_range_min", 0)
        low_range_max = r.get("low_range_max", 0)
        peak_zone_days = r.get("peak_zone_days", 0)
        low_price_range_days = r.get("low_price_range_days", 0)
        eps_ttm = r.get("eps_ttm")
        eps = r.get("eps")
        bps = r.get("bps")
        name_cn = r.get("name_cn")
        name_en = r.get("name_en")
        
        # 选择显示名称
        display_name = name_cn or name_en or sym
        
        emoji = "📈" if (change or 0) >= 0 else "📉"
        parts.append(f"*{display_name} ({sym})*")
        parts.append(f"`  💰 当前价格: {price:.2f}`")
        parts.append(f"`  📊 涨跌幅: {change:+.2f}%` {emoji}")
        parts.append(f"`  🏔️ 历史最高: {historical_high:.2f}`")
        parts.append(f"`  📈 最高价区间均价: {peak_zone_avg:.2f}`")
        parts.append(f"`  📉 低价区间: [{low_range_min:.2f}, {low_range_max:.2f}]`")
        parts.append(f"`  📅 最高价区间天数: {peak_zone_days}天`")
        parts.append(f"`  📅 高价区间后低价区间天数: {low_price_range_days}天`")
        parts.append(f"`  📊 相对历史最高: {undervalued_ratio:.2f}%`")
        
        # 显示财务指标
        if eps_ttm:
            parts.append(f"`  💵 每股收益(TTM): {float(eps_ttm):.2f}`")
        elif eps:
            parts.append(f"`  💵 每股收益: {float(eps):.2f}`")
        
        if bps:
            parts.append(f"`  📋 每股净资产: {float(bps):.2f}`")
        
        parts.append("")  # 空行分隔

    return "\n".join(parts)


def check_market_drops():
    """检查并推送市值分组跌幅预警"""
    try:
        from .notifiers.market_drop_notifier import notify_market_drops
        msgs = notify_market_drops(limit=20)  # 限制最多20条
        if msgs:
            print(f"\n----------- 跌幅预警推送 -----------")
            print(f"已推送 {len(msgs)} 条跌幅预警")
            print("---------------------------------")
        else:
            print("\n----------- 跌幅预警检查 -----------")
            print("当前无符合跌幅阈值的股票")
            print("---------------------------------")
    except Exception as e:
        print(f"跌幅预警检查失败: {e}")
