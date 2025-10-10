# src/database/models.py
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List
import json
from datetime import datetime
from decimal import Decimal


@dataclass
class StockInfo:
    """股票信息数据模型"""
    symbol: str
    name_cn: Optional[str] = None
    name_en: Optional[str] = None
    name_hk: Optional[str] = None
    exchange: Optional[str] = None
    currency: Optional[str] = None
    lot_size: Optional[int] = None
    total_shares: Optional[int] = None
    circulating_shares: Optional[int] = None
    hk_shares: Optional[int] = None
    eps: Optional[str] = None
    eps_ttm: Optional[str] = None
    bps: Optional[str] = None
    dividend_yield: Optional[str] = None
    stock_derivatives: Optional[List[int]] = None
    board: Optional[str] = None
    list_time: Optional[str] = None
    delisting_time: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def __post_init__(self):
        """初始化后处理"""
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.updated_at is None:
            self.updated_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        data = asdict(self)
        # 将stock_derivatives列表转换为JSON字符串
        if data.get('stock_derivatives') is not None:
            data['stock_derivatives'] = json.dumps(data['stock_derivatives'])
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StockInfo':
        """从字典创建实例"""
        # 处理stock_derivatives字段
        if 'stock_derivatives' in data and data['stock_derivatives']:
            if isinstance(data['stock_derivatives'], str):
                try:
                    data['stock_derivatives'] = json.loads(data['stock_derivatives'])
                except json.JSONDecodeError:
                    data['stock_derivatives'] = None
            elif not isinstance(data['stock_derivatives'], list):
                data['stock_derivatives'] = None
        else:
            data['stock_derivatives'] = None

        return cls(**data)

    def to_sql_values(self) -> tuple:
        """转换为SQL插入/更新用的元组"""
        data = self.to_dict()
        # 移除updated_at，这些由数据库自动管理
        data.pop('updated_at', None)
        
        # 按列顺序返回值
        columns = [
            'symbol', 'name_cn', 'name_en', 'name_hk', 'exchange', 'currency',
            'lot_size', 'total_shares', 'circulating_shares', 'hk_shares',
            'eps', 'eps_ttm', 'bps', 'dividend_yield', 'stock_derivatives', 'board'
        ]
        return tuple(data.get(col) for col in columns)

    def update_timestamp(self):
        """更新修改时间"""
        self.updated_at = datetime.now().isoformat()

    def validate(self) -> List[str]:
        """验证数据有效性，返回错误信息列表"""
        errors = []
        
        if not self.symbol or not self.symbol.strip():
            errors.append("股票代码不能为空")
        
        if self.lot_size is not None and self.lot_size < 0:
            errors.append("每手股数不能为负数")
            
        if self.total_shares is not None and self.total_shares < 0:
            errors.append("总股本不能为负数")
            
        if self.circulating_shares is not None and self.circulating_shares < 0:
            errors.append("流通股本不能为负数")
            
        if self.hk_shares is not None and self.hk_shares < 0:
            errors.append("港股股本不能为负数")
        
        return errors

    def __str__(self) -> str:
        """字符串表示"""
        return f"StockInfo(symbol={self.symbol}, name_cn={self.name_cn}, exchange={self.exchange})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"StockInfo(symbol='{self.symbol}', name_cn='{self.name_cn}', "
                f"name_en='{self.name_en}', exchange='{self.exchange}', "
                f"currency='{self.currency}', lot_size={self.lot_size})")


class StockInfoFilter:
    """股票信息查询过滤器"""
    
    def __init__(self):
        self.exchange: Optional[str] = None
        self.currency: Optional[str] = None
        self.board: Optional[str] = None
        self.min_lot_size: Optional[int] = None
        self.max_lot_size: Optional[int] = None
        self.has_derivatives: Optional[bool] = None
        self.limit: Optional[int] = None
        self.offset: Optional[int] = None

    def to_sql_where(self) -> tuple:
        """转换为SQL WHERE条件和参数"""
        conditions = []
        params = []
        
        if self.exchange:
            conditions.append("exchange = ?")
            params.append(self.exchange)
            
        if self.currency:
            conditions.append("currency = ?")
            params.append(self.currency)
            
        if self.board:
            conditions.append("board = ?")
            params.append(self.board)
            
        if self.min_lot_size is not None:
            conditions.append("lot_size >= ?")
            params.append(self.min_lot_size)
            
        if self.max_lot_size is not None:
            conditions.append("lot_size <= ?")
            params.append(self.max_lot_size)
            
        if self.has_derivatives is not None:
            if self.has_derivatives:
                conditions.append("stock_derivatives IS NOT NULL AND stock_derivatives != ''")
            else:
                conditions.append("(stock_derivatives IS NULL OR stock_derivatives = '')")
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params

    def to_sql_limit(self) -> str:
        """转换为SQL LIMIT子句"""
        if self.limit is None:
            return ""
        
        if self.offset is not None:
            return f" LIMIT {self.offset}, {self.limit}"
        else:
            return f" LIMIT {self.limit}"


