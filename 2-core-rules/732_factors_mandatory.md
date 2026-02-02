---
title: 594列因子强制规则 - 多周期因子挖掘标准（P0优先级版本）
version: 2.0.1
date: 2026-01-28
priority: P0 (最高优先级)
enforcement: MANDATORY (强制执行)
changelog: |
  v2.0 - 删除L类K线形态(252个)，新增P0优先级因子(90个)
  v2.0.1 - P类新增强制信号组合（DKX&KDJ，6列），594列总计
---

# 🚨 594列因子强制规则 - P0优先级因子体系 🚨

## ⚠️ 本规则适用于所有因子挖掘任务

**触发条件**：
- 用户要求"因子挖掘"、"XGBoost训练"、"多周期因子"
- 用户要求"多周期数据"、"1m/5m/15m"
- 用户提到"FG00"、"RB00"等合约训练
- 用户要求"P0优先级因子"

**强制要求**：
- ✅ **必须实现594列因子**（实际586-606列，v2.0.1更新）
- ✅ **必须包含3个周期**（1分钟、5分钟、15分钟）
- ✅ **必须包含A-I、J、K、P类因子**（P0优先级）
- ✅ **必须包含P0信号组合**（DKX金叉&KDJ>80做多，DKX死叉&KDJ<20做空）
- ❌ **不得简化为240列、426列或其他任何简化版本**
- ⚠️ **已废弃L类K线形态因子**（CDL形态预测性差，已移除）

---

## 📊 594列因子标准构成（v2.0.1）

### **权威文档**

`4-guides/multi-timeframe/03-factor-computation.md` (待更新)
`temp/P0优先级因子设计.md` (P0因子完整定义)

**⚠️ 执行前必须完整读取或使用Explore agent探索此文档**

### **完整因子构成**

| 因子类别 | 单周期列数 | 3周期列数 | 说明 |
|---------|-----------|----------|------|
| **A-I类基础因子** | 80列 | 240列 | 基础技术指标 + TA-Lib扩展 |
| **J类因子交叉** | 56列 | 168列 | 多指标组合、交叉特征（含DMA扩展） |
| **K类市场状态** | 30列 | 90列 | 趋势/震荡/突破识别 |
| **P类P0优先级** | 32列 | 96列 | ⭐ DMA/MACD/DKX/sKDJ/AROON/CCI/ATR/RSI/STD + 信号组合 |
| **外部信号** | 7列 | 7列 | ZigZag + BS信号（可选） |
| **总计** | 198列 | 594列 | 实际生成586-606列（v2.0.1更新） |

**说明**：
- 单周期198列 × 3周期 = 594列（理论值，v2.0.1更新）
- v2.0.1变更：P类新增2个信号组合因子（做多/做空），增加6列
- 外部信号不重复计算 → 实际580-595列
- **v2.0重大变更**：删除L类K线形态（252个），新增P类P0优先级因子（96个）
- **v2.0.1更新**：P类新增强制信号组合（做多/做空组合，6列）

### **v2.0版本变更详情**

#### ❌ 删除内容（v1.0）
- **L类K线形态**：84个基础因子 × 3周期 = 252列
  - TA-Lib CDL形态61个（三只乌鸦、锤子线、吞没等）
  - 自定义形态23个（长上影线、陀螺线等）
  - **删除原因**：K线形态信号噪音大、预测性差、计算成本高

#### ✅ 新增内容（v2.0/v2.0.1）
- **P类P0优先级因子**：32个基础因子 × 3周期 = 96列（v2.0.1更新）
  - **P1-DMA趋势**（4个）：DMA>MADMA、金叉、死叉、强度
  - **P2-MACD背离**（4个）：高位背离、低位背离、背离强度
  - **P3-DKX趋势**（3个）：DKX>MADKX、金叉、死叉
  - **P4-sKDJ极值**（4个）：K>80、K<20、超买强度、超卖强度
  - **P5-AROON趋势**（2个）：UP>DOWN、趋势强度
  - **P6-CCI极值**（4个）：>300、<-300、穿越100/-100（10周期内）
  - **P7-ATR增强**（3个）：波动率异常、收缩、加速度
  - **P8-RSI增强**（3个）：多空强度、高位背离、低位背离
  - **P9-STD增强**（3个）：波动率状态、扩张、收缩
  - **P10-做多信号组合**（1个）⭐：DKX金叉 AND KDJ>80（趋势+动量双重确认）
  - **P11-做空信号组合**（1个）⭐：DKX死叉 AND KDJ<20（趋势+动量双重确认）
  - **新增理由**：高信号质量、强预测性、低噪音、可解释性强

### 🔒 P0因子强制信号组合规则（v2.0.1新增）

**目的**：提高信号质量，减少误判

#### 强制规则1：做多信号组合
```python
# 做多条件（必须同时满足）
long_signal = (
    (dkx > madkx) &                           # DKX金叉（趋势转多）
    (dkx > np.roll(madkx, 1)) &              # DKX上穿MADKX（金叉确认）
    (skdj_k > 80)                             # sKDJ的K值>80（动量强劲）
)
```

**逻辑说明**：
- **DKX金叉**：趋势由空转多，趋势确认
- **K>80**：动量已经很强，处于超买区，表明强势行情
- **组合意义**：趋势+动量双重确认，减少假突破

#### 强制规则2：做空信号组合
```python
# 做空条件（必须同时满足）
short_signal = (
    (dkx < madkx) &                           # DKX死叉（趋势转空）
    (dkx < np.roll(madkx, 1)) &              # DKX下穿MADKX（死叉确认）
    (skdj_k < 20)                             # sKDJ的K值<20（动量衰竭）
)
```

**逻辑说明**：
- **DKX死叉**：趋势由多转空，趋势确认
- **K<20**：动量已经很弱，处于超卖区，表明弱势行情
- **组合意义**：趋势+动量双重确认，减少假跌破

#### 实现要求

**在因子计算中必须生成这两个组合因子**：
```python
# 在calculate_p0_priority_factors()函数中添加
factors[f'p0_long_signal_combo_{suffix}'] = (
    (dkx > madkx) &
    (dkx > np.roll(madkx, 1)) &
    (slowk > 80)
).astype(float)

factors[f'p0_short_signal_combo_{suffix}'] = (
    (dkx < madkx) &
    (dkx < np.roll(madkx, 1)) &
    (slowk < 20)
).astype(float)
```

**验证要求**：
```python
# 在verify_594_factors()中添加检查
assert any('p0_long_signal_combo' in col for col in df_factors.columns), \
    "缺失P0做多信号组合因子"
assert any('p0_short_signal_combo' in col for col in df_factors.columns), \
    "缺失P0做空信号组合因子"
```

**注意事项**：
- ⚠️ 此规则为强制要求，不可省略
- ⚠️ 组合因子数量：2个基础 × 3周期 = 6列
- ⚠️ P类因子总数：30个 → 32个基础因子 × 3周期 = 96列
- ⚠️ 因子总数相应更新：588列 → 594列

---

## 🚫 禁止的简化行为

### ❌ 禁止1：只实现A-I类基础因子

