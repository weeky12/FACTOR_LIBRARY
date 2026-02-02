#!/usr/bin/env python3
"""
多核性能测试脚本

测试不同n_jobs参数对计算性能的影响
"""

import time
import numpy as np
import pandas as pd
from calculate_selected_factors import SelectedFactorCalculator

def test_multicore():
    """测试多核加速效果"""

    # 模拟数据
    np.random.seed(42)
    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=100, freq='1min'),
        'open': np.random.rand(100) * 100 + 3000,
        'high': np.random.rand(100) * 100 + 3050,
        'low': np.random.rand(100) * 100 + 2950,
        'close': np.random.rand(100) * 100 + 3000,
        'volume': np.random.randint(100, 1000, 100)
    })

    # SC00最优因子索引
    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645]

    # 初始化计算器
    calculator = SelectedFactorCalculator(selected_indices)

    print("="*80)
    print("多核性能测试")
    print("="*80)
    print(f"数据量: {len(df)} bar")
    print(f"选中因子: {len(selected_indices)} 个")
    print("="*80)

    # 测试不同核心数
    n_jobs_list = [1, 2, 4, 8]
    results = {}

    for n_jobs in n_jobs_list:
        print(f"\n测试 n_jobs={n_jobs} ...")

        # 预热（第一次调用会触发Numba JIT编译）
        if n_jobs == 1:
            _ = calculator.calculate(df, method='smart', n_jobs=n_jobs)
            print("  [OK] Numba预热完成")

        # 正式测试（运行3次取平均）
        times = []
        for i in range(3):
            start = time.time()
            result = calculator.calculate(df, method='smart', n_jobs=n_jobs)
            elapsed = time.time() - start
            times.append(elapsed)

        avg_time = np.mean(times)
        results[n_jobs] = avg_time

        print(f"  平均耗时: {avg_time:.2f}秒 (3次运行)")
        print(f"  结果形状: {result.shape}")

    # 计算加速比
    print("\n" + "="*80)
    print("性能对比")
    print("="*80)

    base_time = results[1]
    for n_jobs, elapsed in results.items():
        speedup = base_time / elapsed
        efficiency = speedup / n_jobs * 100

        print(f"n_jobs={n_jobs:2d}: {elapsed:6.2f}秒 | "
              f"加速比: {speedup:4.2f}x | "
              f"效率: {efficiency:5.1f}%")

    # 推荐配置
    print("\n" + "="*80)
    print("推荐配置")
    print("="*80)

    # 找出效率最高的配置
    best_efficiency_jobs = max(results.keys(),
                               key=lambda j: (base_time / results[j]) / j)

    print(f"1. VnPy实盘策略: n_jobs=1 (避免多进程开销)")
    print(f"2. 离线回测: n_jobs={best_efficiency_jobs} (最佳性价比)")
    print(f"3. 服务器训练: n_jobs=256 (充分利用资源)")

    print("\n" + "="*80)
    print("结论")
    print("="*80)

    best_speedup = base_time / results[max(results.keys())]
    print(f"串行耗时: {base_time:.2f}秒")
    print(f"最快耗时: {results[max(results.keys())]:.2f}秒 (n_jobs={max(results.keys())})")
    print(f"最大加速: {best_speedup:.2f}x")

    if best_speedup < 1.5:
        print("\n多核加速效果有限，建议:")
        print("  - 使用n_jobs=1即可（VnPy策略）")
        print("  - 或者实现方案2（层级过滤）获得更大加速")
    else:
        print("\n多核加速效果显著，建议:")
        print(f"  - 离线测试: n_jobs={best_efficiency_jobs}")
        print("  - 服务器训练: n_jobs=256")

if __name__ == '__main__':
    test_multicore()
