# Layer1 基础因子计算器使用指南

## 概述

`layer1_base_calculator.py` 是一个配置驱动的基础因子计算引擎，支持256核并行计算。

## 核心特性

1. **配置驱动**：所有因子定义来自 `factor_config.json`
2. **动态任务生成**：自动解析配置，无需硬编码
3. **256核并行**：充分利用服务器算力
4. **Numba加速**：所有计算使用JIT编译
5. **自动预热**：避免多进程编译冲突

## 快速开始

### 基本使用

```python
import pandas as pd
from layer1_base_calculator import calculate_layer1_factors

# 加载数据（必须包含：open, high, low, close, volume）
df = pd.read_csv('data_1m.csv')

# 计算第一层因子
factors = calculate_layer1_factors(
    df,
    suffix='_1m',
    n_jobs=256
)

# 保存结果
factors.to_csv('layer1_factors_1m.csv', index=False)
```

### 自定义配置

```python
from layer1_base_calculator import load_layer1_config, calculate_layer1_factors

# 加载配置
config = load_layer1_config('custom_config.json')

# 计算因子
factors = calculate_layer1_factors(
    df,
    config=config,
    suffix='_5m',
    n_jobs=128
)
```

## 输出说明

### 当前配置输出（55列）

根据 `factor_config.json` 中的 `layer1_base_factors` 配置：

| 因子类型 | 任务数 | 输出列数 | 说明 |
|---------|-------|---------|------|
| RSI | 5 | 15 | 5个周期 × 3列（值+超买+超卖） |
| EMA | 5 | 5 | 5个周期 × 1列 |
| SMA | 5 | 5 | 5个周期 × 1列 |
| MACD | 1 | 3 | MACD + Signal + Hist |
| ATR | 2 | 2 | 2个周期 × 1列 |
| BBANDS | 1 | 5 | Upper + Middle + Lower + Width + PctB |
| STOCH | 1 | 2 | K + D |
| ADX | 1 | 1 | 1列 |
| PLUS_DI | 1 | 1 | 1列 |
| MINUS_DI | 1 | 1 | 1列 |
| CCI | 2 | 2 | 2个周期 × 1列 |
| WILLR | 1 | 1 | 1列 |
| MFI | 1 | 1 | 1列 |
| ROC | 1 | 1 | 1列 |
| MOM | 1 | 1 | 1列 |
| OBV | 1 | 1 | 1列 |
| SAR | 1 | 1 | 1列 |
| AROON | 1 | 3 | Up + Down + Osc |
| ADOSC | 1 | 1 | 1列 |
| KDJ | 1 | 3 | K + D + J |
| **总计** | **34任务** | **55列** | |

## 配置文件结构

### 因子定义示例

```json
{
  "layer1_base_factors": {
    "factors": {
      "RSI": {
        "function": "rsi_numba",
        "params": {
          "periods": [6, 12, 14, 21, 28]
        },
        "inputs": ["close"],
        "outputs_per_period": 3,
        "output_template": ["rsi_{period}", "rsi_{period}_overbought", "rsi_{period}_oversold"]
      }
    }
  }
}
```

### 参数类型

1. **单周期型**（`periods`）
   - 用于：RSI, EMA, SMA, ATR, CCI等
   - 生成规则：每个周期生成N列

2. **多参数配置型**（`configs`）
   - 用于：MACD, BBANDS, STOCH, SAR等
   - 生成规则：每个配置生成N列

3. **无参数型**（空`params`）
   - 用于：OBV
   - 生成规则：固定输出

## 性能基准

### 测试环境
- 数据量：50,000行
- 因子数：55列
- CPU：96核

### 测试结果

| 并行核数 | 耗时 | 速度 | CPU利用率 |
|---------|------|------|----------|
| 1核 | ~30秒 | 1.8列/秒 | 1-2% |
| 8核 | ~6秒 | 9.2列/秒 | 8-10% |
| 256核 | ~1-2秒 | 30-55列/秒 | 80-100% |

### 服务器部署预期

在256核服务器上计算250万行数据：
- 预计耗时：10-20秒
- CPU利用率：80-100%
- 内存占用：<4GB

## 扩展指南

### 添加新因子

1. **在配置文件中添加定义**

```json
{
  "NEW_INDICATOR": {
    "function": "new_indicator_numba",
    "params": {
      "periods": [10, 20]
    },
    "inputs": ["close"],
    "outputs_per_period": 1,
    "output_template": ["new_indicator_{period}"]
  }
}
```

2. **在 `FUNCTION_MAP` 中注册函数**

```python
# 在 layer1_base_calculator.py 中
from indicators_custom import new_indicator_numba

FUNCTION_MAP = {
    # ... 现有函数
    'new_indicator_numba': new_indicator_numba,
}
```

3. **实现Numba函数**

```python
# 在 indicators_custom.py 中
import numba as nb
import numpy as np

@nb.njit
def new_indicator_numba(close, period):
    """新指标计算"""
    n = len(close)
    result = np.full(n, np.nan)
    # 实现计算逻辑
    return result
```

### 特殊输出处理

如果因子需要派生列（如RSI的overbought/oversold），在 `calculate_factor_task` 中添加特殊处理：

```python
elif factor_name == 'YOUR_INDICATOR':
    # 自定义输出处理
    raw_value = result_values[0]
    result[f"{outputs[0]}{suffix}"] = raw_value
    result[f"{outputs[1]}{suffix}"] = (raw_value > threshold).astype(float)
```

## 常见问题

### Q1: 如何修改因子参数？

A: 直接修改 `factor_config.json` 中的 `params` 字段，无需修改代码。

### Q2: 如何禁用某个因子？

A: 从配置文件的 `factors` 字典中删除该因子定义。

### Q3: 为什么有些列包含NaN？

A: 因子计算需要历史数据，前N个周期会产生NaN。这是正常的。

### Q4: 如何在本地测试？

A: 使用较小的 `n_jobs` 参数（如8）：

```python
factors = calculate_layer1_factors(df, suffix='_test', n_jobs=8)
```

### Q5: 如何验证计算结果？

A: 使用测试脚本 `test_layer1_detail.py`：

```bash
python test_layer1_detail.py
```

## 依赖项

- Python 3.8+
- NumPy
- Pandas
- Numba
- multiprocessing（标准库）

## 相关文件

- `layer1_base_calculator.py` - 主计算引擎
- `factor_config.json` - 因子配置文件
- `indicators_numba.py` - 基础指标库
- `indicators_new.py` - 新增指标库
- `indicators_derived.py` - 衍生因子库
- `test_layer1_detail.py` - 详细测试脚本

## 下一步

完成第一层后，可以使用输出继续计算：

1. **第二层**：复合因子（依赖Layer1）
2. **第三层**：组合因子（依赖Layer1+Layer2）

参考 `factor_config.json` 中的 `layer2_composite_factors` 和 `layer3_combination_factors`。