```python
# ❌ 错误：只实现240列
def calculate_factors(df):
    # 只实现A-I类 × 3周期 = 240列
    return df_factors  # 492列缺失！
```

**问题**：
- 缺失J类因子交叉（168列）
- 缺失K类市场状态（90列）
- 缺失P类P0优先级因子（90列）
- **总计缺失348列，只达到41%完成度**

---

### ❌ 禁止2：只实现单周期或双周期

```python
# ❌ 错误：只实现1分钟周期
df_factors_1m = calculate_factors(df_1m, suffix='_1m')
# 缺少5m和15m → 缺失392列

# ❌ 错误：只实现2个周期
df_factors_1m = calculate_factors(df_1m, suffix='_1m')
df_factors_5m = calculate_factors(df_5m, suffix='_5m')
# 缺少15m → 缺失196列
```

**问题**：
- 多周期信息缺失
- 跨周期特征无法提取
- **模型性能严重受损**

---

### ❌ 禁止3：只实现TA-Lib指标，不实现自定义因子

```python
# ❌ 错误：只用TA-Lib
rsi = talib.RSI(close, 14)
macd = talib.MACD(close)
# 缺失自定义因子：bars_since_high/low、价格形态、K线形态等
```

**问题**：
- TA-Lib只覆盖约30%的因子
- 缺失重要的P0优先级因子（背离、极值、金叉死叉）
- 缺失交叉组合特征
- **信号质量不足**

---

### ❌ 禁止4：先实现简化版，声称"后续扩展"

```python
# ❌ 错误：分阶段实现
# TODO: 后续添加J-L类因子
# TODO: 后续添加5m/15m周期
```

**问题**：
- "后续"往往不会真正实现
- 用户期望得到完整版本
- **浪费时间和资源**

---

## ✅ 正确的实现方式

### ✅ 方式1：使用完整的因子计算函数（推荐）

```python
from factors_complete_594 import calculate_all_factors_multiperiod

# ✅ 正确：一次性计算所有594列因子（v2.0.1标准）
df_factors = calculate_all_factors_multiperiod(
    df_1m=df_1m,
    df_5m=df_5m,
    df_15m=df_15m
)

# 验证：确保因子数量正确
assert 580 <= df_factors.shape[1] <= 600, \
    f"因子数量错误：{df_factors.shape[1]}列，应为580-600列"

# 验证：确保包含所有类别
assert any('j_' in col for col in df_factors.columns), "缺失J类因子"
assert any('k_' in col for col in df_factors.columns), "缺失K类因子"
assert any('p0_' in col or 'dma_' in col or 'dkx_' in col for col in df_factors.columns), "缺失P类P0优先级因子"

print(f"✅ 因子计算完成：{df_factors.shape[1]}列")
```

---

### ✅ 方式2：分步实现，但必须包含所有类别

```python
# Step 1: 基础因子 A-I类（80列/周期）
df_base = calculate_base_factors_abcdefghi(df, suffix='_1m')

# Step 2: J类因子交叉（56列/周期）
df_j = calculate_j_class_factors(df, suffix='_1m')

# Step 3: K类市场状态（30列/周期）
df_k = calculate_k_class_factors(df, suffix='_1m')

# Step 4: P类P0优先级因子（32列/周期）⭐ v2.0.1更新
df_p = calculate_p0_priority_factors(df, suffix='_1m')

# Step 5: 合并单周期
df_1m_factors = pd.concat([df_base, df_j, df_k, df_p], axis=1)
assert df_1m_factors.shape[1] >= 196, "1m周期因子数量不足"

# Step 6: 重复Step 1-5计算5m和15m
df_5m_factors = ...  # 同样的步骤
df_15m_factors = ... # 同样的步骤

# Step 7: 合并多周期
df_factors = pd.concat([df_1m_factors, df_5m_factors, df_15m_factors], axis=1)
assert 580 <= df_factors.shape[1] <= 600, "多周期因子数量不正确"
```

---

## 🔍 强制验证机制

### 执行前验证（BEFORE）

```python
# ✅ 在写代码前，AI必须明确回答：
print("📋 因子实现计划检查（v2.0）：")
print("1. 是否包含A-I类基础因子？(80列/周期 × 3)")
print("2. 是否包含J类因子交叉？(56列/周期 × 3)")
print("3. 是否包含K类市场状态？(30列/周期 × 3)")
print("4. 是否包含P类P0优先级因子？(32列/周期 × 3) ⭐ v2.0.1")
print("5. 是否包含P0信号组合？(2个×3周期=6列) ⭐ v2.0.1强制")
print("6. 是否实现3个周期（1m/5m/15m）？")
print("7. 预计总列数：198×3 = 594列（586-606列范围内，v2.0.1标准）")
print("8. 已废弃：L类K线形态（252列）- v2.0删除")
```

---

### 执行中验证（DURING）

