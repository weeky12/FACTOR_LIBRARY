#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 4: 修改导出脚本，集成智能格式化"""

import sys
sys.path.insert(0, '.')

print("Agent 4: 修改导出脚本...")

# 读取原始导出脚本
script_path = '../5-templates/numba-256cores/export_last40_multiperiod_v2.py'

# 创建新版本v3
new_script = '''#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出3周期因子数据最后40行 - v1.0.3智能格式化版

优化点：
1. 修复1分钟周期全为NaN的问题 ✓
2. 智能格式化：
   - 整数值（如0.0, -3.0）显示为整数（0, -3）
   - 小数值保留4位小数，去除尾部0（如1.2000 -> 1.2）
3. NaN值显示为空
"""

import sys
import pandas as pd
import numpy as np
sys.path.insert(0, '..')
from factors_3layer_main import calculate_all_factors_3layer

print("="*80)
print("3周期因子数据导出脚本 v1.0.3 (智能格式化版)")
print("="*80)

# 生成测试数据
print("\\n[步骤1] 生成测试数据...")
np.random.seed(42)
dates = pd.date_range('2025-01-01', periods=5000, freq='1min')
df = pd.DataFrame({
    'datetime': dates,
    'open': np.random.randn(5000).cumsum() + 100,
    'high': np.random.randn(5000).cumsum() + 101,
    'low': np.random.randn(5000).cumsum() + 99,
    'close': np.random.randn(5000).cumsum() + 100,
    'volume': np.random.randint(1000, 10000, 5000)
})
print(f"  生成数据: {len(df)}条")

# 计算3周期因子
print("\\n[步骤2] 计算3周期因子（multiperiod=True）...")
print("  预期: 588列（196列 × 3周期）")
factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,
    multiperiod=True,
    warmup_periods=100
)

print(f"\\n[结果统计]")
print(f"  实际数据行数: {len(factors)}")
print(f"  实际因子列数: {len(factors.columns)}")
print(f"  NaN值总数: {factors.isna().sum().sum()}")
print(f"  Inf值总数: {np.isinf(factors.select_dtypes(include=[np.number])).sum().sum()}")

# 统计各周期
cols_1m = [c for c in factors.columns if '_1m' in c]
cols_5m = [c for c in factors.columns if '_5m' in c]
cols_15m = [c for c in factors.columns if '_15m' in c]

print(f"\\n[周期统计]")
print(f"  1分钟周期: {len(cols_1m)}列")
print(f"  5分钟周期: {len(cols_5m)}列")
print(f"  15分钟周期: {len(cols_15m)}列")
print(f"  总计: {len(cols_1m) + len(cols_5m) + len(cols_15m)}列")

# 提取最后40行
print("\\n[步骤3] 提取最后40行数据...")
last_40 = factors.tail(40).copy()
print(f"  提取行数: {len(last_40)}")
print(f"  列数: {len(last_40.columns)}")

# 智能格式化导出函数
def smart_export_csv(df, filename):
    """智能格式化CSV导出"""
    with open(filename, 'w', encoding='utf-8') as f:
        # 写入标题
        f.write(','.join(df.columns) + '\\\\n')

        # 写入数据（逐行智能格式化）
        for _, row in df.iterrows():
            row_values = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    row_values.append('')  # NaN显示为空
                elif val == int(val):
                    row_values.append(str(int(val)))  # 整数值（无小数点）
                else:
                    # 小数值，保留4位小数，去除尾部0
                    formatted = f'{val:.4f}'
                    # 去除尾部0，但保留至少1位小数
                    formatted = formatted.rstrip('0')
                    if formatted.endswith('.'):
                        formatted = formatted + '0'
                    row_values.append(formatted)
            f.write(','.join(row_values) + '\\\\n')

# 导出CSV
csv_file = 'factors_last40_rows_v1.0.3_smart.csv'
print(f"\\n[步骤4] 导出CSV文件（智能格式化）: {csv_file}")
smart_export_csv(last_40, csv_file)

import os
file_size = os.path.getsize(csv_file)
print(f"  文件大小: {file_size / 1024:.2f} KB")

# 验证导出
print("\\n[步骤5] 验证导出文件...")
df_verify = pd.read_csv(csv_file)
print(f"  读取验证: {len(df_verify)}行 × {len(df_verify.columns)}列")

# 检查格式示例
print("\\n[格式检查示例]")
print("  第1行前10列值:")
for i, col in enumerate(df_verify.columns[:10], 1):
    val = df_verify.iloc[0][col]
    print(f"    {i}. {col}: {val}")

print("\\n" + "="*80)
print("✅ 导出完成！")
print("="*80)
print(f"\\n格式优化:")
print("  - 整数值: 0, -3, 1 (无小数点)")
print("  - 小数值: 1.2345, 0.5 (智能去除尾部0)")
print("  - NaN值: 空（不显示）")
'''

output_file = 'export_last40_multiperiod_v3.py'
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(new_script)

print(f"Agent 4: 完成，输出: {output_file}")
