"""
Layer3组合因子详细测试脚本

验证：
1. CCI快速穿越组合信号
2. J类因子交叉组合特征
3. K类市场状态识别特征
4. 输出因子数量和质量

作者: Worker4
创建时间: 2026-01-31
"""

import numpy as np
import pandas as pd
import sys
import time

# 导入Layer1/Layer2/Layer3计算器
from layer1_base_calculator import calculate_layer1_factors, load_layer1_config
from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config
from layer3_combination_calculator import calculate_layer3_factors, load_layer3_config


def generate_realistic_data(n=5000):
    """
    生成更真实的测试数据（带趋势和波动）

    参数:
        n: 数据长度

    返回:
        DataFrame
    """
    np.random.seed(42)

    # 生成带趋势的价格
    trend = np.linspace(0, 10, n)
    volatility = np.random.randn(n) * 2
    close = 100 + trend + volatility

    # 生成OHLCV
    high = close + np.abs(np.random.randn(n))
    low = close - np.abs(np.random.randn(n))
    open_arr = close - np.random.randn(n) * 0.5
    volume = np.abs(np.random.randn(n) * 1000 + 5000)

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': open_arr,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    return df


def test_layer3_cci_rapid_cross():
    """
    测试CCI快速穿越组合信号
    """
    print("\n" + "="*80)
    print("测试1: CCI快速穿越组合信号")
    print("="*80)

    # 生成测试数据
    n = 5000
    df = generate_realistic_data(n)
    print(f"\n数据长度: {n}")

    # 计算Layer1
    print("\n[1] 计算Layer1因子...")
    layer1_config = load_layer1_config()
    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=4)
    print(f"  Layer1因子: {layer1_factors.shape[1]} 列")

    # 计算Layer2
    print("\n[2] 计算Layer2因子...")
    layer2_config = load_layer2_config()
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )
    print(f"  Layer2因子: {layer2_factors.shape[1]} 列")

    # 计算Layer3
    print("\n[3] 计算Layer3因子...")
    layer3_config = load_layer3_config()
    layer3_factors = calculate_layer3_factors(
        df, layer1_factors, layer2_factors, layer3_config, suffix='_1m'
    )
    print(f"  Layer3因子: {layer3_factors.shape[1]} 列")

    # 验证CCI快速穿越信号
    print("\n[4] 验证CCI快速穿越组合:")
    if 'cci_rapid_cross_up_1m' in layer3_factors.columns:
        up_signals = (layer3_factors['cci_rapid_cross_up_1m'] == 1.0).sum()
        down_signals = (layer3_factors['cci_rapid_cross_down_1m'] == 1.0).sum()
        print(f"  多头信号数: {up_signals} ({up_signals/n*100:.2f}%)")
        print(f"  空头信号数: {down_signals} ({down_signals/n*100:.2f}%)")

        # 检查信号的依赖关系
        print("\n  [依赖验证]")
        cci_high_level = layer2_factors['cci_high_level_1m']
        cci_cross_100 = layer2_factors['cci_cross_100_recent_1m']

        print(f"  CCI高位标记(>300): {(cci_high_level == 1.0).sum()}")
        print(f"  CCI低位标记(<-300): {(cci_high_level == -1.0).sum()}")
        print(f"  6周期内穿越100: {(cci_cross_100 == 1.0).sum()}")

        # 验证逻辑正确性
        expected_up = (
            (cci_high_level == 1.0) &
            (cci_cross_100 == 1.0)
        ).sum()
        print(f"\n  [逻辑验证]")
        print(f"  预期多头信号数: {expected_up}")
        print(f"  实际多头信号数: {up_signals}")
        print(f"  匹配: {'OK' if expected_up == up_signals else 'FAIL'}")
    else:
        print("  [ERROR] 缺失CCI快速穿越信号列")

    print("\n[OK] CCI快速穿越组合测试完成")


def test_layer3_j_class_factors():
    """
    测试J类因子交叉组合特征
    """
    print("\n" + "="*80)
    print("测试2: J类因子交叉组合特征")
    print("="*80)

    # 生成测试数据
    n = 3000
    df = generate_realistic_data(n)
    print(f"\n数据长度: {n}")

    # 计算Layer1/Layer2（简化）
    print("\n[1] 计算Layer1和Layer2因子...")
    layer1_config = load_layer1_config()
    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=4)

    layer2_config = load_layer2_config()
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )

    # 计算Layer3
    print("\n[2] 计算Layer3因子...")
    layer3_config = load_layer3_config()
    layer3_factors = calculate_layer3_factors(
        df, layer1_factors, layer2_factors, layer3_config, suffix='_1m'
    )

    # 验证J类因子
    print("\n[3] 验证J类因子:")
    j_cols = [col for col in layer3_factors.columns if col.startswith('j') and col.endswith('_1m')]
    print(f"  J类因子数量: {len(j_cols)}")
    print(f"  预期数量: 50")
    print(f"  匹配: {'OK' if len(j_cols) == 50 else 'FAIL'}")

    # 统计J类因子
    print("\n  [统计摘要]")
    j_df = layer3_factors[j_cols]

    print(f"  总计: {len(j_cols)} 列")
    print(f"  数据长度: {len(j_df)}")
    print(f"  NaN比例: {j_df.isna().sum().sum() / (len(j_df) * len(j_cols)) * 100:.2f}%")

    # 显示前10个J因子的统计信息
    print("\n  [前10个J因子统计]")
    for i in range(1, 11):
        col_name = f'j{i}_1m'
        if col_name in j_df.columns:
            mean_val = j_df[col_name].mean()
            std_val = j_df[col_name].std()
            min_val = j_df[col_name].min()
            max_val = j_df[col_name].max()
            non_zero = (j_df[col_name] != 0).sum()
            print(f"  {col_name}: 均值={mean_val:8.4f}, 标准差={std_val:8.4f}, "
                  f"范围=[{min_val:8.4f}, {max_val:8.4f}], 非零={non_zero}")

    print("\n[OK] J类因子测试完成")