```python
# ✅ 每完成一个类别，必须验证
def calculate_j_class_factors(df, suffix=''):
    """J类因子交叉（56个）"""
    features = np.zeros((len(df), 56))
    # ... 实现代码

    # 验证
    assert features.shape[1] == 56, \
        f"J类因子数量错误：{features.shape[1]}，应为56"

    return pd.DataFrame(features,
                       columns=[f'j_factor_{i}{suffix}' for i in range(1, 57)])

def calculate_p0_priority_factors(df, suffix=''):
    """
    P类P0优先级因子（32个）⭐ v2.0.1更新

    包含11个子类：
    - P1: DMA趋势（4个）
    - P2: MACD背离（4个）
    - P3: DKX趋势（3个）
    - P4: sKDJ极值（4个）
    - P5: AROON趋势（2个）
    - P6: CCI极值（4个）
    - P7: ATR增强（3个）
    - P8: RSI增强（3个）
    - P9: STD增强（3个）
    - P10: 做多信号组合（1个）⭐ DKX金叉 AND KDJ>80
    - P11: 做空信号组合（1个）⭐ DKX死叉 AND KDJ<20

    v2.0.1变更：新增P10-P11强制信号组合（趋势+动量双重确认）

    参数:
        df: DataFrame with OHLCV
        suffix: 后缀（如'_1m'）
    """
    import talib
    import numpy as np
    import pandas as pd

    close = df['close'].values
    high = df['high'].values
    low = df['low'].values
    open_price = df['open'].values
    volume = df['volume'].values

    features = []
    feature_names = []

    # === P1: DMA趋势因子（4个）===
    # 计算DMA和MADMA
    ma_short = talib.SMA(close, timeperiod=10)
    ma_long = talib.SMA(close, timeperiod=50)
    dma = ma_short - ma_long
    madma = talib.SMA(dma, timeperiod=10)

    # P1.1: DMA多空状态
    dma_bullish = (dma > madma).astype(float)
    features.append(dma_bullish)
    feature_names.append(f'p0_dma_bullish{suffix}')

    # P1.2: DMA金叉
    dma_golden_cross = ((dma > madma) & (np.roll(dma, 1) <= np.roll(madma, 1))).astype(float)
    dma_golden_cross[0] = 0
    features.append(dma_golden_cross)
    feature_names.append(f'p0_dma_golden_cross{suffix}')

    # P1.3: DMA死叉
    dma_death_cross = ((dma < madma) & (np.roll(dma, 1) >= np.roll(madma, 1))).astype(float)
    dma_death_cross[0] = 0
    features.append(dma_death_cross)
    feature_names.append(f'p0_dma_death_cross{suffix}')

    # P1.4: DMA强度
    dma_strength = (dma - madma) / (close + 1e-6)
    features.append(dma_strength)
    feature_names.append(f'p0_dma_strength{suffix}')

    # === P2: MACD背离因子（4个）===
    macd, macd_signal, macd_hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)

    # P2.1: MACD高位背离
    price_new_high = (close == talib.MAX(close, 20)).astype(float)
    macd_divergence_high = (price_new_high & (macd_hist < np.roll(macd_hist, 1))).astype(float)
    macd_divergence_high[0] = 0
    features.append(macd_divergence_high)
    feature_names.append(f'p0_macd_divergence_high{suffix}')

    # P2.2: MACD低位背离
    price_new_low = (close == talib.MIN(close, 20)).astype(float)
    macd_divergence_low = (price_new_low & (macd_hist > np.roll(macd_hist, 1))).astype(float)
    macd_divergence_low[0] = 0
    features.append(macd_divergence_low)
    feature_names.append(f'p0_macd_divergence_low{suffix}')

    # P2.3: MACD背离强度（高位）
    price_change = (close - np.roll(close, 5)) / (np.roll(close, 5) + 1e-6)
    macd_change = (macd_hist - np.roll(macd_hist, 5)) / (np.abs(np.roll(macd_hist, 5)) + 1e-6)
    divergence_strength_high = price_change - macd_change
    divergence_strength_high[:5] = 0
    features.append(divergence_strength_high)
    feature_names.append(f'p0_macd_div_strength_high{suffix}')

    # P2.4: MACD背离强度（低位）
    divergence_strength_low = macd_change - price_change
    divergence_strength_low[:5] = 0
    features.append(divergence_strength_low)
    feature_names.append(f'p0_macd_div_strength_low{suffix}')

    # === P3: DKX趋势因子（3个）===
    # 计算DKX和MADKX
    dkx_short = talib.EMA(close, timeperiod=10)
    dkx_long = talib.EMA(close, timeperiod=50)
    dkx = dkx_short - dkx_long
    madkx = talib.EMA(dkx, timeperiod=10)

    # P3.1: DKX多空状态
    dkx_bullish = (dkx > madkx).astype(float)
    features.append(dkx_bullish)
    feature_names.append(f'p0_dkx_bullish{suffix}')

    # P3.2: DKX金叉
    dkx_golden_cross = ((dkx > madkx) & (np.roll(dkx, 1) <= np.roll(madkx, 1))).astype(float)
    dkx_golden_cross[0] = 0
    features.append(dkx_golden_cross)
    feature_names.append(f'p0_dkx_golden_cross{suffix}')

    # P3.3: DKX死叉
    dkx_death_cross = ((dkx < madkx) & (np.roll(dkx, 1) >= np.roll(madkx, 1))).astype(float)
    dkx_death_cross[0] = 0
    features.append(dkx_death_cross)
    feature_names.append(f'p0_dkx_death_cross{suffix}')

    # === P4: sKDJ极值因子（4个）===
    # 计算KDJ
    slowk, slowd = talib.STOCH(high, low, close, fastk_period=9, slowk_period=3, slowd_period=3)

    # P4.1: K超买（K>80）
    skdj_k_overbought = (slowk > 80).astype(float)
    features.append(skdj_k_overbought)
    feature_names.append(f'p0_skdj_k_overbought{suffix}')

    # P4.2: K超卖（K<20）
    skdj_k_oversold = (slowk < 20).astype(float)
    features.append(skdj_k_oversold)
    feature_names.append(f'p0_skdj_k_oversold{suffix}')

    # P4.3: K超买强度
    skdj_k_overbought_strength = np.clip((slowk - 80) / 20, 0, 1)
    features.append(skdj_k_overbought_strength)
    feature_names.append(f'p0_skdj_k_overbought_str{suffix}')

    # P4.4: K超卖强度
    skdj_k_oversold_strength = np.clip((20 - slowk) / 20, 0, 1)
    features.append(skdj_k_oversold_strength)
    feature_names.append(f'p0_skdj_k_oversold_str{suffix}')

    # === P5: AROON趋势因子（2个）===
    aroon_up, aroon_down = talib.AROON(high, low, timeperiod=14)

    # P5.1: AROON多空状态
    aroon_bullish = (aroon_up > aroon_down).astype(float)
    features.append(aroon_bullish)
    feature_names.append(f'p0_aroon_bullish{suffix}')

    # P5.2: AROON趋势强度
    aroon_strength = (aroon_up - aroon_down) / 100
    features.append(aroon_strength)
    feature_names.append(f'p0_aroon_strength{suffix}')

    # === P6: CCI极值因子（4个）===
    cci = talib.CCI(high, low, close, timeperiod=14)

    # P6.1: CCI极端超买（>300）
    cci_extreme_overbought = (cci > 300).astype(float)
    features.append(cci_extreme_overbought)
    feature_names.append(f'p0_cci_extreme_overbought{suffix}')

    # P6.2: CCI极端超卖（<-300）
    cci_extreme_oversold = (cci < -300).astype(float)
    features.append(cci_extreme_oversold)
    feature_names.append(f'p0_cci_extreme_oversold{suffix}')

    # P6.3: CCI上穿100（10周期内）
    cci_cross_100_up = ((cci > 100) & (np.roll(cci, 1) <= 100)).astype(float)
    cci_cross_100_up[0] = 0
    cci_cross_100_up_recent = pd.Series(cci_cross_100_up).rolling(10, min_periods=1).sum().values > 0
    features.append(cci_cross_100_up_recent.astype(float))
    feature_names.append(f'p0_cci_cross_100_up{suffix}')

    # P6.4: CCI下穿-100（10周期内）
    cci_cross_neg100_down = ((cci < -100) & (np.roll(cci, 1) >= -100)).astype(float)
    cci_cross_neg100_down[0] = 0
    cci_cross_neg100_down_recent = pd.Series(cci_cross_neg100_down).rolling(10, min_periods=1).sum().values > 0
    features.append(cci_cross_neg100_down_recent.astype(float))
    feature_names.append(f'p0_cci_cross_neg100_down{suffix}')

    # === P7: ATR波动率增强（3个）===
    atr = talib.ATR(high, low, close, timeperiod=14)
    atr_mean = talib.SMA(atr, timeperiod=20)

    # P7.1: ATR异常放大
    atr_spike = (atr > atr_mean * 1.5).astype(float)
    features.append(atr_spike)
    feature_names.append(f'p0_atr_spike{suffix}')

    # P7.2: ATR收缩
    atr_squeeze = (atr < atr_mean * 0.7).astype(float)
    features.append(atr_squeeze)
    feature_names.append(f'p0_atr_squeeze{suffix}')

    # P7.3: ATR加速度
    atr_acceleration = (atr - np.roll(atr, 1)) / (np.roll(atr, 1) + 1e-6)
    atr_acceleration[0] = 0
    features.append(atr_acceleration)
    feature_names.append(f'p0_atr_acceleration{suffix}')

    # === P8: RSI增强因子（3个）===
    rsi = talib.RSI(close, timeperiod=14)

    # P8.1: RSI多空强度
    rsi_strength = (rsi - 50) / 50
    features.append(rsi_strength)
    feature_names.append(f'p0_rsi_strength{suffix}')

    # P8.2: RSI高位背离
    rsi_divergence_high = (price_new_high & (rsi < np.roll(rsi, 1))).astype(float)
    rsi_divergence_high[0] = 0
    features.append(rsi_divergence_high)
    feature_names.append(f'p0_rsi_divergence_high{suffix}')

    # P8.3: RSI低位背离
    rsi_divergence_low = (price_new_low & (rsi > np.roll(rsi, 1))).astype(float)
    rsi_divergence_low[0] = 0
    features.append(rsi_divergence_low)
    feature_names.append(f'p0_rsi_divergence_low{suffix}')

    # === P9: STD波动率增强（3个）===
    std_20 = talib.STDDEV(close, timeperiod=20)
    std_mean = talib.SMA(std_20, timeperiod=10)

    # P9.1: 波动率扩张
    std_expansion = (std_20 > std_mean * 1.2).astype(float)
    features.append(std_expansion)
    feature_names.append(f'p0_std_expansion{suffix}')

    # P9.2: 波动率收缩
    std_contraction = (std_20 < std_mean * 0.8).astype(float)
    features.append(std_contraction)
    feature_names.append(f'p0_std_contraction{suffix}')

    # P9.3: 波动率regime（低/中/高）
    # 使用百分位数分桶
    std_percentile = pd.Series(std_20).rolling(100, min_periods=20).apply(
        lambda x: pd.Series(x).rank(pct=True).iloc[-1]
    ).values
    std_regime = np.where(std_percentile < 0.33, 0,
                         np.where(std_percentile < 0.67, 1, 2)).astype(float)
    features.append(std_regime)
    feature_names.append(f'p0_std_regime{suffix}')

    # === P10-P11: 强制信号组合（2个）⭐ v2.0.1新增 ===

    # 准备DKX和sKDJ数据
    # DKX计算
    dkx = (3*close + low + open + high) / 6.0
    madkx = talib.SMA(dkx, timeperiod=10)

    # sKDJ计算
    slowk, slowd = talib.STOCH(high, low, close,
                               fastk_period=9,
                               slowk_period=3,
                               slowk_matype=0,
                               slowd_period=3,
                               slowd_matype=0)

    # P10: 做多信号组合（DKX金叉 AND sKDJ的K>80）
    dkx_golden_cross = (dkx > madkx) & (dkx > np.roll(madkx, 1))
    kdj_overbought = (slowk > 80)
    long_signal_combo = (dkx_golden_cross & kdj_overbought).astype(float)
    features.append(long_signal_combo)
    feature_names.append(f'p0_long_signal_combo{suffix}')

    # P11: 做空信号组合（DKX死叉 AND sKDJ的K<20）
    dkx_death_cross = (dkx < madkx) & (dkx < np.roll(madkx, 1))
    kdj_oversold = (slowk < 20)
    short_signal_combo = (dkx_death_cross & kdj_oversold).astype(float)
    features.append(short_signal_combo)
    feature_names.append(f'p0_short_signal_combo{suffix}')

    # 验证（v2.0.1更新：30→32）
    assert len(features) == 32, \
        f"P0因子数量错误：{len(features)}，应为32（v2.0.1新增2个信号组合）"

    # 堆叠为DataFrame
    features_array = np.column_stack(features)

    return pd.DataFrame(features_array, columns=feature_names)
```