@dataclass
class TradeData:
    """成交数据模型"""
    symbol: str
    last_done: str
    prev_close: str
    open: str
    high: str
    low: str
    timestamp: int
    volume: int
    turnover: str
    trade_status: int
    trade_date: Optional[str] = None  # 交易日期，格式：YYYY-MM-DD
    id: Optional[int] = None  # 数据库主键ID
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def __post_init__(self):
        """初始化后处理"""
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.updated_at is None:
            self.updated_at = datetime.now().isoformat()
        
        # 如果没有指定交易日期，从时间戳推导
        if self.trade_date is None and self.timestamp:
            try:
                dt = datetime.fromtimestamp(self.timestamp / 1000)  # 假设时间戳是毫秒
                self.trade_date = dt.strftime("%Y-%m-%d")
            except (ValueError, OSError):
                self.trade_date = datetime.now().strftime("%Y-%m-%d")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TradeData':
        """从字典创建实例"""
        return cls(**data)

    def to_sql_values(self) -> tuple:
        """转换为SQL插入/更新用的元组"""
        data = self.to_dict()
        # 移除updated_at，这些由数据库自动管理
        data.pop('updated_at', None)
        
        # 按列顺序返回值
        columns = [
            'symbol', 'last_done', 'prev_close', 'open', 'high', 'low',
            'timestamp', 'volume', 'turnover', 'trade_status', 'trade_date'
        ]
        return tuple(data.get(col) for col in columns)

    def update_timestamp(self):
        """更新修改时间"""
        self.updated_at = datetime.now().isoformat()

    def validate(self) -> List[str]:
        """验证数据有效性，返回错误信息列表"""
        errors = []
        
        if not self.symbol or not self.symbol.strip():
            errors.append("股票代码不能为空")
        
        if self.timestamp <= 0:
            errors.append("时间戳必须大于0")
            
        if self.volume < 0:
            errors.append("成交量不能为负数")
            
        if self.trade_status < 0:
            errors.append("交易状态不能为负数")
        
        # 验证价格字段
        price_fields = ['last_done', 'prev_close', 'open', 'high', 'low', 'turnover']
        for field in price_fields:
            value = getattr(self, field)
            if value is not None and value != "":
                try:
                    float(value)
                except (ValueError, TypeError):
                    errors.append(f"{field} 必须是有效的数字")
        
        return errors

    def __str__(self) -> str:
        """字符串表示"""
        return f"TradeData(symbol={self.symbol}, last_done={self.last_done}, volume={self.volume}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"TradeData(symbol='{self.symbol}', last_done='{self.last_done}', "
                f"prev_close='{self.prev_close}', volume={self.volume}, "
                f"timestamp={self.timestamp}, trade_date='{self.trade_date}')")


class TradeDataFilter:
    """成交数据查询过滤器"""
    
    def __init__(self):
        self.symbol: Optional[str] = None
        self.trade_date: Optional[str] = None
        self.start_date: Optional[str] = None
        self.end_date: Optional[str] = None
        self.trade_status: Optional[int] = None
        self.min_volume: Optional[int] = None
        self.max_volume: Optional[int] = None
        self.limit: Optional[int] = None
        self.offset: Optional[int] = None

    def to_sql_where(self) -> tuple:
        """转换为SQL WHERE条件和参数"""
        conditions = []
        params = []
        
        if self.symbol:
            conditions.append("symbol = ?")
            params.append(self.symbol)
            
        if self.trade_date:
            conditions.append("trade_date = ?")
            params.append(self.trade_date)
            
        if self.start_date:
            conditions.append("trade_date >= ?")
            params.append(self.start_date)
            
        if self.end_date:
            conditions.append("trade_date <= ?")
            params.append(self.end_date)
            
        if self.trade_status is not None:
            conditions.append("trade_status = ?")
            params.append(self.trade_status)
            
        if self.min_volume is not None:
            conditions.append("volume >= ?")
            params.append(self.min_volume)
            
        if self.max_volume is not None:
            conditions.append("volume <= ?")
            params.append(self.max_volume)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params

    def to_sql_limit(self) -> str:
        """转换为SQL LIMIT子句"""
        if self.limit is None:
            return ""
        
        if self.offset is not None:
            return f" LIMIT {self.offset}, {self.limit}"
        else:
            return f" LIMIT {self.limit}"


