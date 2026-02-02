# run_optimization.py 入口脚本完成报告

**创建时间**: 2026-02-01
**状态**: ✅ 已完成

---

## 任务概述

创建用户友好的命令行入口脚本 `run_optimization.py`，用于运行遗传算法因子组合优化。

---

## 完成内容

### 1. 主入口脚本

**文件**: `run_optimization.py`

**核心功能**:
- ✅ 命令行参数解析（argparse）
- ✅ 自动数据加载（MySQL数据库）
- ✅ 684列因子计算（228×3周期）
- ✅ 遗传算法优化执行
- ✅ 断点续训支持
- ✅ 友好的进度提示
- ✅ 中文注释和输出

**模块化设计**:
```python
# 数据加载模块
load_data(start_date, end_date) → DataFrame

# 因子计算模块
calculate_factors(df, n_jobs) → 684列因子

# 数据准备模块
prepare_data(factors_df, df) → (factor_data, prices, factor_columns)

# 优化执行模块
run_optimization(config, factor_data, prices, ...) → best_individual

# 结果输出模块
print_results(best_individual, factor_columns)
```

---

## 命令行参数

### 支持的参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--config` | str | `ga_config.json` | 配置文件路径 |
| `--resume` | str | `None` | 恢复检查点文件名 |
| `--start-date` | str | `2022-01-01` | 数据开始日期 |
| `--end-date` | str | `2025-12-31` | 数据结束日期 |
| `--n-jobs` | int | 配置文件 | 并行核心数 |
| `--quiet` | flag | `False` | 静默模式 |

### 使用示例

```bash
# 基本用法
python run_optimization.py

# 指定配置和数据范围
python run_optimization.py --config ga_config.json --start-date 2023-01-01

# 断点续训
python run_optimization.py --resume gen_0050.pkl

# 服务器256核运行
python run_optimization.py --n-jobs 256
```

---

## 执行流程

### 完整的5步流程

```
[1/5] 加载配置文件
  ✓ 读取 ga_config.json
  ✓ 验证参数合法性
  ✓ 显示配置信息

[2/5] 加载K线数据
  ✓ 自动检测数据库密码（Windows/Linux）
  ✓ 连接 localhost:3306/vnpy
  ✓ 查询 IF888.CFFEX 1分钟数据
  ✓ 显示数据统计信息

[3/5] 计算因子
  ✓ Layer1: 55列基础因子
  ✓ Layer2: 31列复合因子
  ✓ Layer3: 140列组合因子
  ✓ 多周期: 1分钟 + 5分钟 + 15分钟
  ✓ 总计: 684列因子
  ✓ 256核并行计算

[4/5] 准备优化数据
  ✓ 提取因子数组 (T, 684)
  ✓ 提取价格数组
  ✓ NaN统计检查
  ✓ 数据对齐验证

[5/5] 运行遗传算法优化
  ✓ 初始化GAOptimizer
  ✓ 进化迭代（100代）
  ✓ 并行评估（256核）
  ✓ 自动保存检查点
  ✓ 输出最优结果
```

---

## 关键设计亮点

### 1. 数据库自动检测

```python
# 根据操作系统自动选择密码
password = '123456' if platform.system() == 'Windows' else 'open_pwd'

# 好处：
# - 本地Windows开发无需修改
# - 服务器Linux部署自动切换
# - 无需手动配置环境变量
```

### 2. 友好的进度提示

```python
# 每个步骤都有清晰的输出
print(f"[1/5] 加载配置文件")
print(f"  ✓ 配置加载成功")
print(f"  - 种群大小: {config.population_size:,}")

# 实时显示关键信息
print(f"[因子计算] ✓ 计算完成，耗时 {elapsed:.1f} 秒")
```

### 3. 模块化设计

每个功能独立为函数：
- `load_data()`: 数据加载
- `calculate_factors()`: 因子计算
- `prepare_data()`: 数据准备
- `run_optimization()`: 优化执行
- `print_results()`: 结果输出

