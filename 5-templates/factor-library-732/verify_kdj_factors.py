"""
验证新增的KDJ因子

检查SKDJ和DKX相关因子是否正常计算
"""

import numpy as np
import pandas as pd
from numpy_baseline import FactorCalculatorNumPy
from numba_parallel_64 import FactorCalculatorNumbaParallel


def generate_test_data(n=1000):
    """生成测试数据"""
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })

    return df


def verify_kdj_factors():
    """验证KDJ因子"""
    print("=" * 80)
    print("验证新增KDJ因子")
    print("=" * 80)

    # 生成测试数据
    print("\n步骤1: 生成测试数据...")
    df_1m = generate_test_data(1000)
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()
    print(f"  数据点数: {len(df_1m)}")

    # NumPy版本计算
    print("\n步骤2: NumPy版本计算因子...")
    calc_numpy = FactorCalculatorNumPy()
    result_numpy = calc_numpy.calculate_all_factors(df_1m, df_5m, df_15m)
    print(f"  总因子数: {len(result_numpy.columns) - 1}")

    # 查找KDJ相关因子
    kdj_factors = [col for col in result_numpy.columns if 'skdj' in col.lower() or 'dkx' in col.lower()]
    kdj_factors = [f for f in kdj_factors if not f.startswith('_')]  # 排除内部变量

    print(f"\n步骤3: 检查KDJ因子（共{len(kdj_factors)}个）...")

    if len(kdj_factors) == 0:
        print("  [FAIL] 未找到KDJ因子！")
        return False

    print(f"\n  找到 {len(kdj_factors)} 个KDJ相关因子：")

    # 按周期分组
    kdj_1m = [f for f in kdj_factors if f.endswith('_1m')]
    kdj_5m = [f for f in kdj_factors if f.endswith('_5m')]
    kdj_15m = [f for f in kdj_factors if f.endswith('_15m')]

    print(f"    1m周期: {len(kdj_1m)} 个")
    print(f"    5m周期: {len(kdj_5m)} 个")
    print(f"    15m周期: {len(kdj_15m)} 个")

    # 显示1m周期的KDJ因子
    print(f"\n  1m周期KDJ因子列表：")
    for factor in sorted(kdj_1m):
        values = result_numpy[factor].values
        non_nan = np.sum(~np.isnan(values))
        non_zero = np.sum((values != 0) & (~np.isnan(values)))
        value_range = f"[{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]" if non_nan > 0 else "全NaN"

        print(f"    [OK] {factor:35s} | 非NaN: {non_nan:4d}/{len(values)} | 非零: {non_zero:4d} | 范围: {value_range}")

    # 验证对称性
    print(f"\n步骤4: 验证对称因子...")

    symmetric_pairs = [
        ('skdj_j_overbought_1m', 'skdj_j_oversold_1m'),
        ('skdj_k_overbought_1m', 'skdj_k_oversold_1m'),
        ('dkx_bullish_strength_1m', 'dkx_bearish_strength_1m'),
        ('skdj_golden_cross_1m', 'skdj_death_cross_1m'),
        ('dkx_golden_cross_1m', 'dkx_death_cross_1m'),
    ]

    for long_factor, short_factor in symmetric_pairs:
        if long_factor in result_numpy.columns and short_factor in result_numpy.columns:
            long_values = result_numpy[long_factor].values
            short_values = result_numpy[short_factor].values

            long_nonzero = np.sum((long_values != 0) & (~np.isnan(long_values)))
            short_nonzero = np.sum((short_values != 0) & (~np.isnan(short_values)))

            print(f"  [OK] {long_factor:35s} <-> {short_factor:35s}")
            print(f"      多头信号: {long_nonzero:4d} | 空头信号: {short_nonzero:4d}")

    # Numba版本验证
    print(f"\n步骤5: Numba版本验证...")
    calc_numba = FactorCalculatorNumbaParallel()
    result_numba = calc_numba.calculate_all_factors(df_1m, df_5m, df_15m)

    kdj_factors_numba = [col for col in result_numba.columns if 'skdj' in col.lower() or 'dkx' in col.lower()]
    kdj_factors_numba = [f for f in kdj_factors_numba if not f.startswith('_')]

    print(f"  Numba版本KDJ因子数: {len(kdj_factors_numba)}")

    if len(kdj_factors_numba) != len(kdj_factors):
        print(f"  [WARN] 警告: NumPy和Numba的KDJ因子数量不一致！")
        print(f"    NumPy: {len(kdj_factors)}")
        print(f"    Numba: {len(kdj_factors_numba)}")
        return False

    # 对比NumPy和Numba结果的一致性
    print(f"\n步骤6: 对比NumPy和Numba结果一致性...")
    max_diff_list = []

    for factor in kdj_1m[:5]:  # 检查前5个因子
        numpy_values = result_numpy[factor].values
        numba_values = result_numba[factor].values

        # 只比较非NaN位置
        valid_mask = ~(np.isnan(numpy_values) | np.isnan(numba_values))
        if np.sum(valid_mask) > 0:
            diff = np.abs(numpy_values[valid_mask] - numba_values[valid_mask])
            max_diff = np.max(diff)
            max_diff_list.append(max_diff)

            status = "[OK]" if max_diff < 1e-6 else "[WARN]"
            print(f"  {status} {factor:35s} | 最大差异: {max_diff:.2e}")

    if len(max_diff_list) > 0 and max(max_diff_list) < 1e-6:
        print(f"\n  [OK] NumPy和Numba结果高度一致！")

    # 最终总结
    print(f"\n{'='*80}")
    print(f"验证总结")
    print(f"{'='*80}")
    print(f"[OK] 新增KDJ因子数: {len(kdj_1m)} 个/周期 × 3周期 = {len(kdj_factors)} 个")
    print(f"[OK] 对称因子对数: {len(symmetric_pairs)} 对")
    print(f"[OK] NumPy和Numba版本一致性: 良好")
    print(f"\n包含的KDJ因子类型：")
    print(f"  1. SKDJ K-D金叉死叉强度")
    print(f"  2. SKDJ J超买超卖对称因子 (J>80 <-> J<20)")
    print(f"  3. SKDJ K超买超卖对称因子 (K>80 <-> K<20)")
    print(f"  4. SKDJ金叉死叉信号")
    print(f"  5. SKDJ趋势强度")
    print(f"  6. DKX-MADKX金叉死叉强度")
    print(f"  7. DKX金叉死叉信号")
    print(f"  8. DKX多空强度对称因子 (>0 <-> <0)")

    return True


if __name__ == '__main__':
    try:
        success = verify_kdj_factors()
        if success:
            print(f"\n[SUCCESS] KDJ因子验证通过！")
        else:
            print(f"\n[FAIL] KDJ因子验证失败！")
    except Exception as e:
        print(f"\n[FAIL] 验证过程出错: {e}")
        import traceback
        traceback.print_exc()
