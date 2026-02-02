#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复版：factors_3layer_main.py

修复问题：
1. 1分钟因子索引与5m/15m对齐后的索引不匹配
2. 导致concat时1m列全为NaN

修复方案：
- 在concat之前，确保factors_1m的索引与df_1m一致
- 或者对factors_5m/15m也应用相同的warmup截断
"""

# 原文件第242-251行的修复版本
def calculate_multiperiod_factors_fixed(
    df_1m: pd.DataFrame,
    n_jobs: int = 256,
    warmup_periods: int = 0
) -> pd.DataFrame:
    """
    修复版：计算多周期因子（1m/5m/15m）

    修复了1分钟因子索引对齐问题
    """
    import pandas as pd
    import time
    from factors_numba_parallel import calculate_single_period_factors
    from multiperiod_calculator import resample_to_5m, resample_to_15m, align_to_1m

    print("\n" + "="*80)
    print("计算多周期因子（1m/5m/15m）- 修复版")
    print("="*80)
    print(f"1分钟数据: {len(df_1m):,} 条")
    print(f"并行核心: {n_jobs}")
    print(f"预热期: {warmup_periods} 条")

    start_time = time.time()

    # ========== 步骤1: 聚合数据 ==========
    print(f"\n{'='*60}")
    print("步骤1/4: 聚合高周期数据")
    print(f"{'='*60}")

    df_5m = resample_to_5m(df_1m)
    df_15m = resample_to_15m(df_1m)

    print(f"  1分钟: {len(df_1m):,} 条")
    print(f"  5分钟: {len(df_5m):,} 条")
    print(f"  15分钟: {len(df_15m):,} 条")

    # ========== 步骤2: 计算各周期因子 ==========
    print(f"\n{'='*60}")
    print("步骤2/4: 计算各周期因子")
    print(f"{'='*60}")

    # 计算1分钟因子（连续周期=6，暂时不应用预热期）
    factors_1m_raw = calculate_single_period_factors(
        df_1m,
        suffix='_1m',
        consecutive_periods=6,
        n_jobs=n_jobs,
        warmup_periods=0  # 修复：暂时不去掉预热期
    )

    # 计算5分钟因子
    warmup_5m = warmup_periods // 5 if warmup_periods > 0 else 0
    factors_5m = calculate_single_period_factors(
        df_5m,
        suffix='_5m',
        consecutive_periods=3,
        n_jobs=n_jobs,
        warmup_periods=0  # 修复：暂时不去掉预热期
    )

    # 计算15分钟因子
    warmup_15m = warmup_periods // 15 if warmup_periods > 0 else 0
    factors_15m = calculate_single_period_factors(
        df_15m,
        suffix='_15m',
        consecutive_periods=3,
        n_jobs=n_jobs,
        warmup_periods=0  # 修复：暂时不去掉预热期
    )

    # ========== 步骤3: 对齐索引 ==========
    print(f"\n{'='*60}")
    print("步骤3/4: 对齐高周期因子到1分钟")
    print(f"{'='*60}")

    # 添加datetime列用于对齐
    factors_5m_with_time = factors_5m.copy()
    factors_5m_with_time['datetime'] = df_5m['datetime'].values

    factors_15m_with_time = factors_15m.copy()
    factors_15m_with_time['datetime'] = df_15m['datetime'].values

    # 对齐到1分钟
    factors_5m_aligned = align_to_1m(factors_5m_with_time, df_1m)
    factors_15m_aligned = align_to_1m(factors_15m_with_time, df_1m)

    print(f"  1分钟: {factors_1m_raw.shape}")
    print(f"  5分钟对齐: {factors_5m_aligned.shape}")
    print(f"  15分钟对齐: {factors_15m_aligned.shape}")

    # 验证索引一致性
    print(f"\n[索引验证]")
    print(f"  1m索引范围: {factors_1m_raw.index[0]}-{factors_1m_raw.index[-1]}")
    print(f"  5m索引范围: {factors_5m_aligned.index[0]}-{factors_5m_aligned.index[-1]}")
    print(f"  15m索引范围: {factors_15m_aligned.index[0]}-{factors_15m_aligned.index[-1]}")

    # ========== 步骤4: 合并因子 ==========
    print(f"\n{'='*60}")
    print("步骤4/4: 合并多周期因子")
    print(f"{'='*60}")

    # 修复：确保索引一致
    multiperiod_factors = pd.concat([
        factors_1m_raw,
        factors_5m_aligned,
        factors_15m_aligned
    ], axis=1)

    # 修复：在合并后统一应用预热期截断
    if warmup_periods > 0:
        print(f"\n[应用预热期截断]")
        print(f"  截断前: {len(multiperiod_factors)}行")
        multiperiod_factors = multiperiod_factors.iloc[warmup_periods:].copy()
        print(f"  截断后: {len(multiperiod_factors)}行")

    elapsed = time.time() - start_time

    print(f"\n{'='*80}")
    print("[SUCCESS] 多周期因子计算完成")
    print(f"{'='*80}")
    print(f"  总因子数: {multiperiod_factors.shape[1]} 列")
    print(f"  数据行数: {multiperiod_factors.shape[0]:,} 条")
    print(f"  总耗时: {elapsed:.1f}秒")
    print(f"  平均速度: {multiperiod_factors.shape[1]/elapsed:.1f} 列/秒")
    print(f"{'='*80}\n")

    # 验证1分钟数据
    cols_1m = [c for c in multiperiod_factors.columns if '_1m' in c]
    nan_1m = multiperiod_factors[cols_1m].isna().sum().sum()
    print(f"[数据质量检查]")
    print(f"  1分钟列NaN数: {nan_1m}/{len(multiperiod_factors) * len(cols_1m)}")
    if nan_1m == len(multiperiod_factors) * len(cols_1m):
        print("  ⚠️ 警告：1分钟列全为NaN！")
    else:
        print(f"  ✅ 1分钟列有效率: {(1 - nan_1m/(len(multiperiod_factors)*len(cols_1m)))*100:.2f}%")

    return multiperiod_factors


if __name__ == "__main__":
    import numpy as np
    import pandas as pd

    # 测试修复
    print("="*80)
    print("测试修复版多周期计算")
    print("="*80)

    # 生成测试数据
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

    # 计算因子
    factors = calculate_multiperiod_factors_fixed(df, n_jobs=256, warmup_periods=100)

    # 检查最后40行
    last_40 = factors.tail(40)
    cols_1m = [c for c in last_40.columns if '_1m' in c]
    nan_1m = last_40[cols_1m].isna().sum().sum()

    print(f"\n最后40行数据检查:")
    print(f"  1分钟列数: {len(cols_1m)}")
    print(f"  NaN数: {nan_1m}/{40 * len(cols_1m)}")

    if nan_1m == 0:
        print("  ✅ 修复成功：1分钟列有值！")
    elif nan_1m < 40 * len(cols_1m):
        print(f"  ⚠️ 部分修复：还有{nan_1m}个NaN")
    else:
        print("  ❌ 修复失败：1分钟列仍然全为NaN")
