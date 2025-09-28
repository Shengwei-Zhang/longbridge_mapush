# src/main.py
from src.universe import load_universe
from src.screener import (
    screen_stocks,
    _build_cli_filter,
    _build_expr_filter,
    _load_user_filter,
    _format_pretty,
)
from src.notifiers.telegram import send_telegram_message
from src.longport_client import build_lp_client, get_stock_quotes
import src.config as config


def run():
    # 1) 读取标的
    universe_names = ["NASDAQ100", "SP500"]
    symbols = load_universe(universe_names)
    if not symbols:
        print("[Warning] 本地列表为空，使用 config.FALLBACK_SYMBOLS 兜底")
        symbols = getattr(config, "FALLBACK_SYMBOLS", [])

    # print(f"[Universe] Loaded {len(symbols)} symbols")
    # print(symbols)

    # 只想先核对列表就退出
    if getattr(config, "PRINT_SYMBOLS_ONLY", False):
        return

    # 2) 初始化 LongPort client
    client = build_lp_client()

    # 3) 获取行情（分批）
    quotes = get_stock_quotes(symbols, client=client)

    print(f"[Quotes] fetched {len(quotes)} rows")
    if quotes:
        from pprint import pprint
        pprint(quotes[0])
        breakpoint()

    # 4) 筛选（把依赖行情的过滤放这里）
    cli_filter   = _build_cli_filter(
        min_price=None, max_price=None,
        min_change=None, max_change=None,
        min_turnover=None, max_turnover=None,
    )
    expr_filter  = _build_expr_filter(None)
    user_filter  = _load_user_filter()

    rows = screen_stocks(quotes, cli_filter, expr_filter, user_filter)

    # 5) 输出 & 推送
    msg = _format_pretty(rows)
    print("\n----------- 待发送消息 -----------")
    print(msg)
    print("---------------------------------")

    # ok = send_telegram_message(msg)
    # print("Telegram 发送成功" if ok else "Telegram 发送失败")


if __name__ == "__main__":
    run()
