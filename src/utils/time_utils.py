# src/utils/time_utils.py
"""
时间戳转换工具函数
提供统一的时间戳转换和格式化功能
"""
from datetime import datetime
from typing import Union


def timestamp_to_datetime(timestamp: Union[int, float, datetime]) -> datetime:
    """
    将时间戳转换为datetime对象
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        
    Returns:
        datetime对象
    """
    if isinstance(timestamp, datetime):
        return timestamp
    elif isinstance(timestamp, (int, float)):
        # 判断是毫秒还是秒
        if timestamp > 1e10:  # 毫秒时间戳
            return datetime.fromtimestamp(timestamp / 1000)
        else:  # 秒时间戳
            return datetime.fromtimestamp(timestamp)
    else:
        raise ValueError(f"不支持的时间戳类型: {type(timestamp)}")


def datetime_to_timestamp_ms(dt: datetime) -> int:
    """
    将datetime对象转换为毫秒时间戳
    
    Args:
        dt: datetime对象
        
    Returns:
        毫秒时间戳
    """
    return int(dt.timestamp() * 1000)


def timestamp_to_string(timestamp: Union[int, float, datetime], 
                       format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    将时间戳转换为字符串
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        format_str: 格式化字符串
        
    Returns:
        格式化的时间字符串
    """
    dt = timestamp_to_datetime(timestamp)
    return dt.strftime(format_str)


def timestamp_to_date_string(timestamp: Union[int, float, datetime]) -> str:
    """
    将时间戳转换为日期字符串（YYYY-MM-DD）
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        
    Returns:
        日期字符串
    """
    return timestamp_to_string(timestamp, "%Y-%m-%d")


def timestamp_to_datetime_str(timestamp: Union[int, float, datetime]) -> str:
    """
    将时间戳转换为日期时间字符串（YYYY-MM-DD HH:MM:SS）
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        
    Returns:
        日期时间字符串
    """
    return timestamp_to_string(timestamp, "%Y-%m-%d %H:%M:%S")


def normalize_timestamp(timestamp: Union[int, float, datetime]) -> int:
    """
    将时间戳标准化为毫秒时间戳
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        
    Returns:
        毫秒时间戳
    """
    if isinstance(timestamp, datetime):
        return datetime_to_timestamp_ms(timestamp)
    elif isinstance(timestamp, (int, float)):
        if timestamp > 1e10:  # 已经是毫秒
            return int(timestamp)
        else:  # 秒时间戳，转换为毫秒
            return int(timestamp * 1000)
    else:
        raise ValueError(f"不支持的时间戳类型: {type(timestamp)}")


def get_current_timestamp_ms() -> int:
    """
    获取当前时间的毫秒时间戳
    
    Returns:
        当前时间的毫秒时间戳
    """
    return int(datetime.now().timestamp() * 1000)


def format_timestamp_for_display(timestamp: Union[int, float, datetime]) -> str:
    """
    格式化时间戳用于显示
    
    Args:
        timestamp: 时间戳（毫秒、秒或datetime对象）
        
    Returns:
        格式化的显示字符串
    """
    dt = timestamp_to_datetime(timestamp)
    now = datetime.now()
    
    # 如果是今天
    if dt.date() == now.date():
        return f"今天 {dt.strftime('%H:%M:%S')}"
    
    # 如果是昨天
    from datetime import timedelta
    yesterday = now - timedelta(days=1)
    if dt.date() == yesterday.date():
        return f"昨天 {dt.strftime('%H:%M:%S')}"
    
    # 如果是今年
    if dt.year == now.year:
        return dt.strftime("%m-%d %H:%M:%S")
    
    # 其他情况
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# 测试函数
def test_timestamp_conversion():
    """测试时间戳转换功能"""
    print("🧪 测试时间戳转换功能")
    
    # 测试数据
    test_cases = [
        1758643200000,  # 毫秒时间戳
        1758643200,     # 秒时间戳
        datetime(2025, 9, 24, 0, 0, 0),  # datetime对象
    ]
    
    for i, test_case in enumerate(test_cases):
        print(f"\n测试用例 {i+1}: {test_case} (类型: {type(test_case)})")
        
        try:
            # 转换为datetime
            dt = timestamp_to_datetime(test_case)
            print(f"  -> datetime: {dt}")
            
            # 转换为毫秒时间戳
            ms = normalize_timestamp(test_case)
            print(f"  -> 毫秒时间戳: {ms}")
            
            # 转换为字符串
            date_str = timestamp_to_date_string(test_case)
            print(f"  -> 日期字符串: {date_str}")
            
            # 格式化显示
            display_str = format_timestamp_for_display(test_case)
            print(f"  -> 显示格式: {display_str}")
            
        except Exception as e:
            print(f"  ❌ 转换失败: {e}")


if __name__ == "__main__":
    test_timestamp_conversion()
