# src/longport_client.py
from __future__ import annotations
from typing import List, Dict, Any, Iterable
import time

from longport.openapi import Config, QuoteContext, Period, AdjustType
import src.config as config


# ========== 适配器：把 SDK 的调用封装成统一 get_quotes ==========
class LongPortAdapter:
    def __init__(self, qc: QuoteContext):
        self.qc = qc

    def get_quotes(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """
        获取一批行情，兼容当前 SDK（返回 list[SecurityQuote]）
        """
        if hasattr(self.qc, "quote"):
            resp = self.qc.quote(symbols)
            # print("quote",resp)
            
        elif hasattr(self.qc, "quote_quote"):
            resp = self.qc.quote_quote(symbols)
        else:
            raise AttributeError("QuoteContext has neither 'quote' nor 'quote_quote'")

        # 在你的 SDK 里 resp 已经是 list
        if not isinstance(resp, list):
            resp = [resp]

        rows: List[Dict[str, Any]] = []
        # print("resp",type(resp[0]))
        for d in resp:
            # 处理 SecurityQuote 对象，使用属性访问而不是字典访问
            symbol = getattr(d, 'symbol', None)
            last_done = getattr(d, 'last_done', None)
            prev_close = getattr(d, 'prev_close', None)
            turnover = getattr(d, 'turnover', None)
            volume = getattr(d, 'volume', None)
            
            # 获取更多字段
            open_price = getattr(d, 'open', None)
            high = getattr(d, 'high', None)
            low = getattr(d, 'low', None)
            timestamp = getattr(d, 'timestamp', None)
            trade_status = getattr(d, 'trade_status', None)
            
            rows.append({
                "symbol": symbol,
                "last_done": last_done,
                "prev_close": prev_close,
                "turnover": turnover,
                "volume": volume,
                "open": open_price,
                "high": high,
                "low": low,
                "timestamp": timestamp,
                "trade_status": trade_status,
            })
           
        return rows

    def get_static_info(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """
        获取股票静态信息，包括基本信息如名称、交易所等
        """
        if hasattr(self.qc, "static_info"):
            resp = self.qc.static_info(symbols)
        else:
            raise AttributeError("QuoteContext has no 'static_info' method")

        # 在你的 SDK 里 resp 已经是 list
        if not isinstance(resp, list):
            resp = [resp]

        rows: List[Dict[str, Any]] = []
        for d in resp:
            # 处理静态信息对象
            symbol = getattr(d, 'symbol', None)
            name_cn = getattr(d, 'name_cn', None)
            name_en = getattr(d, 'name_en', None)
            name_hk = getattr(d, 'name_hk', None)
            exchange = getattr(d, 'exchange', None)
            currency = getattr(d, 'currency', None)
            lot_size = getattr(d, 'lot_size', None)
            total_shares = getattr(d, 'total_shares', None)
            circulating_shares = getattr(d, 'circulating_shares', None)
            hk_shares = getattr(d, 'hk_shares', None)
            eps = getattr(d, 'eps', None)
            eps_ttm = getattr(d, 'eps_ttm', None)
            bps = getattr(d, 'bps', None)
            dividend_yield = getattr(d, 'dividend_yield', None)
            stock_derivatives = getattr(d, 'stock_derivatives', None)
            board = getattr(d, 'board', None)
            
            rows.append({
                "symbol": symbol,
                "name_cn": name_cn,
                "name_en": name_en,
                "name_hk": name_hk,
                "exchange": exchange,
                "currency": currency,
                "lot_size": lot_size,
                "total_shares": total_shares,
                "circulating_shares": circulating_shares,
                "hk_shares": hk_shares,
                "eps": eps,
                "eps_ttm": eps_ttm,
                "bps": bps,
                "dividend_yield": dividend_yield,
                "stock_derivatives": stock_derivatives,
                "board": board,
            })
           
        return rows

    def get_candlesticks(self, symbol: str, period: Period = Period.Day, count: int = 1000, adjust_type: AdjustType = AdjustType.ForwardAdjust) -> List[Dict[str, Any]]:
        """
        获取K线数据
        
        Args:
            symbol: 股票代码
            period: 时间周期，默认为日线
            count: 数据条数，默认1000
            adjust_type: 复权类型，1=前复权，0=不复权，默认前复权
            
        Returns:
            K线数据列表
        """
        if hasattr(self.qc, "candlesticks"):
            resp = self.qc.candlesticks(symbol, period, count, adjust_type)
        else:
            raise AttributeError("QuoteContext has no 'candlesticks' method")

        # 处理K线数据
        if not isinstance(resp, list):
            resp = [resp]

        rows: List[Dict[str, Any]] = []
        for d in resp:
            # 处理K线数据对象
            timestamp = getattr(d, 'timestamp', None)
            open_price = getattr(d, 'open', None)
            high = getattr(d, 'high', None)
            low = getattr(d, 'low', None)
            close = getattr(d, 'close', None)
            volume = getattr(d, 'volume', None)
            turnover = getattr(d, 'turnover', None)
            trade_session = getattr(d, 'trade_session', None)
            
            rows.append({
                "symbol": symbol,
                "timestamp": timestamp,
                "open": open_price,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "turnover": turnover,
                "trade_session": trade_session,
            })
           
        return rows





def build_lp_client() -> LongPortAdapter:
    """构建 LongPort 客户端"""
    # 1. 统一创建 Config 对象
    # 优先从 config.py 或 .env 文件中读取配置
    if config.APP_KEY and config.APP_SECRET and config.ACCESS_TOKEN:
        cfg = Config(
            app_key=config.APP_KEY,
            app_secret=config.APP_SECRET,
            access_token=config.ACCESS_TOKEN,
        )
    else:
        # 如果 config.py 中为空，则从环境变量回退
        # 这要求你设置 LONGBRIDGE_APP_KEY 等环境变量
        print("注意：未在 config.py 中找到凭证，尝试从环境变量加载...")
        cfg = Config.from_env()

    # 2. **修正**: 直接用 Config 对象初始化 QuoteContext
    # 这是最推荐且兼容性最好的方式，让 SDK 内部处理 HttpClient 的创建
    qc = QuoteContext(cfg)
    return LongPortAdapter(qc)


# ========== 分批工具 & 过滤 ==========
def _chunked(iterable: Iterable[str], n: int):
    batch = []
    for x in iterable:
        batch.append(x)
        if len(batch) >= n:
            yield batch
            batch = []
    if batch:
        yield batch


def _is_supported(symbol: str) -> bool:
    """按需过滤无权限或不支持的标的"""
    s = symbol.upper()
    if s.endswith(".USOPTION"):
        return False
    return True


# ========== 对外：分批抓取行情，规避 too many symbols ==========
def get_stock_quotes(symbols: List[str], client: LongPortAdapter) -> List[Dict[str, Any]]:
    """
    分批请求 LongPort 行情，规避 'request too many symbols'
    - 过滤不支持市场
    - 可选总量裁剪（config.LP_MAX_TOTAL_SYMBOLS）
    - 分批抓取（config.LP_MAX_SYMBOLS_PER_CALL）
    """
    symbols = [s for s in symbols if _is_supported(s)]
    if not symbols:
        return []

    max_total = getattr(config, "LP_MAX_TOTAL_SYMBOLS", None)
    if isinstance(max_total, int) and max_total > 0:
        symbols = symbols[:max_total]

    batch_size = int(getattr(config, "LP_MAX_SYMBOLS_PER_CALL", 80)) or 80
    all_rows: List[Dict[str, Any]] = []

    for i, batch in enumerate(_chunked(symbols, batch_size), start=1):
        try:
            rows = client.get_quotes(batch)
            all_rows.extend(rows)
            time.sleep(0.15)  # 友好限速
        except Exception as e:
            msg = str(e)
            # 打印详细的错误信息用于调试
            import traceback
            print(f"[LongPort] 批次{i} 调用失败：{e}")
            print(f"[LongPort] 错误详情：{traceback.format_exc()}")
            # 如果仍提示 too many symbols，临时减半重试
            if "too many symbols" in msg.lower() and batch_size > 1:
                half = max(1, batch_size // 2)
                print(f"[LongPort] 批次{i} 仍超限，降到 {half} 重试")
                for sub in _chunked(batch, half):
                    try:
                        rows = client.get_quotes(sub)
                        all_rows.extend(rows)
                        time.sleep(0.15)
                    except Exception as e2:
                        print(f"[LongPort] 子批失败：{e2}（跳过）")
                        continue
            else:
                print(f"[LongPort] 批次{i} 调用失败：{e}（继续）")
                continue

    return all_rows


def get_quotes_data(symbols):
    """获取股票行情数据"""
    client = build_lp_client()
    quotes = get_stock_quotes(symbols, client=client)
    
    print(f"[Quotes] fetched {len(quotes)} rows")
    if quotes:
        from pprint import pprint
        pprint(quotes[0])
    
    return quotes


def get_static_info_data(symbols):
    """获取股票静态信息数据"""
    client = build_lp_client()
    static_info = get_stock_static_info(symbols, client=client)
    
    print(f"[Static Info] fetched {len(static_info)} rows")
    if static_info:
        from pprint import pprint
        pprint(static_info[0])
    
    return static_info


def get_stock_static_info(symbols: List[str], client: LongPortAdapter) -> List[Dict[str, Any]]:
    """
    分批请求 LongPort 静态信息，规避 'request too many symbols'
    - 过滤不支持市场
    - 可选总量裁剪（config.LP_MAX_TOTAL_SYMBOLS）
    - 分批抓取（config.LP_MAX_SYMBOLS_PER_CALL）
    """
    symbols = [s for s in symbols if _is_supported(s)]
    if not symbols:
        return []

    max_total = getattr(config, "LP_MAX_TOTAL_SYMBOLS", None)
    if isinstance(max_total, int) and max_total > 0:
        symbols = symbols[:max_total]

    batch_size = int(getattr(config, "LP_MAX_SYMBOLS_PER_CALL", 80)) or 80
    all_rows: List[Dict[str, Any]] = []

    for i, batch in enumerate(_chunked(symbols, batch_size), start=1):
        try:
            rows = client.get_static_info(batch)
            all_rows.extend(rows)
            time.sleep(0.15)  # 友好限速
        except Exception as e:
            msg = str(e)
            # 打印详细的错误信息用于调试
            import traceback
            print(f"[LongPort] 静态信息批次{i} 调用失败：{e}")
            print(f"[LongPort] 错误详情：{traceback.format_exc()}")
            # 如果仍提示 too many symbols，临时减半重试
            if "too many symbols" in msg.lower() and batch_size > 1:
                half = max(1, batch_size // 2)
                print(f"[LongPort] 静态信息批次{i} 仍超限，降到 {half} 重试")
                for sub in _chunked(batch, half):
                    try:
                        rows = client.get_static_info(sub)
                        all_rows.extend(rows)
                        time.sleep(0.15)
                    except Exception as e2:
                        print(f"[LongPort] 静态信息子批失败：{e2}（跳过）")
                        continue
            else:
                print(f"[LongPort] 静态信息批次{i} 调用失败：{e}（继续）")
                continue

    return all_rows


def get_candlesticks_data(symbol: str, period: Period = Period.Day, count: int = 1000, adjust_type: AdjustType = AdjustType.ForwardAdjust) -> List[Dict[str, Any]]:
    """
    获取K线数据
    
    Args:
        symbol: 股票代码
        period: 时间周期，默认为日线
        count: 数据条数，默认1000
        adjust_type: 复权类型，1=前复权，0=不复权，默认前复权
        
    Returns:
        K线数据列表
    """
    client = build_lp_client()
    return client.get_candlesticks(symbol, period, count, adjust_type)