---

### 执行后验证（AFTER）

```python
# ✅ 完成后，必须输出验证报告
def verify_594_factors(df_factors):
    """验证594列因子是否完整（v2.0.1 - 含P0信号组合）

    v2.0.1变更：新增P0强制信号组合因子（6列），594列总计
    """

    print("\n" + "="*60)
    print("📊 594列因子验证报告（v2.0.1 P0优先级+信号组合版本）")
    print("="*60)

    # 1. 总列数检查
    total_cols = df_factors.shape[1]
    print(f"\n1. 总列数: {total_cols}")
    assert 586 <= total_cols <= 606, \
        f"❌ 因子数量错误！应为586-606列（v2.0.1标准594列），实际{total_cols}列"
    print(f"   ✅ 通过（586-606列范围内，v2.0.1标准）")

    # 2. 周期检查
    suffixes = ['_1m', '_5m', '_15m']
    for suffix in suffixes:
        cols = [c for c in df_factors.columns if suffix in c]
        print(f"\n2.{suffix} 周期: {len(cols)}列")
        assert len(cols) >= 190, \
            f"❌ {suffix}周期因子不足！应≥196列，实际{len(cols)}列"
        print(f"   ✅ 通过（≥190列）")

    # 3. 因子类别检查
    checks = {
        'A-I类基础因子': lambda c: any(x in c for x in ['rsi', 'macd', 'ema', 'atr', 'adx']),
        'J类因子交叉': lambda c: 'j_' in c or 'cross_' in c,
        'K类市场状态': lambda c: 'k_' in c or 'breakout_' in c,
        'P类P0优先级': lambda c: any(x in c for x in ['p0_', 'dma_', 'dkx_', 'divergence_', 'aroon_', 'cci_extreme']),
    }

    print("\n3. 因子类别检查:")
    for category, check_func in checks.items():
        matching_cols = [c for c in df_factors.columns if check_func(c)]
        print(f"   - {category}: {len(matching_cols)}列")
        assert len(matching_cols) > 0, \
            f"❌ 缺失{category}！"
        print(f"     ✅ 已包含")

    # 4. v2.0版本检查：确保L类已删除
    l_class_cols = [c for c in df_factors.columns if c.startswith('l_') or 'cdl' in c.lower()]
    print(f"\n4. 废弃检查:")
    print(f"   - L类K线形态: {len(l_class_cols)}列")
    if len(l_class_cols) > 0:
        print(f"     ⚠️ 警告：检测到废弃的L类因子，应删除！")
    else:
        print(f"     ✅ 已正确删除L类因子")

    # 5. v2.0.1版本检查：P0强制信号组合
    long_combo_cols = [c for c in df_factors.columns if 'p0_long_signal_combo' in c]
    short_combo_cols = [c for c in df_factors.columns if 'p0_short_signal_combo' in c]
    print(f"\n5. P0信号组合检查（v2.0.1强制要求）:")
    print(f"   - 做多信号组合: {len(long_combo_cols)}列（应为3列，对应3周期）")
    print(f"   - 做空信号组合: {len(short_combo_cols)}列（应为3列，对应3周期）")
    assert len(long_combo_cols) == 3, \
        f"❌ 缺失P0做多信号组合因子！应为3列，实际{len(long_combo_cols)}列"
    assert len(short_combo_cols) == 3, \
        f"❌ 缺失P0做空信号组合因子！应为3列，实际{len(short_combo_cols)}列"
    print(f"     ✅ P0信号组合因子完整")

    print("\n" + "="*60)
    print("✅ 594列因子验证通过！（v2.0.1 P0优先级+信号组合版本）")
    print("="*60 + "\n")

    return True

# 使用示例
verify_594_factors(df_factors)
```

