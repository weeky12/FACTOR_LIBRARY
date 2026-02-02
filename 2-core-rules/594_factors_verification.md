---
**⚠️ DEPRECATED WARNING - 此文档已过时**

此文档引用的因子数量已更新至v2.0.1标准：
- ~~228列~~ → 230列（单周期）
- ~~684列~~ → 690列（多周期）
- ~~114列~~ → 116列（Layer3）
- ~~32个P0因子~~ → 34个P0因子（P1-P11）

请参考最新文档：
- 主README: README_P0.md
- 因子总结: P0_FACTOR_SUMMARY.md
- 快速参考: QUICK_REFERENCE.md

**更新时间**: 2026-02-02
**版本**: v2.0.1

---

---
title: 594列因子验证规范 - 完整的验证流程和代码
version: 2.0.1
date: 2026-01-29
parent_doc: 732_factors_mandatory.md
priority: P0 (最高优先级)
enforcement: MANDATORY (强制执行)
---

# 594列因子验证规范

## 📋 文档说明

本文档是 `732_factors_mandatory.md` 的配套文档，包含完整的因子验证流程、代码实现和验收标准。

**主规则文档**: `2-core-rules/732_factors_mandatory.md` - 594列因子强制规则

**相关文档**:
- **P0因子设计**: `temp/P0优先级因子设计.md` - P0因子的32个基础因子完整定义
- **P0信号组合**: `temp/P0信号组合规则添加报告.md` - DKX&KDJ信号组合详细说明
- **XGBoost规范**: `2-core-rules/xgboost_training_standards.md` - XGBoost训练规范

---

## 🔍 三阶段验证机制

因子挖掘任务必须经过三个阶段的验证：

1. **执行前验证(BEFORE)** - 在写代码前，明确计划和目标
2. **执行中验证(DURING)** - 每完成一个类别，立即验证
3. **执行后验证(AFTER)** - 完成后输出完整验证报告

---

## 📝 阶段1：执行前验证（BEFORE）

在写代码前，AI必须明确回答以下问题，确认实现计划：

```python
# ✅ 在写代码前，AI必须明确回答：
print("📋 因子实现计划检查（v2.0.1）：")
print("1. 是否包含A-I类基础因子？(80列/周期 × 3)")
print("2. 是否包含J类因子交叉？(56列/周期 × 3)")
print("3. 是否包含K类市场状态？(30列/周期 × 3)")
print("4. 是否包含P类P0优先级因子？(32列/周期 × 3) ⭐ v2.0.1")
print("5. 是否包含P0信号组合？(2个×3周期=6列) ⭐ v2.0.1强制")
print("6. 是否实现3个周期（1m/5m/15m）？")
print("7. 预计总列数：198×3 = 594列（586-606列范围内，v2.0.1标准）")
print("8. 已废弃：L类K线形态（252列）- v2.0删除")
```

**要求**：
- ✅ AI必须明确回答所有8个问题
- ✅ 如果任何一项回答"否"，必须停止并询问用户
- ✅ 确认总列数在586-606范围内
- ✅ 确认L类因子不会被实现

---

## 🔧 阶段2：执行中验证（DURING）

每完成一个因子类别的实现，必须立即验证数量和格式是否正确。

### 示例1：J类因子验证

```python
def calculate_j_class_factors(df, suffix=''):
    """J类因子交叉（56个）"""
    features = np.zeros((len(df), 56))
    # ... 实现代码 ...

    # ✅ 验证：确保数量正确
    assert features.shape[1] == 56, \
        f"J类因子数量错误：{features.shape[1]}，应为56"

    return pd.DataFrame(features,
                       columns=[f'j_factor_{i}{suffix}' for i in range(1, 57)])
```

---

### 示例2：P类P0优先级因子完整实现（v2.0.1）

这是P0因子的完整实现代码，包含32个基础因子（含P10-P11信号组合）。

```python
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

    返回:
        DataFrame: 34列P0因子

    详细设计文档: temp/P0优先级因子设计.md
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
    dkx = (3*close + low + open_price + high) / 6.0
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

    # ✅ 验证（v2.0.1更新：30→32）
    assert len(features) == 32, \
        f"P0因子数量错误：{len(features)}，应为32（v2.0.1新增2个信号组合）"

    # 堆叠为DataFrame
    features_array = np.column_stack(features)

    return pd.DataFrame(features_array, columns=feature_names)
```

---

## ✅ 阶段3：执行后验证（AFTER）

完成所有因子计算后，必须运行完整的验证函数并输出验证报告。

### verify_594_factors() 完整实现

```python
def verify_594_factors(df_factors):
    """
    验证594列因子是否完整（v2.0.1 - 含P0信号组合）

    v2.0.1变更：新增P0强制信号组合因子（6列），594列总计

    参数:
        df_factors: 因子DataFrame

    返回:
        bool: 验证是否通过

    抛出:
        AssertionError: 如果验证失败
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

## 🎯 成功标准（v2.0.1）

### 验收标准

因子实现必须满足以下所有标准才算成功：

1. ✅ **总列数**：586-606列（v2.0.1标准594列，考虑外部信号和对齐差异）
2. ✅ **周期覆盖**：包含1m/5m/15m三个周期
3. ✅ **因子类别**：A-I-J-K-P全部包含（P0优先级因子）
4. ✅ **P0信号组合**：做多/做空组合因子各3列（v2.0.1强制要求）
5. ✅ **验证通过**：`verify_594_factors()` 输出"✅ 验证通过"
6. ✅ **无缺失**：每个类别的因子数量符合标准
7. ✅ **无废弃因子**：确认L类因子已删除（v2.0要求）

---

### 示例验收报告（v2.0.1）

完整的验证报告应该如下所示：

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

## ⚠️ 违规后果

### 如果AI违反本规则

1. **用户有权要求重做** - AI必须承认错误
2. **必须重新读取完整标准** - 不得沿用简化版代码
3. **必须实现完整594列** - 不得再次简化（v2.0.1标准）
4. **必须输出验证报告** - 证明符合标准

---

### 常见违规案例（v2.0更新）

| 违规行为 | 实际列数 | 缺失列数 | 完成度 |
|---------|---------|---------|--------|
| 只实现A-I类 | 240列 | 348列 | 41% |
| 只实现A-I+J类 | 408列 | 180列 | 69% |
| 只实现单周期 | 196列 | 392列 | 33% |
| 只实现双周期 | 392列 | 196列 | 67% |
| 仍实现L类（已废弃） | 840列 | -252列 | ⚠️ 使用旧标准 |

**所有违规行为都必须重做，实现完整594列（v2.0.1）！**

---

## 📚 相关文档

**主规则文档**: `2-core-rules/732_factors_mandatory.md` - 594列因子强制规则

**P0因子设计**: `temp/P0优先级因子设计.md` - P0因子详细设计

**P0信号组合**: `temp/P0信号组合规则添加报告.md` - 信号组合详细说明

**XGBoost规范**: `2-core-rules/xgboost_training_standards.md` - XGBoost训练规范

---

**创建日期**: 2026-01-29
**版本**: 2.0.1
**维护者**: CTA量化交易工具包
