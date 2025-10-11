def user_filter(rec: dict) -> bool:
    """
    用户自定义筛选器
    现在使用低估股票筛选逻辑
    """
    # 导入低估筛选器
    from .undervalued_filter import undervalued_filter
    return undervalued_filter(rec)