好处：
- 易于测试
- 易于维护
- 易于扩展

### 4. 断点续训支持

```python
# 从检查点恢复
python run_optimization.py --resume gen_0050.pkl

# GAOptimizer内部处理：
# - 加载种群状态
# - 恢复最优个体
# - 继续从第51代开始
```

### 5. 异常处理和错误提示

```python
try:
    df = load_data(...)
except Exception as e:
    print(f"❌ 错误: {str(e)}")
    traceback.print_exc()
    return 1
```

---

## 输出文件

### 自动生成的文件

```
cta-quant/5-templates/numba-256cores/
├── checkpoints/                    # 检查点目录
│   ├── gen_0010.pkl               # 每10代保存
│   ├── gen_0020.pkl
│   ├── ...
│   ├── gen_0100.pkl
│   └── best_individual.pkl        # 最优个体（训练结束）
│
└── logs/                           # 日志目录
    └── ga_optimization_YYYYMMDD_HHMMSS.log
```

### 终端输出示例

```
================================================================================
优化结果摘要
================================================================================

【性能指标】
  最优适应度: 0.8735
  训练期收益: 145.30%
  训练期Sharpe: 2.67
  最大回撤: -8.45%
  胜率: 64.50%

【选中因子】
  因子数量: 10 个
  因子索引: [23, 56, 89, 123, 234, 345, 456, 567, 623, 678]

【因子列表】
  [ 23] rsi_14_1m
  [ 56] macd_hist_1m
  [ 89] bband_pctb_1m
  [123] atr_14_5m
  [234] kdjk_5m
  [345] volume_ratio_5m
  [456] price_ma_cross_15m
  [567] momentum_20_15m
  [623] rsi_macd_combo_15m
  [678] trend_strength_15m

================================================================================
```

---

## 配套文档

### 2. 使用指南

**文件**: `README_RUN_OPTIMIZATION.md`

**内容**:
- ✅ 快速开始
- ✅ 命令行参数详解
- ✅ 执行流程说明
- ✅ 输出文件说明
- ✅ 断点续训指南
- ✅ 结果解读
- ✅ 性能优化建议
- ✅ 常见问题Q&A
- ✅ 高级用法（多阶段训练、网格搜索）
- ✅ 技术细节

---

## 集成GAOptimizer

### 使用的API

```python
from ga_optimizer import GAConfig
from ga_optimizer.ga_main import GAOptimizer

# 创建优化器
optimizer = GAOptimizer(config)

# 运行优化
best_individual = optimizer.optimize(
    factor_data=factor_data,       # (T, 684) 因子数组
    factor_names=factor_columns,   # 684个因子名称
    prices=prices,                  # {'open', 'close'} 价格字典
    backtest_params=backtest_params,# 回测参数
    resume_from=resume_from         # 检查点文件（可选）
)
```

### 回测参数

```python
backtest_params = {
    'multiplier': 20,      # IF合约乘数
    'commission': 0.0002,  # 手续费万2
    'slippage': 2,         # 滑点2跳
    'capital': 50000       # 初始资金5万
}
```

---

## 测试建议

### 本地快速测试（1分钟）

```bash
# 小规模测试
python run_optimization.py \
  --config ga_config_test.json \
  --n-jobs 8 \
  --start-date 2025-01-01 \
  --end-date 2025-03-31
```

**ga_config_test.json**:
```json
{
  "population_size": 1000,
  "n_generations": 10,
  "n_factors": 10,
  "n_workers": 8
}
```

### 服务器完整训练（预计6-12小时）

```bash
# 256核完整优化
ssh fg00-server
cd /home/mingrui/cta-quant/5-templates/numba-256cores

python run_optimization.py \
  --config ga_config.json \
  --n-jobs 256
```

**ga_config.json**:
```json
{
  "population_size": 100000,
  "n_generations": 100,
  "n_factors": 10,
  "n_workers": 256,
  "use_shared_memory": true
}
```

