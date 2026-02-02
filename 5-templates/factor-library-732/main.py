"""
732列因子库主启动脚本

功能：
1. 加载和计算所有732个因子（NumPy基线版 或 Numba并行版）
2. 验证因子计算正确性
3. 性能基准测试
4. 导出因子数据

使用方法：
    python main.py --mode numpy          # 使用NumPy版本（基线）
    python main.py --mode numba          # 使用Numba并行版本（64线程）
    python main.py --verify              # 验证因子正确性
    python main.py --benchmark           # 性能基准测试
"""

import argparse
import numpy as np
import pandas as pd
import time
from pathlib import Path
from typing import Dict, Tuple

# 导入因子计算器
from numpy_baseline import FactorCalculatorNumPy
from numba_parallel_64 import FactorCalculatorNumbaParallel as FactorCalculatorNumba


def generate_test_data(n: int = 1000, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    生成测试数据（3个周期）

    参数:
        n: 数据点数
        seed: 随机种子

    返回:
        (df_1m, df_5m, df_15m): 三个周期的测试数据
    """
    np.random.seed(seed)

    def _gen_df(n: int, freq: str) -> pd.DataFrame:
        close = np.random.randn(n).cumsum() + 100
        return pd.DataFrame({
            'datetime': pd.date_range('2024-01-01', periods=n, freq=freq),
            'open': close + np.random.randn(n) * 0.5,
            'high': close + np.abs(np.random.randn(n)),
            'low': close - np.abs(np.random.randn(n)),
            'close': close,
            'volume': np.random.randint(1000, 10000, n).astype(float)
        })

    df_1m = _gen_df(n, '1min')
    df_5m = _gen_df(n, '5min')
    df_15m = _gen_df(n, '15min')

    return df_1m, df_5m, df_15m


def calculate_factors(mode: str = 'numpy', n: int = 1000) -> pd.DataFrame:
    """
    计算所有732个因子

    参数:
        mode: 'numpy' 或 'numba'
        n: 数据点数

    返回:
        包含所有因子的DataFrame
    """
    print("=" * 80)
    print(f" 732列因子库 - {mode.upper()}版本")
    print("=" * 80)

    # 生成测试数据
    print(f"\n生成测试数据（n={n}）...")
    df_1m, df_5m, df_15m = generate_test_data(n)

    # 选择计算器
    if mode == 'numpy':
        calculator = FactorCalculatorNumPy()
    elif mode == 'numba':
        calculator = FactorCalculatorNumba()
    else:
        raise ValueError(f"不支持的模式: {mode}，请使用 'numpy' 或 'numba'")

    # 计算因子
    print(f"开始计算因子...")
    start_time = time.time()

    result_df = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

    elapsed = time.time() - start_time

    # 统计信息
    factor_cols = [col for col in result_df.columns if col != 'datetime']
    print(f"\n计算完成！")
    print(f"  因子数: {len(factor_cols)}")
    print(f"  数据点: {len(result_df)}")
    print(f"  耗时: {elapsed:.3f}秒")
    print(f"  速度: {len(factor_cols) / elapsed:.2f} 因子/秒")

    return result_df


def verify_factors(result_df: pd.DataFrame) -> Dict:
    """
    验证因子计算结果

    参数:
        result_df: 因子计算结果

    返回:
        验证统计信息
    """
    print("\n" + "=" * 80)
    print(" 因子验证")
    print("=" * 80)

    factor_cols = [col for col in result_df.columns if col != 'datetime']

    # 统计占位符（全NaN）
    placeholder_count = 0
    real_count = 0
    placeholder_list = []

    for col in factor_cols:
        values = result_df[col].values
        if np.all(np.isnan(values)):
            placeholder_count += 1
            placeholder_list.append(col)
        else:
            real_count += 1

    # 按周期统计
    period_stats = {}
    for period in ['1m', '5m', '15m']:
        period_factors = [col for col in factor_cols if col.endswith(f'_{period}')]
        period_real = sum(1 for col in period_factors if not np.all(np.isnan(result_df[col].values)))
        period_stats[period] = (period_real, len(period_factors))

    # 打印结果
    print(f"\n总体统计:")
    print(f"  总因子数: {len(factor_cols)}")
    print(f"  真实实现: {real_count}/{len(factor_cols)} ({real_count/len(factor_cols)*100:.1f}%)")
    print(f"  占位符（全NaN）: {placeholder_count}")

    print(f"\n按周期统计:")
    for period, (real, total) in period_stats.items():
        print(f"  {period}: {real}/{total} 真实实现")

    if placeholder_list:
        print(f"\n占位符因子列表（前10个）:")
        for i, name in enumerate(placeholder_list[:10], 1):
            print(f"  {i}. {name}")
        if len(placeholder_list) > 10:
            print(f"  ... 还有 {len(placeholder_list)-10} 个")
    else:
        print("\n✓ 所有因子均已真实实现！")

    return {
        'total': len(factor_cols),
        'real': real_count,
        'placeholder': placeholder_count,
        'period_stats': period_stats,
        'placeholder_list': placeholder_list
    }


def benchmark(n_list: list = [100, 500, 1000, 5000]) -> pd.DataFrame:
    """
    性能基准测试

    参数:
        n_list: 测试的数据点数列表

    返回:
        性能测试结果DataFrame
    """
    print("\n" + "=" * 80)
    print(" 性能基准测试")
    print("=" * 80)

    results = []

    for n in n_list:
        print(f"\n测试数据点数: {n}")

        for mode in ['numpy', 'numba']:
            # 生成数据
            df_1m, df_5m, df_15m = generate_test_data(n)

            # 选择计算器
            if mode == 'numpy':
                calculator = FactorCalculatorNumPy()
            else:
                calculator = FactorCalculatorNumba()

            # 计时
            start = time.time()
            result_df = calculator.calculate_all_factors(df_1m, df_5m, df_15m)
            elapsed = time.time() - start

            factor_count = len([col for col in result_df.columns if col != 'datetime'])
            speed = factor_count / elapsed

            results.append({
                '数据点数': n,
                '模式': mode.upper(),
                '因子数': factor_count,
                '耗时(秒)': f"{elapsed:.3f}",
                '速度(因子/秒)': f"{speed:.2f}"
            })

            print(f"  {mode.upper()}: {elapsed:.3f}秒, {speed:.2f} 因子/秒")

    result_df = pd.DataFrame(results)

    print("\n基准测试结果:")
    print(result_df.to_string(index=False))

    return result_df


def export_factors(result_df: pd.DataFrame, output_path: str = 'factors_output.csv'):
    """
    导出因子数据

    参数:
        result_df: 因子计算结果
        output_path: 输出文件路径
    """
    print(f"\n导出因子数据到: {output_path}")
    result_df.to_csv(output_path, index=False)
    print(f"✓ 导出完成！")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='732列因子库主启动脚本')
    parser.add_argument('--mode', type=str, default='numpy', choices=['numpy', 'numba'],
                        help='计算模式: numpy（基线）或 numba（64线程并行）')
    parser.add_argument('--n', type=int, default=1000,
                        help='数据点数（默认1000）')
    parser.add_argument('--verify', action='store_true',
                        help='验证因子计算结果')
    parser.add_argument('--benchmark', action='store_true',
                        help='运行性能基准测试')
    parser.add_argument('--export', type=str, default=None,
                        help='导出因子数据到CSV文件')

    args = parser.parse_args()

    # 运行基准测试
    if args.benchmark:
        benchmark_df = benchmark()
        return

    # 计算因子
    result_df = calculate_factors(mode=args.mode, n=args.n)

    # 验证因子
    if args.verify:
        verify_stats = verify_factors(result_df)

    # 导出因子
    if args.export:
        export_factors(result_df, args.export)

    print("\n" + "=" * 80)
    print(" 完成！")
    print("=" * 80)


if __name__ == '__main__':
    main()
