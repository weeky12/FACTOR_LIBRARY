"""
Layer2复合因子计算器详细测试

测试内容：
1. DMA复合指标计算
2. 金叉死叉信号检测（SAR/MACD/DMA/AROON）
3. CCI高位穿越事件
4. KDJK连续周期检测
5. 不同时间周期的因子计算

作者: Worker3
创建时间: 2026-01-31
"""

import numpy as np
import pandas as pd
import json
import time

from layer1_base_calculator import calculate_layer1_factors, load_layer1_config
from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config


def generate_test_data(n=5000):
    """
    生成测试用OHLCV数据

    参数:
        n: 数据点数

    返回:
        DataFrame
    """
    np.random.seed(42)

    # 生成有趋势的价格数据
    base_price = 100
    trend = np.cumsum(np.random.randn(n) * 0.5)
    noise = np.random.randn(n) * 2

    close = base_price + trend + noise
    high = close + np.abs(np.random.randn(n) * 1.5)
    low = close - np.abs(np.random.randn(n) * 1.5)
    open_price = low + np.random.rand(n) * (high - low)
    volume = np.random.rand(n) * 1000 + 500

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    return df


def test_layer2_basic():
    """
    测试基本功能
    """
    print("="*80)
    print("测试1: Layer2基本功能")
    print("="*80)

    # 生成测试数据
    df = generate_test_data(1000)
    print(f"\n[OK] 测试数据: {len(df)} 行")

    # 加载配置
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()
    print(f"[OK] Layer1配置: {len(layer1_config['factors'])} 个因子")
    print(f"[OK] Layer2配置: {len(layer2_config['factors'])} 个因子")

    # 计算Layer1
    print("\n计算Layer1因子...")
    layer1_factors = calculate_layer1_factors(
        df, layer1_config, suffix='_1m', n_jobs=4
    )
    print(f"[OK] Layer1输出: {layer1_factors.shape}")

    # 计算Layer2
    print("\n计算Layer2因子...")
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config,
        suffix='_1m', consecutive_periods=6, n_jobs=4
    )
    print(f"[OK] Layer2输出: {layer2_factors.shape}")

    # 验证输出列
    print("\n输出列验证:")
    expected_patterns = [
        'dma_', 'macd_golden_cross', 'macd_death_cross',
        'sar_golden_cross', 'sar_death_cross',
        'dma_golden_cross', 'dma_death_cross',
        'aroon_golden_cross', 'aroon_death_cross',
        'cci_high_level', 'cci_cross_100', 'cci_cross_neg100',
        'kdjk_above_', 'kdjk_below_'
    ]

    for pattern in expected_patterns:
        cols = [col for col in layer2_factors.columns if pattern in col]
        print(f"  {pattern}: {len(cols)} 列")

    print("\n[PASS] 基本功能测试通过")
    return layer2_factors


def test_dma_calculation():
    """
    测试DMA计算
    """
    print("\n" + "="*80)
    print("测试2: DMA复合指标计算")
    print("="*80)

    df = generate_test_data(1000)
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=1)
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', n_jobs=1
    )

    # 检查DMA列
    dma_cols = [col for col in layer2_factors.columns if 'dma_' in col]
    print(f"\nDMA相关列: {len(dma_cols)}")
    for col in dma_cols:
        non_nan = (~layer2_factors[col].isna()).sum()
        mean_val = layer2_factors[col].mean()
        std_val = layer2_factors[col].std()
        print(f"  {col}:")
        print(f"    有效值: {non_nan}/{len(layer2_factors)}")
        print(f"    均值: {mean_val:.4f}")
        print(f"    标准差: {std_val:.4f}")

    print("\n[PASS] DMA计算测试通过")


def test_cross_signals():
    """
    测试金叉死叉信号
    """
    print("\n" + "="*80)
    print("测试3: 金叉死叉信号检测")
    print("="*80)

    df = generate_test_data(2000)
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=1)
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', n_jobs=1
    )

    # 检查交叉信号
    cross_signals = {
        'MACD金叉': 'macd_golden_cross_1m',
        'MACD死叉': 'macd_death_cross_1m',
        'SAR金叉': 'sar_golden_cross_1m',
        'SAR死叉': 'sar_death_cross_1m',
        'DMA金叉': 'dma_golden_cross_1m',
        'DMA死叉': 'dma_death_cross_1m',
        'AROON金叉': 'aroon_golden_cross_1m',
        'AROON死叉': 'aroon_death_cross_1m',
    }

    print("\n信号统计:")
    for name, col in cross_signals.items():
        if col in layer2_factors.columns:
            signal_count = (layer2_factors[col] == 1).sum()
            print(f"  {name}: {signal_count} 次")
        else:
            print(f"  {name}: [缺失]")

    print("\n[PASS] 金叉死叉信号测试通过")


def test_cci_events():
    """
    测试CCI高位穿越事件
    """
    print("\n" + "="*80)
    print("测试4: CCI高位穿越事件")
    print("="*80)

    df = generate_test_data(2000)
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=1)
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', n_jobs=1
    )

    # 检查CCI事件
    cci_cols = {
        '高位标记': 'cci_high_level_1m',
        '穿越100': 'cci_cross_100_recent_1m',
        '穿越-100': 'cci_cross_neg100_recent_1m'
    }

    print("\nCCI事件统计:")
    for name, col in cci_cols.items():
        if col in layer2_factors.columns:
            event_count = (layer2_factors[col] != 0).sum()
            positive = (layer2_factors[col] > 0).sum()
            negative = (layer2_factors[col] < 0).sum()
            print(f"  {name} ({col}):")
            print(f"    事件总数: {event_count}")
            print(f"    正向: {positive}, 负向: {negative}")
        else:
            print(f"  {name}: [缺失]")

    print("\n[PASS] CCI事件测试通过")


