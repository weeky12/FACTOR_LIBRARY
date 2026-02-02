"""
三层因子完整测试脚本

测试覆盖：
1. 单周期因子计算（168列）
2. 多周期因子计算（504列）
3. 性能测试（256核并行）
4. 因子质量检查（NaN/Inf/零值）

作者: Worker5
创建时间: 2026-01-31
"""

import pandas as pd
import numpy as np
import time
import warnings
from factors_3layer_main import calculate_all_factors_3layer


def test_single_period():
    """
    测试1: 单周期因子计算（168列）
    """
    print("\n" + "="*80)
    print("测试1: 单周期因子计算（1m周期，168列）")
    print("="*80)

    # 生成测试数据
    n = 10000
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"\n测试数据: {len(df):,} 条")

    # 计算因子
    start_time = time.time()
    factors = calculate_all_factors_3layer(
        df,
        n_jobs=8,
        multiperiod=False
    )
    elapsed = time.time() - start_time

    # 验证结果
    print(f"\n{'='*60}")
    print("验证结果")
    print(f"{'='*60}")

    # 验证1: 因子数量
    expected_cols = 204
    actual_cols = factors.shape[1]
    status = "✓" if actual_cols == expected_cols else "✗"
    print(f"  {status} 因子数量: {actual_cols} 列（预期 {expected_cols} 列）")

    # 验证2: 数据长度
    status = "✓" if len(factors) == len(df) else "✗"
    print(f"  {status} 数据长度: {len(factors)} 行（预期 {len(df)} 行）")

    # 验证3: NaN检查
    nan_counts = factors.isna().sum()
    nan_cols = nan_counts[nan_counts > 0]
    print(f"\n  NaN值检查: {len(nan_cols)} 列包含NaN")
    if len(nan_cols) > 0:
        print(f"    （显示前5列）:")
        for col in nan_cols.head().index:
            pct = nan_counts[col] / len(factors) * 100
            print(f"    - {col}: {nan_counts[col]} 个NaN ({pct:.1f}%)")

    # 验证4: Inf检查
    inf_cols = []
    for col in factors.columns:
        if np.isinf(factors[col]).any():
            inf_cols.append(col)

    status = "✓" if len(inf_cols) == 0 else "✗"
    print(f"\n  {status} Inf值检查: {len(inf_cols)} 列包含Inf")
    if len(inf_cols) > 0:
        print(f"    警告列: {inf_cols[:5]}")

    # 统计信息
    print(f"\n{'='*60}")
    print("性能统计")
    print(f"{'='*60}")
    print(f"  计算耗时: {elapsed:.1f}秒")
    print(f"  处理速度: {len(df)/elapsed:.0f} 行/秒")
    print(f"  因子生成速度: {factors.shape[1]/elapsed:.1f} 列/秒")

    return factors


def test_multiperiod():
    """
    测试2: 多周期因子计算（504列）
    """
    print("\n" + "="*80)
    print("测试2: 多周期因子计算（1m/5m/15m，504列）")
    print("="*80)

    # 生成测试数据（使用较小数据集以加快测试）
    n = 3000  # 3000条1分钟数据
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"\n测试数据: {len(df):,} 条（1分钟）")

    # 计算多周期因子
    start_time = time.time()
    factors = calculate_all_factors_3layer(
        df,
        n_jobs=8,
        multiperiod=True
    )
    elapsed = time.time() - start_time

    # 验证结果
    print(f"\n{'='*60}")
    print("验证结果")
    print(f"{'='*60}")

    # 验证1: 因子数量
    expected_cols = 612  # 204 × 3
    actual_cols = factors.shape[1]
    status = "✓" if actual_cols == expected_cols else "✗"
    print(f"  {status} 因子数量: {actual_cols} 列（预期 {expected_cols} 列）")

    # 验证2: 周期分布
    cols_1m = [col for col in factors.columns if '_1m' in col]
    cols_5m = [col for col in factors.columns if '_5m' in col]
    cols_15m = [col for col in factors.columns if '_15m' in col]

    print(f"\n  周期分布:")
    print(f"    1分钟: {len(cols_1m)} 列（预期 204 列）")
    print(f"    5分钟: {len(cols_5m)} 列（预期 204 列）")
    print(f"    15分钟: {len(cols_15m)} 列（预期 204 列）")

    # 验证3: 对齐检查
    status = "✓" if len(factors) == len(df) else "✗"
    print(f"\n  {status} 索引对齐: {len(factors)} 行（预期 {len(df)} 行）")

    # 验证4: NaN统计
    nan_1m = sum(factors[col].isna().sum() > 0 for col in cols_1m)
    nan_5m = sum(factors[col].isna().sum() > 0 for col in cols_5m)
    nan_15m = sum(factors[col].isna().sum() > 0 for col in cols_15m)

    print(f"\n  NaN值分布:")
    print(f"    1分钟: {nan_1m} 列包含NaN")
    print(f"    5分钟: {nan_5m} 列包含NaN")
    print(f"    15分钟: {nan_15m} 列包含NaN")

    # 性能统计
    print(f"\n{'='*60}")
    print("性能统计")
    print(f"{'='*60}")
    print(f"  计算耗时: {elapsed:.1f}秒")
    print(f"  处理速度: {len(df)/elapsed:.0f} 行/秒")
    print(f"  因子生成速度: {factors.shape[1]/elapsed:.1f} 列/秒")

    return factors


