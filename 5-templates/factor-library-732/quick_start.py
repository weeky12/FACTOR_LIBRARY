"""
快速启动示例

演示如何快速使用732列因子库
"""

import numpy as np
import pandas as pd
from numpy_baseline import FactorCalculatorNumPy
from numba_parallel_64 import FactorCalculatorNumbaParallel as FactorCalculatorNumba


def example_1_basic_usage():
    """示例1：基本使用"""
    print("=" * 80)
    print("示例1：基本使用 - NumPy版本")
    print("=" * 80)

    # 1. 生成测试数据
    n = 500
    df_1m = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()

    # 2. 计算因子
    calculator = FactorCalculatorNumPy()
    result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

    # 3. 查看结果
    factor_cols = [col for col in result.columns if col != 'datetime']
    print(f"\n计算完成！")
    print(f"  因子数: {len(factor_cols)}")
    print(f"  数据点: {len(result)}")
    print(f"\n前5列因子预览:")
    print(result[['datetime'] + factor_cols[:5]].head())


def example_2_numba_parallel():
    """示例2：Numba并行版本"""
    print("\n\n" + "=" * 80)
    print("示例2：Numba并行版本（64线程）")
    print("=" * 80)

    # 生成测试数据
    n = 1000
    df_1m = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()

    # 使用Numba并行版本
    calculator = FactorCalculatorNumba()
    result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

    factor_cols = [col for col in result.columns if col != 'datetime']
    print(f"\n计算完成！")
    print(f"  因子数: {len(factor_cols)}")
    print(f"  数据点: {len(result)}")


def example_3_specific_factors():
    """示例3：查看特定因子"""
    print("\n\n" + "=" * 80)
    print("示例3：查看J类核心因子")
    print("=" * 80)

    # 生成测试数据
    n = 500
    df_1m = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()

    # 计算因子
    calculator = FactorCalculatorNumPy()
    result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

    # 查看J类核心因子
    j_factors = [
        'ma5_ma20_cross_1m',
        'rsi_trend_consistency_1m',
        'volume_price_breakout_1m',
        'price_bb_rsi_1m',
        'adx_trend_strength_1m'
    ]

    print(f"\nJ类核心因子示例:")
    for factor in j_factors:
        if factor in result.columns:
            values = result[factor].values
            non_zero = np.sum((values != 0) & (~np.isnan(values)))
            print(f"  {factor}:")
            print(f"    非零值数: {non_zero}/{len(values)}")
            if non_zero > 0:
                print(f"    范围: [{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]")


def example_4_export_data():
    """示例4：导出因子数据"""
    print("\n\n" + "=" * 80)
    print("示例4：导出因子数据")
    print("=" * 80)

    # 生成测试数据
    n = 500
    df_1m = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()

    # 计算因子
    calculator = FactorCalculatorNumba()
    result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

    # 导出数据
    output_file = 'example_factors_output.csv'
    result.to_csv(output_file, index=False)

    print(f"\n✓ 因子数据已导出到: {output_file}")
    print(f"  行数: {len(result)}")
    print(f"  列数: {len(result.columns)}")


if __name__ == '__main__':
    # 运行所有示例
    example_1_basic_usage()
    example_2_numba_parallel()
    example_3_specific_factors()
    example_4_export_data()

    print("\n\n" + "=" * 80)
    print("所有示例运行完成！")
    print("=" * 80)
    print("\n提示：")
    print("  1. 使用 'python main.py --help' 查看更多选项")
    print("  2. 使用 'jupyter notebook factor_calculator.ipynb' 打开交互界面")
    print("  3. 查看 README.md 了解更多使用方法")
