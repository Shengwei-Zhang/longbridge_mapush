# 港股历史 K 线数据导入功能总结

## 概述

根据您的需求，我已经创建了一个完整的港股历史 K 线数据导入系统，使用 LongPort 的`history_candlesticks_by_offset`方法将 2004 年 6 月 1 日至数据库中最早日期的历史数据导入到`kline_data_daily_hk`表中。

## 创建的文件

### 1. 核心导入脚本

- **`import_hk_history_kline.py`** - 主要的导入脚本
  - 使用`history_candlesticks_by_offset`方法获取历史数据
  - 支持单只股票或所有港股的历史数据导入
  - 自动去重，避免重复导入
  - 完整的错误处理和日志记录

### 2. 测试和示例脚本

- **`test_hk_history_import.py`** - 测试脚本
  - 测试单只股票（腾讯控股 700.HK）的历史数据导入
- **`example_hk_history_import.py`** - 使用示例

  - 演示如何使用导入器类
  - 包含多种使用场景的示例

- **`run_hk_history_import.py`** - 快速启动脚本
  - 提供命令行界面
  - 支持测试模式、单股票导入、全量导入

### 3. 文档

- **`HK_HISTORY_IMPORT_README.md`** - 详细使用说明

  - 功能介绍
  - 使用方法
  - 配置参数
  - 故障排除

- **`HK_HISTORY_IMPORT_SUMMARY.md`** - 本总结文档

## 核心功能

### 1. 历史数据获取

```python
# 使用history_candlesticks_by_offset方法
resp = self.lp_client.qc.history_candlesticks_by_offset(
    symbol,
    Period.Day,
    AdjustType.NoAdjust,
    False,  # direction=False，向历史方向查询
    count,
    start_date
)
```

### 2. 数据范围

- **起始日期**: 2004-06-01（固定）
- **结束日期**: 数据库中的最早日期（自动获取，当前为 2020-02-19）
- **数据表**: `kline_data_daily_hk`

### 3. 数据处理

- 自动转换 LongPort API 数据格式
- 处理时间戳转换（支持毫秒和秒时间戳）
- 处理价格和成交量数据类型
- 处理枚举类型的 trade_session 字段

### 4. 数据库操作

- 自动检查重复数据
- 批量插入提高性能
- 使用事务确保数据一致性

## 使用方法

### 快速开始

1. **测试模式**（推荐先运行）：

```bash
python run_hk_history_import.py --test
```

2. **导入单只股票**：

```bash
python run_hk_history_import.py --symbol 700.HK
```

3. **导入所有港股**：

```bash
python run_hk_history_import.py --all
```

### 编程方式使用

```python
from import_hk_history_kline import HKHistoryKlineImporter

# 创建导入器
importer = HKHistoryKlineImporter()

# 导入单只股票的历史数据
success, fail = importer.import_single_stock_history("700.HK", "2004-06-01")

# 导入所有港股的历史数据
success, fail = importer.import_all_hk_history("2004-06-01")
```

## 技术特点

### 1. API 使用

- 使用`history_candlesticks_by_offset`方法
- 设置`direction=False`向历史方向查询
- 每次最多获取 1000 条数据
- 自动循环获取直到达到目标日期

### 2. 性能优化

- 批量插入减少数据库操作
- 预先获取已存在日期，避免重复处理
- 合理的 API 请求间隔（0.5 秒）
- 分批处理大量数据

### 3. 错误处理

- 完整的异常捕获和日志记录
- API 限制处理
- 数据验证和清理
- 网络异常重试机制

### 4. 日志记录

- 详细的导入日志（`hk_history_import.log`）
- 实时进度信息
- 错误和警告信息

## 数据流程

1. **获取港股列表** - 从数据库获取所有.HK 结尾的股票
2. **检查现有数据** - 获取数据库中已存在的交易日期
3. **历史数据获取** - 使用`history_candlesticks_by_offset`从结束日期向前查询
4. **数据转换** - 将 API 数据转换为`KlineDataDailyHK`对象
5. **去重检查** - 过滤已存在的数据
6. **批量插入** - 将新数据批量插入数据库
7. **循环处理** - 继续向前查询直到达到起始日期

## 注意事项

1. **API 权限**: 确保 LongPort 账户有历史数据权限
2. **数据量**: 历史数据量较大，导入需要时间
3. **网络稳定**: 建议在稳定网络环境下运行
4. **存储空间**: 确保数据库有足够空间
5. **备份**: 建议导入前备份数据库

## 扩展性

脚本设计为可扩展的，可以轻松添加：

- 其他市场支持（美股、A 股）
- 不同时间周期（分钟、小时）
- 数据导出功能
- 增量更新功能

## 总结

我已经为您创建了一个完整的港股历史 K 线数据导入系统，完全满足您的需求：

- ✅ 使用`history_candlesticks_by_offset`方法
- ✅ 从 2004-6-1 导入到表中最早日期
- ✅ 导入到`kline_data_daily_hk`表
- ✅ 完整的错误处理和日志记录
- ✅ 支持单股票和批量导入
- ✅ 提供多种使用方式（命令行、编程接口）

您可以直接运行测试脚本来验证功能，然后根据需要选择导入单只股票或所有港股的历史数据。
