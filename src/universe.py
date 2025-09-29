# src/universe.py
from __future__ import annotations
import csv
from pathlib import Path
from typing import Iterable, List, Set, Optional
import os
import src.config as config

# 工程根目录下的 data 目录
DATA_DIR = Path(__file__).resolve().parent / "data"

# 集合名 → 默认 CSV 文件名
DEFAULT_MAP = {
    "NASDAQ100": "nadaq100_lists.csv",  # 你目录里的文件名
    "SP500": "sp500_lists.csv",
}

# 允许从环境变量覆盖路径（可选）
# 例如：export UNIVERSE_NASDAQ100=/abs/path/nasdaq100.csv
ENV_PREFIX = "UNIVERSE_"


def _read_csv_symbols(csv_path: Path) -> List[str]:
    symbols: List[str] = []
    if not csv_path.exists():
        print(f"[Universe] 文件不存在：{csv_path}")
        return symbols

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            if not rows:
                print(f"[Universe] 空文件：{csv_path}")
                return symbols

            # 如果表头里包含 symbol/ticker/code，就优先用这一列
            candidates = {"symbol", "ticker", "code"}
            valid_cols = [c for c in reader.fieldnames if c and c.strip().lower() in candidates]

            if valid_cols:
                target_col = valid_cols[0]
                print(f"[Universe] 使用列 '{target_col}' 读取符号")
                for r in rows:
                    val = r.get(target_col, "").strip()
                    if val:
                        symbols.append(val)
            else:
                # 没有匹配列 → 尝试第一列
                first_col = reader.fieldnames[0]
                print(f"[Universe] 未找到Symbol列，使用第一列 '{first_col}' 读取符号")
                for r in rows:
                    val = r.get(first_col, "").strip()
                    if val:
                        symbols.append(val)
    except Exception as e:
        print(f"[Universe] 读取失败：{csv_path}，原因：{e}")

    return symbols


def _normalize_symbols(items: Iterable[str]) -> List[str]:
    """去重、清洗空白，简单合法性过滤。"""
    out: List[str] = []
    seen: Set[str] = set()
    for s in items:
        s = (s or "").strip()
        if not s:
            continue
        # 最简单的合法性：包含点（如 700.HK / AAPL.US），或纯字母数字
        if "." not in s and not s.replace("-", "").isalnum():
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def load_universe(universe_names: Iterable[str]) -> List[str]:
    """
    根据集合名列表加载股票池：
    - 优先使用环境变量 UNIVERSE_<NAME>=/path.csv
    - 否则使用 src/data 下的默认映射
    加载失败或总数为 0 时返回 []，交由 main.py 进行兜底。
    """
    all_symbols: List[str] = []

    for name in universe_names:
        key = str(name).strip().upper()
        # 环境变量覆盖
        env_path = os.getenv(f"{ENV_PREFIX}{key}")
        if env_path:
            path = Path(env_path)
        else:
            # 默认 CSV 路径
            filename = DEFAULT_MAP.get(key)
            if not filename:
                print(f"[Universe] 未识别的集合名：{name}（跳过）")
                continue
            path = DATA_DIR / filename

        print(f"[Universe] 读取集合 {key} → {path}")
        part = _read_csv_symbols(path)
        part = _normalize_symbols(part)

        if not part:
            print(f"[Universe] 集合 {key} 无可用符号（可能为空或解析失败）")
        else:
            print(f"[Universe] 集合 {key} 读取 {len(part)} 条")
            all_symbols.extend(part)

    all_symbols = _normalize_symbols(all_symbols)
    if not all_symbols:
        print("[Universe] 所有集合均未读到有效标的，将返回空列表交由主程序兜底。")
    else:
        print(f"[Universe] 合并去重后共 {len(all_symbols)} 条")
    return all_symbols


def get_symbols_list(test_symbols=None):
    """获取股票符号列表"""
    # 只有在明确指定 test_symbols=True 时才使用测试符号
    if test_symbols is True:
        symbols = getattr(config, "FALLBACK_SYMBOLS", [])
        print(f"[Config] 使用测试符号模式，将请求 {len(symbols)} 个 FALLBACK_SYMBOLS: {symbols}")
    else:
        # 默认情况（包括 test_symbols=None 和 test_symbols=False）都使用data数据
        universe_names = ["NASDAQ100", "SP500"]
        symbols = load_universe(universe_names)
        print(f"[Config] 使用正常模式，将请求 {len(symbols)} 个股票")

    # 如果读取data失败（symbols为空），则使用FALLBACK_SYMBOLS兜底
    if not symbols:
        print("[Warning] 本地列表为空，使用 config.FALLBACK_SYMBOLS 兜底")
        symbols = getattr(config, "FALLBACK_SYMBOLS", [])
    
    return symbols
