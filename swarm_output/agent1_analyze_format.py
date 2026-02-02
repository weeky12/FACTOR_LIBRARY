#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 1: 分析CSV中的数值格式问题"""

import pandas as pd
import numpy as np

csv_file = 'factors_last40_final.csv'
output_file = 'format_analysis.txt'

print("Agent 1: 开始分析数值格式问题...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("数值格式问题分析报告\n")
    f.write("="*80 + "\n\n")

    f.write("【问题描述】\n")
    f.write("CSV中存在整数值被格式化为小数的问题：\n")
    f.write("  当前: 0.0000, -3.0000, 1.0000\n")
    f.write("  期望: 0, -3, 1\n\n")

    f.write("【分析方法】\n")
    f.write("检查每列中是否存在'整数值被格式化为小数'的情况\n")
    f.write("判断标准: 小数部分全为0的值\n\n")

    # 统计每列的数值类型
    integer_value_cols = []
    mixed_cols = []
    float_only_cols = []

    for col in df.columns:
        non_nan = df[col].dropna()
        if len(non_nan) == 0:
            continue

        # 检查是否所有非NaN值都是整数
        if all(v == int(v) for v in non_nan):
            integer_value_cols.append(col)
        # 检查是否混合（有整数也有小数）
        elif any(v == int(v) for v in non_nan) and any(v != int(v) for v in non_nan):
            mixed_cols.append(col)
        else:
            float_only_cols.append(col)

    f.write(f"【列分类统计】\n")
    f.write(f"  纯整数值列: {len(integer_value_cols)}列\n")
    f.write(f"  混合值列: {len(mixed_cols)}列（既有整数也有小数）\n")
    f.write(f"  纯小数值列: {len(float_only_cols)}列\n\n")

    # 纯整数值列示例
    f.write(f"【纯整数值列示例】({len(integer_value_cols)}列)\n")
    for col in integer_value_cols[:20]:
        unique_vals = df[col].dropna().unique()
        f.write(f"  {col}: {sorted(unique_vals)[:10]}\n")
    if len(integer_value_cols) > 20:
        f.write(f"  ... (共{len(integer_value_cols)}列)\n")
    f.write("\n")

    # 混合值列示例
    f.write(f"【混合值列示例】({len(mixed_cols)}列)\n")
    if mixed_cols:
        for col in mixed_cols[:10]:
            non_nan = df[col].dropna()
            integer_vals = [v for v in non_nan if v == int(v)]
            float_vals = [v for v in non_nan if v != int(v)]
            f.write(f"  {col}:\n")
            f.write(f"    整数值: {integer_vals[:5]}\n")
            f.write(f"    小数值: {float_vals[:5]}\n")
        if len(mixed_cols) > 10:
            f.write(f"  ... (共{len(mixed_cols)}列)\n")
    else:
        f.write("  无\n")
    f.write("\n")

    # 纯小数值列示例
    f.write(f"【纯小数值列示例】({len(float_only_cols)}列)\n")
    for col in float_only_cols[:10]:
        vals = df[col].dropna().head(5).values
        f.write(f"  {col}: {vals}\n")
    if len(float_only_cols) > 10:
        f.write(f"  ... (共{len(float_only_cols)}列)\n")
    f.write("\n")

    # 总结
    f.write("【优化建议】\n")
    f.write(f"1. 纯整数值列({len(integer_value_cols)}列): 应该格式化为整数（无小数点）\n")
    f.write(f"2. 混合值列({len(mixed_cols)}列): 需要智能判断，整数值显示为整数，小数值保留4位\n")
    f.write(f"3. 纯小数值列({len(float_only_cols)}列): 保持4位小数\n")

    f.write("\n" + "="*80 + "\n")
    f.write("分析完成\n")

print(f"Agent 1: 完成，输出: {output_file}")
