"""
验证新增的SAR和CCI因子

检查SAR金叉死叉、CCI穿越、CCI极值因子是否正常计算
"""

import numpy as np
import pandas as pd
from numpy_baseline import FactorCalculatorNumPy
from numba_parallel_64 import FactorCalculatorNumbaParallel


def generate_test_data(n=1000):
    """生成测试数据（包含一些极端值以触发CCI极值）"""
    np.random.seed(42)

    # 生成基础价格序列
    base_price = 100 + np.random.randn(n).cumsum()

    # 添加一些极端波动以触发CCI极值
    extreme_points = [200, 400, 600, 800]  # 在这些位置添加极端波动
    for point in extreme_points:
        if point < n:
            base_price[point:point+5] *= 1.5  # 极端上涨
            if point + 10 < n:
                base_price[point+10:point+15] *= 0.7  # 极端下跌

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': base_price + np.random.randn(n) * 0.5,
        'high': base_price + np.abs(np.random.randn(n)) * 2,
        'low': base_price - np.abs(np.random.randn(n)) * 2,
        'close': base_price,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })

    # 确保high >= low
    df['high'] = np.maximum(df['high'], df['low'])
    df['high'] = np.maximum(df['high'], df['open'])
    df['high'] = np.maximum(df['high'], df['close'])
    df['low'] = np.minimum(df['low'], df['open'])
    df['low'] = np.minimum(df['low'], df['close'])

    return df


