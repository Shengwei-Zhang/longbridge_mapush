# 数据库管理功能说明

本项目已集成完整的 SQLite 数据库管理功能，用于存储和管理股票信息。

## 📁 文件结构

```
src/database/
├── __init__.py          # 模块初始化
├── config.py            # 数据库配置
├── models.py            # 数据模型定义
├── manager.py           # 数据库管理器
├── migrations.py        # 数据库迁移
├── service.py           # 服务层
├── cli.py              # 命令行工具
└── examples.py         # 使用示例
```

## 🚀 快速开始

### 1. 初始化数据库

```bash
# 通过命令行初始化
python -m src.cli db init

# 或在代码中初始化
from src.database.migrations import initialize_database
initialize_database()
```

### 2. 运行股票筛选（自动同步到数据库）

```bash
# 正常运行（会同步数据到数据库）
python -m src.cli run

# 不同步到数据库
python -m src.cli run --no-sync-db

# 使用测试数据
python -m src.cli run --TEST_SYMBOLS True
```

## 🛠️ 数据库管理命令

### 基本操作

```bash
# 查看数据库状态
python -m src.cli db status

# 备份数据库
python -m src.cli db backup

# 指定备份文件名
python -m src.cli db backup --name my_backup

# 恢复数据库
python -m src.cli db restore /path/to/backup.db

# 重置数据库（删除所有数据）
python -m src.cli db reset --force
```

### 股票数据操作

```bash
# 列出所有股票
python -m src.cli db list

# 按交易所过滤
python -m src.cli db list --exchange US

# 按货币过滤
python -m src.cli db list --currency HKD

# 按板块过滤
python -m src.cli db list --board 科技

# 限制返回数量
python -m src.cli db list --limit 10

# 获取单只股票信息
python -m src.cli db get 700.HK

# 添加股票信息
python -m src.cli db add 700.HK --name-cn "腾讯控股" --exchange HK --currency HKD

# 删除股票信息
python -m src.cli db delete 700.HK --force
```

## 💻 编程接口

### 基本使用

```python
from src.database.service import get_stock_service
from src.database.models import StockInfo, StockInfoFilter

# 获取服务实例
stock_service = get_stock_service()

# 创建股票信息
stock = StockInfo(
    symbol="700.HK",
    name_cn="腾讯控股",
    name_en="Tencent Holdings",
    exchange="HK",
    currency="HKD",
    lot_size=100
)

# 插入股票信息
stock_service.db_manager.insert_stock(stock)

# 查询股票信息
retrieved_stock = stock_service.db_manager.get_stock("700.HK")
```

### 批量操作

```python
# 批量插入
stocks = [
    StockInfo(symbol="AAPL.US", name_cn="苹果", exchange="US"),
    StockInfo(symbol="TSLA.US", name_cn="特斯拉", exchange="US")
]
success_count, fail_count = stock_service.db_manager.insert_stocks_batch(stocks)
```

### 数据查询

```python
# 按条件查询
filter_obj = StockInfoFilter()
filter_obj.exchange = "US"
filter_obj.limit = 10
us_stocks = stock_service.db_manager.get_stocks(filter_obj)

# 搜索股票
tech_stocks = stock_service.search_stocks(
    exchange="US",
    board="科技",
    limit=5
)
```

### 数据同步

```python
# 从API数据同步到数据库
quotes_data = [
    {
        "symbol": "700.HK",
        "name_cn": "腾讯控股",
        "exchange": "HK",
        "currency": "HKD"
    }
]
success_count, fail_count = stock_service.sync_stock_data(quotes_data)
```

## 📊 数据库结构

### stocks_info 表

| 字段名             | 类型             | 说明                    |
| ------------------ | ---------------- | ----------------------- |
| symbol             | TEXT PRIMARY KEY | 股票代码                |
| name_cn            | TEXT             | 中文名称                |
| name_en            | TEXT             | 英文名称                |
| name_hk            | TEXT             | 港名                    |
| exchange           | TEXT             | 交易所                  |
| currency           | TEXT             | 货币                    |
| lot_size           | INTEGER          | 每手股数                |
| total_shares       | INTEGER          | 总股本                  |
| circulating_shares | INTEGER          | 流通股本                |
| hk_shares          | INTEGER          | 港股股本                |
| eps                | TEXT             | 每股收益                |
| eps_ttm            | TEXT             | 每股收益 TTM            |
| bps                | TEXT             | 每股净资产              |
| dividend_yield     | TEXT             | 股息收益率              |
| stock_derivatives  | TEXT             | 衍生品信息（JSON 格式） |
| board              | TEXT             | 板块                    |
| created_at         | TEXT             | 创建时间                |
| updated_at         | TEXT             | 更新时间                |

### 索引

- `idx_stock_info_exchange`: 交易所索引
- `idx_stock_info_board`: 板块索引
- `idx_stock_info_currency`: 货币索引

## 🔧 配置选项

### 数据库配置 (src/database/config.py)

```python
DATABASE_CONFIG = {
    "path": "stocks.db",           # 数据库文件路径
    "timeout": 30.0,              # 连接超时时间
    "check_same_thread": False,   # 允许多线程访问
    "isolation_level": None,      # 自动提交模式
}

BACKUP_CONFIG = {
    "max_backups": 10,            # 保留的最大备份文件数
    "backup_prefix": "stocks_backup_",
    "backup_suffix": ".db"
}
```

## 📈 性能优化

1. **索引优化**: 在常用查询字段上创建索引
2. **批量操作**: 使用批量插入/更新减少数据库连接次数
3. **连接池**: 使用上下文管理器管理数据库连接
4. **备份策略**: 自动清理旧备份文件

## 🛡️ 数据安全

1. **自动备份**: 每次恢复前自动备份当前数据库
2. **数据验证**: 插入前验证数据完整性
3. **事务支持**: 使用事务确保数据一致性
4. **错误处理**: 完善的异常处理和日志记录

## 🔍 故障排除

### 常见问题

1. **数据库锁定**: 检查是否有其他进程在使用数据库
2. **权限问题**: 确保对数据库文件有读写权限
3. **磁盘空间**: 确保有足够的磁盘空间存储数据库和备份

### 日志查看

```python
import logging
logging.basicConfig(level=logging.INFO)
# 数据库操作日志会显示详细信息
```

## 📝 示例代码

运行完整示例：

```bash
python -m src.database.examples
```

这将运行所有数据库使用示例，展示各种功能的用法。

## 🔄 版本迁移

数据库支持版本迁移，自动处理结构变更：

```python
from src.database.migrations import DatabaseMigration, DatabaseManager

db_manager = DatabaseManager()
migration = DatabaseMigration(db_manager)
migration.migrate_to_latest()
```

## 📞 技术支持

如有问题，请检查：

1. 数据库文件权限
2. 磁盘空间是否充足
3. Python 依赖是否正确安装
4. 日志文件中的错误信息