def test_performance():
    """
    测试3: 性能测试（256核）
    """
    print("\n" + "="*80)
    print("测试3: 性能测试（256核并行）")
    print("="*80)

    # 生成大规模测试数据
    n = 50000  # 5万条数据
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"\n测试数据: {len(df):,} 条（1分钟）")

    # 测试不同核心数的性能
    core_configs = [8, 16, 32, 64, 128, 256]
    results = []

    for n_cores in core_configs:
        print(f"\n{'='*60}")
        print(f"测试配置: {n_cores} 核")
        print(f"{'='*60}")

        try:
            start_time = time.time()
            factors = calculate_all_factors_3layer(
                df,
                n_jobs=n_cores,
                multiperiod=False
            )
            elapsed = time.time() - start_time

            result = {
                'cores': n_cores,
                'elapsed': elapsed,
                'speed': len(df) / elapsed,
                'factor_speed': factors.shape[1] / elapsed
            }
            results.append(result)

            print(f"  耗时: {elapsed:.1f}秒")
            print(f"  处理速度: {len(df)/elapsed:.0f} 行/秒")
            print(f"  因子生成速度: {factors.shape[1]/elapsed:.1f} 列/秒")

        except Exception as e:
            print(f"  [ERROR] 测试失败: {e}")
            continue

    # 性能对比
    if len(results) > 0:
        print(f"\n{'='*60}")
        print("性能对比汇总")
        print(f"{'='*60}")
        print(f"{'核心数':<10} {'耗时(秒)':<12} {'处理速度(行/秒)':<20} {'因子速度(列/秒)':<20}")
        print("-" * 60)

        for r in results:
            print(f"{r['cores']:<10} {r['elapsed']:<12.1f} {r['speed']:<20.0f} {r['factor_speed']:<20.1f}")

        # 计算加速比
        if len(results) > 1:
            baseline = results[0]['elapsed']
            print(f"\n  加速比（相对于{results[0]['cores']}核）:")
            for r in results:
                speedup = baseline / r['elapsed']
                print(f"    {r['cores']}核: {speedup:.2f}x")


