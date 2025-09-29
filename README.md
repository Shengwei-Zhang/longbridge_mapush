# LB Listen API

一个基于 LongPort API 的股票筛选和监听系统，支持实时行情获取、股票筛选和 Telegram 通知功能。

## 快速开始

```bash
# 1. 克隆项目
git clone <your-repo-url>
cd lb_listen_api

# 2. 创建环境
conda create -n lb python=3.9
conda activate lb

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量（创建 .env 文件）
cp .env.example .env  # 如果存在示例文件
# 编辑 .env 文件，添加你的 LongPort 和 Telegram 配置

# 5. 运行测试
python -m src.main --TEST_SYMBOLS=True
```

## 功能特性

- 📊 **多市场支持**：支持美股（NASDAQ100、SP500）和港股
- 🔍 **智能筛选**：基于价格、涨跌幅、成交量等多维度筛选股票
- 📱 **实时通知**：通过 Telegram 发送筛选结果
- ⚡ **批量处理**：支持大量股票的批量行情获取
- 🧪 **测试模式**：支持使用测试股票列表进行开发调试

## 项目结构

```
lb_listen_api/
├── src/
│   ├── config.py          # 配置文件和环境变量
│   ├── main.py            # 主程序入口（极简版）
│   ├── cli.py             # 命令行参数处理
│   ├── runner.py          # 主运行逻辑
│   ├── longport_client.py # LongPort API 客户端
│   ├── universe.py        # 股票宇宙管理和符号获取
│   ├── screener.py        # 股票筛选逻辑和结果输出
│   ├── filters.py         # 筛选器定义
│   ├── notifiers/
│   │   └── telegram.py    # Telegram 通知器
│   ├── data/
│   │   ├── nadaq100_lists.csv  # NASDAQ100 股票列表
│   │   └── sp500_lists.csv     # SP500 股票列表
│   └── test_longport.py   # LongPort 连接测试
├── .env                   # 环境变量配置（需要创建）
├── .gitignore            # Git 忽略文件
├── requirements.txt      # 项目依赖
└── README.md            # 项目文档
```

## 安装和配置

### 1. 环境准备

```bash
# 创建 conda 环境
conda create -n lb python=3.9
conda activate lb

# 安装依赖
pip install -r requirements.txt
```

### 2. 环境变量配置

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

### 3. LongPort 账户设置

1. 注册 [LongPort](https://longportapp.com/) 账户
2. 获取 API 密钥和访问令牌
3. 确保账户有相应的市场数据权限

## 使用方法

### 基本用法

```bash
# 激活环境
conda activate lb

# 运行股票筛选（使用默认配置）
python -m src.main

# 使用测试模式（仅使用 FALLBACK_SYMBOLS）
python -m src.main --TEST_SYMBOLS=True

# 使用正常模式（使用完整股票列表）
python -m src.main --TEST_SYMBOLS=False

# 查看帮助信息
python -m src.main --help
```

### 运行示例

**测试模式输出示例：**

```bash
$ python -m src.main --TEST_SYMBOLS=True
[Config] 命令行设置 TEST_SYMBOLS = True
[Config] 使用测试符号模式，将请求 4 个 FALLBACK_SYMBOLS: ['700.HK', 'BABA.US', 'AAPL.US', 'NVDA.US']
[Quotes] fetched 4 rows
{'last_done': Decimal('663.500'), 'prev_close': Decimal('644.000'), 'symbol': '700.HK', 'turnover': Decimal('10397024858.000'), 'volume': 15810606}

----------- 待发送消息 -----------
（无符合条件的标的）
---------------------------------
```

**正常模式输出示例：**

```bash
$ python -m src.main --TEST_SYMBOLS=False
[Config] 命令行设置 TEST_SYMBOLS = False
[Universe] 读取集合 NASDAQ100 → /Users/zhangsw/lb_listen_api/src/data/nadaq100_lists.csv
[Universe] 集合 NASDAQ100 读取 101 条
[Universe] 读取集合 SP500 → /Users/zhangsw/lb_listen_api/src/data/sp500_lists.csv
[Universe] 集合 SP500 读取 503 条
[Universe] 合并去重后共 516 条
[Config] 使用正常模式，将请求 516 个股票
[Quotes] fetched 516 rows
{'last_done': Decimal('360.370'), 'prev_close': Decimal('354.160'), 'symbol': 'ADBE.US', 'turnover': Decimal('1100254537.000'), 'volume': 3072990}

----------- 待发送消息 -----------
（无符合条件的标的）
---------------------------------
```

### 配置选项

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

### 股票筛选

系统支持多种筛选条件：

- **价格筛选**：最小/最大价格
- **涨跌幅筛选**：最小/最大涨跌幅
- **成交量筛选**：最小/最大成交量
- **表达式筛选**：自定义筛选表达式

## 开发指南

### 测试 LongPort 连接

```bash
python -m src.test_longport
```

### 添加新的股票市场

1. 在 `src/data/` 目录下添加新的 CSV 文件
2. 在 `src/universe.py` 中添加对应的加载逻辑
3. 在 `src/main.py` 中更新 `universe_names` 列表

### 自定义筛选器

在 `src/filters.py` 中定义新的筛选器函数，然后在 `src/screener.py` 中集成。

## 故障排除

### 常见问题

1. **LongPort API 连接失败**

   - 检查 API 密钥和访问令牌是否正确
   - 确认账户有相应的市场数据权限
   - 验证 `.env` 文件中的配置是否正确

2. **SecurityQuote 对象错误**

   - 如果遇到 `'builtins.SecurityQuote' object is not a mapping` 错误
   - 这通常是由于 LongPort SDK 版本不兼容导致的
   - 确保使用最新版本的 longport SDK

3. **Telegram 通知失败**

   - 检查 Bot Token 和 Chat ID 是否正确
   - 确认 Bot 已添加到目标群组
   - 验证网络连接是否正常

4. **Python 版本兼容性**

   - 项目使用 Python 3.9+，确保环境版本正确
   - 如果使用 Python 3.10+，某些类型注解语法可能需要调整

5. **依赖安装问题**
   - 确保在正确的 conda 环境中安装依赖
   - 如果遇到权限问题，尝试使用 `pip install --user`

### 调试模式

启用调试模式查看详细信息：

```python
# 在 config.py 中设置
PRINT_SYMBOLS_ONLY = True  # 仅打印股票列表
```

### 测试连接

```bash
# 测试 LongPort 连接
python -m src.test_longport

# 测试特定股票数据
python -m src.main --TEST_SYMBOLS=True
```

### 日志分析

程序运行时会输出详细的日志信息：

- `[Config]` - 配置相关日志
- `[Universe]` - 股票列表加载日志
- `[LongPort]` - API 调用日志
- `[Quotes]` - 行情数据获取日志

## 许可证

本项目仅供学习和研究使用。

## 贡献

欢迎提交 Issue 和 Pull Request 来改进项目。

## 更新日志

- **v1.2.0**: 代码重构和错误修复

  - 重构了 main.py，将函数分散到不同模块中
  - 修复了 LongPort API SecurityQuote 对象处理错误
  - 添加了详细的错误日志和调试信息
  - 完善了项目文档和依赖管理

- **v1.1.0**: 功能增强

  - 添加了命令行参数支持
  - 支持测试模式和正常模式切换
  - 优化了股票数据获取和筛选逻辑

- **v1.0.0**: 初始版本
  - 支持基本的股票筛选和通知功能
  - 集成 LongPort API 和 Telegram 通知
  - 支持 NASDAQ100 和 SP500 股票列表
