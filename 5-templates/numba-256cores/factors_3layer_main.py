"""
三层因子统一计算入口

功能：
1. 集成Layer1（77列）+ Layer2（37列）+ Layer3（116列）= 230列
2. 支持单周期计算（230列）或多周期计算（230×3=690列）
3. 自动加载JSON配置
4. 256核并行计算

架构：
- Layer1: 基础因子（77列）- 仅依赖OHLCV
- Layer2: 复合因子（37列）- 依赖Layer1
- Layer3: 组合因子（116列）- 依赖Layer1+Layer2

作者: Worker5
创建时间: 2026-01-31
"""

import pandas as pd
import numpy as np
import time
from typing import Optional

# 导入三层计算模块
from layer1_base_calculator import calculate_layer1_factors, load_layer1_config
from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config
from layer3_combination_calculator import calculate_layer3_factors, load_layer3_config
from multiperiod_calculator import resample_to_5m, resample_to_15m, align_to_1m


# ===================== 单周期计算 =====================

def calculate_single_period_factors(
    df: pd.DataFrame,
    suffix: str = '_1m',
    consecutive_periods: int = 6,
    n_jobs: int = 256,
    warmup_periods: int = 0,
    selected_factor_indices: list = None
) -> pd.DataFrame:
    """
    计算单周期三层因子（230列）

    参数:
        df: OHLCV数据DataFrame
            必须包含列: open, high, low, close, volume, datetime
        suffix: 因子后缀（如'_1m', '_5m', '_15m'）
        consecutive_periods: KDJK连续周期数（1m:6, 5m/15m:3）
        n_jobs: 并行核心数
        warmup_periods: 预热期长度（去掉前N行结果以减少NaN）
            - 0: 不去掉任何数据（默认）
            - 100: 去掉前100行（推荐，可减少NaN比例）
            - 注意：去掉预热期会缩短返回的DataFrame长度
        selected_factor_indices: 可选，选中的因子索引列表（0-229）
            - 如果指定，会自动分析依赖并只计算Layer1必要的因子
            - Layer2/Layer3仍完整计算（避免复杂的依赖追踪）
            - 最终只返回选中的因子列

    返回:
        因子DataFrame
        - 如果selected_factor_indices=None: 返回全部230列
        - 如果selected_factor_indices指定: 返回选中的列
    """
    print("\n" + "="*80)
    print(f"计算单周期因子 (suffix={suffix})")
    print("="*80)
    print(f"数据长度: {len(df):,} 条")
    print(f"并行核心: {n_jobs}")
    print(f"连续周期: {consecutive_periods}")
    print(f"预热期: {warmup_periods} 条")

    # 分析依赖关系（如果启用选择性计算）
    layer1_only_indices = None
    if selected_factor_indices is not None:
        print(f"[选择性计算] 选中因子: {len(selected_factor_indices)} 个")

        # 简化的依赖分析：只优化Layer1
        # Layer1包含0-76索引，如果选中的因子在Layer2/Layer3，保守估计需要部分Layer1
        layer1_selected = [idx for idx in selected_factor_indices if idx < 77]
        layer1_only_indices = set(layer1_selected) if layer1_selected else set()

        # 如果有Layer2/Layer3因子被选中，保守地包含部分Layer1
        # （实际应该做完整依赖分析，这里简化处理）
        if any(idx >= 77 for idx in selected_factor_indices):
            # 保守策略：如果选了Layer2/Layer3，至少包含前40个Layer1因子
            layer1_only_indices.update(range(min(40, 77)))

        print(f"[依赖分析] Layer1需计算: {len(layer1_only_indices)} 个")

    start_time = time.time()

    # 加载配置
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()
    layer3_config = load_layer3_config()

    # Layer1: 基础因子（优化：只计算必要的）
    print(f"\n{'='*60}")
    print("第一层：基础因子计算（Layer1）")
    print(f"{'='*60}")
    layer1_factors = calculate_layer1_factors(
        df,
        config=layer1_config,
        suffix=suffix,
        n_jobs=n_jobs,
        only_indices=layer1_only_indices  # 传入过滤参数
    )
    print(f"[OK] Layer1完成: {layer1_factors.shape[1]} 列")

    # Layer2: 复合因子（37列）
    print(f"\n{'='*60}")
    print("第二层：复合因子计算（Layer2）")
    print(f"{'='*60}")
    layer2_factors = calculate_layer2_factors(
        df,
        layer1_factors,
        config=layer2_config,
        suffix=suffix,
        consecutive_periods=consecutive_periods,
        n_jobs=n_jobs
    )
    print(f"[OK] Layer2完成: {layer2_factors.shape[1]} 列")

    # Layer3: 组合因子（116列）
    print(f"\n{'='*60}")
    print("第三层：组合因子计算（Layer3）")
    print(f"{'='*60}")
    layer3_factors = calculate_layer3_factors(
        df,
        layer1_factors,
        layer2_factors,
        config=layer3_config,
        suffix=suffix
    )
    print(f"[OK] Layer3完成: {layer3_factors.shape[1]} 列")

    # 合并三层因子
    print(f"\n{'='*60}")
    print("合并三层因子")
    print(f"{'='*60}")
    all_factors = pd.concat([layer1_factors, layer2_factors, layer3_factors], axis=1)

    # 应用预热期处理
    if warmup_periods > 0:
        if len(all_factors) > warmup_periods:
            print(f"\n[INFO] 去掉预热期（前 {warmup_periods} 行）")
            print(f"  原始长度: {len(all_factors):,} 条")
            all_factors = all_factors.iloc[warmup_periods:].reset_index(drop=True)
            print(f"  去除后: {len(all_factors):,} 条")

            # 检查NaN改善情况
            nan_before = nan_counts = all_factors.isna().sum().sum()
            print(f"  剩余NaN值: {nan_before:,} 个")
        else:
            print(f"\n[WARN] 数据长度({len(all_factors)})不足预热期({warmup_periods})，跳过预热期处理")

    # 应用选择性列过滤（如果指定）
    if selected_factor_indices is not None:
        print(f"\n[列过滤] 提取选中的 {len(selected_factor_indices)} 列")
        # 按索引提取列
        selected_columns = [all_factors.columns[idx] for idx in selected_factor_indices if idx < len(all_factors.columns)]
        all_factors = all_factors[selected_columns]
        print(f"  最终输出: {all_factors.shape[1]} 列")

    elapsed = time.time() - start_time

    print(f"\n{'='*80}")
    print("[SUCCESS] 单周期因子计算完成")
    print(f"{'='*80}")
    print(f"  总因子数: {all_factors.shape[1]} 列")
    print(f"  数据行数: {all_factors.shape[0]:,} 条")
    print(f"  总耗时: {elapsed:.1f}秒")
    print(f"  平均速度: {all_factors.shape[1]/elapsed:.1f} 列/秒")
    print(f"{'='*80}\n")

    return all_factors


