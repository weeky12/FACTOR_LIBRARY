#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 2: 统计需要优化的列"""

import pandas as pd
import numpy as np

csv_file = 'factors_last40_final.csv'
output_file = 'columns_to_optimize.txt'

print("Agent 2: 统计需要优化的列...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("需要格式优化的列统计\n")
    f.write("="*80 + "\n\n")

    # 检查每列中是否存在 x.0000 格式的值
    cols_with_zero_decimals = []

    for col in df.columns:
        non_nan = df[col].dropna()
        if len(non_nan) == 0:
            continue

        # 检查是否有值的小数部分为0（即整数值）
        has_zero_decimal = any(v == int(v) for v in non_nan)

        if has_zero_decimal:
            # 统计整数值和小数值的数量
            integer_count = sum(1 for v in non_nan if v == int(v))
            float_count = len(non_nan) - integer_count

            cols_with_zero_decimals.append({
                'column': col,
                'integer_count': integer_count,
                'float_count': float_count,
                'total': len(non_nan),
                'integer_pct': integer_count / len(non_nan) * 100
            })

    f.write(f"【统计结果】\n")
    f.write(f"需要优化的列数: {len(cols_with_zero_decimals)}\n\n")

    # 按整数值比例排序
    cols_with_zero_decimals.sort(key=lambda x: x['integer_pct'], reverse=True)

    f.write("【列详情】(按整数值比例排序)\n\n")
    for i, info in enumerate(cols_with_zero_decimals[:50], 1):
        f.write(f"{i}. {info['column']}\n")
        f.write(f"   整数值: {info['integer_count']}/{info['total']} ({info['integer_pct']:.1f}%)\n")
        f.write(f"   小数值: {info['float_count']}/{info['total']}\n")

    if len(cols_with_zero_decimals) > 50:
        f.write(f"\n... (共{len(cols_with_zero_decimals)}列)\n")

    # 分类统计
    all_integer = [c for c in cols_with_zero_decimals if c['integer_pct'] == 100]
    mostly_integer = [c for c in cols_with_zero_decimals if 50 < c['integer_pct'] < 100]
    mixed = [c for c in cols_with_zero_decimals if c['integer_pct'] <= 50]

    f.write(f"\n【分类统计】\n")
    f.write(f"  100% 整数值: {len(all_integer)}列\n")
    f.write(f"  50-100% 整数值: {len(mostly_integer)}列\n")
    f.write(f"  <50% 整数值: {len(mixed)}列\n")

    f.write("\n" + "="*80 + "\n")
    f.write("统计完成\n")

print(f"Agent 2: 完成，输出: {output_file}")
