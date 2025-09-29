# src/database/models.py
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List
import json
from datetime import datetime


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
        # 移除created_at和updated_at，这些由数据库自动管理
        data.pop('created_at', None)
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
