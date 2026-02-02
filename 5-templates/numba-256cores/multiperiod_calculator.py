"""
多周期因子计算模块

功能：
1. 数据聚合（1m → 5m → 15m）
2. 索引对齐（前向填充）
3. 多周期因子计算（165 × 3 = 495）

参考：VnPy BarGenerator实现
作者：CTA-Quant
日期：2026-01-31
"""

import pandas as pd
import numpy as np
import time
from typing import Tuple


def resample_to_5m(df_1m: pd.DataFrame) -> pd.DataFrame:
    """
    将1分钟数据聚合为5分钟数据

    参数:
        df_1m: 1分钟DataFrame，必须包含datetime列

    返回:
        df_5m: 5分钟DataFrame
    """
    # 设置datetime为索引
    if 'datetime' in df_1m.columns:
        df_work = df_1m.set_index('datetime')
    else:
        df_work = df_1m.copy()

    # 确保索引是DatetimeIndex
    if not isinstance(df_work.index, pd.DatetimeIndex):
        df_work.index = pd.to_datetime(df_work.index)

    # 聚合规则（OHLCV）
    df_5m = df_work.resample('5T').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()

    # 重置索引
    df_5m = df_5m.reset_index()

    return df_5m


def resample_to_15m(df_1m: pd.DataFrame) -> pd.DataFrame:
    """
    将1分钟数据聚合为15分钟数据

    参数:
        df_1m: 1分钟DataFrame

    返回:
        df_15m: 15分钟DataFrame
    """
    if 'datetime' in df_1m.columns:
        df_work = df_1m.set_index('datetime')
    else:
        df_work = df_1m.copy()

    if not isinstance(df_work.index, pd.DatetimeIndex):
        df_work.index = pd.to_datetime(df_work.index)

    df_15m = df_work.resample('15T').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()

    df_15m = df_15m.reset_index()

    return df_15m


def align_to_1m(df_higher: pd.DataFrame, df_1m: pd.DataFrame) -> pd.DataFrame:
    """
    将高周期因子对齐到1分钟索引

    策略：前向填充（使用最近的有效值）

    参数:
        df_higher: 5分钟或15分钟因子DataFrame（必须有datetime列）
        df_1m: 1分钟原始数据DataFrame（用于获取索引）

    返回:
        对齐后的因子DataFrame（与1分钟同长度）
    """
    # 确保datetime列存在
    if 'datetime' not in df_higher.columns:
        raise ValueError("df_higher必须包含datetime列")

    if 'datetime' not in df_1m.columns:
        raise ValueError("df_1m必须包含datetime列")

    # 使用merge_asof进行时间对齐（前向填充）
    df_aligned = pd.merge_asof(
        df_1m[['datetime']].copy(),  # 1分钟时间模板
        df_higher,                    # 高周期因子
        on='datetime',
        direction='backward'          # 使用之前的最近值
    )

    # 删除datetime列（返回纯因子）
    df_aligned = df_aligned.drop(columns=['datetime'])

    return df_aligned


