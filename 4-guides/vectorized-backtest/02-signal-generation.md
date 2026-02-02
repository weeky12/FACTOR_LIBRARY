# 信号生成方法

## 元数据

**拆分来源**: `向量化开发完整指南.md`
**版本**: v1.0
**创建日期**: 2026-01-23
**适用范围**: 向量化回测信号生成阶段
**内容说明**: 包含因子计算、因子清洗、信号合成、阈值判断

---

## 📋 目录

1. [因子计算](#因子计算)
2. [因子数据清洗](#因子数据清洗)
3. [信号生成](#信号生成)
4. [完整示例](#完整示例)

---

## 因子计算

### ⚠️ 完整因子库（强制引用）

**因子计算权威文档**: `4-guides/multi-timeframe/03-factor-computation.md`（已自动加载）

**因子总览**（244个/周期，732列/三周期）:
- 基础因子：A-I类（84个）
- 高级因子：J-L类（160个）
- 核心指标：DKX/MADKX、SKDJ、MACD、RSI、ATR
- 市场状态：趋势/震荡/突破识别
- K线形态：80+形态识别

**默认策略**: 使用全部732列因子（避免信息丢失）

**完整因子计算代码**: 参考 `03-factor-computation.md`（包含全部244个因子的完整实现）

---

### 简化示例（仅供理解）

以下示例仅用于说明因子计算流程，实际使用请参考完整因子库：

```python
import talib
import pandas as pd

# 示例：计算单个因子（实际应使用完整因子库）
# RSI示例
rsi_14_1m = talib.RSI(df_multi['close'].values, timeperiod=14)

# ⚠️ 完整732列因子计算，请使用:
# from factor_computation import calculate_all_factors
# df_factors = calculate_all_factors(df_multi)
#
# 详见: 4-guides/multi-timeframe/03-factor-computation.md

print(f"因子计算完成: {df_factors.shape}")  # 输出: (N, 732)
```

---

## 因子数据清洗

### 移除无效列

```python
# 移除全NaN列
df_factors = df_factors.dropna(axis=1, how='all')

# 移除常数列
variances = df_factors.var()
df_factors = df_factors.loc[:, variances > 1e-10]

print(f"✅ 移除无效列后: {df_factors.shape}")
```

### 处理异常值

```python
# 处理无穷值
df_factors = df_factors.replace([np.inf, -np.inf], np.nan)

# 前向填充
df_factors = df_factors.fillna(method='ffill').fillna(method='bfill').fillna(0)

print(f"✅ 异常值处理完成")
```

### 异常值截断

```python
# 异常值处理（3 sigma截断）
for col in df_factors.columns:
    mean = df_factors[col].mean()
    std = df_factors[col].std()
    df_factors[col] = df_factors[col].clip(mean - 3*std, mean + 3*std)

print(f"✅ 异常值截断完成")
```

### 完整清洗函数

```python
def clean_factors(df_factors):
    """
    清洗因子数据

    参数:
        df_factors (pd.DataFrame): 原始因子数据

    返回:
        pd.DataFrame: 清洗后的因子数据
    """
    print(f"原始因子: {df_factors.shape}")

    # 1. 移除全NaN列
    df_factors = df_factors.dropna(axis=1, how='all')

    # 2. 移除常数列
    variances = df_factors.var()
    df_factors = df_factors.loc[:, variances > 1e-10]

    # 3. 处理无穷值
    df_factors = df_factors.replace([np.inf, -np.inf], np.nan)

    # 4. 前向填充
    df_factors = df_factors.fillna(method='ffill').fillna(method='bfill').fillna(0)

    # 5. 异常值截断（3 sigma）
    for col in df_factors.columns:
        mean = df_factors[col].mean()
        std = df_factors[col].std()
        df_factors[col] = df_factors[col].clip(mean - 3*std, mean + 3*std)

    print(f"清洗后因子: {df_factors.shape}")
    return df_factors

# 使用示例
df_factors = clean_factors(df_factors)
```

### 保存因子数据

```python
# 保存到Parquet文件（高效压缩）
output_path = '/home/mingrui/data/FG00_factors_2023_2025.parquet'
df_factors.to_parquet(output_path, compression='snappy')

print(f"✅ 因子数据已保存到: {output_path}")
```

---

## 信号生成

### 简单信号生成

**单因子信号**:
```python
# 示例: RSI策略
# 做多信号: RSI < 30
# 做空信号: RSI > 70

long_signals = df_factors['rsi_14_1m'] < 30
short_signals = df_factors['rsi_14_1m'] > 70

signals = np.zeros(len(df_factors), dtype=np.int8)
signals[long_signals] = 1
signals[short_signals] = -1

print(f"✅ 信号生成完成: 做多={np.sum(signals==1)}, 做空={np.sum(signals==-1)}")
```

### 多因子组合信号

**因子加权组合**:
```python
# 示例: 多因子组合信号
# 假设已训练好因子权重（从GA优化或机器学习模型获得）

factor_names = ['rsi_14_1m', 'macd_hist_1m', 'bb_position_1m']
factor_weights = np.array([0.3, 0.4, 0.3])  # 从优化结果获得

# 向量化计算信号分数（矩阵乘法）
signal_scores = df_factors[factor_names].values @ factor_weights

# 向量化生成信号（无循环）
entry_threshold = 0.002
long_signals = signal_scores > entry_threshold
short_signals = signal_scores < -entry_threshold

signals = np.zeros(len(df_factors), dtype=np.int8)
signals[long_signals] = 1
signals[short_signals] = -1

print(f"✅ 信号生成完成: 做多={np.sum(signals==1)}, 做空={np.sum(signals==-1)}")
```

### 因子标准化

**标准化后组合**:
```python
from sklearn.preprocessing import StandardScaler

# 标准化因子
scaler = StandardScaler()
factors_scaled = scaler.fit_transform(df_factors[factor_names].values)

# 计算信号分数
signal_scores = factors_scaled @ factor_weights

# 生成信号
entry_threshold = 0.5  # 标准化后的阈值
long_signals = signal_scores > entry_threshold
short_signals = signal_scores < -entry_threshold

signals = np.zeros(len(df_factors), dtype=np.int8)
signals[long_signals] = 1
signals[short_signals] = -1

print(f"✅ 信号生成完成: 做多={np.sum(signals==1)}, 做空={np.sum(signals==-1)}")
```

### 信号生成函数

```python
def generate_signals(df_factors, factor_names, factor_weights, entry_threshold,
                     use_standardization=True):
    """
    生成交易信号（向量化）

    参数:
        df_factors (pd.DataFrame): 因子数据
        factor_names (list): 使用的因子名称列表
        factor_weights (np.ndarray): 因子权重数组
        entry_threshold (float): 入场阈值
        use_standardization (bool): 是否使用标准化

    返回:
        np.ndarray: 信号数组 (1=做多, -1=做空, 0=空仓)
    """
    # 提取因子矩阵
    factor_matrix = df_factors[factor_names].values

    # 标准化（可选）
    if use_standardization:
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        factor_matrix = scaler.fit_transform(factor_matrix)

    # 计算信号分数（向量化，矩阵乘法）
    signal_scores = factor_matrix @ factor_weights

    # 生成信号（向量化，无循环）
    signals = np.zeros(len(df_factors), dtype=np.int8)
    signals[signal_scores > entry_threshold] = 1
    signals[signal_scores < -entry_threshold] = -1

    # 统计
    long_count = np.sum(signals == 1)
    short_count = np.sum(signals == -1)

    print(f"✅ 信号生成完成:")
    print(f"   做多信号: {long_count} ({long_count/len(signals):.2%})")
    print(f"   做空信号: {short_count} ({short_count/len(signals):.2%})")
    print(f"   空仓: {len(signals) - long_count - short_count} ({(len(signals) - long_count - short_count)/len(signals):.2%})")

    return signals

# 使用示例
factor_names = ['rsi_14_1m', 'macd_hist_1m', 'bb_position_1m']
factor_weights = np.array([0.3, 0.4, 0.3])
entry_threshold = 0.5

signals = generate_signals(df_factors, factor_names, factor_weights,
                          entry_threshold, use_standardization=True)
```

---

## 完整示例

**因子计算和信号生成完整流程**:
```python
"""
因子计算和信号生成完整流程
保存为: research/signal_generation.py
"""

import pandas as pd
import numpy as np
import talib
from sklearn.preprocessing import StandardScaler

def compute_factors_and_signals(df_multi, factor_names, factor_weights, entry_threshold):
    """
    完整的因子计算和信号生成流程

    参数:
        df_multi (pd.DataFrame): 多周期数据
        factor_names (list): 使用的因子名称列表
        factor_weights (np.ndarray): 因子权重数组
        entry_threshold (float): 入场阈值

    返回:
        tuple: (df_factors, signals)
    """
    # 1. 计算因子
    print("[1/4] 计算因子...")
    factors = {}

    # RSI
    factors['rsi_14_1m'] = talib.RSI(df_multi['close_price'].values, timeperiod=14)

    # MACD
    macd, signal, hist = talib.MACD(df_multi['close_price'].values)
    factors['macd_hist_1m'] = hist

    # 布林带位置
    upper, middle, lower = talib.BBANDS(df_multi['close_price'].values)
    factors['bb_position_1m'] = (df_multi['close_price'].values - lower) / (upper - lower)

    df_factors = pd.DataFrame(factors, index=df_multi.index)
    print(f"   因子数量: {df_factors.shape[1]}")

    # 2. 清洗因子
    print("[2/4] 清洗因子...")
    df_factors = df_factors.dropna(axis=1, how='all')
    df_factors = df_factors.replace([np.inf, -np.inf], np.nan)
    df_factors = df_factors.fillna(method='ffill').fillna(method='bfill').fillna(0)
    print(f"   清洗后: {df_factors.shape[1]} 列")

    # 3. 标准化
    print("[3/4] 标准化因子...")
    scaler = StandardScaler()
    factor_matrix = scaler.fit_transform(df_factors[factor_names].values)

    # 4. 生成信号
    print("[4/4] 生成信号...")
    signal_scores = factor_matrix @ factor_weights

    signals = np.zeros(len(df_factors), dtype=np.int8)
    signals[signal_scores > entry_threshold] = 1
    signals[signal_scores < -entry_threshold] = -1

    print(f"   做多信号: {np.sum(signals==1)}")
    print(f"   做空信号: {np.sum(signals==-1)}")

    return df_factors, signals

# 使用示例
if __name__ == '__main__':
    # 加载多周期数据
    df_multi = pd.read_parquet('/home/mingrui/data/FG00_multi_period_2023_2025.parquet')

    # 定义因子和权重
    factor_names = ['rsi_14_1m', 'macd_hist_1m', 'bb_position_1m']
    factor_weights = np.array([0.3, 0.4, 0.3])
    entry_threshold = 0.5

    # 执行
    df_factors, signals = compute_factors_and_signals(
        df_multi, factor_names, factor_weights, entry_threshold
    )

    # 保存
    df_factors.to_parquet('/home/mingrui/data/FG00_factors.parquet')
    np.save('/home/mingrui/data/FG00_signals.npy', signals)

    print(f"\n✅ 完成")
```

---

## 参考文档

- **`c初步向量化数据功能.md`** - 完整因子计算列表（732列）
- **`数据挖掘工作流.md`** - 因子计算和特征工程
- **`vectorized_backtest_standard.md`** - 向量化回测标准规则

---

## 注意事项

1. **向量化计算**: 必须使用NumPy/Pandas向量化操作，禁止使用Python循环
2. **因子数量**: 默认使用全部732列因子，不进行筛选
3. **因子清洗**: 必须处理NaN、Inf、常数列、异常值
4. **信号阈值**: 入场阈值需要通过优化获得，不能随意设置
5. **标准化**: 多因子组合建议使用标准化，确保因子量纲一致

---

**文档结束**
