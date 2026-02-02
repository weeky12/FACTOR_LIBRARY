#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P0因子效果验证 - 不含机器学习
仅分析P0因子的IC/IR和有效性
"""

import warnings
warnings.filterwarnings('ignore')

import sys
import time
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import json

sys.path.insert(0, '/home/mingrui/research/cta-quant/5-templates/numba-256cores')

from factors_3layer_main import calculate_all_factors_3layer

print("=" * 80)
print("P0因子效果验证（IC/IR分析）")
print("=" * 80)
print()

# =====================================================================
# STEP 1: 加载数据
# =====================================================================

print("[步骤1/5] 从vnpy数据库加载数据")
print("-" * 80)

engine = create_engine(
    'mysql+pymysql://root:open_pwd@localhost:3306/vnpy',
    pool_pre_ping=True,
    pool_recycle=3600
)

# 加载最近3个月数据
query = """
SELECT
    datetime as timestamp,
    open_price as open,
    high_price as high,
    low_price as low,
    close_price as close,
    volume
FROM dbbardata
WHERE symbol = 'FG00'
    AND `interval` = '1m'
    AND datetime >= '2025-11-01'
    AND datetime <= '2026-01-31'
ORDER BY datetime
"""

print("  加载FG00 1分钟数据（2025-11-01至2026-01-31）...")
df = pd.read_sql(query, engine)
df['datetime'] = pd.to_datetime(df['timestamp'])
df = df[['datetime', 'open', 'high', 'low', 'close', 'volume']]

print(f"  [OK] 加载完成: {len(df):,}条数据")
print(f"  时间范围: {df['datetime'].iloc[0]} ~ {df['datetime'].iloc[-1]}")
print()

# =====================================================================
# STEP 2: 计算684列因子
# =====================================================================

print("[步骤2/5] 计算684列因子（含P0）")
print("-" * 80)

start_time = time.time()

factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,
    multiperiod=True,
    warmup_periods=100
)

elapsed = time.time() - start_time

print(f"  [OK] 计算完成")
print(f"  耗时: {elapsed:.2f}秒")
print(f"  输出: {len(factors)}行 × {len(factors.columns)}列")
print()

# =====================================================================
# STEP 3: 计算未来收益（用于IC分析）
# =====================================================================

print("[步骤3/5] 计算未来收益率")
print("-" * 80)

# 获取对齐的价格数据
n_factors = len(factors)
price_data = df['close'].iloc[-n_factors:].reset_index(drop=True)

# 计算不同周期的未来收益
forward_returns = pd.DataFrame(index=range(len(price_data)))

for period in [1, 5, 10, 20]:
    forward_returns[f'return_{period}'] = price_data.pct_change(period).shift(-period)

print(f"  [OK] 计算完成")
print(f"  周期: 1/5/10/20分钟")
print(f"  有效样本: {forward_returns.dropna().shape[0]}")
print()

# =====================================================================
# STEP 4: P0因子IC/IR分析
# =====================================================================

print("[步骤4/5] P0因子IC/IR分析")
print("-" * 80)

# 提取P0因子
p0_cols = [c for c in factors.columns if c.startswith('p')]
print(f"  P0因子数量: {len(p0_cols)}")
print()

# 计算IC（信息系数 - Pearson相关系数）
def calculate_ic(factor_df, returns_df):
    """计算因子IC"""
    ic_results = []

    for col in factor_df.columns:
        factor_values = factor_df[col].values

        ic_dict = {'factor': col}

        for ret_col in returns_df.columns:
            ret_values = returns_df[ret_col].values

            # 移除NaN
            mask = ~(np.isnan(factor_values) | np.isnan(ret_values))
            if mask.sum() < 10:
                ic_dict[ret_col] = np.nan
                continue

            # 计算相关系数
            ic = np.corrcoef(factor_values[mask], ret_values[mask])[0, 1]
            ic_dict[ret_col] = ic

        ic_results.append(ic_dict)

    return pd.DataFrame(ic_results)

# 计算所有P0因子的IC
p0_factors = factors[p0_cols]
ic_df = calculate_ic(p0_factors, forward_returns)

# 计算IC均值和IR（信息比率 = IC均值 / IC标准差）
print("  P0因子IC分析（各周期）:")
print()

for ret_col in ['return_1', 'return_5', 'return_10', 'return_20']:
    ic_values = ic_df[ret_col].dropna()

    if len(ic_values) == 0:
        continue

    ic_mean = ic_values.mean()
    ic_std = ic_values.std()
    ir = ic_mean / ic_std if ic_std > 0 else 0
    ic_abs_mean = ic_values.abs().mean()

    period = ret_col.split('_')[1]

    print(f"    {period}分钟收益:")
    print(f"      IC均值: {ic_mean:.4f}")
    print(f"      IC标准差: {ic_std:.4f}")
    print(f"      IR (信息比率): {ir:.4f}")
    print(f"      |IC|均值: {ic_abs_mean:.4f}")
    print(f"      正IC占比: {(ic_values > 0).sum() / len(ic_values) * 100:.1f}%")
    print()

# 找出最有效的P0因子（基于1分钟收益）
print("  Top 10 最有效P0因子（1分钟收益）:")
print()

if 'return_1' in ic_df.columns:
    top_factors = ic_df.nlargest(10, 'return_1', keep='all')[['factor', 'return_1']]

    for idx, row in top_factors.iterrows():
        print(f"    {row['factor']}: IC = {row['return_1']:.4f}")

print()

# =====================================================================
# STEP 5: 保存结果
# =====================================================================

print("[步骤5/5] 保存分析结果")
print("-" * 80)

# 保存IC分析结果
output_csv = '/home/mingrui/research/cta-quant/swarm_output/p0_ic_analysis.csv'
ic_df.to_csv(output_csv, index=False)
print(f"  [OK] IC分析结果: {output_csv}")

# 保存统计摘要
summary = {}

for ret_col in ['return_1', 'return_5', 'return_10', 'return_20']:
    if ret_col not in ic_df.columns:
        continue

    ic_values = ic_df[ret_col].dropna()
    if len(ic_values) == 0:
        continue

    period = ret_col.split('_')[1]

    summary[f'{period}min'] = {
        'ic_mean': float(ic_values.mean()),
        'ic_std': float(ic_values.std()),
        'ir': float(ic_values.mean() / ic_values.std()) if ic_values.std() > 0 else 0,
        'ic_abs_mean': float(ic_values.abs().mean()),
        'positive_ic_ratio': float((ic_values > 0).sum() / len(ic_values))
    }

results = {
    'test_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'data_period': f"{df['datetime'].iloc[0]} ~ {df['datetime'].iloc[-1]}",
    'data_rows': len(df),
    'factors_count': len(factors.columns),
    'p0_factors_count': len(p0_cols),
    'calc_time': elapsed,
    'ic_summary': summary,
    'top_10_factors': top_factors.to_dict('records') if 'return_1' in ic_df.columns else []
}

output_json = '/home/mingrui/research/cta-quant/swarm_output/p0_validation_results.json'
with open(output_json, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(f"  [OK] 验证结果: {output_json}")
print()

print("=" * 80)
print("[SUCCESS] P0因子效果验证完成")
print("=" * 80)
print()

print("关键发现:")
print(f"  - P0因子数量: {len(p0_cols)}")
print(f"  - 因子计算耗时: {elapsed:.2f}秒")

if summary:
    print(f"  - 1分钟IC均值: {summary.get('1min', {}).get('ic_mean', 0):.4f}")
    print(f"  - 1分钟IR: {summary.get('1min', {}).get('ir', 0):.4f}")

print()
