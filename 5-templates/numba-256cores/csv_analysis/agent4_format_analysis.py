#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 4: 数值格式问题分析"""

import pandas as pd
import sys

csv_file = '../factors_last40_rows_v1.0.1_multiperiod_588cols.csv'
output_file = 'integer_columns.txt'

print("Agent 4: 开始数值格式问题分析...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("数值格式问题分析报告\n")
    f.write("="*80 + "\n\n")

    f.write("【问题】\n")
    f.write("整数值（0, 1）被格式化为 0.0000, 1.0000\n")
    f.write("导致CSV文件中出现不必要的小数点\n\n")

    f.write("【应该保持整数格式的列】\n\n")

    integer_cols = []

    # 1. overbought/oversold 列（0/1标志）
    overbought_oversold = [c for c in df.columns if 'overbought' in c.lower() or 'oversold' in c.lower()]
    integer_cols.extend(overbought_oversold)

    f.write(f"1. Overbought/Oversold标志列: {len(overbought_oversold)}列\n")
    for col in overbought_oversold[:15]:
        # 检查实际值
        unique_vals = df[col].dropna().unique()
        f.write(f"   - {col}: {sorted(unique_vals)}\n")
    if len(overbought_oversold) > 15:
        f.write(f"   ... (共{len(overbought_oversold)}列)\n")
    f.write("\n")

    # 2. golden_cross/death_cross 列（0/1标志）
    cross_cols = [c for c in df.columns if 'golden_cross' in c.lower() or 'death_cross' in c.lower()]
    integer_cols.extend(cross_cols)

    f.write(f"2. Golden Cross/Death Cross标志列: {len(cross_cols)}列\n")
    for col in cross_cols[:15]:
        unique_vals = df[col].dropna().unique()
        f.write(f"   - {col}: {sorted(unique_vals)}\n")
    if len(cross_cols) > 15:
        f.write(f"   ... (共{len(cross_cols)}列)\n")
    f.write("\n")

    # 3. consecutive 列
    consecutive_cols = [c for c in df.columns if 'consecutive' in c.lower()]
    integer_cols.extend(consecutive_cols)

    f.write(f"3. Consecutive检测列: {len(consecutive_cols)}列\n")
    for col in consecutive_cols:
        unique_vals = df[col].dropna().unique()
        f.write(f"   - {col}: {sorted(unique_vals) if len(unique_vals) < 10 else f'{len(unique_vals)} unique values'}\n")
    f.write("\n")

    # 4. 检查其他可能是整数的列（值域在[0,1]或[-1,1]）
    other_integer_cols = []
    for col in df.columns:
        if col not in integer_cols:
            non_nan = df[col].dropna()
            if len(non_nan) > 0:
                # 检查是否所有非NaN值都是0或1
                unique_vals = non_nan.unique()
                if len(unique_vals) <= 10 and all(v in [0, 1, -1, 0.0, 1.0, -1.0] for v in unique_vals):
                    other_integer_cols.append(col)

    integer_cols.extend(other_integer_cols)

    f.write(f"4. 其他整数列（值域为0/1/-1）: {len(other_integer_cols)}列\n")
    for col in other_integer_cols[:20]:
        unique_vals = df[col].dropna().unique()
        f.write(f"   - {col}: {sorted(unique_vals)}\n")
    if len(other_integer_cols) > 20:
        f.write(f"   ... (共{len(other_integer_cols)}列)\n")
    f.write("\n")

    # 总结
    f.write("【总结】\n")
    f.write(f"应保持整数格式的列: {len(set(integer_cols))}列\n")
    f.write(f"应保持浮点格式的列: {len(df.columns) - len(set(integer_cols))}列\n\n")

    # 导出完整列表
    f.write("【完整整数列列表】\n")
    for i, col in enumerate(sorted(set(integer_cols)), 1):
        f.write(f"{i}. {col}\n")

    f.write("\n" + "="*80 + "\n")
    f.write("分析完成\n")

print(f"Agent 4: 完成，输出文件: {output_file}")
