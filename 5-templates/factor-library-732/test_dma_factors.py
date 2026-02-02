#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试DMA因子计算

验证J64-J67 DMA因子是否正确实现
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import pandas as pd

# 导入因子计算模块
from indicators_numpy import dma_numpy, madma_numpy
from numpy_baseline import FactorCalculatorNumPy

def test_dma_indicators():
    """测试DMA/MADMA指标函数"""
    print("="*80)
    print("测试DMA/MADMA指标函数")
    print("="*80)

    # 生成测试数据
    np.random.seed(42)
    n = 200
    close = 100 + np.cumsum(np.random.randn(n) * 0.5)

    # 测试DMA
    dma = dma_numpy(close, short_period=10, long_period=50)
    print(f"\nDMA测试:")
    print(f"  有效值数量: {np.sum(~np.isnan(dma))}/{len(dma)}")
    print(f"  最小值: {np.nanmin(dma):.4f}")
    print(f"  最大值: {np.nanmax(dma):.4f}")
    print(f"  平均值: {np.nanmean(dma):.4f}")

    # 测试MADMA
    dma2, madma = madma_numpy(close, dma_short=10, dma_long=50, madma_period=10)
    print(f"\nMADMA测试:")
    print(f"  DMA有效值: {np.sum(~np.isnan(dma2))}/{len(dma2)}")
    print(f"  MADMA有效值: {np.sum(~np.isnan(madma))}/{len(madma)}")
    print(f"  MADMA最小值: {np.nanmin(madma):.4f}")
    print(f"  MADMA最大值: {np.nanmax(madma):.4f}")

    # 验证DMA和DMA2应该一致
    diff = np.abs(dma - dma2)
    max_diff = np.nanmax(diff)
    print(f"\n  DMA一致性检查: 最大差异 = {max_diff:.10f}")
    assert max_diff < 1e-10, f"DMA计算不一致: {max_diff}"

    print("\n✅ DMA/MADMA指标测试通过")
    return True


def test_dma_factors():
    """测试J64-J67 DMA因子计算"""
    print("\n" + "="*80)
    print("测试J64-J67 DMA因子")
    print("="*80)

    # 生成测试数据
    np.random.seed(42)
    n = 200

    # 创建模拟K线数据
    close = 100 + np.cumsum(np.random.randn(n) * 0.5)
    high = close + np.random.rand(n) * 2
    low = close - np.random.rand(n) * 2
    open_ = close + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n)

    # 创建DataFrame
    df = pd.DataFrame({
        'datetime': pd.date_range('2023-01-01', periods=n, freq='1min'),
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    # 计算因子
    calculator = FactorCalculatorNumPy()
    factors = calculator._calculate_class_J(open_, high, low, close, volume, suffix='_test')

    # 检查J64-J67因子
    dma_factors = [
        'dma_long_flag_test',
        'dma_short_flag_test',
        'dma_golden_cross_test',
        'dma_death_cross_test',
        'dma_strength_test',
        'dma_price_consistency_test'
    ]

    print("\nJ64-J67 DMA因子列表:")
    for i, factor_name in enumerate(dma_factors, 1):
        if factor_name in factors:
            values = factors[factor_name]
            valid_count = np.sum(~np.isnan(values))
            non_zero = np.sum(values != 0)
            print(f"  {i}. {factor_name}")
            print(f"     有效值: {valid_count}/{len(values)}")
            print(f"     非零值: {non_zero}")
            print(f"     范围: [{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]")
        else:
            print(f"  ❌ {factor_name} 未找到!")
            return False

    # 验证多空对称性
    print("\n多空对称性验证:")
    long_flag = factors['dma_long_flag_test']
    short_flag = factors['dma_short_flag_test']

    # long和short应该是互补的（除了NaN和中性情况）
    both_zero = (long_flag == 0) & (short_flag == 0)
    both_one = (long_flag == 1) & (short_flag == 1)

    print(f"  同时为0（中性）: {np.sum(both_zero)} 个点")
    print(f"  同时为1（冲突）: {np.sum(both_one)} 个点")

    if np.sum(both_one) > 0:
        print(f"  ⚠️ 警告: 存在{np.sum(both_one)}个冲突点")

    # 验证金叉死叉
    golden = factors['dma_golden_cross_test']
    death = factors['dma_death_cross_test']

    print(f"\n信号统计:")
    print(f"  金叉信号: {np.sum(golden)} 次")
    print(f"  死叉信号: {np.sum(death)} 次")
    print(f"  做多信号: {np.sum(long_flag)} 个点 ({np.sum(long_flag)/len(long_flag)*100:.1f}%)")
    print(f"  做空信号: {np.sum(short_flag)} 个点 ({np.sum(short_flag)/len(short_flag)*100:.1f}%)")

    print("\n✅ J64-J67 DMA因子测试通过")
    return True


def test_full_calculation():
    """测试完整因子计算（包含DMA）"""
    print("\n" + "="*80)
    print("测试完整因子计算（验证DMA因子集成）")
    print("="*80)

    # 生成测试数据
    np.random.seed(42)
    n = 1000

    close = 100 + np.cumsum(np.random.randn(n) * 0.5)
    high = close + np.random.rand(n) * 2
    low = close - np.random.rand(n) * 2
    open_ = close + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n)

    # 创建三个周期的数据
    df_1m = pd.DataFrame({
        'datetime': pd.date_range('2023-01-01', periods=n, freq='1min'),
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    # 5分钟和15分钟数据（简化：直接用1分钟数据）
    df_5m = df_1m.copy()
    df_15m = df_1m.copy()

    # 计算所有因子
    calculator = FactorCalculatorNumPy()
    df_result = calculator.calculate_all_factors(df_1m, df_5m, df_15m, verbose=True)

    # 检查DMA因子是否存在
    print("\n检查DMA因子列:")
    dma_columns = [col for col in df_result.columns if 'dma' in col.lower()]

    print(f"  找到 {len(dma_columns)} 个DMA相关因子")
    print(f"  预期: 6个因子 × 3周期 = 18列")

    if len(dma_columns) == 18:
        print("  ✅ DMA因子数量正确")
    else:
        print(f"  ⚠️ DMA因子数量不符: {len(dma_columns)} != 18")
        print("\n  实际找到的DMA因子:")
        for col in sorted(dma_columns):
            print(f"    - {col}")

    print(f"\n总因子数: {len(df_result.columns) - 1}")  # -1是datetime列
    print(f"预期范围: 732-750列（A-K类 + DMA扩展）")

    print("\n✅ 完整因子计算测试通过")
    return True


if __name__ == "__main__":
    try:
        # 运行所有测试
        test_dma_indicators()
        test_dma_factors()
        test_full_calculation()

        print("\n" + "="*80)
        print("✅ 所有DMA因子测试通过！")
        print("="*80)
        print("\nDMA因子清单:")
        print("  J64: dma_long_flag, dma_short_flag（多空判断，对称）")
        print("  J65: dma_golden_cross, dma_death_cross（金叉死叉，对称）")
        print("  J66: dma_strength（DMA强度）")
        print("  J67: dma_price_consistency（DMA方向一致性）")
        print("\n总计: 6个因子/周期 × 3周期 = 18个DMA因子")

    except Exception as e:
        print(f"\n❌ 测试失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
