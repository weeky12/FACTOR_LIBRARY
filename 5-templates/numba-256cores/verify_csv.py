#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""验证导出的CSV文件"""

import pandas as pd
import numpy as np

csv_file = 'factors_last40_rows_v1.0.1_multiperiod_588cols.csv'

print("="*80)
print("CSV文件验证报告")
print("="*80)

# 读取CSV
df = pd.read_csv(csv_file)

print(f"\n【基本信息】")
print(f"  行数: {len(df)}")
print(f"  列数: {len(df.columns)}")
print(f"  总单元格: {len(df) * len(df.columns)}")
print(f"  文件大小: {len(open(csv_file, 'rb').read()) / 1024:.2f} KB")

print(f"\n【数据质量】")
nan_count = df.isna().sum().sum()
inf_count = np.isinf(df.select_dtypes(include='number')).sum().sum()
print(f"  NaN单元格: {nan_count}")
print(f"  Inf单元格: {inf_count}")
print(f"  NaN比例: {nan_count / (len(df) * len(df.columns)) * 100:.2f}%")

print(f"\n【列名示例】")
print(f"  前10列:")
for i, col in enumerate(df.columns[:10], 1):
    print(f"    {i}. {col}")

print(f"\n  后10列:")
for i, col in enumerate(df.columns[-10:], 1):
    print(f"    {i}. {col}")

print(f"\n【周期分布】")
cols_1m = [c for c in df.columns if '_1m' in c]
cols_5m = [c for c in df.columns if '_5m' in c]
cols_15m = [c for c in df.columns if '_15m' in c]
print(f"  1分钟周期: {len(cols_1m)}列")
print(f"  5分钟周期: {len(cols_5m)}列")
print(f"  15分钟周期: {len(cols_15m)}列")
print(f"  总计: {len(cols_1m) + len(cols_5m) + len(cols_15m)}列")

print(f"\n【数据示例】第30行（非NaN值）")
row_30 = df.iloc[30]
non_nan = row_30[~row_30.isna()][:10]
for col, val in non_nan.items():
    print(f"  {col}: {val}")

print(f"\n【数值精度检查】（查看小数位数）")
# 找到第一个有有效数值的单元格
for col in df.columns:
    for idx in range(len(df)):
        val = df.loc[idx, col]
        if pd.notna(val) and val != 0:
            print(f"  列: {col}")
            print(f"  原始值: {val}")
            print(f"  字符串形式: {str(val)}")
            if '.' in str(val):
                decimal_places = len(str(val).split('.')[-1])
                print(f"  小数位数: {decimal_places}")
            break
    else:
        continue
    break

print(f"\n【Layer分布统计】")
# 统计各层因子
layer1_cols = []
layer2_cols = []
layer3_cols = []

for col in df.columns:
    col_lower = col.lower()
    # Layer2特征关键词
    if any(kw in col_lower for kw in ['golden_cross', 'death_cross', 'dma_', 'cci_high_', 'kdjk_consecutive']):
        layer2_cols.append(col)
    # Layer3特征关键词
    elif any(kw in col_lower for kw in ['j1_', 'j2_', 'k1_', 'k2_', 'cci_cross']):
        layer3_cols.append(col)
    # 其他归为Layer1
    else:
        layer1_cols.append(col)

print(f"  Layer1基础因子: {len(layer1_cols)}列")
print(f"  Layer2复合因子: {len(layer2_cols)}列")
print(f"  Layer3组合因子: {len(layer3_cols)}列")

print(f"\n【验证结果】")
if len(df) == 40:
    print(f"  ✅ 行数正确: 40行")
else:
    print(f"  ❌ 行数错误: {len(df)}行 (预期40行)")

if len(df.columns) == 588:
    print(f"  ✅ 列数正确: 588列")
else:
    print(f"  ❌ 列数错误: {len(df.columns)}列 (预期588列)")

if inf_count == 0:
    print(f"  ✅ 无Inf值")
else:
    print(f"  ❌ 存在Inf值: {inf_count}个")

if len(cols_1m) == 196 and len(cols_5m) == 196 and len(cols_15m) == 196:
    print(f"  ✅ 3周期因子分布正确: 196×3=588")
else:
    print(f"  ❌ 周期分布错误: 1m={len(cols_1m)}, 5m={len(cols_5m)}, 15m={len(cols_15m)}")

print("\n" + "="*80)
print("✅ CSV文件验证完成！")
print("="*80)
