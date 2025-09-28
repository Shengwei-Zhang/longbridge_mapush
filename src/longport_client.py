# src/longport_client.py
from __future__ import annotations
from typing import List, Dict, Any, Iterable
import time

from longport.openapi import Config, HttpClient, QuoteContext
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
        elif hasattr(self.qc, "quote_quote"):
            resp = self.qc.quote_quote(symbols)
        else:
            raise AttributeError("QuoteContext has neither 'quote' nor 'quote_quote'")

        # 在新的 SDK 中，resp 可能是一个带 quotes/quote_list 的容器
        def _normalize_quotes(obj: Any) -> List[Any]:
            if obj is None:
                return []
            if isinstance(obj, list):
                return obj
            for attr in ("quotes", "quote_list", "items", "data"):
                if hasattr(obj, attr):
                    inner = getattr(obj, attr)
                    if inner is None:
                        return []
                    if isinstance(inner, list):
                        return inner
                    try:
                        return list(inner)
                    except TypeError:
                        pass
            try:
                return list(obj)
            except TypeError:
                return [obj]

        resp = _normalize_quotes(resp)

        rows: List[Dict[str, Any]] = []
        for r in resp:
            d: Dict[str, Any] = {}
            if hasattr(r, "to_dict") and callable(getattr(r, "to_dict")):
                try:
                    maybe_dict = r.to_dict()
                    if isinstance(maybe_dict, dict):
                        d = dict(maybe_dict)
                except Exception:
                    d = {}
            if not d and hasattr(r, "_asdict") and callable(getattr(r, "_asdict")):
                try:
                    maybe_dict = r._asdict()
                    if isinstance(maybe_dict, dict):
                        d = dict(maybe_dict)
                except Exception:
                    d = {}
            if not d and isinstance(r, dict):
                d = dict(r)
            if not d and hasattr(r, "__dict__"):
                d = dict(vars(r))
            if not d:
                fallback_fields = [
                    "symbol",
                    "code",
                    "security",
                    "last_done",
                    "last_price",
                    "price",
                    "prev_close",
                    "pre_close",
                    "turnover",
                    "change_rate",
                ]
                for field in fallback_fields:
                    if hasattr(r, field):
                        d[field] = getattr(r, field)
            if not d:
                d = {"raw": r}

            symbol = d.get("symbol") or d.get("code") or d.get("security")
            last_done = d.get("last_done") or d.get("last_price") or d.get("price")
            prev_close = d.get("prev_close") or d.get("pre_close")
            turnover = d.get("turnover")

            # 计算涨跌幅
            change_rate = d.get("change_rate")
            if change_rate is None and last_done is not None and prev_close not in (None, 0):
                try:
                    change_rate = (float(last_done) - float(prev_close)) / float(prev_close) * 100.0
                except Exception:
                    change_rate = None

            rows.append({
                "symbol": symbol,
                "last_done": last_done,
                "prev_close": prev_close,
                "turnover": turnover,
                "change_rate": change_rate,
                **d,  # 保留原始字段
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
