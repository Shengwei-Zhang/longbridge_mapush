# 港股历史 K 线数据导入使用说明

## 环境设置

由于 conda 环境配置问题，请使用以下方式运行脚本：

### 方法 1：使用完整路径（推荐）

```bash
# 激活conda环境
conda activate lb

# 使用完整路径运行Python
/Users/zhangsw/miniconda3/envs/lb/bin/python check_hk_earliest_dates.py
/Users/zhangsw/miniconda3/envs/lb/bin/python test_hk_history_import.py
/Users/zhangsw/miniconda3/envs/lb/bin/python import_hk_history_kline.py
```

### 方法 2：创建别名

```bash
# 在 ~/.bashrc 或 ~/.zshrc 中添加
alias lbpython="/Users/zhangsw/miniconda3/envs/lb/bin/python"

# 然后可以使用
lbpython check_hk_earliest_dates.py
lbpython test_hk_history_import.py
lbpython import_hk_history_kline.py
```

## 脚本功能说明

### 1. 检查统计信息

```bash
# 查看所有股票的最早日期分布
/Users/zhangsw/miniconda3/envs/lb/bin/python check_hk_earliest_dates.py

# 查看特定股票的最早日期
/Users/zhangsw/miniconda3/envs/lb/bin/python check_hk_earliest_dates.py --symbol 700.HK
```

### 2. 测试单只股票导入

```bash
# 测试腾讯控股(700.HK)的历史数据导入
/Users/zhangsw/miniconda3/envs/lb/bin/python test_hk_history_import.py
```

### 3. 导入所有港股历史数据

```bash
# 导入所有港股从2004-06-01到各自最早日期的历史数据
/Users/zhangsw/miniconda3/envs/lb/bin/python import_hk_history_kline.py
```

## 核心改进

### ✅ 已解决的问题

1. **每只股票的最早日期不一致** - 现在为每只股票单独获取其最早日期
2. **环境配置问题** - 提供了正确的 Python 路径使用方法
3. **数据导入逻辑** - 使用`history_candlesticks_by_offset`方法正确导入历史数据

### 📊 当前数据状态

- **2699.HK**: 最早日期 2020-02-19
- **1918.HK**: 最早日期 2020-08-31
- **2007.HK**: 最早日期 2020-11-18
- **1755.HK**: 最早日期 2021-03-08
- **3380.HK**: 最早日期 2021-05-24
- **2688.HK**: 最早日期 2021-08-27
- **3900.HK**: 最早日期 2021-09-01
- **17.HK**: 最早日期 2021-09-02
- **2196.HK, 659.HK, 823.HK**: 最早日期 2021-09-03
- **其他 86 只股票**: 最早日期 2021-09-06

### 🎯 导入效果

- **700.HK 测试成功**: 从 2021-09-06 导入到 2004-06-16，新增 4248 条历史数据
- **总记录数**: 从 1005 条增加到 5253 条
- **数据完整性**: 现在覆盖了从 2004 年 6 月 16 日到 2025 年 10 月 9 日的完整历史数据

## 使用建议

1. **先运行统计脚本** - 了解当前数据状态
2. **测试单只股票** - 验证导入功能正常
3. **批量导入** - 根据需要导入所有股票的历史数据

## 注意事项

- 历史数据导入需要时间，建议在网络稳定的环境下运行
- 每只股票的历史数据量不同，导入时间也会不同
- 系统会自动去重，不会重复导入已存在的数据
- 建议在导入前备份数据库