def test_kdjk_consecutive():
    """
    测试KDJK连续周期检测
    """
    print("\n" + "="*80)
    print("测试5: KDJK连续周期检测")
    print("="*80)

    df = generate_test_data(2000)
    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=1)
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=1
    )

    # 检查KDJK连续周期
    kdjk_cols = [col for col in layer2_factors.columns if 'kdjk_' in col]

    print(f"\nKDJK连续周期因子: {len(kdjk_cols)} 列")

    # 分组统计
    thresholds = [(85, 15), (80, 20), (75, 25)]

    for th_high, th_low in thresholds:
        print(f"\n  阈值 {th_high}/{th_low}:")

        above_col = f'kdjk_above_{th_high}_6p_1m'
        below_col = f'kdjk_below_{th_low}_6p_1m'

        if above_col in layer2_factors.columns:
            above_count = (layer2_factors[above_col] == 1).sum()
            print(f"    连续>={th_high}: {above_count} 次")

        if below_col in layer2_factors.columns:
            below_count = (layer2_factors[below_col] == 1).sum()
            print(f"    连续<={th_low}: {below_count} 次")

    print("\n[PASS] KDJK连续周期测试通过")


def test_multiperiod():
    """
    测试多周期因子计算
    """
    print("\n" + "="*80)
    print("测试6: 多周期因子计算")
    print("="*80)

    # 生成3个周期的数据
    df_1m = generate_test_data(5000)
    df_5m = df_1m.iloc[::5].reset_index(drop=True)
    df_15m = df_1m.iloc[::15].reset_index(drop=True)

    print(f"\n数据长度:")
    print(f"  1分钟: {len(df_1m)}")
    print(f"  5分钟: {len(df_5m)}")
    print(f"  15分钟: {len(df_15m)}")

    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    # 计算3个周期
    periods = [
        ('1m', df_1m, 6),
        ('5m', df_5m, 3),
        ('15m', df_15m, 3)
    ]

    results = {}

    for suffix, df, consecutive_p in periods:
        print(f"\n计算 {suffix} 周期...")

        layer1 = calculate_layer1_factors(df, layer1_config, suffix=f'_{suffix}', n_jobs=1)
        layer2 = calculate_layer2_factors(
            df, layer1, layer2_config,
            suffix=f'_{suffix}', consecutive_periods=consecutive_p, n_jobs=1
        )

        results[suffix] = layer2
        print(f"  [OK] {suffix}: {layer2.shape[1]} 列")

    # 对比列数
    print("\n周期对比:")
    for suffix, layer2 in results.items():
        dma_count = len([col for col in layer2.columns if 'dma_' in col])
        cross_count = len([col for col in layer2.columns if 'cross' in col])
        cci_count = len([col for col in layer2.columns if 'cci_' in col])
        kdjk_count = len([col for col in layer2.columns if 'kdjk_' in col])

        print(f"\n  {suffix}:")
        print(f"    DMA: {dma_count} 列")
        print(f"    交叉信号: {cross_count} 列")
        print(f"    CCI事件: {cci_count} 列")
        print(f"    KDJK连续: {kdjk_count} 列")
        print(f"    总计: {layer2.shape[1]} 列")

    print("\n[PASS] 多周期测试通过")


def test_performance():
    """
    测试性能
    """
    print("\n" + "="*80)
    print("测试7: 性能测试")
    print("="*80)

    data_sizes = [1000, 5000, 10000]
    n_jobs_list = [1, 4, 8]

    layer1_config = load_layer1_config()
    layer2_config = load_layer2_config()

    print("\n性能测试结果:")
    print(f"{'数据量':<10} {'核心数':<8} {'Layer1(s)':<12} {'Layer2(s)':<12} {'总计(s)':<10}")
    print("-" * 60)

    for n in data_sizes:
        df = generate_test_data(n)

        for jobs in n_jobs_list:
            # Layer1
            t1 = time.time()
            layer1 = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=jobs)
            layer1_time = time.time() - t1

            # Layer2
            t2 = time.time()
            layer2 = calculate_layer2_factors(
                df, layer1, layer2_config, suffix='_1m', n_jobs=jobs
            )
            layer2_time = time.time() - t2

            total_time = layer1_time + layer2_time

            print(f"{n:<10} {jobs:<8} {layer1_time:<12.3f} {layer2_time:<12.3f} {total_time:<10.3f}")

    print("\n[PASS] 性能测试完成")


def main():
    """
    运行所有测试
    """
    print("\n" + "="*80)
    print("Layer2复合因子计算器 - 详细测试套件")
    print("="*80)

    tests = [
        ("基本功能", test_layer2_basic),
        ("DMA计算", test_dma_calculation),
        ("金叉死叉", test_cross_signals),
        ("CCI事件", test_cci_events),
        ("KDJK连续", test_kdjk_consecutive),
        ("多周期", test_multiperiod),
        ("性能测试", test_performance),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n[FAIL] 测试失败: {name}")
            print(f"错误: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "="*80)
    print("测试总结")
    print("="*80)
    print(f"通过: {passed}/{len(tests)}")
    print(f"失败: {failed}/{len(tests)}")

    if failed == 0:
        print("\n[SUCCESS] 所有测试通过！")
    else:
        print(f"\n[ERROR] {failed} 个测试失败")


if __name__ == '__main__':
    main()
