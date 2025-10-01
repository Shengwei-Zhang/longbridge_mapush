# K 线数据库设计文档

## 📊 概述

本文档描述了为存储股票 K 线数据而设计的数据库架构。该设计支持多种时间周期的 K 线数据存储，并提供高效的查询性能。

## 🏗️ 数据库架构

### 核心表结构

#### 1. `kline_data` - 通用 K 线数据表

存储所有时间周期的 K 线数据，支持分钟级到月级的数据。

| 字段名        | 类型    | 说明         | 约束         |
| ------------- | ------- | ------------ | ------------ |
| symbol        | TEXT    | 股票代码     | NOT NULL     |
| period        | TEXT    | 时间周期     | NOT NULL     |
| timestamp     | INTEGER | 时间戳(毫秒) | NOT NULL     |
| open          | REAL    | 开盘价       | NOT NULL     |
| high          | REAL    | 最高价       | NOT NULL     |
| low           | REAL    | 最低价       | NOT NULL     |
| close         | REAL    | 收盘价       | NOT NULL     |
| volume        | INTEGER | 成交量       | NOT NULL     |
| turnover      | REAL    | 成交额       | 可选         |
| trade_session | INTEGER | 交易时段     | 可选         |
| created_at    | TEXT    | 创建时间     | 默认当前时间 |

**主键**: `(symbol, period, timestamp)`

**支持的时间周期**:

- `1m` - 1 分钟
- `5m` - 5 分钟
- `15m` - 15 分钟
- `30m` - 30 分钟
- `1h` - 1 小时
- `4h` - 4 小时
- `1d` - 日线
- `1w` - 周线
- `1M` - 月线

#### 2. `kline_data_daily` - 日 K 线数据表

专门存储日 K 线数据，使用日期作为主键，便于日线分析。

| 字段名        | 类型    | 说明                 | 约束         |
| ------------- | ------- | -------------------- | ------------ |
| symbol        | TEXT    | 股票代码             | NOT NULL     |
| trade_date    | TEXT    | 交易日期(YYYY-MM-DD) | NOT NULL     |
| open          | REAL    | 开盘价               | NOT NULL     |
| high          | REAL    | 最高价               | NOT NULL     |
| low           | REAL    | 最低价               | NOT NULL     |
| close         | REAL    | 收盘价               | NOT NULL     |
| volume        | INTEGER | 成交量               | NOT NULL     |
| turnover      | REAL    | 成交额               | 可选         |
| trade_session | INTEGER | 交易时段             | 可选         |
| created_at    | TEXT    | 创建时间             | 默认当前时间 |

**主键**: `(symbol, trade_date)`

## 🔍 索引设计

### 性能优化索引

#### kline_data 表索引

```sql
-- 单字段索引
CREATE INDEX idx_kline_data_symbol ON kline_data(symbol);
CREATE INDEX idx_kline_data_period ON kline_data(period);
CREATE INDEX idx_kline_data_timestamp ON kline_data(timestamp);

-- 复合索引
CREATE INDEX idx_kline_data_symbol_period ON kline_data(symbol, period);
CREATE INDEX idx_kline_data_symbol_timestamp ON kline_data(symbol, timestamp);
CREATE INDEX idx_kline_data_period_timestamp ON kline_data(period, timestamp);
CREATE INDEX idx_kline_data_symbol_period_timestamp ON kline_data(symbol, period, timestamp);
```

#### kline_data_daily 表索引

```sql
-- 单字段索引
CREATE INDEX idx_kline_daily_symbol ON kline_data_daily(symbol);
CREATE INDEX idx_kline_daily_trade_date ON kline_data_daily(trade_date);

-- 复合索引
CREATE INDEX idx_kline_daily_symbol_date ON kline_data_daily(symbol, trade_date);
```

## 📈 数据模型

### KlineData 模型

```python
@dataclass
class KlineData:
    symbol: str                    # 股票代码
    period: str                    # 时间周期
    timestamp: int                 # 时间戳(毫秒)
    open: float                    # 开盘价
    high: float                    # 最高价
    low: float                     # 最低价
    close: float                   # 收盘价
    volume: int                    # 成交量
    turnover: Optional[float]      # 成交额
    trade_session: Optional[int]   # 交易时段
    created_at: Optional[str]      # 创建时间
```

### KlineDataDaily 模型

```python
@dataclass
class KlineDataDaily:
    symbol: str                    # 股票代码
    trade_date: str                # 交易日期(YYYY-MM-DD)
    open: float                    # 开盘价
    high: float                    # 最高价
    low: float                     # 最低价
    close: float                   # 收盘价
    volume: int                    # 成交量
    turnover: Optional[float]      # 成交额
    trade_session: Optional[int]   # 交易时段
    created_at: Optional[str]      # 创建时间
```

## 🛠️ 服务层设计

### KlineDataService 服务类

提供 K 线数据的业务逻辑处理：

#### 主要功能