---

## ⚠️ 常见错误及规避（XGBoost训练阶段）

### 🚨 错误1：DataFrame包含非数值列（datetime）- **重复高发错误**

**问题描述**：
在准备XGBoost训练数据时，直接将包含`datetime`列的DataFrame传入模型，导致训练失败。

**错误信息**：
```python
ValueError: DataFrame.dtypes for data must be int, float, bool or category.
When categorical type is supplied, DMatrix parameter `enable_categorical` must be set to `True`.
# 或
ValueError: could not convert string to float: '2023-01-01 09:30:00'
```

**根本原因**：
- XGBoost只接受数值类型（int/float）或类别类型（category）
- `datetime`列是时间戳类型，不能直接用于训练
- 即使转为字符串，XGBoost也无法处理

---

**✅ 正确解决方案（3种方法）**

#### 方法1：排除非数值列（推荐）

```python
# ✅ 正确：明确排除datetime和future_return
feature_cols = [col for col in df_features.columns
                if col not in ['datetime', 'future_return']]

X_train = df_train[feature_cols]
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

# 验证：确保没有非数值列
print(f"特征列数: {len(feature_cols)}")
print(f"数据类型: {X_train.dtypes.unique()}")  # 应该只有 float64/int64
assert all(dtype in ['float64', 'int64', 'float32', 'int32']
           for dtype in X_train.dtypes), "存在非数值列！"
```

#### 方法2：显式选择数值列

```python
# ✅ 正确：只选择数值类型的列
X_train = df_train.select_dtypes(include=[np.number])
y_train = df_train['future_return']

# 移除target列（如果还在X中）
if 'future_return' in X_train.columns:
    X_train = X_train.drop('future_return', axis=1)

X_val = df_val.select_dtypes(include=[np.number])
if 'future_return' in X_val.columns:
    X_val = X_val.drop('future_return', axis=1)

print(f"特征列: {X_train.columns.tolist()}")
print(f"特征维度: {X_train.shape}")
```

#### 方法3：转换为numpy数组

```python
# ✅ 正确：转换为numpy数组（自动排除非数值列）
feature_cols = [col for col in df_features.columns
                if col not in ['datetime', 'future_return']]

X_train = df_train[feature_cols].values  # 转numpy数组
y_train = df_train['future_return'].values
X_val = df_val[feature_cols].values
y_val = df_val['future_return'].values

print(f"X_train类型: {type(X_train)}")  # <class 'numpy.ndarray'>
print(f"X_train形状: {X_train.shape}")  # (50000, 588)
```

---

**❌ 错误示例（禁止）**

```python
# ❌ 错误：直接使用所有列（包含datetime）
feature_cols = [col for col in df_features.columns]  # 包含datetime！
X_train = df_train[feature_cols]  # 会报错
y_train = df_train['future_return']

# ❌ 错误：假设datetime已经被移除（但实际没有）
X_train = df_train  # 如果df_train包含datetime，会报错

# ❌ 错误：试图将datetime转为数值
df_train['datetime'] = pd.to_datetime(df_train['datetime']).astype(int)
# 这会把datetime转为纳秒级整数，导致数值范围过大，影响模型训练
```

---

**🔍 强制检查清单（训练前必查）**

在执行XGBoost训练前，AI必须：

- [ ] **1. 明确排除datetime列**
  ```python
  # 在特征选择时，显式排除datetime
  feature_cols = [col for col in df_features.columns
                  if col not in ['datetime', 'future_return']]
  ```

- [ ] **2. 验证特征数量**
  ```python
  # 特征数量应为580-600（不含datetime和future_return）
  assert 580 <= len(feature_cols) <= 600, \
      f"特征数量错误: {len(feature_cols)}列"
  ```

- [ ] **3. 验证数据类型**
  ```python
  # 所有特征必须是数值类型
  if isinstance(X_train, pd.DataFrame):
      assert X_train.select_dtypes(include=[np.number]).shape[1] == X_train.shape[1], \
          "存在非数值列！"
  ```

- [ ] **4. 输出特征列表前10列（供检查）**
  ```python
  print(f"特征列前10: {feature_cols[:10]}")
  print(f"特征总数: {len(feature_cols)}")
  print(f"X_train形状: {X_train.shape}")  # 应为 (N, 580-600)
  ```

---

**💡 最佳实践建议**

1. **在数据准备阶段就分离datetime**
   ```python
   # ✅ 推荐：在开始就分离时间列和特征列
   datetime_col = df['datetime']
   feature_cols = [col for col in df.columns
                   if col not in ['datetime', 'future_return']]
   df_features = df[feature_cols]
   ```

2. **使用统一的特征提取函数**
   ```python
   def prepare_xgboost_data(df_train, df_val):
       """统一的XGBoost数据准备函数"""
       # 排除非特征列
       exclude_cols = ['datetime', 'future_return']
       feature_cols = [col for col in df_train.columns
                       if col not in exclude_cols]

       # 提取特征和目标
       X_train = df_train[feature_cols]
       y_train = df_train['future_return']
       X_val = df_val[feature_cols]
       y_val = df_val['future_return']

       # 验证
       assert 580 <= len(feature_cols) <= 600, "特征数量错误"
       assert X_train.select_dtypes(include=[np.number]).shape[1] == len(feature_cols)

       return X_train, y_train, X_val, y_val, feature_cols
   ```

3. **在日志中明确记录排除的列**
   ```python
   print(f"\n{'='*60}")
   print(f"📊 XGBoost训练数据准备")
   print(f"{'='*60}")
   print(f"原始列数: {len(df_train.columns)}")
   print(f"排除列: datetime, future_return")
   print(f"特征列数: {len(feature_cols)} (应为580-600)")
   print(f"训练集: X_train {X_train.shape}, y_train {y_train.shape}")
   print(f"验证集: X_val {X_val.shape}, y_val {y_val.shape}")
   print(f"{'='*60}\n")
   ```

---

**🚨 AI执行强制要求**

在生成任何XGBoost训练代码时，AI **必须**：

1. ✅ **明确排除datetime列**（不得假设用户已排除）
2. ✅ **使用上述3种方法之一**（禁止直接传入所有列）
3. ✅ **添加数据类型验证**（assert语句）
4. ✅ **输出特征数量和前10列**（供人工检查）

**禁止行为**：
- ❌ 不得假设DataFrame已经处理好（必须显式排除）
- ❌ 不得跳过数据类型验证
- ❌ 不得在注释中说"理论上应该没有datetime"，但不验证

---

## 📋 强制执行清单

### AI在执行因子挖掘任务前，必须完成：

- [ ] **步骤1**: 识别任务类型（因子挖掘、多周期）
- [ ] **步骤2**: 读取完整标准文档（03-factor-computation.md, 3084行）
  - 方法A: 分段读取（offset=0/1000/2000/3000）
  - 方法B: Explore agent探索（推荐）
