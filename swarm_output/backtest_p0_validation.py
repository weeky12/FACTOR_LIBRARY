#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P0因子完整回测验证
对比588列（无P0）vs 684列（含P0）的策略性能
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
print("P0因子完整回测验证")
print("=" * 80)
print()

# =====================================================================
# STEP 1: 加载数据
# =====================================================================

print("[步骤1/6] 从vnpy数据库加载数据")
print("-" * 80)

engine = create_engine(
    'mysql+pymysql://root:open_pwd@localhost:3306/vnpy',
    pool_pre_ping=True,
    pool_recycle=3600
)

# 加载最近6个月数据进行回测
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
    AND datetime >= '2025-08-01'
    AND datetime <= '2026-01-31'
ORDER BY datetime
"""

print("  加载FG00 1分钟数据（2025-08-01至2026-01-31）...")
df = pd.read_sql(query, engine)
df['datetime'] = pd.to_datetime(df['timestamp'])
df = df[['datetime', 'open', 'high', 'low', 'close', 'volume']]

print(f"  [OK] 加载完成: {len(df):,}条数据")
print(f"  时间范围: {df['datetime'].iloc[0]} ~ {df['datetime'].iloc[-1]}")
print()

# =====================================================================
# STEP 2: 计算684列因子（含P0）
# =====================================================================

print("[步骤2/6] 计算684列因子（含P0）")
print("-" * 80)

start_time = time.time()

factors_684 = calculate_all_factors_3layer(
    df,
    n_jobs=256,
    multiperiod=True,
    warmup_periods=100
)

elapsed_684 = time.time() - start_time

print(f"  [OK] 计算完成")
print(f"  耗时: {elapsed_684:.2f}秒")
print(f"  输出: {len(factors_684)}行 × {len(factors_684.columns)}列")
print()

# 验证P0因子
p0_cols = [c for c in factors_684.columns if c.startswith('p')]
print(f"  P0因子数: {len(p0_cols)}列")
print()

# =====================================================================
# STEP 3: 计算588列因子（不含P0）
# =====================================================================

print("[步骤3/6] 计算588列因子（不含P0 - 对照组）")
print("-" * 80)

# 移除P0因子列
non_p0_cols = [c for c in factors_684.columns if not c.startswith('p')]
factors_588 = factors_684[non_p0_cols].copy()

print(f"  [OK] 移除P0因子")
print(f"  输出: {len(factors_588)}行 × {len(factors_588.columns)}列")
print()

# =====================================================================
# STEP 4: 数据质量分析
# =====================================================================

print("[步骤4/6] 数据质量分析")
print("-" * 80)

def analyze_quality(df, name):
    """分析数据质量"""
    print(f"  {name}:")

    total_cells = len(df) * len(df.columns)
    nan_count = df.isna().sum().sum()
    inf_count = np.isinf(df.select_dtypes(include=[np.number])).sum().sum()
    nan_pct = nan_count / total_cells * 100

    print(f"    总单元格: {total_cells:,}")
    print(f"    NaN: {nan_count:,} ({nan_pct:.3f}%)")
    print(f"    Inf: {inf_count:,}")
    print()

analyze_quality(factors_684, "684列（含P0）")
analyze_quality(factors_588, "588列（无P0）")

# =====================================================================
# STEP 5: 简单策略回测对比
# =====================================================================

print("[步骤5/6] 简单策略回测对比")
print("-" * 80)

def simple_backtest(factors_df, returns, name):
    """
    简单回测：使用因子和进行方向预测

    策略逻辑：
    - 计算所有因子的标准化和
    - sum > threshold: 做多
    - sum < -threshold: 做空
    - else: 空仓
    """
    print(f"  {name}:")

    # 标准化所有因子
    factors_norm = (factors_df - factors_df.mean()) / (factors_df.std() + 1e-8)

    # 计算因子和作为信号
    signal_score = factors_norm.sum(axis=1)

    # 生成交易信号
    threshold = signal_score.std() * 0.5  # 0.5倍标准差

    signals = pd.Series(0, index=signal_score.index)
    signals[signal_score > threshold] = 1   # 做多
    signals[signal_score < -threshold] = -1  # 做空

    # 计算策略收益
    strategy_returns = signals.shift(1) * returns  # 滞后1期
    strategy_returns = strategy_returns.fillna(0)

    # 计算累计收益
    cum_returns = (1 + strategy_returns).cumprod()

    # 计算指标
    total_return = cum_returns.iloc[-1] - 1
    sharpe = strategy_returns.mean() / strategy_returns.std() * np.sqrt(252 * 24 * 60) if strategy_returns.std() > 0 else 0

    # 计算最大回撤
    cum_max = cum_returns.cummax()
    drawdown = (cum_returns - cum_max) / cum_max
    max_drawdown = drawdown.min()

    # 统计交易次数
    trade_count = (signals.diff() != 0).sum()
    long_count = (signals == 1).sum()
    short_count = (signals == -1).sum()

    print(f"    总收益: {total_return*100:.2f}%")
    print(f"    Sharpe比率: {sharpe:.3f}")
    print(f"    最大回撤: {max_drawdown*100:.2f}%")
    print(f"    交易次数: {trade_count}")
    print(f"    做多次数: {long_count} ({long_count/len(signals)*100:.1f}%)")
    print(f"    做空次数: {short_count} ({short_count/len(signals)*100:.1f}%)")
    print()

    return {
        'total_return': total_return,
        'sharpe': sharpe,
        'max_drawdown': max_drawdown,
        'trade_count': trade_count,
        'long_count': long_count,
        'short_count': short_count,
        'signals': signals,
        'cum_returns': cum_returns
    }

# 计算实际收益（基于close价格）
# 对齐factors和price数据
price_data = df.set_index('datetime')['close']

# 找到共同的索引（因子数据会少一些，因为warmup）
# factors_684的索引是整数，需要映射回时间
# 由于factors返回的是截断后的数据，我们需要对齐

# 简化：使用最后N行对齐
n_factors = len(factors_684)
price_aligned = price_data.iloc[-n_factors:].reset_index(drop=True)
returns = price_aligned.pct_change().fillna(0)

# 重置索引以对齐
factors_684_reset = factors_684.reset_index(drop=True)
factors_588_reset = factors_588.reset_index(drop=True)

result_684 = simple_backtest(factors_684_reset, returns, "684列（含P0）")
result_588 = simple_backtest(factors_588_reset, returns, "588列（无P0）")

# =====================================================================
# STEP 6: 结果对比
# =====================================================================

print("[步骤6/6] 性能对比总结")
print("-" * 80)

print("  指标对比:")
print(f"    {'指标':<20} {'588列（无P0）':<20} {'684列（含P0）':<20} {'提升':<15}")
print("  " + "-" * 75)

def compare_metric(name, val_588, val_684, is_pct=True):
    """对比指标"""
    if is_pct:
        diff = val_684 - val_588
        print(f"    {name:<20} {val_588*100:>10.2f}% {val_684*100:>18.2f}% {diff*100:>13.2f}%")
    else:
        diff_pct = (val_684 - val_588) / abs(val_588) * 100 if val_588 != 0 else 0
        print(f"    {name:<20} {val_588:>15.3f} {val_684:>18.3f} {diff_pct:>12.1f}%")

compare_metric("总收益", result_588['total_return'], result_684['total_return'], True)
compare_metric("Sharpe比率", result_588['sharpe'], result_684['sharpe'], False)
compare_metric("最大回撤", result_588['max_drawdown'], result_684['max_drawdown'], True)

print()
print("  交易统计:")
print(f"    588列 - 交易次数: {result_588['trade_count']}, 做多: {result_588['long_count']}, 做空: {result_588['short_count']}")
print(f"    684列 - 交易次数: {result_684['trade_count']}, 做多: {result_684['long_count']}, 做空: {result_684['short_count']}")

print()
print("=" * 80)
print("[SUCCESS] P0因子回测验证完成")
print("=" * 80)

# 保存详细结果
output_file = '/home/mingrui/research/cta-quant/swarm_output/p0_backtest_results.json'
results = {
    'test_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'data_period': f"{df['datetime'].iloc[0]} ~ {df['datetime'].iloc[-1]}",
    'data_rows': len(df),
    'factors_684': {
        'columns': len(factors_684.columns),
        'rows': len(factors_684),
        'p0_factors': len(p0_cols),
        'calc_time': elapsed_684,
        'backtest': {
            'total_return': float(result_684['total_return']),
            'sharpe': float(result_684['sharpe']),
            'max_drawdown': float(result_684['max_drawdown']),
            'trade_count': int(result_684['trade_count']),
            'long_count': int(result_684['long_count']),
            'short_count': int(result_684['short_count'])
        }
    },
    'factors_588': {
        'columns': len(factors_588.columns),
        'rows': len(factors_588),
        'backtest': {
            'total_return': float(result_588['total_return']),
            'sharpe': float(result_588['sharpe']),
            'max_drawdown': float(result_588['max_drawdown']),
            'trade_count': int(result_588['trade_count']),
            'long_count': int(result_588['long_count']),
            'short_count': int(result_588['short_count'])
        }
    },
    'improvement': {
        'total_return': float(result_684['total_return'] - result_588['total_return']),
        'sharpe': float(result_684['sharpe'] - result_588['sharpe']),
        'max_drawdown': float(result_684['max_drawdown'] - result_588['max_drawdown'])
    }
}

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(f"\n详细结果已保存: {output_file}")
print()