def test_factor_quality():
    """
    测试4: 因子质量检查
    """
    print("\n" + "="*80)
    print("测试4: 因子质量检查")
    print("="*80)

    # 生成测试数据
    n = 5000
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"\n测试数据: {len(df):,} 条")

    # 计算因子
    factors = calculate_all_factors_3layer(
        df,
        n_jobs=8,
        multiperiod=False
    )

    # 质量检查
    print(f"\n{'='*60}")
    print("质量检查报告")
    print(f"{'='*60}")

    # 检查1: NaN值
    print("\n[1] NaN值检查")
    nan_counts = factors.isna().sum()
    total_nan = nan_counts.sum()
    nan_cols = nan_counts[nan_counts > 0]

    print(f"  包含NaN的列数: {len(nan_cols)}")
    print(f"  总NaN数量: {total_nan:,}")

    if len(nan_cols) > 0:
        print(f"\n  NaN比例最高的5列:")
        top_nan = nan_counts.nlargest(5)
        for col, count in top_nan.items():
            pct = count / len(factors) * 100
            print(f"    {col}: {count} ({pct:.1f}%)")

    # 检查2: Inf值
    print(f"\n[2] Inf值检查")
    inf_cols = []
    for col in factors.columns:
        if np.isinf(factors[col]).any():
            inf_count = np.isinf(factors[col]).sum()
            inf_cols.append((col, inf_count))

    print(f"  包含Inf的列数: {len(inf_cols)}")
    if len(inf_cols) > 0:
        print(f"\n  前5列:")
        for col, count in inf_cols[:5]:
            print(f"    {col}: {count} 个Inf")

    # 检查3: 零值统计
    print(f"\n[3] 零值检查")
    zero_cols = []
    for col in factors.columns:
        zero_count = (factors[col] == 0).sum()
        zero_pct = zero_count / len(factors) * 100
        if zero_pct > 50:  # 超过50%为零
            zero_cols.append((col, zero_count, zero_pct))

    print(f"  超过50%为零的列数: {len(zero_cols)}")
    if len(zero_cols) > 0:
        print(f"\n  前5列:")
        for col, count, pct in sorted(zero_cols, key=lambda x: x[2], reverse=True)[:5]:
            print(f"    {col}: {count} ({pct:.1f}%)")

    # 检查4: 值域统计
    print(f"\n[4] 值域统计")
    print(f"\n  前10列统计:")
    print(f"  {'列名':<30} {'最小值':<12} {'最大值':<12} {'均值':<12} {'标准差':<12}")
    print("-" * 80)

    for col in factors.columns[:10]:
        valid_data = factors[col].dropna()
        if len(valid_data) > 0:
            min_val = valid_data.min()
            max_val = valid_data.max()
            mean_val = valid_data.mean()
            std_val = valid_data.std()

            print(f"  {col:<30} {min_val:<12.4f} {max_val:<12.4f} {mean_val:<12.4f} {std_val:<12.4f}")

    # 检查5: 层级分布
    print(f"\n[5] 层级分布")

    layer1_cols = []
    layer2_cols = []
    layer3_cols = []

    # 简单分类（基于常见命名模式）
    for col in factors.columns:
        col_lower = col.lower()
        if any(x in col_lower for x in ['rsi', 'ema', 'sma', 'macd', 'atr', 'bband',
                                          'stoch', 'adx', 'di', 'cci', 'willr',
                                          'mfi', 'roc', 'mom', 'obv', 'sar', 'aroon',
                                          'adosc', 'kdj_k', 'kdj_d', 'kdj_j']):
            layer1_cols.append(col)
        elif any(x in col_lower for x in ['dma', 'cross', 'consecutive', 'high_level']):
            layer2_cols.append(col)
        elif col_lower.startswith('j') or col_lower.startswith('k'):
            layer3_cols.append(col)

    print(f"  Layer1（基础因子）: {len(layer1_cols)} 列")
    print(f"  Layer2（复合因子）: {len(layer2_cols)} 列")
    print(f"  Layer3（组合因子）: {len(layer3_cols)} 列")

    # 质量评分
    print(f"\n{'='*60}")
    print("质量评分")
    print(f"{'='*60}")

    score = 100
    issues = []

    if len(inf_cols) > 0:
        score -= 20
        issues.append(f"包含Inf值的列: {len(inf_cols)}")

    if total_nan > len(factors) * 0.1:
        score -= 15
        issues.append(f"NaN值过多: {total_nan:,}")

    if len(zero_cols) > len(factors.columns) * 0.2:
        score -= 10
        issues.append(f"零值列过多: {len(zero_cols)}")

    print(f"  综合评分: {score}/100")
    if len(issues) > 0:
        print(f"\n  发现问题:")
        for issue in issues:
            print(f"    - {issue}")
    else:
        print(f"\n  ✓ 因子质量良好")


# ===================== 主测试函数 =====================

def run_all_tests():
    """
    运行所有测试
    """
    print("="*80)
    print("三层因子完整测试套件")
    print("="*80)
    print("\n包含测试:")
    print("  1. 单周期因子计算（168列）")
    print("  2. 多周期因子计算（504列）")
    print("  3. 性能测试（256核并行）")
    print("  4. 因子质量检查")

    try:
        # 测试1: 单周期
        test_single_period()

        # 测试2: 多周期
        test_multiperiod()

        # 测试3: 性能测试（可选，耗时较长）
        # test_performance()

        # 测试4: 质量检查
        test_factor_quality()

        print("\n" + "="*80)
        print("[SUCCESS] 所有测试完成")
        print("="*80)

    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    # 禁用警告
    warnings.filterwarnings('ignore')

    # 运行所有测试
    run_all_tests()