1. **数据导入**: 从 API 数据导入 K 线数据
2. **数据查询**: 按条件查询 K 线数据
3. **技术指标**: 计算移动平均线等技术指标
4. **统计分析**: 提供数据统计信息

#### 核心方法

```python
class KlineDataService:
    def import_kline_data_from_api(self, api_data, period="1d") -> Tuple[int, int]
    def import_daily_kline_data_from_api(self, api_data) -> Tuple[int, int]
    def get_kline_data_for_symbol(self, symbol, period="1d", days=30) -> List[KlineData]
    def get_daily_kline_data_for_symbol(self, symbol, days=30) -> List[KlineDataDaily]
    def calculate_technical_indicators(self, kline_data_list) -> List[Dict]
    def get_kline_statistics(self) -> Dict[str, Any]
```

## 📊 使用示例

### 1. 导入 K 线数据

```python
from src.database.kline_service import get_kline_service

# 获取服务实例
kline_service = get_kline_service()

# 模拟API数据
api_data = [
    {
        "symbol": "AAPL.US",
        "candlesticks": [
            {
                "timestamp": 1640995200000,  # 2022-01-01
                "open": 180.0,
                "high": 185.0,
                "low": 178.0,
                "close": 183.5,
                "volume": 50000000,
                "turnover": 9175000000.0,
                "trade_session": 1
            }
        ]
    }
]

# 导入数据
success_count, fail_count = kline_service.import_kline_data_from_api(api_data, period="1d")
```

### 2. 查询 K 线数据

```python
# 获取AAPL最近30天的日K线数据
kline_data = kline_service.get_kline_data_for_symbol("AAPL.US", period="1d", days=30)

# 获取日K线数据
daily_data = kline_service.get_daily_kline_data_for_symbol("AAPL.US", days=30)
```

### 3. 计算技术指标

```python
# 计算技术指标
indicators = kline_service.calculate_technical_indicators(kline_data)

# 指标包括：
# - MA5, MA10, MA20 (移动平均线)
# - change_rate (涨跌幅)
# - volume_ratio (成交量比)
```

### 4. 数据库操作

```python
from src.database.manager import DatabaseManager
from src.database.models import KlineData

db_manager = DatabaseManager()

# 创建K线数据
kline_data = KlineData(
    symbol="AAPL.US",
    period="1d",
    timestamp=1640995200000,
    open=180.0,
    high=185.0,
    low=178.0,
    close=183.5,
    volume=50000000
)

# 插入数据
success = db_manager.insert_kline_data(kline_data)

# 查询数据
retrieved = db_manager.get_kline_data("AAPL.US", "1d", 1640995200000)
```

## 🚀 性能优化

### 1. 索引策略

- 为常用查询字段创建单字段索引
- 为复合查询创建复合索引
- 使用覆盖索引减少回表查询

### 2. 数据分区

- 按时间周期分区存储
- 按股票代码分区存储
- 定期清理历史数据

### 3. 查询优化

- 使用 LIMIT 限制返回数据量
- 使用合适的 WHERE 条件
- 避免全表扫描

## 📋 数据验证

### 数据完整性检查

1. **价格验证**: 最高价 >= 最低价，最高价 >= max(开盘价, 收盘价)
2. **时间验证**: 时间戳必须大于 0
3. **成交量验证**: 成交量不能为负数
4. **日期格式验证**: 日 K 线数据的日期格式必须为 YYYY-MM-DD

### 数据一致性

- 使用复合主键防止重复数据
- 使用 INSERT OR REPLACE 处理数据更新
- 事务保证数据一致性

## 🔄 数据迁移

数据库支持版本迁移，自动处理结构变更：

```python
from src.database.migrations import initialize_database

# 初始化数据库（自动执行迁移）
initialize_database()
```

### 迁移版本

- **版本 4**: 添加 K 线数据表
- **版本 5**: 添加 K 线数据索引

## 📈 扩展性

### 支持更多时间周期

可以轻松添加新的时间周期，如：

- `1s` - 1 秒
- `3m` - 3 分钟
- `6h` - 6 小时
- `2d` - 2 天

### 支持更多技术指标

可以扩展技术指标计算：

- RSI (相对强弱指数)
- MACD (移动平均收敛散度)
- 布林带
- KDJ 指标

### 支持更多市场

可以扩展支持：

- 期货市场
- 外汇市场
- 加密货币市场

## 🛡️ 数据安全

### 备份策略

- 定期自动备份
- 增量备份支持
- 备份文件压缩

### 数据恢复

- 支持从备份恢复
- 支持部分数据恢复
- 支持数据验证

## 📞 技术支持

如有问题，请检查：

1. 数据库文件权限
2. 磁盘空间是否充足
3. Python 依赖是否正确安装
4. 日志文件中的错误信息

## 🔗 相关文件

- `src/database/config.py` - 数据库配置
- `src/database/models.py` - 数据模型定义
- `src/database/manager.py` - 数据库管理器
- `src/database/kline_service.py` - K 线数据服务
- `src/database/kline_examples.py` - 使用示例
- `src/database/migrations.py` - 数据库迁移
