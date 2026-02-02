#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 2: 因子有效性检查"""

import pandas as pd
import sys

csv_file = '../factors_last40_rows_v1.0.1_multiperiod_588cols.csv'
output_file = 'invalid_factors.txt'

print("Agent 2: 开始因子有效性检查...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("因子有效性检查报告\n")
    f.write("="*80 + "\n\n")

    # 检查最后40行中的有效值分布
    f.write("【最后40行数据有效性】\n\n")

    # 按NaN比例分类因子
    nan_counts = df.isna().sum()

    # 完全有效的因子（0% NaN）
    valid_factors = nan_counts[nan_counts == 0].index.tolist()
    f.write(f"1. 完全有效因子 (0% NaN): {len(valid_factors)}列\n")
    if valid_factors[:10]:
        for col in valid_factors[:10]:
            f.write(f"   - {col}\n")
        if len(valid_factors) > 10:
            f.write(f"   ... (共{len(valid_factors)}列)\n")
    f.write("\n")

    # 部分有效的因子（1-50% NaN）
    partial_valid = nan_counts[(nan_counts > 0) & (nan_counts <= len(df) * 0.5)].index.tolist()
    f.write(f"2. 部分有效因子 (1-50% NaN): {len(partial_valid)}列\n")
    if partial_valid[:10]:
        for col in partial_valid[:10]:
            nan_pct = nan_counts[col] / len(df) * 100
            f.write(f"   - {col}: {nan_pct:.1f}% NaN\n")
        if len(partial_valid) > 10:
            f.write(f"   ... (共{len(partial_valid)}列)\n")
    f.write("\n")

    # 大部分无效的因子（>50% NaN）
    mostly_invalid = nan_counts[nan_counts > len(df) * 0.5].index.tolist()
    f.write(f"3. 大部分无效因子 (>50% NaN): {len(mostly_invalid)}列\n")
    if mostly_invalid[:20]:
        for col in mostly_invalid[:20]:
            nan_pct = nan_counts[col] / len(df) * 100
            f.write(f"   - {col}: {nan_pct:.1f}% NaN\n")
        if len(mostly_invalid) > 20:
            f.write(f"   ... (共{len(mostly_invalid)}列)\n")
    f.write("\n")

    # 分析可能的问题
    f.write("【可能的问题因子】\n\n")

    # 检查RSI类因子（理论上应该有值）
    rsi_cols = [c for c in df.columns if 'rsi_' in c.lower()]
    rsi_nan = nan_counts[rsi_cols]
    problematic_rsi = rsi_nan[rsi_nan > len(df) * 0.5].index.tolist()

    f.write(f"1. RSI因子问题 ({len(problematic_rsi)}/{len(rsi_cols)}列有问题)\n")
    if problematic_rsi:
        for col in problematic_rsi[:10]:
            f.write(f"   - {col}: {nan_counts[col]}/{len(df)} NaN\n")
    else:
        f.write("   ✅ RSI因子正常\n")
    f.write("\n")

    # 检查EMA/SMA因子
    ema_sma_cols = [c for c in df.columns if 'ema_' in c.lower() or 'sma_' in c.lower()]
    ema_sma_nan = nan_counts[ema_sma_cols]
    problematic_ma = ema_sma_nan[ema_sma_nan > len(df) * 0.5].index.tolist()

    f.write(f"2. EMA/SMA因子问题 ({len(problematic_ma)}/{len(ema_sma_cols)}列有问题)\n")
    if problematic_ma:
        for col in problematic_ma[:10]:
            f.write(f"   - {col}: {nan_counts[col]}/{len(df)} NaN\n")
    else:
        f.write("   ✅ EMA/SMA因子正常\n")
    f.write("\n")

    # 检查1分钟周期（应该最少NaN）
    cols_1m = [c for c in df.columns if '_1m' in c]
    nan_1m = nan_counts[cols_1m]
    high_nan_1m = nan_1m[nan_1m > len(df) * 0.3].index.tolist()

    f.write(f"3. 1分钟周期高NaN因子 ({len(high_nan_1m)}列)\n")
    if high_nan_1m:
        for col in high_nan_1m[:15]:
            f.write(f"   - {col}: {nan_counts[col]}/{len(df)} NaN\n")
        if len(high_nan_1m) > 15:
            f.write(f"   ... (共{len(high_nan_1m)}列)\n")
    else:
        f.write("   ✅ 1分钟周期因子正常\n")

    f.write("\n" + "="*80 + "\n")
    f.write("检查完成\n")

print(f"Agent 2: 完成，输出文件: {output_file}")
