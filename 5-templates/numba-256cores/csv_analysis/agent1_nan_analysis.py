#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 1: CSV空值分析"""

import pandas as pd
import sys

csv_file = '../factors_last40_rows_v1.0.1_multiperiod_588cols.csv'
output_file = 'csv_nan_analysis.txt'

print("Agent 1: 开始CSV空值分析...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("CSV空值分析报告\n")
    f.write("="*80 + "\n\n")

    f.write(f"文件: {csv_file}\n")
    f.write(f"总行数: {len(df)}\n")
    f.write(f"总列数: {len(df.columns)}\n")
    f.write(f"总单元格: {len(df) * len(df.columns)}\n\n")

    # 统计每列的NaN数量
    nan_counts = df.isna().sum()
    total_nan = nan_counts.sum()

    f.write(f"总NaN数量: {total_nan}\n")
    f.write(f"NaN比例: {total_nan / (len(df) * len(df.columns)) * 100:.2f}%\n\n")

    # 找出全为NaN的列
    all_nan_cols = nan_counts[nan_counts == len(df)].index.tolist()
    f.write(f"【全为NaN的列】({len(all_nan_cols)}列)\n")
    if all_nan_cols:
        for i, col in enumerate(all_nan_cols[:20], 1):
            f.write(f"  {i}. {col}\n")
        if len(all_nan_cols) > 20:
            f.write(f"  ... (共{len(all_nan_cols)}列)\n")
    else:
        f.write("  无\n")
    f.write("\n")

    # 找出大部分为NaN的列（>90% NaN）
    mostly_nan_cols = nan_counts[(nan_counts > len(df) * 0.9) & (nan_counts < len(df))].index.tolist()
    f.write(f"【大部分为NaN的列】(>90% NaN, {len(mostly_nan_cols)}列)\n")
    if mostly_nan_cols:
        for i, col in enumerate(mostly_nan_cols[:20], 1):
            nan_pct = nan_counts[col] / len(df) * 100
            f.write(f"  {i}. {col}: {nan_counts[col]}/{len(df)} ({nan_pct:.1f}%)\n")
        if len(mostly_nan_cols) > 20:
            f.write(f"  ... (共{len(mostly_nan_cols)}列)\n")
    else:
        f.write("  无\n")
    f.write("\n")

    # NaN分布统计
    f.write("【NaN分布统计】\n")
    f.write(f"  0% NaN (全有值): {(nan_counts == 0).sum()}列\n")
    f.write(f"  1-25% NaN: {((nan_counts > 0) & (nan_counts <= len(df) * 0.25)).sum()}列\n")
    f.write(f"  26-50% NaN: {((nan_counts > len(df) * 0.25) & (nan_counts <= len(df) * 0.5)).sum()}列\n")
    f.write(f"  51-75% NaN: {((nan_counts > len(df) * 0.5) & (nan_counts <= len(df) * 0.75)).sum()}列\n")
    f.write(f"  76-90% NaN: {((nan_counts > len(df) * 0.75) & (nan_counts <= len(df) * 0.9)).sum()}列\n")
    f.write(f"  91-99% NaN: {((nan_counts > len(df) * 0.9) & (nan_counts < len(df))).sum()}列\n")
    f.write(f"  100% NaN (全为空): {(nan_counts == len(df)).sum()}列\n")
    f.write("\n")

    # 按周期统计
    f.write("【按周期统计NaN】\n")
    for period in ['_1m', '_5m', '_15m']:
        period_cols = [c for c in df.columns if period in c]
        period_nan = nan_counts[period_cols].sum()
        period_total = len(df) * len(period_cols)
        f.write(f"  {period}: {period_nan}/{period_total} ({period_nan/period_total*100:.2f}%)\n")

    f.write("\n" + "="*80 + "\n")
    f.write("分析完成\n")

print(f"Agent 1: 完成，输出文件: {output_file}")