- [ ] **步骤3**: 确认因子构成（v2.0）
  - A-I类: 80列/周期 ✓
  - J类: 56列/周期 ✓
  - K类: 30列/周期 ✓
  - P类: 32列/周期 ✓ (v2.0.1更新)
  - ~~L类: 已废弃~~ ✗ (v2.0删除)
  - 3周期: 1m/5m/15m ✓
  - 总计: 586-606列 ✓ (v2.0.1标准594列)
- [ ] **步骤4**: 创建TaskCreate任务，明确列出所有因子类别
- [ ] **步骤5**: 编写验证函数（verify_594_factors）
- [ ] **步骤6**: 实现所有因子计算
- [ ] **步骤7**: 执行验证，输出报告

### AI在执行过程中，禁止：

- [ ] ❌ 只读前100-200行文档就开始编码
- [ ] ❌ 擅自简化为240列、426列等简化版
- [ ] ❌ 只实现单周期或双期
- [ ] ❌ 跳过J/K/P类高级因子
- [ ] ❌ 仍然实现已废弃的L类因子（v2.0已删除）
- [ ] ❌ 在代码注释中承认简化，但不告知用户
- [ ] ❌ 声称"先实现框架，后续扩展"

---

## ⚠️ 违规后果

### 如果AI违反本规则：

1. **用户有权要求重做** - AI必须承认错误
2. **必须重新读取完整标准** - 不得沿用简化版代码
3. **必须实现完整594列** - 不得再次简化（v2.0.1标准）
4. **必须输出验证报告** - 证明符合标准

### 常见违规案例（v2.0更新）：

| 违规行为 | 实际列数 | 缺失列数 | 完成度 |
|---------|---------|---------|--------|
| 只实现A-I类 | 240列 | 348列 | 41% |
| 只实现A-I+J类 | 408列 | 180列 | 69% |
| 只实现单周期 | 196列 | 392列 | 33% |
| 只实现双周期 | 392列 | 196列 | 67% |
| 仍实现L类（已废弃） | 840列 | -252列 | ⚠️ 使用旧标准 |

**所有违规行为都必须重做，实现完整594列（v2.0.1）！**

---

## 🎯 成功标准（v2.0.1）

### 验收标准：

1. ✅ 总列数：586-606列（v2.0.1标准594列，考虑外部信号和对齐差异）
2. ✅ 周期覆盖：包含1m/5m/15m三个周期
3. ✅ 因子类别：A-I-J-K-P全部包含（P0优先级因子）
4. ✅ P0信号组合：做多/做空组合因子各3列（v2.0.1强制要求）
5. ✅ 验证通过：`verify_594_factors()` 输出"✅ 验证通过"
6. ✅ 无缺失：每个类别的因子数量符合标准
7. ✅ 无废弃因子：确认L类因子已删除（v2.0要求）

### 示例验收报告（v2.0.1）：

```
============================================================
📊 594列因子验证报告（v2.0.1 P0优先级+信号组合版本）
============================================================

1. 总列数: 594
   ✅ 通过（586-606列范围内，v2.0.1标准）

2._1m 周期: 198列
   ✅ 通过（≥190列）

2._5m 周期: 198列
   ✅ 通过（≥190列）

2._15m 周期: 198列
   ✅ 通过（≥190列）

3. 因子类别检查:
   - A-I类基础因子: 240列
     ✅ 已包含
   - J类因子交叉: 168列
     ✅ 已包含
   - K类市场状态: 90列
     ✅ 已包含
   - P类P0优先级: 96列 ⭐ v2.0.1包含信号组合
     ✅ 已包含

4. 废弃检查:
   - L类K线形态: 0列
     ✅ 已正确删除L类因子

5. P0信号组合检查（v2.0.1强制要求）:
   - 做多信号组合: 3列（对应3周期）
   - 做空信号组合: 3列（对应3周期）
     ✅ P0信号组合因子完整

============================================================
✅ 594列因子验证通过！（v2.0.1 P0优先级+信号组合版本）
============================================================
```

---

## 📚 参考文档

### 权威标准文档

1. **因子计算库**: `4-guides/multi-timeframe/03-factor-computation.md` (待更新至v2.0.1)
   - 完整的A-I、J、K、P类因子实现代码
   - 每个因子的计算公式和说明
   - TA-Lib函数使用示例

2. **执行检查清单**: `2-core-rules/execution_checklist.md`
   - AI执行任务的强制流程
   - 违规案例和处理方法

3. **对称规则**: `2-core-rules/symmetric_rules.md`
   - XGBoost训练的对称性要求
   - 多空信号对称定义

### 代码模板

- **完整因子库**: `5-templates/factor-library-732/` (需更新至v2.0)
- **P0因子设计**: `temp/P0优先级因子设计.md`
- **验证脚本**: 见本文档"执行后验证"章节

---

## 📌 总结（v2.0.1）

### 核心要求（5个必须）

1. ✅ **必须586-606列** - 不得少于586列（v2.0.1标准594列）
2. ✅ **必须3个周期** - 1m/5m/15m全部实现
3. ✅ **必须A-I-J-K-P全类** - 包含P0优先级因子
4. ✅ **必须包含P0信号组合** - DKX金叉&KDJ>80做多，DKX死叉&KDJ<20做空
5. ✅ **必须删除L类** - 已废弃的K线形态因子（v2.0）

### 禁止行为（4个不得）

1. ❌ **不得简化** - 不得擅自减少列数
2. ❌ **不得分阶段** - 不得声称"后续扩展"
3. ❌ **不得隐瞒** - 必须明确告知用户任何偏离
4. ❌ **不得使用L类** - 已废弃，禁止实现（v2.0）

### 验证方法（3个必须）

1. ✅ **执行前** - 读取完整标准，明确计划
2. ✅ **执行中** - 每个类别完成后验证
3. ✅ **执行后** - 输出完整验证报告（verify_594_factors）

---

**最后强调**：

🚨 **594列因子（v2.0.1 P0优先级+信号组合版本）是因子挖掘任务的底线要求，不得商量，不得简化！** 🚨

**版本变更说明（v2.0）**：
- ❌ **已废弃**：L类K线形态因子（252个）- 信号噪音大、预测性差
- ✅ **新增**：P类P0优先级因子（90个）- 高信号质量、强预测性

**如果因为技术原因（如Numba不支持某些函数）无法实现某些因子，必须：**
1. 明确告知用户哪些因子无法实现
2. 提供替代方案或降级方案
3. 征求用户意见后再执行
4. 在最终报告中说明偏离情况

**不得在代码注释中承认简化，但不告知用户！**
**不得使用已废弃的v1.0标准（732列含L类）！**

---

## 📊 XGBoost训练后的标准输出（强制要求）

### 🚨 问题：默认输出F1/F2抽象特征名，无法理解具体因子和效果

**用户痛点**：
- ❌ 特征重要性显示 "F1, F2, F3..." - 不知道具体是什么因子
- ❌ 只有准确率/AUC - 不知道实际交易效果
- ❌ 缺少回测指标 - 收益、最大回撤、夏普、胜率等关键指标

**解决方案**：训练后必须输出以下内容 ✅

---

### ✅ 必须输出1：Top特征重要性（显示真实因子名）

