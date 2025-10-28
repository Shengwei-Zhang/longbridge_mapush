def user_filter(rec: dict) -> bool:
    """
    用户自定义筛选器
    现在使用低估股票筛选逻辑
    """
    # 导入低估筛选器
    from .undervalued_filter import undervalued_filter
    return undervalued_filter(rec)


def market_drop_filter(rec: dict) -> bool:
    """
    市值跌幅筛选器
    检查股票是否触发跌幅预警阈值
    """
    from .utils import (
        classify_market_cap_hk, classify_market_cap_us, 
        thresholds_for_class, latest_market_cap, latest_drops_for_symbol
    )
    from .database.manager import DatabaseManager
    
    try:
        symbol = rec.get('symbol')
        if not symbol:
            return False
            
        # 确定市场类型
        market = "hk" if symbol.endswith(".HK") else ("us" if symbol.endswith(".US") else None)
        if market is None:
            return False
            
        # 获取市值信息
        db = DatabaseManager()
        cap_info = latest_market_cap(db, symbol, market)
        if not cap_info:
            return False
            
        market_cap, currency = cap_info
        
        # 市值分类
        size_class = classify_market_cap_hk(market_cap) if market == "hk" else classify_market_cap_us(market_cap)
        if size_class is None:
            return False
            
        # 获取跌幅信息
        drops_info = latest_drops_for_symbol(db, symbol, market)
        if not drops_info:
            return False
            
        # 获取阈值
        th = thresholds_for_class(size_class)
        
        # 检查是否触发任何跌幅阈值
        # 注意：跌幅为负数，所以使用 <= 比较（例如：-5.0 <= -3.0 为 True）
        triggered = (
            (drops_info.get("daily", {}).get("drop", 0) <= -th.daily) or
            (drops_info.get("weekly", {}).get("drop", 0) <= -th.weekly) or
            (drops_info.get("monthly", {}).get("drop", 0) <= -th.monthly) or
            (drops_info.get("quarterly", {}).get("drop", 0) <= -th.quarterly) or
            (drops_info.get("half_year", {}).get("drop", 0) <= -th.half_year) or
            (drops_info.get("yearly", {}).get("drop", 0) <= -th.yearly)
        )
        
        return triggered
        
    except Exception as e:
        print(f"市值跌幅筛选器处理 {rec.get('symbol', 'Unknown')} 时出错: {e}")
        return False
