# LB Listen API

一个基于 LongPort API 的股票筛选和监听系统，支持实时行情获取、股票筛选、K 线数据管理和 Telegram 通知功能。

## 📋 目录

- [功能特性](#-功能特性)
- [快速开始](#-快速开始)
- [安装配置](#-安装配置)
- [使用指南](#-使用指南)
- [项目结构](#-项目结构)
- [开发指南](#-开发指南)
- [故障排除](#-故障排除)
- [更新日志](#-更新日志)

## ✨ 功能特性

- 📊 **多市场支持**：支持美股（NASDAQ100、SP500）和港股
- 🔍 **智能筛选**：基于价格、涨跌幅、成交量等多维度筛选股票
- 📅 **高价区间后低价区间分析**：统计高价区间结束后处于低价区间的总天数，提供更深入的投资参考
- 📱 **实时通知**：通过 Telegram 发送筛选结果
- 🚨 **涨跌幅预警**：按市值分组自动推送日/周/月/季跌幅预警
- 📈 **K 线数据管理**：支持港美股 K 线数据的导入、更新和分析
- ⚡ **批量处理**：支持大量股票的批量行情获取
- 🧪 **测试模式**：支持使用测试股票列表进行开发调试

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <your-repo-url>
cd lb_listen_api

# 创建conda环境
conda create -n lb python=3.9
conda activate lb

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件并配置以下变量：

```env
# LongPort API 配置
LONGBRIDGE_APP_KEY=your_app_key
LONGBRIDGE_APP_SECRET=your_app_secret
LONGBRIDGE_ACCESS_TOKEN=your_access_token

# Telegram 配置
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### 3. 获取 LongPort 账户

1. 注册 [LongPort](https://longportapp.com/) 账户
2. 获取 API 密钥和访问令牌
3. 确保账户有相应的市场数据权限

### 4. 运行测试

```bash
# 测试系统是否正常工作（包含跌幅预警推送）
python -m src.main run --TEST_SYMBOLS=True
```

## ⚙️ 安装配置

### 环境要求

- Python 3.9+
- Conda 或 Virtualenv
- LongPort API 账户
- Telegram Bot（可选）

### 依赖安装

```bash
# 激活环境
conda activate lb

# 安装项目依赖
pip install -r requirements.txt
```

### 配置文件

在 `src/config.py` 中可以配置以下选项：

```python
# 测试符号列表
FALLBACK_SYMBOLS = [
    "700.HK", "BABA.US", "AAPL.US", "NVDA.US"
]

# 是否使用测试符号（默认值）
TEST_SYMBOLS = True

# LongPort API 调用限制
LP_MAX_SYMBOLS_PER_CALL = 80  # 单次调用最大股票数
LP_MAX_TOTAL_SYMBOLS = 800    # 总股票数上限

# 是否仅打印股票列表（调试用）
PRINT_SYMBOLS_ONLY = False
```

## 📖 使用指南

### 可用命令

系统提供以下主要命令：

```bash
# 股票筛选相关（已集成跌幅预警推送）
python -m src.main run                         # 运行股票筛选 + 跌幅预警
python -m src.main run --TEST_SYMBOLS=True     # 测试模式筛选
python -m src.main run --TEST_SYMBOLS=False    # 正常模式筛选

# 跌幅预警（单独触发）
python -m src.main notify_drops                # 推送所有触发预警的股票

# 数据更新相关
python -m src.main stocks_update               # 更新股票基本信息到数据库
python -m src.main k_update                    # 更新K线数据到最新日期
python -m src.main k_update --market hk        # 仅更新港股K线数据
python -m src.main k_update --market us        # 仅更新美股K线数据
python -m src.main k_update --days 7           # 更新最近7天的K线数据

# 帮助信息
python -m src.main --help                      # 显示所有命令帮助
python -m src.main run --help                  # 显示运行命令帮助
python -m src.main k_update --help             # 显示K线更新帮助
```

### 基本工作流程

```bash
# 1. 首次使用：更新股票基本信息
python -m src.main stocks_update

# 2. 更新K线数据（可选）
python -m src.main k_update

# 3. 运行股票筛选（自动包含涨跌幅预警推送）
python -m src.main run
```

### 股票筛选

#### 基本用法

```bash
# 使用数据库中的股票列表进行筛选
python -m src.main run

# 使用测试模式（仅使用测试股票）
python -m src.main run --TEST_SYMBOLS=True

# 使用正常模式（使用完整股票列表）
python -m src.main run --TEST_SYMBOLS=False

# 查看帮助信息
python -m src.main --help
```

#### 筛选条件

系统支持多种筛选条件：

- **低估股票筛选**：识别当前价格低于历史高价 20%以上的盈利股票
- **盈利能力分析**：基于每股收益(EPS)、每股净资产(BPS)等财务指标
- **历史价格分析**：对比当前价格与历史最高价格
- **Telegram 推送**：自动推送筛选结果到 Telegram

#### 低价区间股票筛选逻辑

系统会自动筛选出符合以下条件的股票：

1. **价格条件**：当前价格处于低价区间内（最高均价的 20%-30%）
2. **盈利条件**：具有盈利能力（每股收益>0 或每股净资产>0）
3. **数据完整性**：具有完整的历史价格和财务数据

**筛选算法**：

1. **获取历史数据**：从数据库获取过去 1000 天的所有收盘价格（不足 1000 天则获取所有历史数据）
2. **计算历史最高价**：找到期间内的最高收盘价格
3. **确定最高价区间**：找到最高价下 5%范围内的所有价格点
4. **计算最高均价**：计算最高价区间的平均价格
5. **确定低价区间**：最高均价的 20%-30%作为低价区间
6. **统计高价区间后低价区间天数**：计算高价区间结束日期之后所有处于低价区间的总天数
7. **筛选股票**：当前价格在低价区间内且具有盈利能力的股票

**数据来源**：

- **股票列表**：从 `stocks_static_info` 表获取所有股票代码
- **当前价格**：从 `kline_data_daily_hk` 或 `kline_data_daily_us` 表获取最新收盘价
- **历史价格**：从 K 线数据表查询 1000 天内的所有收盘价格（不足 1000 天则获取所有历史数据）
- **财务数据**：从 `stocks_static_info` 表获取每股收益、每股净资产等数据

筛选结果会包含：

- 股票名称和代码
- 当前价格（来自数据库 K 线数据）
- 涨跌幅（相对于前一日收盘价）
- 历史最高价格
- 最高价区间均价
- 低价区间范围
- 最高价区间天数
- **高价区间后低价区间天数**（新增功能）
- 相对历史最高的比例
- 每股收益(TTM)和每股净资产（保留两位小数）

**推送策略**：

- ✅ **不限制数量**：推送所有符合条件的股票
- ✅ **分批推送**：每批次 10 只股票
- ✅ **智能排序**：先推送美股，再推送港股，各自按市值降序排序（市值大的优先）

#### 运行示例

**测试模式输出：**

```bash
$ python -m src.main run --TEST_SYMBOLS=True
[Config] 命令行设置 TEST_SYMBOLS = True
[Config] 使用测试符号模式，将请求 4 个 FALLBACK_SYMBOLS: ['700.HK', 'BABA.US', 'AAPL.US', 'NVDA.US']
[Quotes] fetched 4 rows
{'last_done': Decimal('663.500'), 'prev_close': Decimal('644.000'), 'symbol': '700.HK', 'turnover': Decimal('10397024858.000'), 'volume': 15810606}

----------- 待发送消息 -----------
（无符合条件的标的）
---------------------------------
```

### 涨跌幅预警（市值分组）

系统会根据最新收盘价计算市值并分组，对满足阈值的标的推送跌幅预警：

- **推送策略**：

  - ✅ **不限制数量**：推送所有触发预警的股票
  - ✅ **分批推送**：每批次 10 只股票
  - ✅ **智能排序**：先推送美股，再推送港股，各自按市值降序排序（市值大的优先）

- 市值分组（港股，以港币计价）：

  - 巨型股：≥3000 亿港币
  - 大盘股：1000-3000 亿港币
  - 中盘股：500-1000 亿港币

- 市值分组（美股，以美元计价）：

  - 巨型股：≥2000 亿美金
  - 大盘股：1000-2000 亿美金
  - 中盘股：500-1000 亿美金

- 跌幅阈值（满足任一即推送）：

  - 巨型股：日 -3%，周 -7%，月 -15%，季 -20%，半年 -25%，年 -30%
  - 大盘股：日 -5%，周 -10%，月 -20%，季 -25%，半年 -30%，年 -40%
  - 中盘股：日 -7%，周 -15%，月 -25%，季 -50%，半年 -60%，年 -70%

- 推送内容说明：
  - 市值以"亿"为单位，保留两位小数（如：3000.00 亿美金）
  - 展示最新收盘价和日期
  - 展示各周期跌幅（近 1 日、近 5 日、近 30 日、近 120 日、近 180 日、近 360 日）
  - 标注触发的阈值（用 🔴 标记）
  - 展示历史峰值价格和日期

示例输出：

```
📉 *跌幅预警* (第 1/2 批)

本批次发现 10 只股票触发跌幅预警：

*META.US Meta Platforms, Inc. (巨型股)*
市值: 16742.67亿美金
最新价格: 666.47 (2025-10-30)
跌幅: *🔴近1日 -11.33%* | *🔴近5日 -11.33%* | 近30日 -14.32% | 近120日 -15.58% | 近180日 -15.58% | 近360日 -15.58%
近360日峰值: 789.45(2025-08-12)
```

### K 线数据管理

#### 更新 K 线数据

```bash
# 更新全部市场K线数据（默认最近30天）
python -m src.main k_update

# 更新港股K线数据
python -m src.main k_update --market hk

# 更新美股K线数据
python -m src.main k_update --market us

# 更新全部市场K线数据
python -m src.main k_update --market all
```

#### 参数说明

- `--market`: 指定要更新的市场

  - `hk`: 仅更新港股 K 线数据
  - `us`: 仅更新美股 K 线数据
  - `all`: 更新全部市场（默认值）

- `--days`: 指定更新最近 N 天的数据（默认 30 天）
  - 例如：`--days 7` 更新最近 7 天的数据
  - 例如：`--days 60` 更新最近 60 天的数据

#### 使用示例

```bash
# 更新港股最近7天的K线数据
python -m src.main k_update --market hk --days 7

# 更新美股最近60天的K线数据
python -m src.main k_update --market us --days 60

# 更新全部市场最近14天的K线数据
python -m src.main k_update --market all --days 14
```

#### 数据存储

- **港股 K 线数据**: 存储在 `kline_data_daily_hk` 表中
- **美股 K 线数据**: 存储在 `kline_data_daily_us` 表中
- **数据字段**: 包含开盘价、最高价、最低价、收盘价、成交量、成交额等

#### 注意事项

1. **首次使用**: 建议先运行 `python -m src.main stocks_update` 更新股票基本信息
2. **网络要求**: 需要稳定的网络连接访问 LongPort API
3. **API 限制**: 受 LongPort API 调用频率限制，大量数据更新可能需要较长时间
4. **数据完整性**: 系统会自动去重，避免重复导入相同日期的数据

## 📁 项目结构

```
lb_listen_api/
├── src/                                    # 核心源代码
│   ├── main.py                            # 主程序入口
│   ├── cli.py                             # 命令行参数处理
│   ├── runner.py                          # 主运行逻辑
│   ├── config.py                          # 配置文件
│   ├── longport_client.py                 # LongPort API 客户端
│   ├── universe.py                        # 股票宇宙管理
│   ├── screener.py                        # 股票筛选逻辑
│   ├── filters.py                         # 筛选器定义
│   ├── notifiers/
│   │   └── telegram.py                    # Telegram 通知器
│   │   └── market_drop_notifier.py        # 市值分组跌幅预警
│   └── database/                          # 数据库管理模块
│       ├── manager.py                     # 数据库管理器
│       ├── models.py                      # 数据模型
│       ├── kline_updater.py               # K线数据更新器
│       ├── service.py                     # 数据库服务层
│       └── migrations.py                  # 数据库迁移
├── analyze_hk_kline_data.py               # 港股K线数据分析
├── analyze_us_kline_data.py               # 美股K线数据分析
├── import_hk_history_kline.py             # 港股历史K线导入
├── import_us_top300_kline_history.py      # 美股历史K线导入
├── requirements.txt                       # 项目依赖
├── stocks.db                              # SQLite 数据库文件
└── README.md                              # 项目文档
```

## 🛠️ 开发指南

### 测试连接

```bash
# 测试 LongPort 连接
python -m src.test_longport

# 测试特定股票数据
python -m src.main run --TEST_SYMBOLS=True
```

### 数据管理

#### 更新股票信息

```bash
# 更新股票基本信息到数据库
python -m src.main stocks_update
```

#### 导入历史 K 线数据

```bash
# 导入港股历史K线数据
python import_hk_history_kline.py

# 导入美股前300只股票历史K线数据
python import_us_top300_kline_history.py
```

#### 分析 K 线数据

```bash
# 分析港股K线数据
python analyze_hk_kline_data.py

# 分析美股K线数据
python analyze_us_kline_data.py
```

### 自定义开发

#### 添加新的股票市场

1. 使用 `python -m src.main stocks_update` 命令更新股票信息到数据库
2. 股票信息会自动从 LongPort API 获取并存储到 SQLite 数据库中

#### 自定义筛选器

在 `src/filters.py` 中定义新的筛选器函数，然后在 `src/screener.py` 中集成。

### 调试模式

启用调试模式查看详细信息：

```python
# 在 config.py 中设置
PRINT_SYMBOLS_ONLY = True  # 仅打印股票列表
```

### 日志分析

程序运行时会输出详细的日志信息：

- `[Config]` - 配置相关日志
- `[Universe]` - 股票列表加载日志
- `[LongPort]` - API 调用日志
- `[Quotes]` - 行情数据获取日志

## 🔧 故障排除

### 常见问题

#### 1. LongPort API 连接失败

- 检查 API 密钥和访问令牌是否正确
- 确认账户有相应的市场数据权限
- 验证 `.env` 文件中的配置是否正确

#### 2. SecurityQuote 对象错误

- 如果遇到 `'builtins.SecurityQuote' object is not a mapping` 错误
- 这通常是由于 LongPort SDK 版本不兼容导致的
- 确保使用最新版本的 longport SDK

#### 3. Telegram 通知失败

- 检查 Bot Token 和 Chat ID 是否正确
- 确认 Bot 已添加到目标群组
- 验证网络连接是否正常

#### 4. Python 版本兼容性

- 项目使用 Python 3.9+，确保环境版本正确
- 如果使用 Python 3.10+，某些类型注解语法可能需要调整

#### 5. 依赖安装问题

- 确保在正确的 conda 环境中安装依赖
- 如果遇到权限问题，尝试使用 `pip install --user`

## 📝 更新日志

### v1.5.0 - 推送策略优化

- ✅ **跌幅预警优化**：
  - ✅ **移除数量限制功能**：完全移除 `--limit` 参数和相关代码，现在固定推送所有触发预警的股票
  - ✅ **移除 20 条限制**：不再限制推送数量，推送所有符合条件的股票
  - ✅ **智能排序**：按市场类型和市值排序，先推送美股，再推送港股，各自按市值降序
  - ✅ **分批推送**：每批次推送 10 只股票
  - ✅ **完整周期检测**：支持所有周期的跌幅检测（日/周/月/季/半年/年）
- ✅ **低价区间筛选优化**：

  - ✅ **移除数量限制**：推送所有符合条件的股票
  - ✅ **智能排序**：按市场类型和市值排序，先推送美股，再推送港股，各自按市值降序
  - ✅ **分批推送**：每批次推送 10 只股票

- ✅ **代码清理**：
  - ✅ 移除所有与 `limit` 参数相关的代码和函数参数
  - ✅ 简化函数签名，统一推送逻辑

### v1.4.0 - 低价区间天数分析功能

- ✅ 新增股票高价区间后低价区间天数统计功能
- ✅ 在筛选结果中显示高价区间后低价区间天数信息
- ✅ 优化财务数据显示格式（保留两位小数）
- ✅ 完善筛选算法的数据统计维度

### v1.3.0 - K 线数据管理功能

- ✅ 添加了 K 线数据更新功能 (`k_update` 命令)
- ✅ 支持港美股 K 线数据的增量更新
- ✅ 添加了历史 K 线数据导入脚本
- ✅ 新增 K 线数据分析和报告生成功能
- ✅ 优化了数据库结构和索引

### v1.2.0 - 代码重构和错误修复

- ✅ 重构了 main.py，将函数分散到不同模块中
- ✅ 修复了 LongPort API SecurityQuote 对象处理错误
- ✅ 添加了详细的错误日志和调试信息
- ✅ 完善了项目文档和依赖管理

### v1.1.0 - 功能增强

- ✅ 添加了命令行参数支持
- ✅ 支持测试模式和正常模式切换
- ✅ 优化了股票数据获取和筛选逻辑

### v1.0.0 - 初始版本

- ✅ 支持基本的股票筛选和通知功能
- ✅ 集成 LongPort API 和 Telegram 通知
- ✅ 支持 NASDAQ100 和 SP500 股票列表

## 📄 许可证

本项目仅供学习和研究使用。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request 来改进项目。

---

**注意**: 使用本系统前请确保已获得相应的 API 权限，并遵守相关服务条款。
