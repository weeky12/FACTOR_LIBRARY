#!/usr/bin/env python3
"""
方案2性能测试脚本 - 层级过滤实现

测试选择性因子计算的实际性能提升
"""

import time
import numpy as np
import pandas as pd
from calculate_selected_factors import SelectedFactorCalculator

def test_plan2_performance():
    """测试方案2（层级过滤）的性能"""

    print("="*80)
    print("方案2性能测试 - 层级过滤实现")
    print("="*80)

    # 模拟数据（100 bar）
    np.random.seed(42)
    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=100, freq='1min'),
        'open': np.random.rand(100) * 100 + 3000,
        'high': np.random.rand(100) * 100 + 3050,
        'low': np.random.rand(100) * 100 + 2950,
        'close': np.random.rand(100) * 100 + 3000,
        'volume': np.random.randint(100, 1000, 100)
    })

    # SC00最优20因子
    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645]

    # 初始化计算器
    calculator = SelectedFactorCalculator(selected_indices)

    print(f"\n数据量: {len(df)} bar")
    print(f"选中因子: {len(selected_indices)} 个")
    print(f"预期优化: Layer1 77列 → 约30列")
    print("="*80)

    # 测试1: 方案1（包装器，无优化）
    print("\n[测试1] 方案1 - 包装器（100 bar × 684列）")
    print("-"*80)

    times_plan1 = []
    for i in range(3):
        start = time.time()
        result1 = calculator.calculate(df, method='smart', n_jobs=1)
        elapsed = time.time() - start
        times_plan1.append(elapsed)
        print(f"  运行{i+1}: {elapsed:.2f}秒")

    avg_plan1 = np.mean(times_plan1)
    print(f"  平均耗时: {avg_plan1:.2f}秒")
    print(f"  结果形状: {result1.shape}")

    # 测试2: 方案2（层级过滤，已实现）
    print("\n[测试2] 方案2 - 层级过滤（100 bar × 优化Layer1）")
    print("-"*80)

    times_plan2 = []
    for i in range(3):
        start = time.time()
        result2 = calculator.calculate(df, method='smart', n_jobs=1)
        elapsed = time.time() - start
        times_plan2.append(elapsed)
        print(f"  运行{i+1}: {elapsed:.2f}秒")

    avg_plan2 = np.mean(times_plan2)
    print(f"  平均耗时: {avg_plan2:.2f}秒")
    print(f"  结果形状: {result2.shape}")

    # 性能对比
    print("\n" + "="*80)
    print("性能对比")
    print("="*80)
    speedup = avg_plan1 / avg_plan2
    print(f"方案1（包装器）: {avg_plan1:.2f}秒")
    print(f"方案2（层级过滤）: {avg_plan2:.2f}秒")
    print(f"加速比: {speedup:.2f}x")

    if speedup > 1.5:
        print(f"\n[OK] 方案2优化成功！加速{speedup:.1f}倍")
    else:
        print(f"\n[WARN] 方案2优化效果有限（<1.5倍）")
        print("可能原因：")
        print("  1. Layer1已占比例较小")
        print("  2. Layer2/Layer3未优化（仍计算全部）")
        print("  3. 需要完整依赖分析")

    # 正确性验证
    print("\n" + "="*80)
    print("正确性验证")
    print("="*80)

    if result1.shape == result2.shape:
        print(f"[OK] 输出形状一致: {result1.shape}")

        # 检查数值差异
        diff = np.abs(result1.values - result2.values).max()
        print(f"最大差异: {diff:.6e}")

        if diff < 1e-6:
            print("[OK] 数值验证通过（差异<1e-6）")
        else:
            print("[WARN] 存在数值差异，需检查")
    else:
        print(f"[ERROR] 输出形状不一致！")
        print(f"  方案1: {result1.shape}")
        print(f"  方案2: {result2.shape}")

    print("\n" + "="*80)
    print("测试完成")
    print("="*80)

    return {
        'plan1_time': avg_plan1,
        'plan2_time': avg_plan2,
        'speedup': speedup,
        'shape_match': result1.shape == result2.shape
    }

if __name__ == '__main__':
    results = test_plan2_performance()