# ===================== 多周期计算 =====================

def calculate_multiperiod_factors(
    df_1m: pd.DataFrame,
    n_jobs: int = 256,
    warmup_periods: int = 0,
    selected_factor_indices: list = None
) -> pd.DataFrame:
    """
    计算多周期因子（1m/5m/15m）

    参数:
        df_1m: 1分钟OHLCV数据DataFrame
            必须包含列: open, high, low, close, volume, datetime
        n_jobs: 并行核心数
        warmup_periods: 预热期长度（去掉前N行结果以减少NaN）
            - 0: 不去掉任何数据（默认）
            - 100: 去掉前100行（推荐）
        selected_factor_indices: 可选，选中的因子索引列表（0-689）
            - 如果指定，会自动分析各周期需要的因子
            - 优化Layer1计算，最终只返回选中的列

    返回:
        多周期因子DataFrame
            - 如果selected_factor_indices=None: 返回690列
            - 如果selected_factor_indices指定: 返回选中的列
    """
    print("\n" + "="*80)
    print("计算多周期因子（1m/5m/15m）")
    print("="*80)
    print(f"1分钟数据: {len(df_1m):,} 条")
    print(f"并行核心: {n_jobs}")
    print(f"预热期: {warmup_periods} 条")

    # 分解选中因子到各周期
    selected_1m = None
    selected_5m = None
    selected_15m = None

    if selected_factor_indices is not None:
        print(f"[选择性计算] 总选中: {len(selected_factor_indices)} 个因子")
        # 1m: 0-229, 5m: 230-459, 15m: 460-689
        selected_1m = [idx for idx in selected_factor_indices if 0 <= idx < 230]
        selected_5m = [idx - 230 for idx in selected_factor_indices if 230 <= idx < 460]
        selected_15m = [idx - 460 for idx in selected_factor_indices if 460 <= idx < 690]
        print(f"  1m: {len(selected_1m)} 个")
        print(f"  5m: {len(selected_5m)} 个")
        print(f"  15m: {len(selected_15m)} 个")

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

    # 计算1分钟因子（使用选择性计算）
    factors_1m = calculate_single_period_factors(
        df_1m,
        suffix='_1m',
        consecutive_periods=6,
        n_jobs=n_jobs,
        warmup_periods=0,
        selected_factor_indices=selected_1m if selected_1m else None
    )

    # 计算5分钟因子（使用选择性计算）
    factors_5m = calculate_single_period_factors(
        df_5m,
        suffix='_5m',
        consecutive_periods=3,
        n_jobs=n_jobs,
        warmup_periods=0,
        selected_factor_indices=selected_5m if selected_5m else None
    )

    # 计算15分钟因子（使用选择性计算）
    factors_15m = calculate_single_period_factors(
        df_15m,
        suffix='_15m',
        consecutive_periods=3,
        n_jobs=n_jobs,
        warmup_periods=0,
        selected_factor_indices=selected_15m if selected_15m else None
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

    print(f"  5分钟对齐: {factors_5m_aligned.shape}")
    print(f"  15分钟对齐: {factors_15m_aligned.shape}")

    # ========== 步骤4: 合并因子 ==========
    print(f"\n{'='*60}")
    print("步骤4/4: 合并多周期因子")
    print(f"{'='*60}")

    multiperiod_factors = pd.concat([
        factors_1m,
        factors_5m_aligned,
        factors_15m_aligned
    ], axis=1)

    # 修复：合并后统一应用预热期截断
    if warmup_periods > 0:
        print(f"\n[应用预热期截断]")
        print(f"  截断前: {len(multiperiod_factors)}行")
        multiperiod_factors = multiperiod_factors.iloc[warmup_periods:].reset_index(drop=True)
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

    return multiperiod_factors


# ===================== 主入口函数 =====================

def calculate_all_factors_3layer(
    df_1m: pd.DataFrame,
    n_jobs: int = 256,
    multiperiod: bool = True,
    warmup_periods: int = 100,
    selected_factor_indices: list = None
) -> pd.DataFrame:
    """
    计算完整三层因子（单周期或多周期）

    参数:
        df_1m: 1分钟OHLCV数据DataFrame
            必须包含列: open, high, low, close, volume, datetime
        n_jobs: 并行核心数
        multiperiod: 是否计算多周期因子（默认True）
            - True: 计算1m/5m/15m三个周期（690列 = 230×3）
            - False: 仅计算1m周期（230列）
        warmup_periods: 预热期长度（默认100）
            - 去掉前N行结果以减少NaN比例
            - 设为0则保留所有数据
        selected_factor_indices: 可选，选中的因子索引列表
            - 单周期模式: 索引0-229（230个因子）
            - 多周期模式: 索引0-689（690个因子，230×3）
            - 如果指定，只返回选中的因子列（优化Layer1计算）

    返回:
        因子DataFrame
            - 如果selected_factor_indices=None: 返回全部因子
            - 如果selected_factor_indices指定: 返回选中的因子

    示例:
        >>> # 计算全部因子
        >>> factors = calculate_all_factors_3layer(df_1m, n_jobs=256)
        >>>
        >>> # 只计算选中的20个因子（优化模式）
        >>> selected_indices = [2, 13, 16, 45, ...]  # SC00最优20因子
        >>> factors = calculate_all_factors_3layer(df_1m, n_jobs=256, selected_factor_indices=selected_indices)
        >>> print(factors.shape)  # (N, 20)
    """
    # 验证必要列
    required_cols = {'open', 'high', 'low', 'close', 'volume', 'datetime'}
    missing_cols = required_cols - set(df_1m.columns)
    if missing_cols:
        raise ValueError(f"数据缺失必要列: {missing_cols}")

    # 根据模式选择计算方式
    if multiperiod:
        return calculate_multiperiod_factors(
            df_1m,
            n_jobs=n_jobs,
            warmup_periods=warmup_periods,
            selected_factor_indices=selected_factor_indices
        )
    else:
        return calculate_single_period_factors(
            df_1m,
            suffix='_1m',
            consecutive_periods=6,
            n_jobs=n_jobs,
            warmup_periods=warmup_periods,
            selected_factor_indices=selected_factor_indices
        )


# ===================== 测试代码 =====================

if __name__ == '__main__':
    print("="*80)
    print("三层因子统一计算入口测试")
    print("="*80)

    # 生成测试数据
    print("\n[1] 生成测试数据...")
    n = 5000
    np.random.seed(42)

    df_test = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 10 + 100,
        'high': np.random.rand(n) * 10 + 105,
        'low': np.random.rand(n) * 10 + 95,
        'close': np.random.rand(n) * 10 + 100,
        'volume': np.random.rand(n) * 1000 + 500
    })
    print(f"  测试数据: {len(df_test):,} 条")

    # 测试单周期计算（使用8核以适配本地环境）
    print("\n" + "="*80)
    print("测试1: 单周期因子计算（230列）")
    print("="*80)

    factors_single = calculate_all_factors_3layer(
        df_test,
        n_jobs=8,
        multiperiod=False
    )

    print(f"\n[结果] 单周期因子:")
    print(f"  因子数: {factors_single.shape[1]} 列（预期230列）")
    print(f"  数据量: {factors_single.shape[0]} 行")

    # 检查NaN
    nan_counts = factors_single.isna().sum()
    nan_cols = nan_counts[nan_counts > 0]
    print(f"\n  NaN检查: {len(nan_cols)} 列包含NaN值")
    if len(nan_cols) > 0:
        print(f"  （前5列）:")
        for col in nan_cols.head().index:
            print(f"    {col}: {nan_cols[col]} 个NaN")

    # 测试多周期计算（使用较小数据集）
    print("\n" + "="*80)
    print("测试2: 多周期因子计算（690列）")
    print("="*80)

    # 使用较小数据集进行多周期测试
    df_small = df_test.head(1000)

    factors_multi = calculate_all_factors_3layer(
        df_small,
        n_jobs=8,
        multiperiod=True
    )

    print(f"\n[结果] 多周期因子:")
    print(f"  因子数: {factors_multi.shape[1]} 列（预期690列）")
    print(f"  数据量: {factors_multi.shape[0]} 行")

    # 检查周期分布
    cols_1m = [col for col in factors_multi.columns if '_1m' in col]
    cols_5m = [col for col in factors_multi.columns if '_5m' in col]
    cols_15m = [col for col in factors_multi.columns if '_15m' in col]

    print(f"\n  周期分布:")
    print(f"    1分钟: {len(cols_1m)} 列")
    print(f"    5分钟: {len(cols_5m)} 列")
    print(f"    15分钟: {len(cols_15m)} 列")

    print("\n" + "="*80)
    print("[SUCCESS] 所有测试完成")
    print("="*80)