@dataclass
class TradeDataHK(TradeData):
    """港股成交数据模型"""
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"TradeDataHK(symbol={self.symbol}, last_done={self.last_done}, volume={self.volume}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"TradeDataHK(symbol='{self.symbol}', last_done='{self.last_done}', "
                f"prev_close='{self.prev_close}', volume={self.volume}, "
                f"timestamp={self.timestamp}, trade_date='{self.trade_date}')")


@dataclass
class TradeDataUS(TradeData):
    """美股成交数据模型"""
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"TradeDataUS(symbol={self.symbol}, last_done={self.last_done}, volume={self.volume}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"TradeDataUS(symbol='{self.symbol}', last_done='{self.last_done}', "
                f"prev_close='{self.prev_close}', volume={self.volume}, "
                f"timestamp={self.timestamp}, trade_date='{self.trade_date}')")


class TradeDataHKFilter(TradeDataFilter):
    """港股成交数据查询过滤器"""
    pass


class TradeDataUSFilter(TradeDataFilter):
    """美股成交数据查询过滤器"""
    pass


@dataclass
class KlineData:
    """K线数据模型"""
    symbol: str
    period: str  # 时间周期：1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1M
    timestamp: int
    date: str  # 日期格式：YYYY-MM-DD HH:MM:SS
    open: float
    high: float
    low: float
    close: float
    volume: int
    turnover: Optional[float] = None
    trade_session: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        """初始化后处理"""
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KlineData':
        """从字典创建实例"""
        return cls(**data)

    def to_sql_values(self) -> tuple:
        """转换为SQL插入/更新用的元组"""
        return (
            self.symbol, self.period, self.timestamp, self.date, self.open, self.high,
            self.low, self.close, self.volume, self.turnover, self.trade_session
        )

    def validate(self) -> List[str]:
        """验证数据有效性，返回错误信息列表"""
        errors = []
        
        if not self.symbol or not self.symbol.strip():
            errors.append("股票代码不能为空")
        
        if not self.period or not self.period.strip():
            errors.append("时间周期不能为空")
        
        if self.timestamp <= 0:
            errors.append("时间戳必须大于0")
        
        if not self.date or not self.date.strip():
            errors.append("日期不能为空")
        
        if self.open <= 0:
            errors.append("开盘价必须大于0")
        
        if self.high <= 0:
            errors.append("最高价必须大于0")
        
        if self.low <= 0:
            errors.append("最低价必须大于0")
        
        if self.close <= 0:
            errors.append("收盘价必须大于0")
        
        if self.volume < 0:
            errors.append("成交量不能为负数")
        
        if self.high < self.low:
            errors.append("最高价不能低于最低价")
        
        if self.high < max(self.open, self.close):
            errors.append("最高价不能低于开盘价或收盘价")
        
        if self.low > min(self.open, self.close):
            errors.append("最低价不能高于开盘价或收盘价")
        
        return errors

    def __str__(self) -> str:
        """字符串表示"""
        return f"KlineData(symbol={self.symbol}, period={self.period}, timestamp={self.timestamp})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"KlineData(symbol='{self.symbol}', period='{self.period}', "
                f"timestamp={self.timestamp}, open={self.open}, high={self.high}, "
                f"low={self.low}, close={self.close}, volume={self.volume})")


