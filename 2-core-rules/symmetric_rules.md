---
title: XGBoost多空对称规则 - 中心文档
version: 1.0.0
author: AI_Generated
date: 2026-01-25
priority: P0 (核心规范)
applies_to:
  - XGBoost模型训练
  - 金叉死叉策略
  - 因子工程
  - 向量化回测
---

# XGBoost多空对称规则 - 中心文档

> **⚠️ 强制约束**: 所有使用XGBoost的策略必须遵守本文档的对称规则

---

## 📋 目录

1. [核心理念](#核心理念)
2. [对称规则分类](#对称规则分类)
3. [完整对称特征表](#完整对称特征表)
4. [命名规范](#命名规范)
5. [代码示例](#代码示例)
6. [常见误区](#常见误区)
7. [实现检查清单](#实现检查清单)

---

## 核心理念

### 为什么需要多空对称？

**问题**: XGBoost是树模型，无法自动学习"多空对称"关系

**示例**:
```python
# ❌ 错误：只给多头特征
features = ['RSI > 75', 'MACD > 0', 'DKX > MADKX']
# 问题：模型不知道RSI < 25对应做空

# ✅ 正确：多空对称特征
features = [
    'rsi_long_flag',    'rsi_short_flag',     # RSI对称
    'macd_long_flag',   'macd_short_flag',    # MACD对称
    'dkx_long_flag',    'dkx_short_flag'      # DKX对称
]
```

### 趋势跟踪 vs 反转策略

**⚠️ 重要**: 本skill采用**趋势跟踪策略**（顺势而为）

| 指标 | 趋势跟踪策略（本skill） | 反转策略（不采用） |
|------|----------------------|------------------|
| **RSI** | RSI > 75 → 做多（强势延续） | RSI > 75 → 做空（超买反转） |
| | RSI < 25 → 做空（弱势延续） | RSI < 25 → 做多（超卖反转） |
| **MACD** | DIFF > DEA → 做多（金叉） | DIFF > DEA → 等待回调做空 |
| | DIFF < DEA → 做空（死叉） | DIFF < DEA → 等待反弹做多 |
| **DKX** | DKX > MADKX → 做多（多头市场） | DKX > MADKX → 等待高位做空 |
| | DKX < MADKX → 做空（空头市场） | DKX < MADKX → 等待低位做多 |

**核心逻辑**:
- 高位信号 → 强势，继续做多（不是反转做空）
- 低位信号 → 弱势，继续做空（不是反转做多）
- 金叉信号 → 上涨开始，做多（不是等待回调）
- 死叉信号 → 下跌开始，做空（不是等待反弹）

---

## 对称规则分类

### 1. 阈值类对称（高低位判断）

**规则**: `值 > 高阈值H` 必须配对 `值 < (100 - H)` 或 `值 < 低阈值L`

**应用指标**: RSI、SKDJ、CCI、WILLR

**示例**:
```python
# RSI 对称（配置: rsi_high_level = 75）
rsi_high = 75
rsi_low = 100 - 75 = 25  # 自动对称

rsi_long_flag = (RSI > 75)   # 多头：超买区域（趋势跟踪）
rsi_short_flag = (RSI < 25)  # 空头：超卖区域（趋势跟踪）
```

### 2. 比较类对称（金叉死叉）

**规则**: `A > B` 必须配对 `A < B`

**应用指标**: MACD、DKX、DMA、KDJ、AROON、均线

**示例**:
```python
# MACD 对称
macd_cross = DIFF - DEA

macd_long_flag = (DIFF > DEA)   # 多头：金叉
macd_short_flag = (DIFF < DEA)  # 空头：死叉

# DKX 对称
dkx_cross = DKX - MADKX

dkx_long_flag = (DKX > MADKX)   # 多头：金叉
dkx_short_flag = (DKX < MADKX)  # 空头：死叉
```

### 3. 通道类对称（突破方向）

**规则**: 上轨突破 必须配对 下轨突破

**应用指标**: Bollinger、Keltner、Donchian

**示例**:
```python
# 布林带对称
bb_long_flag = (close > BB_upper)   # 多头：突破上轨
bb_short_flag = (close < BB_lower)  # 空头：突破下轨
```

### 4. 动量类对称（正负动量）

**规则**: 正动量 必须配对 负动量

**应用指标**: MOM、ROC、HMA斜率

**示例**:
```python
# 动量对称
mom = close - close.shift(10)

mom_long_flag = (mom > 0)   # 多头：正动量
mom_short_flag = (mom < 0)  # 空头：负动量
```

### 5. 分位类对称（高低分位）

**规则**: 高分位 必须配对 低分位

**应用指标**: ATR分位、价格分位、成交量分位

**示例**:
```python
# ATR分位对称
atr_percentile = ATR当前值 / rolling_max(ATR, 120)

atr_long_flag = (atr_percentile > 0.8)   # 多头：高波动
atr_short_flag = (atr_percentile < 0.2)  # 空头：低波动
```

---

## 完整对称特征表

### A. 趋势类对称特征

| 指标 | 多头标志 (long_flag) | 空头标志 (short_flag) | 多头强度 (long_strength) | 空头强度 (short_strength) |
|------|---------------------|---------------------|----------------------|----------------------|
| **DKX** | DKX > MADKX | DKX < MADKX | (DKX - MADKX) / 100 | (MADKX - DKX) / 100 |
| **DMA** | DMA > AMA | DMA < AMA | (DMA - AMA) / close | (AMA - DMA) / close |
| **MACD** | DIFF > DEA | DIFF < DEA | (DIFF - DEA) / close | (DEA - DIFF) / close |
| **KDJ** | K > D | K < D | (K - D) / 100 | (D - K) / 100 |
| **AROON** | UP > DOWN | UP < DOWN | (UP - DOWN) / 100 | (DOWN - UP) / 100 |
| **均线** | MA5 > MA20 | MA5 < MA20 | (MA5 - MA20) / close | (MA20 - MA5) / close |
| **RSI** | RSI > 75 | RSI < 25 | (RSI - 75) / 25 | (25 - RSI) / 25 |
| **SKDJ** | J > 80 | J < 20 | (J - 80) / 20 | (20 - J) / 20 |
| **DI** | +DI > -DI | +DI < -DI | (+DI - -DI) / 100 | (-DI - +DI) / 100 |
| **回归斜率** | slope > 0 | slope < 0 | slope / max(abs(slope)) | -slope / max(abs(slope)) |

### B. 通道类对称特征

| 指标 | 多头标志 | 空头标志 | 多头强度 | 空头强度 |
|------|---------|---------|---------|---------|
| **布林带** | close > upper | close < lower | (close - upper) / (upper - mid) | (lower - close) / (mid - lower) |
| **Keltner** | close > upper | close < lower | (close - upper) / ATR | (lower - close) / ATR |
| **Squeeze** | BB宽度 < KC宽度 且 突破 | BB宽度 < KC宽度 且 跌破 | - | - |

### C. 动量类对称特征

| 指标 | 多头标志 | 空头标志 | 多头强度 | 空头强度 |
|------|---------|---------|---------|---------|
| **MOM** | mom > 0 | mom < 0 | mom / close | -mom / close |
| **ROC** | roc > 0 | roc < 0 | roc / 100 | -roc / 100 |
| **HMA** | hma_slope > 0 | hma_slope < 0 | hma_slope / close | -hma_slope / close |

### D. 波动类对称特征

| 指标 | 多头标志 | 空头标志 | 说明 |
|------|---------|---------|------|
| **ATR分位** | atr_pct > 0.8 | atr_pct < 0.2 | 高波动做多，低波动做空 |
| **波动率Z-score** | vol_zscore > 2.0 | vol_zscore < -2.0 | 异常高波动/异常低波动 |

### E. 价量类对称特征

| 指标 | 多头标志 | 空头标志 | 多头强度 | 空头强度 |
|------|---------|---------|---------|---------|
| **OBV** | OBV > MA(OBV, 20) | OBV < MA(OBV, 20) | (OBV - MA) / MA | (MA - OBV) / MA |
| **价量分位** | pv_product_pct > 0.8 | pv_product_pct < 0.2 | - | - |
| **价量动量** | vol_weighted_mom > 0 | vol_weighted_mom < 0 | mom / close | -mom / close |
| **VWAP偏离** | close > VWAP | close < VWAP | (close - VWAP) / VWAP | (VWAP - close) / VWAP |

### F. 结构类对称特征

| 指标 | 多头标志 | 空头标志 | 多头强度 | 空头强度 |
|------|---------|---------|---------|---------|
| **body** | body > 0 | body < 0 | body / close | -body / close |
| **body_ratio** | body_ratio > 0.7 | body_ratio < 0.3 | (ratio - 0.7) / 0.3 | (0.3 - ratio) / 0.3 |
| **Fisher** | fisher > 0 | fisher < 0 | fisher / max(abs(fisher)) | -fisher / max(abs(fisher)) |

---

## 命名规范

### 强制命名规则

**所有对称特征必须使用以下4个后缀**:

```python
{indicator}_long_flag       # 多头标志（0/1二值）
{indicator}_short_flag      # 空头标志（0/1二值）
{indicator}_long_strength   # 多头强度（0-1归一化）
{indicator}_short_strength  # 空头强度（0-1归一化）
```

### 命名示例

```python
# ✅ 正确命名
'dkx_long_flag'           # DKX多头标志
'dkx_short_flag'          # DKX空头标志
'dkx_long_strength'       # DKX多头强度
'dkx_short_strength'      # DKX空头强度

'rsi_long_flag'           # RSI多头标志
'rsi_short_flag'          # RSI空头标志

# ❌ 错误命名
'dkx_buy_signal'          # 不符合规范
'dkx_sell_signal'         # 不符合规范
'rsi_overbought'          # 不符合规范
'rsi_oversold'            # 不符合规范
```

---

## 代码示例

### 示例1: RSI对称特征（阈值类）

```python
def calc_rsi_symmetric(close, rsi_high_level=75):
    """
    计算RSI对称特征

    ⚠️ 策略类型：趋势跟踪
    - RSI > 75 → 做多（强势延续）
    - RSI < 25 → 做空（弱势延续）

    参数:
        close: 收盘价序列
        rsi_high_level: 高位阈值（默认75），低位自动对称为100-75=25

    返回:
        DataFrame with 4 columns: long_flag, short_flag, long_strength, short_strength

    参考: 2-core-rules/symmetric_rules.md
    """
    import talib
    import numpy as np
    import pandas as pd

    # 计算RSI
    rsi = talib.RSI(close, timeperiod=14)

    # 对称阈值
    rsi_low_level = 100 - rsi_high_level  # 75 → 25

    # 避免除零
    long_den = max(1e-8, 100 - rsi_high_level)  # 25
    short_den = max(1e-8, rsi_low_level)         # 25

    return pd.DataFrame({
        # 多头特征
        'rsi_long_flag': (rsi > rsi_high_level).astype(int),  # RSI > 75
        'rsi_long_strength': np.maximum(0, rsi - rsi_high_level) / long_den,

        # 空头特征（对称）
        'rsi_short_flag': (rsi < rsi_low_level).astype(int),  # RSI < 25
        'rsi_short_strength': np.maximum(0, rsi_low_level - rsi) / short_den
    })
```

### 示例2: MACD对称特征（比较类）

```python
def calc_macd_symmetric(close):
    """
    计算MACD对称特征

    ⚠️ 策略类型：趋势跟踪
    - DIFF > DEA → 做多（金叉）
    - DIFF < DEA → 做空（死叉）

    参数:
        close: 收盘价序列

    返回:
        DataFrame with 4 columns: long_flag, short_flag, long_strength, short_strength

    参考: 2-core-rules/symmetric_rules.md
    """
    import talib
    import numpy as np
    import pandas as pd

    # 计算MACD
    macd, signal, hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)

    # 金叉死叉差值
    macd_cross = macd - signal  # DIFF - DEA

    return pd.DataFrame({
        # 多头特征
        'macd_long_flag': (macd_cross > 0).astype(int),  # DIFF > DEA (金叉)
        'macd_long_strength': np.maximum(0, macd_cross) / (close + 1e-8),

        # 空头特征（对称）
        'macd_short_flag': (macd_cross < 0).astype(int),  # DIFF < DEA (死叉)
        'macd_short_strength': np.maximum(0, -macd_cross) / (close + 1e-8)
    })
```

### 示例3: DKX对称特征（比较类）

```python
def calc_dkx_symmetric(high, low, close, open_p, n=12, m=5):
    """
    计算DKX对称特征

    ⚠️ 策略类型：趋势跟踪
    - DKX > MADKX → 做多（金叉，多头市场）
    - DKX < MADKX → 做空（死叉，空头市场）

    参数:
        high, low, close, open_p: OHLC数据
        n: DKX周期（默认12）
        m: MADKX平滑周期（默认5）

    返回:
        DataFrame with 4 columns: long_flag, short_flag, long_strength, short_strength

    参考: 2-core-rules/symmetric_rules.md
    """
    import talib
    import numpy as np
    import pandas as pd

    # 计算DKX
    mid = (3 * close + low + open_p + high) / 6
    mid_series = pd.Series(mid)
    mid_ref = mid_series.shift(n).fillna(mid_series).values
    dkx = np.where(mid > 0, (mid - mid_ref) / mid * 100, 0.0)

    # 计算MADKX
    madkx = talib.SMA(dkx, m)

    # 金叉死叉差值
    dkx_cross = dkx - madkx

    # 归一化分母
    cross_norm = np.maximum(1e-8, np.abs(dkx_cross).max())

    return pd.DataFrame({
        # 多头特征
        'dkx_long_flag': (dkx_cross > 0).astype(int),  # DKX > MADKX (金叉)
        'dkx_long_strength': np.maximum(0, dkx_cross) / cross_norm,

        # 空头特征（对称）
        'dkx_short_flag': (dkx_cross < 0).astype(int),  # DKX < MADKX (死叉)
        'dkx_short_strength': np.maximum(0, -dkx_cross) / cross_norm
    })
```

### 示例4: 布林带对称特征（通道类）

```python
def calc_bollinger_symmetric(close, period=20, dev=2.0):
    """
    计算布林带对称特征

    ⚠️ 策略类型：趋势跟踪
    - close > upper → 做多（突破上轨）
    - close < lower → 做空（突破下轨）

    参数:
        close: 收盘价序列
        period: 布林带周期（默认20）
        dev: 标准差倍数（默认2.0）

    返回:
        DataFrame with 4 columns: long_flag, short_flag, long_strength, short_strength

    参考: 2-core-rules/symmetric_rules.md
    """
    import talib
    import numpy as np
    import pandas as pd

    # 计算布林带
    upper, middle, lower = talib.BBANDS(close, timeperiod=period, nbdevup=dev, nbdevdn=dev)

    return pd.DataFrame({
        # 多头特征
        'bb_long_flag': (close > upper).astype(int),  # 突破上轨
        'bb_long_strength': np.maximum(0, close - upper) / (upper - middle + 1e-8),

        # 空头特征（对称）
        'bb_short_flag': (close < lower).astype(int),  # 突破下轨
        'bb_short_strength': np.maximum(0, lower - close) / (middle - lower + 1e-8)
    })
```

---

## 常见误区

### ❌ 误区1: RSI超买做空 vs ✅ RSI超买做多

**错误理解**（反转策略）:
```python
# ❌ 错误：认为RSI > 75应该做空
rsi_short_flag = (rsi > 75)  # 超买反转做空
rsi_long_flag = (rsi < 25)   # 超卖反转做多
```

**正确理解**（趋势跟踪策略，本skill采用）:
```python
# ✅ 正确：RSI > 75做多（强势延续）
rsi_long_flag = (rsi > 75)   # 超买区域，趋势强劲，做多
rsi_short_flag = (rsi < 25)  # 超卖区域，趋势疲弱，做空
```

**原因说明**:
- **期货市场特性**: 趋势一旦形成，往往会延续（惯性）
- **RSI > 75**: 说明上涨动能强劲，应该顺势做多，而不是逆势做空
- **RSI < 25**: 说明下跌动能强劲，应该顺势做空，而不是逆势做多

**何时使用反转策略**:
- 震荡市场（无明显趋势）
- 超短线日内交易
- **注意**: 反转策略不在本skill范围内

### ❌ 误区2: MACD金叉等待回调 vs ✅ MACD金叉立即做多

**错误理解**:
```python
# ❌ 错误：MACD金叉后等待回调再做多
if macd_cross > 0:
    wait_for_pullback()  # 等待回调
```

**正确理解**:
```python
# ✅ 正确：MACD金叉立即做多
macd_long_flag = (macd_cross > 0)  # 金叉出现，立即做多
```

**原因说明**:
- **向量化回测**: 需要即时信号，无法"等待回调"
- **趋势跟踪**: 金叉本身就是入场信号，不是"观察信号"

### ❌ 误区3: 多空不对称 vs ✅ 严格对称

**错误示例**:
```python
# ❌ 错误：只有多头特征，缺少空头对称
features = [
    'dkx_long_flag',
    'macd_long_flag',
    'rsi_long_flag'
    # 缺少：dkx_short_flag, macd_short_flag, rsi_short_flag
]
```

**正确示例**:
```python
# ✅ 正确：多空严格对称
features = [
    'dkx_long_flag',    'dkx_short_flag',
    'macd_long_flag',   'macd_short_flag',
    'rsi_long_flag',    'rsi_short_flag'
]
```

### ❌ 误区4: 阈值不对称 vs ✅ 阈值对称

**错误示例**:
```python
# ❌ 错误：高位75，低位30（不对称）
rsi_long_flag = (rsi > 75)
rsi_short_flag = (rsi < 30)  # 30 ≠ 100 - 75
```

**正确示例**:
```python
# ✅ 正确：高位75，低位25（对称）
rsi_high = 75
rsi_low = 100 - 75  # 自动对称 = 25
rsi_long_flag = (rsi > 75)
rsi_short_flag = (rsi < 25)
```

---

## 实现检查清单

### 开发阶段

- [ ] **特征计算函数**
  - [ ] 每个指标都有 `calc_{indicator}_symmetric()` 函数
  - [ ] 函数返回4列: `long_flag`, `short_flag`, `long_strength`, `short_strength`
  - [ ] 函数注释中明确说明是趋势跟踪策略
  - [ ] 函数注释中引用本文档: `参考: 2-core-rules/symmetric_rules.md`

- [ ] **配置文件**
  - [ ] 阈值类指标只配置高位阈值（低位自动计算）
  - [ ] 配置文件注释中引用本文档

- [ ] **特征选择**
  - [ ] 使用 `select_features()` 函数时，确保long/short成对出现
  - [ ] 不允许单独选择 `long_flag` 而不选择 `short_flag`

### 训练阶段

- [ ] **训练前检查**
  - [ ] 打印所有特征名称，目视检查是否成对
  - [ ] 检查特征矩阵形状: 特征数应该是偶数（除了非对称辅助特征）

- [ ] **训练后检查（SHAP分析）**
  - [ ] 计算每对特征的SHAP重要性比值
  - [ ] 比值应在0.5-2.0之间（允许一定偏差）
  - [ ] 打印对称性检查报告

### SHAP对称性检查示例

```python
def check_feature_symmetry(shap_values, feature_names):
    """
    检查SHAP特征重要性的多空对称性

    参数:
        shap_values: SHAP值矩阵
        feature_names: 特征名称列表

    要求:
        long/short重要性比值应在0.5-2.0之间

    参考: 2-core-rules/symmetric_rules.md
    """
    import numpy as np

    # 计算每个特征的平均绝对SHAP值
    importance = np.abs(shap_values).mean(axis=0)
    importance_dict = dict(zip(feature_names, importance))

    # 找到所有对称特征对
    symmetric_pairs = []
    for fname in feature_names:
        if fname.endswith('_long_flag') or fname.endswith('_long_strength'):
            base = fname.replace('_long_flag', '').replace('_long_strength', '')

            # 查找对应的short特征
            for suffix in ['_flag', '_strength']:
                if fname.endswith(f'_long{suffix}'):
                    long_name = fname
                    short_name = f'{base}_short{suffix}'
                    if short_name in importance_dict:
                        symmetric_pairs.append((long_name, short_name))

    # 检查对称性
    print("⚖️ 多空对称性检查...")
    for long_name, short_name in symmetric_pairs:
        long_imp = importance_dict[long_name]
        short_imp = importance_dict[short_name]

        # 避免除零
        if short_imp > 1e-8:
            ratio = long_imp / short_imp
        else:
            ratio = 999.0

        # 判断是否对称
        if 0.5 <= ratio <= 2.0:
            status = "✅"
        else:
            status = "⚠️"

        # 提取指标名称
        indicator = long_name.replace('_long_flag', '').replace('_long_strength', '')

        print(f"  {status} {indicator:12s}: long={long_imp:.6f}, short={short_imp:.6f}, ratio={ratio:.2f}")

    print()
```

---

## 适用文档列表

以下文档必须遵守本对称规则：

### 核心规则
- ✅ `SKILL.md` - 引用本文档作为XGBoost规则详细说明
- ✅ `2-core-rules/vectorized_backtest_standard.md` - 向量化回测中的特征工程部分

### 训练脚本
- ✅ `temp/research/train_xgboost_scheme_c.py` - XGBoost方案C
- ✅ `temp/research/train_xgboost_golden_cross.py` - 金叉死叉主导策略
- ✅ 所有未来的XGBoost训练脚本

### 配置文件
- ✅ `temp/research/config_golden_cross.yaml` - 金叉死叉配置
- ✅ 所有未来的策略配置文件

### 使用文档
- ✅ `temp/research/README_GOLDEN_CROSS.md` - 金叉死叉使用说明
- ✅ `4-guides/multi-timeframe/03-factor-computation.md` - 因子计算库（引用对称规则）

### 新增策略
- ✅ 所有使用XGBoost的新策略必须遵守本规则

---

## 版本历史

### v1.0.0 (2026-01-25)
- ✅ 创建对称规则中心文档
- ✅ 整合所有对称特征定义
- ✅ 明确趋势跟踪策略定位
- ✅ 纠正常见误区（RSI做多/做空逻辑）
- ✅ 提供完整代码示例
- ✅ 建立SHAP对称性检查标准

---

**最后更新**: 2026-01-25
**维护者**: AI_Generated
**优先级**: P0 (核心规范，强制遵守)
