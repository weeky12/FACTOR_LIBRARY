#!/usr/bin/env python3
"""
训练期性能测试 - 服务器端
测试方案1在真实训练数据上的性能
"""

import time
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from calculate_selected_factors import SelectedFactorCalculator
import psutil
import os

def load_train_data(start_date='2023-01-01', end_date='2025-06-30'):
    """从数据库加载训练期数据"""
    print("="*80)
    print("加载训练期数据")
    print("="*80)
    print(f"时间范围: {start_date} ~ {end_date}")

    engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

    query = f"""
        SELECT datetime, open_price as open, high_price as high,
               low_price as low, close_price as close, volume
        FROM dbbardata
        WHERE symbol='SC00'
        AND `interval`='1m'
        AND datetime >= '{start_date}'
        AND datetime <= '{end_date}'
        ORDER BY datetime
    """

    df = pd.read_sql(query, engine)
    print(f"加载数据: {len(df):,} 条")
    print(f"时间跨度: {df['datetime'].min()} ~ {df['datetime'].max()}")

    return df

def test_performance(df, window_sizes=[100, 200, 500], n_runs=3):
    """测试不同窗口大小的性能"""

    # SC00最优20因子
    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645]

    calculator = SelectedFactorCalculator(selected_indices)

    print("\n" + "="*80)
    print("性能测试开始")
    print("="*80)

    results = {}

    for window_size in window_sizes:
        print(f"\n[测试窗口: {window_size} bar]")
        print("-"*80)

        # 取最后window_size条数据
        df_window = df.iloc[-window_size:]

        times = []
        memory_usages = []

        for run in range(n_runs):
            # 记录内存（运行前）
            process = psutil.Process(os.getpid())
            mem_before = process.memory_info().rss / 1024 / 1024  # MB

            # 运行测试
            start = time.time()
            result = calculator.calculate(df_window, method='smart', n_jobs=1)
            elapsed = time.time() - start

            # 记录内存（运行后）
            mem_after = process.memory_info().rss / 1024 / 1024  # MB
            mem_delta = mem_after - mem_before

            times.append(elapsed)
            memory_usages.append(mem_delta)

            print(f"  运行{run+1}: {elapsed:.2f}秒, 内存增量: {mem_delta:.1f}MB, 结果: {result.shape}")

        avg_time = np.mean(times)
        std_time = np.std(times)
        avg_memory = np.mean(memory_usages)

        results[window_size] = {
            'avg_time': avg_time,
            'std_time': std_time,
            'avg_memory': avg_memory,
            'shape': result.shape,
            'nan_count': result.isna().sum().sum()
        }

        print(f"  平均耗时: {avg_time:.2f}秒 (±{std_time:.2f})")
        print(f"  平均内存: {avg_memory:.1f}MB")
        print(f"  NaN数量: {result.isna().sum().sum()}")

    return results

def test_multicore(df, window_size=100, n_jobs_list=[1, 4, 8, 16, 32]):
    """测试多核性能"""

    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645]

    calculator = SelectedFactorCalculator(selected_indices)
    df_window = df.iloc[-window_size:]

    print("\n" + "="*80)
    print(f"多核性能测试 ({window_size} bar)")
    print("="*80)

    results = {}

    for n_jobs in n_jobs_list:
        print(f"\n[n_jobs={n_jobs}]")

        times = []
        for i in range(3):
            start = time.time()
            result = calculator.calculate(df_window, method='smart', n_jobs=n_jobs)
            elapsed = time.time() - start
            times.append(elapsed)

        avg_time = np.mean(times)
        results[n_jobs] = avg_time

        speedup = results[1] / avg_time if 1 in results else 1.0
        efficiency = speedup / n_jobs * 100

        print(f"  平均耗时: {avg_time:.2f}秒")
        if n_jobs > 1:
            print(f"  加速比: {speedup:.2f}x, 效率: {efficiency:.1f}%")

    return results

def main():
    """主测试流程"""

    print("\n" + "="*80)
    print("训练期性能测试 - 方案1")
    print("="*80)
    print(f"服务器: {os.uname().nodename}")
    print(f"CPU核心: {psutil.cpu_count()}")
    print(f"总内存: {psutil.virtual_memory().total / 1024 / 1024 / 1024:.1f}GB")

    # 加载数据
    df = load_train_data()

    # 测试1: 不同窗口大小
    window_results = test_performance(df)

    # 测试2: 多核性能
    multicore_results = test_multicore(df)

    # 生成总结
    print("\n" + "="*80)
    print("测试总结")
    print("="*80)

    print("\n[窗口大小对比]")
    for window_size, metrics in window_results.items():
        print(f"  {window_size} bar: {metrics['avg_time']:.2f}秒, "
              f"内存: {metrics['avg_memory']:.1f}MB, "
              f"NaN: {metrics['nan_count']}")

    print("\n[多核加速对比]")
    base_time = multicore_results[1]
    for n_jobs, avg_time in multicore_results.items():
        speedup = base_time / avg_time
        print(f"  n_jobs={n_jobs:2d}: {avg_time:.2f}秒, 加速比: {speedup:.2f}x")

    # 推荐配置
    print("\n[推荐配置]")
    best_window = min(window_results.items(), key=lambda x: x[1]['avg_time'])
    print(f"  最优窗口: {best_window[0]} bar ({best_window[1]['avg_time']:.2f}秒)")
    print(f"  推荐n_jobs: 1 (多核加速不明显)")
    print(f"  预期VnPy性能: {best_window[1]['avg_time']:.2f}秒/次")

    # 保存结果
    import json
    with open('train_period_result.json', 'w') as f:
        json.dump({
            'window_results': {k: {kk: float(vv) if isinstance(vv, (np.floating, np.integer)) else vv
                                   for kk, vv in v.items()}
                              for k, v in window_results.items()},
            'multicore_results': {k: float(v) for k, v in multicore_results.items()},
            'recommendation': {
                'window_size': best_window[0],
                'expected_time': float(best_window[1]['avg_time']),
                'n_jobs': 1
            }
        }, f, indent=2)

    print("\n[OK] 结果已保存: train_period_result.json")
    print("="*80)

if __name__ == '__main__':
    main()
