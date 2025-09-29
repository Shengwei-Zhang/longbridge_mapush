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
        return "（无符合条件的标的）"

    parts: List[str] = ["📈 *每日港美股精选行情* 📉\n"]
    for r in rows:
        sym = r.get("symbol") or r.get("code")
        price = r.get("last_done") or r.get("last_price")
        change = r.get("change_rate")

        emoji = "📈" if (change or 0) >= 0 else "📉"
        parts.append(f"*{sym}*")
        parts.append(f"`  - 最新价: {price}`")
        parts.append(f"`  - 涨跌幅: {change:+.2f}%` {emoji}\n")

    return "\n".join(parts)


def filter_stocks(quotes):
    """筛选股票"""
    cli_filter = _build_cli_filter(
        min_price=None, max_price=None,
        min_change=None, max_change=None,
        min_turnover=None, max_turnover=None,
    )
    expr_filter = _build_expr_filter(None)
    user_filter = _load_user_filter()
    
    return screen_stocks(quotes, cli_filter, expr_filter, user_filter)


def output_results(rows):
    """输出和推送结果"""
    msg = _format_pretty(rows)
    print("\n----------- 待发送消息 -----------")
    print(msg)
    print("---------------------------------")
    
    # ok = send_telegram_message(msg)
    # print("Telegram 发送成功" if ok else "Telegram 发送失败")