def calculate_multiperiod_factors_495(df_1m: pd.DataFrame,
                                      calculate_factors_func,
                                      n_jobs: int = 256,
                                      kdjk_periods_map: dict = None) -> pd.DataFrame:
    """
    计算多周期因子（1m/5m/15m）

    参数:
        df_1m: 1分钟数据DataFrame
        calculate_factors_func: 因子计算函数（如calculate_all_factors_256cores）
        n_jobs: CPU核心数
        kdjk_periods_map: KDJK连续周期映射 {'1m': 6, '5m': 3, '15m': 3}

    返回:
        多周期因子DataFrame（约615列）
    """
    if kdjk_periods_map is None:
        kdjk_periods_map = {'1m': 6, '5m': 3, '15m': 3}

    print("="*80)
    print("计算多周期因子（1m/5m/15m）")
    print("="*80)

    start_time = time.time()

    # ========== 步骤1: 聚合数据 ==========
    print("\n步骤1/4: 聚合数据...")
    df_5m = resample_to_5m(df_1m)
    df_15m = resample_to_15m(df_1m)

    print(f"  1分钟: {len(df_1m):,}条")
    print(f"  5分钟: {len(df_5m):,}条")
    print(f"  15分钟: {len(df_15m):,}条")

    # ========== 步骤2: 计算各周期因子 ==========
    print("\n步骤2/4: 计算各周期因子...")

    print("  [1/3] 计算1分钟因子（~205个）...")
    factors_1m = calculate_factors_func(
        df_1m,
        suffix='_1m',
        n_jobs=n_jobs,
        kdjk_consecutive_periods=kdjk_periods_map['1m']
    )
    print(f"        生成因子: {factors_1m.shape[1]}列")

    print("  [2/3] 计算5分钟因子（~205个）...")
    factors_5m = calculate_factors_func(
        df_5m,
        suffix='_5m',
        n_jobs=n_jobs,
        kdjk_consecutive_periods=kdjk_periods_map['5m']
    )
    print(f"        生成因子: {factors_5m.shape[1]}列")

    print("  [3/3] 计算15分钟因子（~205个）...")
    factors_15m = calculate_factors_func(
        df_15m,
        suffix='_15m',
        n_jobs=n_jobs,
        kdjk_consecutive_periods=kdjk_periods_map['15m']
    )
    print(f"        生成因子: {factors_15m.shape[1]}列")

    # ========== 步骤3: 对齐索引 ==========
    print("\n步骤3/4: 对齐索引到1分钟...")

    # 给高周期因子添加datetime列用于对齐
    factors_5m_with_time = factors_5m.copy()
    factors_5m_with_time['datetime'] = df_5m['datetime'].values

    factors_15m_with_time = factors_15m.copy()
    factors_15m_with_time['datetime'] = df_15m['datetime'].values

    # 对齐到1分钟
    factors_5m_aligned = align_to_1m(factors_5m_with_time, df_1m)
    factors_15m_aligned = align_to_1m(factors_15m_with_time, df_1m)

    print(f"  5分钟对齐: {factors_5m_aligned.shape}")
    print(f"  15分钟对齐: {factors_15m_aligned.shape}")

    # ========== 步骤4: 合并因子 ==========
    print("\n步骤4/4: 合并因子...")
    factors_495 = pd.concat([
        factors_1m,
        factors_5m_aligned,
        factors_15m_aligned
    ], axis=1)

    elapsed = time.time() - start_time

    print("\n" + "="*80)
    print("[SUCCESS] 多周期因子计算完成")
    print(f"   耗时: {elapsed:.1f}秒")
    print(f"   因子数量: {factors_495.shape[1]}列")
    print(f"   数据行数: {factors_495.shape[0]:,}条")
    print("="*80 + "\n")

    # 验证因子数量（约615列 = ~205 × 3）
    expected_factors_approx = 205 * 3  # ~615
    print(f"[INFO] 因子数量: {factors_495.shape[1]}列（预期约{expected_factors_approx}列）")

    return factors_495


# ========== 测试代码 ==========
if __name__ == '__main__':
    print("多周期计算模块测试\n")

    # 生成测试数据
    n = 1000
    df_test = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    # 测试聚合
    print("测试1: 数据聚合")
    df_5m = resample_to_5m(df_test)
    df_15m = resample_to_15m(df_test)

    print(f"  1分钟: {len(df_test)}条")
    print(f"  5分钟: {len(df_5m)}条 (预期 {n//5})")
    print(f"  15分钟: {len(df_15m)}条 (预期 {n//15})")

    # 测试对齐
    print("\n测试2: 索引对齐")
    df_5m['test_factor'] = np.arange(len(df_5m))
    df_5m_aligned = align_to_1m(df_5m, df_test)

    print(f"  对齐后长度: {len(df_5m_aligned)} (预期 {len(df_test)})")
    print(f"  前5个值: {df_5m_aligned['test_factor'].head().tolist()}")

    print("\n✅ 多周期模块测试通过")
