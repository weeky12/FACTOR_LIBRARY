"""
因子计算工具测试脚本

用途:
1. 验证factor_calculator.py功能
2. 生成示例数据并计算因子
3. 检查输出结果
"""

import numpy as np
import pandas as pd
from pathlib import Path
import sys

# 导入工具
from factor_calculator import FactorCalculator


def generate_test_data(n_rows=1000):
    """
    生成测试数据

    模拟真实的期货1分钟K线数据
    """
    print("\n" + "="*80)
    print("生成测试数据")
    print("="*80)

    np.random.seed(42)

    # 生成价格序列（随机游走）
    base_price = 3000.0
    returns = np.random.randn(n_rows) * 0.001  # 0.1%标准差
    close_prices = base_price * np.exp(np.cumsum(returns))

    # 生成OHLC
    volatility = 0.002
    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n_rows, freq='1min'),
        'open': close_prices * (1 + np.random.randn(n_rows) * volatility * 0.5),
        'high': close_prices * (1 + np.abs(np.random.randn(n_rows)) * volatility),
        'low': close_prices * (1 - np.abs(np.random.randn(n_rows)) * volatility),
        'close': close_prices,
        'volume': np.random.randint(1000, 10000, n_rows)
    })

    print(f"✅ 生成数据: {n_rows}条")
    print(f"   时间范围: {df['datetime'].iloc[0]} 至 {df['datetime'].iloc[-1]}")
    print(f"   价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")

    return df


def test_basic_calculation():
    """测试1: 基础因子计算"""
    print("\n" + "="*80)
    print("测试1: 基础因子计算")
    print("="*80)

    # 生成测试数据
    df = generate_test_data(n_rows=1000)

    # 创建计算器（使用少量核心）
    calculator = FactorCalculator(n_jobs=4, verbose=True)

    # 计算因子
    factors = calculator.calculate(df)

    # 验证结果
    print("\n验证结果:")
    print(f"  因子形状: {factors.shape}")
    print(f"  预期因子数: 495")

    if factors.shape[1] == 495:
        print("  ✅ 因子数量正确")
    else:
        print(f"  ❌ 因子数量错误: 预期495，实际{factors.shape[1]}")
        return False

    # 检查NaN
    nan_counts = factors.isna().sum().sum()
    print(f"  NaN值数量: {nan_counts}")

    if nan_counts < factors.size * 0.1:  # 允许10%的NaN（初始周期）
        print("  ✅ NaN值在合理范围")
    else:
        print(f"  ⚠️ NaN值过多: {nan_counts}/{factors.size}")

    # 显示前5列
    print(f"\n前5列因子:")
    for col in factors.columns[:5]:
        print(f"  - {col}")

    return True


def test_file_io():
    """测试2: 文件读写"""
    print("\n" + "="*80)
    print("测试2: 文件读写")
    print("="*80)

    # 生成测试数据
    df = generate_test_data(n_rows=1000)

    # 保存测试数据
    input_path = Path('test_data.csv')
    df.to_csv(input_path, index=False)
    print(f"✅ 测试数据已保存: {input_path}")

    # 创建计算器
    calculator = FactorCalculator(n_jobs=4, verbose=True)

    # 从文件计算
    output_path = Path('test_factors.csv')
    factors = calculator.calculate_from_file(
        input_path=input_path,
        output_path=output_path,
        output_format='csv'
    )

    # 验证输出文件
    if output_path.exists():
        print(f"✅ 输出文件已创建: {output_path}")

        # 读取并验证
        factors_loaded = pd.read_csv(output_path)
        print(f"   形状: {factors_loaded.shape}")

        if factors_loaded.shape == factors.shape:
            print("  ✅ 文件保存正确")
        else:
            print("  ❌ 文件形状不匹配")
            return False
    else:
        print(f"❌ 输出文件未创建: {output_path}")
        return False

    # 清理测试文件
    input_path.unlink()
    output_path.unlink()
    print("✅ 测试文件已清理")

    return True


def test_pickle_format():
    """测试3: Pickle格式"""
    print("\n" + "="*80)
    print("测试3: Pickle格式")
    print("="*80)

    # 生成测试数据
    df = generate_test_data(n_rows=500)

    # 保存为Pickle
    input_path = Path('test_data.pkl')
    df.to_pickle(input_path)
    print(f"✅ 测试数据已保存: {input_path}")

    # 创建计算器
    calculator = FactorCalculator(n_jobs=4, verbose=True)

    # 从Pickle计算
    output_path = Path('test_factors.pkl')
    factors = calculator.calculate_from_file(
        input_path=input_path,
        output_path=output_path,
        output_format='pickle'
    )

    # 验证输出
    if output_path.exists():
        print(f"✅ 输出文件已创建: {output_path}")

        # 读取验证
        factors_loaded = pd.read_pickle(output_path)
        if factors_loaded.shape == factors.shape:
            print("  ✅ Pickle保存正确")
        else:
            print("  ❌ 形状不匹配")
            return False
    else:
        print(f"❌ 输出文件未创建")
        return False

    # 清理
    input_path.unlink()
    output_path.unlink()
    print("✅ 测试文件已清理")

    return True


def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("因子计算工具测试套件")
    print("="*80)

    tests = [
        ("基础因子计算", test_basic_calculation),
        ("文件读写", test_file_io),
        ("Pickle格式", test_pickle_format),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"\n❌ 测试失败: {test_name}")
            print(f"   错误: {e}")
            results.append((test_name, False))

    # 汇总结果
    print("\n" + "="*80)
    print("测试结果汇总")
    print("="*80)

    for test_name, success in results:
        status = "✅ 通过" if success else "❌ 失败"
        print(f"{status} - {test_name}")

    # 统计
    total = len(results)
    passed = sum(1 for _, success in results if success)

    print("\n" + "="*80)
    print(f"总计: {passed}/{total} 测试通过")
    print("="*80)

    if passed == total:
        print("\n✅ 所有测试通过！工具可以正常使用。")
        return 0
    else:
        print(f"\n❌ {total - passed} 个测试失败，请检查。")
        return 1


if __name__ == '__main__':
    sys.exit(main())
