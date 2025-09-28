def user_filter(rec: dict) -> bool:
    # 例：仅美股，价格在10~400，且跌幅不超过-3%
    sym = rec.get("symbol","")
    px = (rec.get("last_price") or 0)
    chg = (rec.get("change_rate") or 0)
    # return sym
    return sym.endswith(".US") and 10 <= px <= 400 and chg >= -3