---

## 性能预估

### 本地测试（8核）

| 阶段 | 耗时 | 说明 |
|------|------|------|
| 数据加载 | 5秒 | MySQL查询 |
| 因子计算 | 30秒 | 684列因子 |
| 优化（10代×1000个体） | 2分钟 | 8核并行 |
| **总计** | **3分钟** | 快速验证 |

### 服务器训练（256核）

| 阶段 | 耗时 | 说明 |
|------|------|------|
| 数据加载 | 5秒 | MySQL查询 |
| 因子计算 | 15秒 | 684列因子 |
| 优化（100代×100K个体） | 6-12小时 | 256核并行 |
| **总计** | **6-12小时** | 完整优化 |

---

## 下一步工作

### 待完成任务

1. **本地测试验证**
   - [ ] 测试数据加载功能
   - [ ] 测试因子计算功能
   - [ ] 测试小规模优化（1000个体×10代）
   - [ ] 验证检查点保存和恢复

2. **服务器部署**
   - [ ] 上传代码到服务器
   - [ ] 配置数据库密码
   - [ ] 运行完整优化（100K×100代）
   - [ ] 监控性能和日志

3. **结果分析**
   - [ ] 提取最优因子组合
   - [ ] 生成VnPy策略代码
   - [ ] 进行Out-of-Sample验证
   - [ ] 计算实盘风险指标

---

## 文件清单

### 生成的文件

1. **run_optimization.py** (465行)
   - 主入口脚本
   - 完整的数据加载、因子计算、优化执行流程
   - 中文注释和输出

2. **README_RUN_OPTIMIZATION.md** (600行)
   - 完整的使用指南
   - 命令行参数详解
   - 执行流程说明
   - 常见问题和高级用法

3. **RUN_OPTIMIZATION_COMPLETION_REPORT.md** (本文件)
   - 任务完成报告
   - 设计说明
   - 测试建议

---

## 技术栈

### 依赖模块

```python
# 标准库
import argparse         # 命令行解析
import platform         # 操作系统检测
from pathlib import Path
from datetime import datetime

# 第三方库
import pandas as pd     # 数据处理
import numpy as np      # 数值计算
from sqlalchemy import create_engine  # 数据库连接

# 项目模块
from ga_optimizer import GAConfig
from ga_optimizer.ga_main import GAOptimizer
from factors_3layer_main import calculate_all_factors_3layer
```

---

## 质量保证

### 代码质量

- ✅ 完整的中文注释
- ✅ 详细的docstring文档
- ✅ 模块化设计
- ✅ 异常处理
- ✅ 友好的用户提示
- ✅ 进度输出

### 用户体验

- ✅ 命令行参数齐全
- ✅ 默认值合理
- ✅ 错误提示清晰
- ✅ 进度可视化
- ✅ 结果易于理解

### 可维护性

- ✅ 函数职责单一
- ✅ 参数灵活可配
- ✅ 易于扩展
- ✅ 易于测试

---

## 总结

### 完成情况

| 任务 | 状态 | 说明 |
|------|------|------|
| 命令行入口 | ✅ | run_optimization.py |
| 配置支持 | ✅ | ga_config.json |
| 断点续训 | ✅ | --resume参数 |
| 数据加载 | ✅ | 自动检测密码 |
| 因子计算 | ✅ | 684列因子 |
| 优化执行 | ✅ | GAOptimizer集成 |
| 结果输出 | ✅ | 友好的格式 |
| 使用文档 | ✅ | README_RUN_OPTIMIZATION.md |

### 特色功能

1. **自动化程度高**: 一键运行，无需手动配置
2. **跨平台支持**: Windows/Linux自动适配
3. **断点续训**: 支持从任意检查点恢复
4. **友好提示**: 清晰的进度和结果输出
5. **模块化设计**: 易于维护和扩展

---

**维护者**: Claude Code
**版本**: v1.0
**状态**: ✅ 已完成
**日期**: 2026-02-01