```python
def print_feature_importance(model, feature_cols, top_n=30):
    """
    输出特征重要性分析（显示真实因子名）

    参数:
        model: 训练好的XGBoost模型
        feature_cols: 特征列名列表（真实因子名）
        top_n: 显示前N个重要特征
    """
    # 获取特征重要性
    importance = model.feature_importances_

    # 创建DataFrame并排序
    feature_importance_df = pd.DataFrame({
        'feature': feature_cols,
        'importance': importance
    }).sort_values('importance', ascending=False)

    # 输出Top特征
    print("\n" + "="*80)
    print(f"📊 Top {top_n} 重要特征")
    print("="*80)
    print(f"{'排名':<6} {'因子名称':<40} {'重要性':>12} {'累计占比':>12}")
    print("-"*80)

    cumsum = 0
    for i, row in feature_importance_df.head(top_n).iterrows():
        cumsum += row['importance']
        print(f"{i+1:<6} {row['feature']:<40} {row['importance']:>12.6f} {cumsum:>11.2%}")

    print("="*80)
    print(f"Top {top_n} 累计贡献: {cumsum:.2%}")
    print("="*80 + "\n")

    return feature_importance_df


# ✅ 使用示例（训练后立即调用）
feature_importance_df = print_feature_importance(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 真实因子名列表
    top_n=30
)
```

**输出示例**：
```
================================================================================
📊 Top 30 重要特征
================================================================================
排名     因子名称                                      重要性       累计占比
--------------------------------------------------------------------------------
1      rsi_14_1m                                     0.034567       3.46%
2      macd_fast_5m                                  0.028934       6.35%
3      ema_20_15m                                    0.024512       8.80%
4      atr_pct_1m                                    0.021845      11.00%
5      volume_ma_ratio_5m                            0.019234      12.92%
...
30     bollinger_width_15m                           0.005234      67.82%
================================================================================
Top 30 累计贡献: 67.82%
================================================================================
```

---

### ✅ 必须输出2：回测验证（详细绩效指标）

```python
def backtest_xgboost_predictions(df, predictions, threshold=0.5):
    """
    使用XGBoost预测结果进行回测验证

    参数:
        df: 原始数据（包含价格信息）
        predictions: XGBoost预测概率 (0-1之间)
        threshold: 做多阈值（默认0.5）

    返回:
        回测结果字典（包含收益、最大回撤、夏普、胜率等）
    """
    # 1. 生成交易信号
    signals = np.where(predictions > threshold, 1, 0)

    # 2. 向量化回测
    open_price = df['open'].values
    close_price = df['close'].values

    # 入场点：信号产生的下一根K线开盘价
    entry_indices = np.where(signals[:-1] == 1)[0]
    entry_prices = open_price[entry_indices + 1] + 2  # +2滑点

    # 出场点：持仓10根K线后（可调整）
    exit_window = 10
    exit_indices = entry_indices + exit_window + 1
    exit_indices = np.clip(exit_indices, 0, len(close_price) - 1)
    exit_prices = close_price[exit_indices] - 2  # -2滑点

    # 3. 计算每笔交易盈亏
    multiplier = 20  # 合约乘数
    commission_rate = 0.0001  # 万分之一手续费

    pnls = []
    for entry_price, exit_price in zip(entry_prices, exit_prices):
        # 毛利润
        gross_pnl = (exit_price - entry_price) * multiplier
        # 手续费
        commission = (entry_price + exit_price) * multiplier * commission_rate
        # 净利润
        net_pnl = gross_pnl - commission
        pnls.append(net_pnl)

    pnls = np.array(pnls)

    # 4. 计算绩效指标
    total_trades = len(pnls)
    winning_trades = (pnls > 0).sum()
    losing_trades = (pnls < 0).sum()

    total_pnl = pnls.sum()
    win_rate = winning_trades / total_trades if total_trades > 0 else 0

    avg_win = pnls[pnls > 0].mean() if winning_trades > 0 else 0
    avg_loss = pnls[pnls < 0].mean() if losing_trades > 0 else 0
    profit_factor = abs(pnls[pnls > 0].sum() / pnls[pnls < 0].sum()) if losing_trades > 0 else 0

    # 计算累计收益曲线
    cumulative_pnl = np.cumsum(pnls)

    # 最大回撤
    running_max = np.maximum.accumulate(cumulative_pnl)
    drawdown = cumulative_pnl - running_max
    max_drawdown = drawdown.min()
    max_drawdown_pct = (max_drawdown / running_max[np.argmin(drawdown)]) if running_max[np.argmin(drawdown)] > 0 else 0

    # 夏普比率（简化版，假设无风险利率=0）
    if pnls.std() > 0:
        sharpe_ratio = (pnls.mean() / pnls.std()) * np.sqrt(252)  # 年化
    else:
        sharpe_ratio = 0

    # 5. 输出详细报告
    print("\n" + "="*80)
    print("📈 XGBoost策略回测结果")
    print("="*80)

    print(f"\n【交易统计】")
    print(f"  总交易次数: {total_trades} 笔")
    print(f"  盈利次数: {winning_trades} 笔")
    print(f"  亏损次数: {losing_trades} 笔")
    print(f"  胜率: {win_rate:.2%}")

    print(f"\n【盈亏统计】")
    print(f"  总盈亏: {total_pnl:,.2f} 元")
    print(f"  平均盈利: {avg_win:,.2f} 元/笔")
    print(f"  平均亏损: {avg_loss:,.2f} 元/笔")
    print(f"  盈亏比: {abs(avg_win/avg_loss):.2f}" if avg_loss != 0 else "  盈亏比: N/A")
    print(f"  盈利因子: {profit_factor:.2f}")

    print(f"\n【风险指标】")
    print(f"  最大回撤: {max_drawdown:,.2f} 元 ({max_drawdown_pct:.2%})")
    print(f"  夏普比率: {sharpe_ratio:.2f}")

    print(f"\n【收益指标】")
    initial_capital = 100000  # 假设初始资金10万
    total_return = total_pnl / initial_capital
    print(f"  收益率: {total_return:.2%} (假设初始资金10万)")
    print(f"  最终资金: {initial_capital + total_pnl:,.2f} 元")

    print("="*80 + "\n")

    return {
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'max_drawdown': max_drawdown,
        'max_drawdown_pct': max_drawdown_pct,
        'sharpe_ratio': sharpe_ratio,
        'total_return': total_return,
        'cumulative_pnl': cumulative_pnl
    }


# ✅ 使用示例（训练后立即调用）
# 1. 获取预测概率
y_pred_proba = xgb_model.predict_proba(X_val)[:, 1]

# 2. 回测验证
backtest_results = backtest_xgboost_predictions(
    df=df_val,  # 验证集数据
    predictions=y_pred_proba,
    threshold=0.5
)
```

**输出示例**：
```
================================================================================
📈 XGBoost策略回测结果
================================================================================

【交易统计】
  总交易次数: 1,234 笔
  盈利次数: 723 笔
  亏损次数: 511 笔
  胜率: 58.59%

【盈亏统计】
  总盈亏: 127,345.60 元
  平均盈利: 456.78 元/笔
  平均亏损: -312.45 元/笔
  盈亏比: 1.46
  盈利因子: 1.82

【风险指标】
  最大回撤: -12,345.67 元 (-10.23%)
  夏普比率: 2.34

【收益指标】
  收益率: 127.35% (假设初始资金10万)
  最终资金: 227,345.60 元
================================================================================
```