@dataclass
class KlineDataDaily:
    """日K线数据模型"""
    symbol: str
    trade_date: str  # YYYY-MM-DD格式
    date: str  # 日期格式：YYYY-MM-DD HH:MM:SS
    open: float
    high: float
    low: float
    close: float
    volume: int
    turnover: Optional[float] = None
    trade_session: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        """初始化后处理"""
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KlineDataDaily':
        """从字典创建实例"""
        return cls(**data)

    def to_sql_values(self) -> tuple:
        """转换为SQL插入/更新用的元组"""
        return (
            self.symbol, self.trade_date, self.date, self.open, self.high,
            self.low, self.close, self.volume, self.turnover, self.trade_session
        )

    def validate(self) -> List[str]:
        """验证数据有效性，返回错误信息列表"""
        errors = []
        
        if not self.symbol or not self.symbol.strip():
            errors.append("股票代码不能为空")
        
        if not self.trade_date or not self.trade_date.strip():
            errors.append("交易日期不能为空")
        
        if not self.date or not self.date.strip():
            errors.append("日期不能为空")
        
        # 验证日期格式
        try:
            datetime.strptime(self.trade_date, "%Y-%m-%d")
        except ValueError:
            errors.append("交易日期格式必须为YYYY-MM-DD")
        
        # 验证date字段格式
        try:
            datetime.strptime(self.date, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            errors.append("日期格式必须为YYYY-MM-DD HH:MM:SS")
        
        if self.open <= 0:
            errors.append("开盘价必须大于0")
        
        if self.high <= 0:
            errors.append("最高价必须大于0")
        
        if self.low <= 0:
            errors.append("最低价必须大于0")
        
        if self.close <= 0:
            errors.append("收盘价必须大于0")
        
        if self.volume < 0:
            errors.append("成交量不能为负数")
        
        if self.high < self.low:
            errors.append("最高价不能低于最低价")
        
        if self.high < max(self.open, self.close):
            errors.append("最高价不能低于开盘价或收盘价")
        
        if self.low > min(self.open, self.close):
            errors.append("最低价不能高于开盘价或收盘价")
        
        return errors

    def __str__(self) -> str:
        """字符串表示"""
        return f"KlineDataDaily(symbol={self.symbol}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"KlineDataDaily(symbol='{self.symbol}', trade_date='{self.trade_date}', "
                f"open={self.open}, high={self.high}, low={self.low}, "
                f"close={self.close}, volume={self.volume})")


@dataclass
class KlineDataFilter:
    """K线数据查询过滤器"""
    symbol: Optional[str] = None
    period: Optional[str] = None
    start_timestamp: Optional[int] = None
    end_timestamp: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    order_by: str = "timestamp DESC"

    def to_where_clause(self) -> tuple:
        """转换为WHERE子句"""
        conditions = []
        params = []
        
        if self.symbol:
            conditions.append("symbol = ?")
            params.append(self.symbol)
        
        if self.period:
            conditions.append("period = ?")
            params.append(self.period)
        
        if self.start_timestamp:
            conditions.append("timestamp >= ?")
            params.append(self.start_timestamp)
        
        if self.end_timestamp:
            conditions.append("timestamp <= ?")
            params.append(self.end_timestamp)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params


@dataclass
class KlineDataDailyFilter:
    """日K线数据查询过滤器"""
    symbol: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    order_by: str = "trade_date DESC"

    def to_where_clause(self) -> tuple:
        """转换为WHERE子句"""
        conditions = []
        params = []
        
        if self.symbol:
            conditions.append("symbol = ?")
            params.append(self.symbol)
        
        if self.start_date:
            conditions.append("trade_date >= ?")
            params.append(self.start_date)
        
        if self.end_date:
            conditions.append("trade_date <= ?")
            params.append(self.end_date)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params


@dataclass
class KlineDataDailyHK(KlineDataDaily):
    """港股日K线数据模型"""
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"KlineDataDailyHK(symbol={self.symbol}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"KlineDataDailyHK(symbol='{self.symbol}', trade_date='{self.trade_date}', "
                f"open={self.open}, high={self.high}, low={self.low}, "
                f"close={self.close}, volume={self.volume})")


@dataclass
class KlineDataDailyUS(KlineDataDaily):
    """美股日K线数据模型"""
    
    def __str__(self) -> str:
        """字符串表示"""
        return f"KlineDataDailyUS(symbol={self.symbol}, trade_date={self.trade_date})"

    def __repr__(self) -> str:
        """详细字符串表示"""
        return (f"KlineDataDailyUS(symbol='{self.symbol}', trade_date='{self.trade_date}', "
                f"open={self.open}, high={self.high}, low={self.low}, "
                f"close={self.close}, volume={self.volume})")


class KlineDataDailyHKFilter(KlineDataDailyFilter):
    """港股日K线数据查询过滤器"""
    pass


class KlineDataDailyUSFilter(KlineDataDailyFilter):
    """美股日K线数据查询过滤器"""
    pass
