#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试P0优先因子计算"""

import sys
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
sys.path.insert(0, str(base_dir))

import numpy as np
import pandas as pd
from layer3_p0_calculator import calculate_all_p0_factors

print("="*80)
print("P0优先因子测试")
print("="*80)

# 生成测试数据
print("\n[步骤1] 生成测试数据...")
np.random.seed(42)
n = 500
dates = pd.date_range('2025-01-01', periods=n, freq='1min')
df = pd.DataFrame({
    'datetime': dates,
    'open': np.random.randn(n).cumsum() + 100,
    'high': np.random.randn(n).cumsum() + 101,
    'low': np.random.randn(n).cumsum() + 99,
    'close': np.random.randn(n).cumsum() + 100,
    'volume': np.random.randint(1000, 10000, n)
})
print(f"  生成数据: {len(df)}条")

# 计算P0因子
print("\n[步骤2] 计算P0因子...")
try:
    p0_factors = calculate_all_p0_factors(df)
    print(f"  [OK] P0因子计算成功")
    print(f"  输出行数: {len(p0_factors)}")
    print(f"  输出列数: {len(p0_factors.columns)}")

    # 统计P0因子
    print("\n[步骤3] P0因子统计...")
    print(f"\n  P0因子列表(共{len(p0_factors.columns)}列):")

    for i, col in enumerate(p0_factors.columns, 1):
        non_nan = p0_factors[col].notna().sum()
        non_zero = (p0_factors[col] != 0).sum()
        mean_val = p0_factors[col].mean()
        print(f"    {i}. {col}: 非NaN={non_nan}, 非零={non_zero}, 均值={mean_val:.4f}")

    # 按类别统计
    print("\n[步骤4] 按类别统计...")
    categories = {}
    for col in p0_factors.columns:
        prefix = col.split('_')[0]
        if prefix not in categories:
            categories[prefix] = []
        categories[prefix].append(col)

    for cat, cols in sorted(categories.items()):
        print(f"\n  {cat}类因子: {len(cols)}个")
        for col in cols:
            print(f"    - {col}")

    # 验证数据质量
    print("\n[步骤5] 数据质量检查...")
    total_nan = p0_factors.isna().sum().sum()
    total_inf = np.isinf(p0_factors.select_dtypes(include=[np.number])).sum().sum()
    print(f"  NaN值总数: {total_nan}")
    print(f"  Inf值总数: {total_inf}")

    if total_nan == 0 and total_inf == 0:
        print(f"  [OK] 数据质量检查通过")
    else:
        print(f"  [WARNING] 存在NaN或Inf值")

    # 保存结果
    output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_test_output.csv')
    p0_factors.to_csv(output_file, index=False)
    print(f"\n[步骤6] 保存测试结果: {output_file}")

    print("\n" + "="*80)
    print("[SUCCESS] P0因子测试完成")
    print("="*80)

except Exception as e:
    print(f"\n[ERROR] P0因子计算失败: {e}")
    import traceback
    traceback.print_exc()
