#!/usr/bin/env python3
"""
验证期性能测试 - 服务器端
对比验证期和训练期的性能差异
"""

import time
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from calculate_selected_factors import SelectedFactorCalculator
import psutil
import os
import json

def load_val_data(start_date='2025-07-01', end_date='2025-10-27'):
    """从数据库加载验证期数据"""
    print("="*80)
    print("加载验证期数据")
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

def test_val_performance(df, window_sizes=[100, 200, 500], n_runs=3):
    """测试验证期性能"""

    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645]

    calculator = SelectedFactorCalculator(selected_indices)

    print("\n" + "="*80)
    print("验证期性能测试")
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
            process = psutil.Process(os.getpid())
            mem_before = process.memory_info().rss / 1024 / 1024

            start = time.time()
            result = calculator.calculate(df_window, method='smart', n_jobs=1)
            elapsed = time.time() - start

            mem_after = process.memory_info().rss / 1024 / 1024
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

def compare_with_train(val_results):
    """对比训练期和验证期结果"""

    print("\n" + "="*80)
    print("训练期 vs 验证期对比")
    print("="*80)

    # 加载训练期结果
    try:
        with open('train_period_result.json', 'r') as f:
            train_data = json.load(f)
            train_results = train_data['window_results']

        print("\n[性能对比]")
        print(f"{'窗口大小':<10} {'训练期(秒)':<12} {'验证期(秒)':<12} {'差异':<10}")
        print("-"*50)

        for window_size in sorted(val_results.keys()):
            train_time = train_results[str(window_size)]['avg_time']
            val_time = val_results[window_size]['avg_time']
            diff_pct = (val_time - train_time) / train_time * 100

            print(f"{window_size:<10} {train_time:<12.2f} {val_time:<12.2f} {diff_pct:+.1f}%")

        print("\n[数据质量对比]")
        print(f"{'窗口大小':<10} {'训练期NaN':<12} {'验证期NaN':<12}")
        print("-"*40)

        for window_size in sorted(val_results.keys()):
            train_nan = train_results[str(window_size)]['nan_count']
            val_nan = val_results[window_size]['nan_count']

            print(f"{window_size:<10} {train_nan:<12} {val_nan:<12}")

    except FileNotFoundError:
        print("[WARN] 未找到训练期结果文件，跳过对比")

def main():
    """主测试流程"""

    print("\n" + "="*80)
    print("验证期性能测试 - 方案1")
    print("="*80)
    print(f"服务器: {os.uname().nodename}")

    # 加载验证期数据
    df = load_val_data()

    # 性能测试
    val_results = test_val_performance(df)

    # 对比训练期
    compare_with_train(val_results)

    # 生成总结
    print("\n" + "="*80)
    print("验证期测试总结")
    print("="*80)

    print("\n[验证期性能]")
    for window_size, metrics in val_results.items():
        print(f"  {window_size} bar: {metrics['avg_time']:.2f}秒, "
              f"内存: {metrics['avg_memory']:.1f}MB, "
              f"NaN: {metrics['nan_count']}")

    # 保存结果
    with open('val_period_result.json', 'w') as f:
        json.dump({
            'window_results': {k: {kk: float(vv) if isinstance(vv, (np.floating, np.integer)) else vv
                                   for kk, vv in v.items()}
                              for k, v in val_results.items()}
        }, f, indent=2)

    print("\n[OK] 结果已保存: val_period_result.json")
    print("="*80)

if __name__ == '__main__':
    main()