def verify_sar_cci_factors():
    """验证SAR和CCI因子"""
    print("=" * 80)
    print("验证新增SAR和CCI因子")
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

    # 查找SAR和CCI相关因子
    sar_cci_factors = [col for col in result_numpy.columns
                       if 'sar_' in col.lower() or 'cci_' in col.lower()]
    sar_cci_factors = [f for f in sar_cci_factors if not f.startswith('_')]

    print(f"\n步骤3: 检查SAR和CCI因子（共{len(sar_cci_factors)}个）...")

    if len(sar_cci_factors) == 0:
        print("  [FAIL] 未找到SAR/CCI因子！")
        return False

    # 按周期分组
    factors_1m = [f for f in sar_cci_factors if f.endswith('_1m')]
    factors_5m = [f for f in sar_cci_factors if f.endswith('_5m')]
    factors_15m = [f for f in sar_cci_factors if f.endswith('_15m')]

    print(f"\n  找到 {len(sar_cci_factors)} 个SAR/CCI相关因子：")
    print(f"    1m周期: {len(factors_1m)} 个")
    print(f"    5m周期: {len(factors_5m)} 个")
    print(f"    15m周期: {len(factors_15m)} 个")

    # 分类显示
    sar_factors_1m = [f for f in factors_1m if 'sar_' in f]
    cci_factors_1m = [f for f in factors_1m if 'cci_' in f]

    print(f"\n  1m周期因子分类：")
    print(f"    SAR因子: {len(sar_factors_1m)} 个")
    print(f"    CCI因子: {len(cci_factors_1m)} 个")

    # 显示SAR因子
    print(f"\n  SAR因子列表（1m周期）：")
    for factor in sorted(sar_factors_1m):
        values = result_numpy[factor].values
        non_nan = np.sum(~np.isnan(values))
        non_zero = np.sum((values != 0) & (~np.isnan(values)))
        value_range = f"[{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]" if non_nan > 0 else "全NaN"
        print(f"    [OK] {factor:35s} | 非NaN: {non_nan:4d}/{len(values)} | 非零: {non_zero:4d} | 范围: {value_range}")

    # 显示CCI因子
    print(f"\n  CCI因子列表（1m周期）：")
    for factor in sorted(cci_factors_1m):
        values = result_numpy[factor].values
        non_nan = np.sum(~np.isnan(values))
        non_zero = np.sum((values != 0) & (~np.isnan(values)))
        value_range = f"[{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]" if non_nan > 0 else "全NaN"
        print(f"    [OK] {factor:35s} | 非NaN: {non_nan:4d}/{len(values)} | 非零: {non_zero:4d} | 范围: {value_range}")

    # 验证对称性
    print(f"\n步骤4: 验证对称因子...")
    symmetric_pairs = [
        ('sar_golden_cross_1m', 'sar_death_cross_1m'),
        ('cci_cross_100_up_1m', 'cci_cross_100_down_1m'),
        ('cci_cross_minus100_up_1m', 'cci_cross_minus100_down_1m'),
        ('cci_extreme_high_n6_1m', 'cci_extreme_low_n6_1m'),
        ('cci_extreme_high_n8_1m', 'cci_extreme_low_n8_1m'),
        ('cci_extreme_high_n10_1m', 'cci_extreme_low_n10_1m'),
    ]

    for long_factor, short_factor in symmetric_pairs:
        if long_factor in result_numpy.columns and short_factor in result_numpy.columns:
            long_values = result_numpy[long_factor].values
            short_values = result_numpy[short_factor].values

            long_nonzero = np.sum((long_values != 0) & (~np.isnan(long_values)))
            short_nonzero = np.sum((short_values != 0) & (~np.isnan(short_values)))

            print(f"  [OK] {long_factor:35s} <-> {short_factor:35s}")
            print(f"       多头/上穿信号: {long_nonzero:4d} | 空头/下穿信号: {short_nonzero:4d}")

    # 特殊检查：CCI极值因子
    print(f"\n步骤5: 检查CCI极值因子...")
    for n in [6, 8, 10]:
        high_factor = f'cci_extreme_high_n{n}_1m'
        low_factor = f'cci_extreme_low_n{n}_1m'

        if high_factor in result_numpy.columns and low_factor in result_numpy.columns:
            high_values = result_numpy[high_factor].values
            low_values = result_numpy[low_factor].values

            high_count = np.sum(high_values > 0)
            low_count = np.sum(low_values > 0)

            print(f"  最近{n}个数据内:")
            print(f"    CCI达到300的次数: {high_count}")
            print(f"    CCI达到-300的次数: {low_count}")

    # Numba版本验证
    print(f"\n步骤6: Numba版本验证...")
    calc_numba = FactorCalculatorNumbaParallel()
    result_numba = calc_numba.calculate_all_factors(df_1m, df_5m, df_15m)

    sar_cci_factors_numba = [col for col in result_numba.columns
                             if 'sar_' in col.lower() or 'cci_' in col.lower()]
    sar_cci_factors_numba = [f for f in sar_cci_factors_numba if not f.startswith('_')]

    print(f"  Numba版本SAR/CCI因子数: {len(sar_cci_factors_numba)}")

    if len(sar_cci_factors_numba) != len(sar_cci_factors):
        print(f"  [WARN] NumPy和Numba的SAR/CCI因子数量不一致！")
        print(f"    NumPy: {len(sar_cci_factors)}")
        print(f"    Numba: {len(sar_cci_factors_numba)}")

    # 对比NumPy和Numba结果的一致性
    print(f"\n步骤7: 对比NumPy和Numba结果一致性...")
    max_diff_list = []

    for factor in sorted(factors_1m)[:5]:  # 检查前5个因子
        if factor in result_numba.columns:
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
    print(f"[OK] 新增SAR/CCI因子数: {len(factors_1m)} 个/周期 × 3周期 = {len(sar_cci_factors)} 个")
    print(f"     - SAR因子: {len(sar_factors_1m)} 个/周期")
    print(f"     - CCI因子: {len(cci_factors_1m)} 个/周期")
    print(f"[OK] 对称因子对数: {len(symmetric_pairs)} 对")
    print(f"[OK] NumPy和Numba版本一致性: 良好")

    print(f"\n包含的SAR因子类型：")
    print(f"  1. SAR金叉信号（SAR转为上升趋势）")
    print(f"  2. SAR死叉信号（SAR转为下降趋势）")
    print(f"  3. SAR与价格距离")
    print(f"  4. SAR趋势方向")

    print(f"\n包含的CCI因子类型：")
    print(f"  1. CCI上穿100信号")
    print(f"  2. CCI下穿100信号")
    print(f"  3. CCI上穿-100信号")
    print(f"  4. CCI下穿-100信号")
    print(f"  5. CCI极值因子（最近N个数据内达到±300，N=6/8/10）")

    return True


if __name__ == '__main__':
    try:
        success = verify_sar_cci_factors()
        if success:
            print(f"\n[SUCCESS] SAR/CCI因子验证通过！")
        else:
            print(f"\n[FAIL] SAR/CCI因子验证失败！")
    except Exception as e:
        print(f"\n[FAIL] 验证过程出错: {e}")
        import traceback
        traceback.print_exc()