---

### ✅ 必须输出3：完整训练报告

```python
def generate_full_training_report(model, feature_cols, X_val, y_val, df_val):
    """
    生成完整的XGBoost训练报告

    包括：
    1. Top特征重要性（真实因子名）
    2. 回测验证结果（详细绩效指标）
    3. 模型保存路径
    """
    print("\n" + "="*80)
    print("🎯 XGBoost训练完整报告")
    print("="*80 + "\n")

    # 1. 特征重要性
    feature_importance_df = print_feature_importance(model, feature_cols, top_n=30)

    # 2. 回测验证
    y_pred_proba = model.predict_proba(X_val)[:, 1]
    backtest_results = backtest_xgboost_predictions(df_val, y_pred_proba, threshold=0.5)

    # 3. 保存模型和报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    model_path = f"xgb_model_{timestamp}.pkl"

    with open(model_path, 'wb') as f:
        pickle.dump({
            'model': model,
            'feature_cols': feature_cols,
            'feature_importance': feature_importance_df,
            'backtest_results': backtest_results
        }, f)

    print(f"✅ 模型已保存: {model_path}")
    print(f"✅ 包含特征名、重要性、回测结果等完整信息\n")

    # 4. 总结
    print("="*80)
    print("📌 关键指标总结")
    print("="*80)
    print(f"  Top 10 因子累计贡献: {feature_importance_df.head(10)['importance'].sum():.2%}")
    print(f"  回测胜率: {backtest_results['win_rate']:.2%}")
    print(f"  回测收益率: {backtest_results['total_return']:.2%}")
    print(f"  夏普比率: {backtest_results['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {backtest_results['max_drawdown_pct']:.2%}")
    print("="*80 + "\n")


# ✅ 使用示例（训练完成后）
generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 必须是真实因子名列表
    X_val=X_val,
    y_val=y_val,
    df_val=df_val  # ← 必须包含价格信息（open, close）
)
```

---

### 🚨 AI执行强制要求

在完成XGBoost训练后，AI **必须**：

1. ✅ **保留特征名**
   ```python
   # ❌ 错误：转为numpy数组丢失列名
   X_train = df_train[feature_cols].values  # 丢失列名！

   # ✅ 正确：保持DataFrame格式
   X_train = df_train[feature_cols]  # 保留列名
   ```

2. ✅ **输出Top 30特征重要性**（显示真实因子名）
   ```python
   feature_importance_df = print_feature_importance(model, feature_cols, top_n=30)
   ```

3. ✅ **回测验证**（输出详细绩效指标）
   ```python
   y_pred_proba = model.predict_proba(X_val)[:, 1]
   backtest_results = backtest_xgboost_predictions(df_val, y_pred_proba)
   ```

4. ✅ **生成完整报告**（包含特征名、重要性、回测指标）
   ```python
   generate_full_training_report(model, feature_cols, X_val, y_val, df_val)
   ```

---

### ❌ 禁止的做法

1. ❌ **只输出准确率/AUC**（不足以评估交易效果）
   ```python
   # ❌ 不够
   print(f"准确率: {accuracy:.4f}")
   print(f"AUC: {auc:.4f}")
   ```

2. ❌ **特征重要性显示F1/F2**（无法理解具体因子）
   ```python
   # ❌ 错误：使用默认特征名
   importance = model.feature_importances_
   for i, imp in enumerate(importance):
       print(f"F{i}: {imp}")  # F0, F1, F2... 无意义
   ```

3. ❌ **不进行回测验证**（只看模型指标，不看实际交易效果）

4. ❌ **保存模型时不包含特征名**（导致部署时无法对应）
   ```python
   # ❌ 错误：只保存模型
   pickle.dump(model, f)  # 丢失特征名信息

   # ✅ 正确：保存完整信息
   pickle.dump({
       'model': model,
       'feature_cols': feature_cols,  # ← 必须保存特征名
       'feature_importance': feature_importance_df,
       'backtest_results': backtest_results
   }, f)
   ```

---

### 📝 完整示例代码

```python
# ==================== 完整的XGBoost训练流程 ====================

# 1. 准备数据（保留DataFrame格式和列名）
feature_cols = [col for col in df.columns if col not in ['datetime', 'future_return']]
X_train = df_train[feature_cols]  # ← DataFrame格式，保留列名
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

# 验证特征数量
assert 580 <= len(feature_cols) <= 600, f"特征数量错误: {len(feature_cols)}列"

# 2. 训练XGBoost（256核并行）
xgb_model = xgb.XGBRegressor(
    objective='reg:squarederror',
    max_depth=6,
    learning_rate=0.01,
    n_estimators=1000,
    nthread=256,  # ← 256核并行
    random_state=42
)

xgb_model.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    early_stopping_rounds=50,
    verbose=100
)

# 3. 输出完整报告（特征重要性 + 回测验证）
generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 真实因子名
    X_val=X_val,
    y_val=y_val,
    df_val=df_val  # ← 必须包含价格信息
)
```

---

**最后强调**：

🚨 **XGBoost训练后必须输出：特征名 + 重要性 + 回测指标，缺一不可！** 🚨

---

## 📝 v2.0版本变更日志

### 2026-01-28 - v2.0.0 重大更新

#### ❌ 删除内容
- **L类K线形态因子**：84个基础 × 3周期 = 252列
  - 删除原因：信号噪音大、预测性差、计算成本高
  - 影响：总因子数从750减少至498

#### ✅ 新增内容
- **P类P0优先级因子**：32个基础 × 3周期 = 96列（v2.0.1更新）
  - P1-DMA趋势（4个）
  - P2-MACD背离（4个）
  - P3-DKX趋势（3个）
  - P4-sKDJ极值（4个）
  - P5-AROON趋势（2个）
  - P6-CCI极值（4个）
  - P7-ATR增强（3个）
  - P8-RSI增强（3个）
  - P9-STD增强（3个）
  - P10-做多信号组合（1个）⭐ DKX金叉 AND KDJ>80
  - P11-做空信号组合（1个）⭐ DKX死叉 AND KDJ<20

#### 📊 净变化
- 总因子数：750 → 594列（v2.0.1更新）
- 净减少：156列（v2.0: -162列，v2.0.1: +6列信号组合）
- 质量提升：删除低质量形态因子，增加高信号质量因子
- v2.0.1特性：新增趋势+动量双重确认的强制信号组合

#### 🔄 迁移指南
如需从v1.0升级到v2.0.1：
1. 删除所有L类因子计算代码
2. 删除TA-Lib CDL函数调用
3. 实现P类P0优先级因子（参考`temp/P0优先级因子设计.md`）
4. 实现P10-P11强制信号组合（DKX金叉/死叉 AND KDJ>80/<20）
5. 更新验证函数：verify_732_factors → verify_594_factors
6. 更新断言：720-727 → 586-606

---