def test_layer3_k_class_factors():
    """
    测试K类市场状态识别特征
    """
    print("\n" + "="*80)
    print("测试3: K类市场状态识别特征")
    print("="*80)

    # 生成测试数据
    n = 3000
    df = generate_realistic_data(n)
    print(f"\n数据长度: {n}")

    # 计算Layer1/Layer2（简化）
    print("\n[1] 计算Layer1和Layer2因子...")
    layer1_config = load_layer1_config()
    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=4)

    layer2_config = load_layer2_config()
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )

    # 计算Layer3
    print("\n[2] 计算Layer3因子...")
    layer3_config = load_layer3_config()
    layer3_factors = calculate_layer3_factors(
        df, layer1_factors, layer2_factors, layer3_config, suffix='_1m'
    )

    # 验证K类因子
    print("\n[3] 验证K类因子:")
    k_cols = [col for col in layer3_factors.columns if col.startswith('k') and col.endswith('_1m')]
    print(f"  K类因子数量: {len(k_cols)}")
    print(f"  预期数量: 30")
    print(f"  匹配: {'OK' if len(k_cols) == 30 else 'FAIL'}")

    # 统计K类因子
    print("\n  [统计摘要]")
    k_df = layer3_factors[k_cols]

    print(f"  总计: {len(k_cols)} 列")
    print(f"  数据长度: {len(k_df)}")
    print(f"  NaN比例: {k_df.isna().sum().sum() / (len(k_df) * len(k_cols)) * 100:.2f}%")

    # 显示前10个K因子的统计信息
    print("\n  [前10个K因子统计]")
    for i in range(1, 11):
        col_name = f'k{i}_1m'
        if col_name in k_df.columns:
            mean_val = k_df[col_name].mean()
            std_val = k_df[col_name].std()
            min_val = k_df[col_name].min()
            max_val = k_df[col_name].max()
            non_zero = (k_df[col_name] != 0).sum()
            print(f"  {col_name}: 均值={mean_val:8.4f}, 标准差={std_val:8.4f}, "
                  f"范围=[{min_val:8.4f}, {max_val:8.4f}], 非零={non_zero}")

    print("\n[OK] K类因子测试完成")


def test_layer3_complete_output():
    """
    测试Layer3完整输出（82列）
    """
    print("\n" + "="*80)
    print("测试4: Layer3完整输出验证")
    print("="*80)

    # 生成测试数据
    n = 2000
    df = generate_realistic_data(n)
    print(f"\n数据长度: {n}")

    # 计算三层因子
    print("\n[1] 计算完整三层因子...")
    start_time = time.time()

    layer1_config = load_layer1_config()
    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=4)

    layer2_config = load_layer2_config()
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )

    layer3_config = load_layer3_config()
    layer3_factors = calculate_layer3_factors(
        df, layer1_factors, layer2_factors, layer3_config, suffix='_1m'
    )

    elapsed = time.time() - start_time
    print(f"\n  总耗时: {elapsed:.2f}秒")

    # 验证输出
    print("\n[2] 验证Layer3输出:")
    print(f"  总列数: {layer3_factors.shape[1]}")
    print(f"  预期列数: 82 (2 CCI + 50 J + 30 K)")

    # 分类统计
    cci_cols = [col for col in layer3_factors.columns if 'cci_rapid_cross' in col]
    j_cols = [col for col in layer3_factors.columns if col.startswith('j') and col.endswith('_1m')]
    k_cols = [col for col in layer3_factors.columns if col.startswith('k') and col.endswith('_1m')]

    print(f"\n  [因子分类统计]")
    print(f"  CCI快速穿越: {len(cci_cols)} 列")
    print(f"  J类因子: {len(j_cols)} 列")
    print(f"  K类因子: {len(k_cols)} 列")
    print(f"  总计: {len(cci_cols) + len(j_cols) + len(k_cols)} 列")

    # 数据质量检查
    print(f"\n  [数据质量检查]")
    total_values = layer3_factors.shape[0] * layer3_factors.shape[1]
    nan_count = layer3_factors.isna().sum().sum()
    inf_count = np.isinf(layer3_factors.values).sum()
    zero_count = (layer3_factors == 0).sum().sum()

    print(f"  总数据点: {total_values}")
    print(f"  NaN数量: {nan_count} ({nan_count/total_values*100:.2f}%)")
    print(f"  Inf数量: {inf_count} ({inf_count/total_values*100:.2f}%)")
    print(f"  零值数量: {zero_count} ({zero_count/total_values*100:.2f}%)")

    print("\n[OK] Layer3完整输出验证完成")


def main():
    """
    主测试函数
    """
    print("="*80)
    print("Layer3组合因子详细测试")
    print("="*80)

    tests = [
        ("CCI快速穿越组合", test_layer3_cci_rapid_cross),
        ("J类因子交叉组合", test_layer3_j_class_factors),
        ("K类市场状态识别", test_layer3_k_class_factors),
        ("Layer3完整输出", test_layer3_complete_output)
    ]

    for test_name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"\n[ERROR] 测试 '{test_name}' 失败:")
            print(f"  {e}")
            import traceback
            traceback.print_exc()
            continue

    print("\n" + "="*80)
    print("[SUCCESS] 所有测试完成")
    print("="*80)


if __name__ == '__main__':
    main()
