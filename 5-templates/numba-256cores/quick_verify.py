#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""快速验证Layer2因子生成"""

from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd
import numpy as np

# 生成测试数据
np.random.seed(42)
dates = pd.date_range('2025-01-01', periods=1000, freq='1min')
df = pd.DataFrame({
    'datetime': dates,
    'open': np.random.randn(1000).cumsum() + 100,
    'high': np.random.randn(1000).cumsum() + 101,
    'low': np.random.randn(1000).cumsum() + 99,
    'close': np.random.randn(1000).cumsum() + 100,
    'volume': np.random.randint(1000, 10000, 1000)
})

# 计算因子
print("开始计算因子...")
result = calculate_all_factors_3layer(df, n_jobs=4, multiperiod=False, warmup_periods=50)

# 识别Layer2因子
layer1_prefixes = [
    'rsi_', 'ema_', 'sma_', 'macd_', 'atr_', 'bband_',
    'stoch_', 'adx_', 'plus_di_', 'minus_di_', 'cci_',
    'willr_', 'mfi_', 'roc_', 'mom_', 'obv_', 'sar_',
    'aroon_', 'adosc_', 'kdjk_', 'kdjd_', 'kdjj_'
]

all_cols = [c for c in result.columns if '_1m' in c]
layer1_cols = [c for c in all_cols if any(c.startswith(p) for p in layer1_prefixes)]
layer3_cols = [c for c in all_cols if c.startswith('j') or c.startswith('k') or 'cci_rapid' in c]
layer2_cols = [c for c in all_cols if c not in layer1_cols and c not in layer3_cols]

# 输出结果
print(f"\n{'='*60}")
print("因子统计:")
print(f"{'='*60}")
print(f"总因子数: {len(all_cols)}列")
print(f"Layer1: {len(layer1_cols)}列")
print(f"Layer2: {len(layer2_cols)}列")
print(f"Layer3: {len(layer3_cols)}列")

print(f"\n{'='*60}")
print("Layer2因子列表:")
print(f"{'='*60}")
for i, col in enumerate(sorted(layer2_cols), 1):
    print(f"{i:2d}. {col}")

# 检查关键因子
print(f"\n{'='*60}")
print("关键检查:")
print(f"{'='*60}")

ema_cross = [c for c in layer2_cols if 'ema_' in c and 'cross' in c]
sma_cross = [c for c in layer2_cols if 'sma_' in c and 'cross' in c]
dma_cols = [c for c in layer2_cols if 'dma_' in c]
cci_high = [c for c in layer2_cols if 'cci_' in c]

print(f"EMA金叉死叉: {len(ema_cross)}列")
for col in ema_cross:
    print(f"  - {col}")

print(f"\nSMA金叉死叉: {len(sma_cross)}列")
for col in sma_cross:
    print(f"  - {col}")

print(f"\nDMA因子: {len(dma_cols)}列")
for col in dma_cols:
    print(f"  - {col}")

print(f"\nCCI高位因子: {len(cci_high)}列")
for col in cci_high:
    print(f"  - {col}")

# 最终判断
print(f"\n{'='*60}")
if len(layer2_cols) == 37:
    print("✅ 修复成功！Layer2因子数量正确（37列）")
else:
    print(f"⚠️ Layer2因子数量异常: {len(layer2_cols)}列（预期37列）")
print(f"{'='*60}")
