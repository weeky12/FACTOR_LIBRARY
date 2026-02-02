#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据一致性验证器

**功能**:
1. 对比向量化计算与VnPy事件驱动的因子值
2. 对比信号预测结果
3. 生成详细的验证报告

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# 启用实时日志输出
import functools
print = functools.partial(print, flush=True)


def load_data(vectorized_csv: str, vnpy_csv: str):
    """
    加载向量化数据和VnPy数据

    参数:
        vectorized_csv: 向量化数据CSV路径
        vnpy_csv: VnPy事件驱动数据CSV路径

    返回:
        tuple: (向量化DataFrame, VnPy DataFrame)
    """
    print("=" * 80)
    print("[步骤1] 加载数据")
    print("=" * 80)

    # 加载向量化数据
    df_vec = pd.read_csv(vectorized_csv)
    df_vec['datetime'] = pd.to_datetime(df_vec['datetime'])

    print(f"\n向量化数据:")
    print(f"  文件: {vectorized_csv}")
    print(f"  记录数: {len(df_vec):,}")
    print(f"  列数: {len(df_vec.columns)}")
    print(f"  时间: {df_vec['datetime'].min()} ~ {df_vec['datetime'].max()}")

    # 加载VnPy数据
    df_vnpy = pd.read_csv(vnpy_csv)
    df_vnpy['datetime'] = pd.to_datetime(df_vnpy['datetime'])

    print(f"\nVnPy事件驱动数据:")
    print(f"  文件: {vnpy_csv}")
    print(f"  记录数: {len(df_vnpy):,}")
    print(f"  列数: {len(df_vnpy.columns)}")
    print(f"  时间: {df_vnpy['datetime'].min()} ~ {df_vnpy['datetime'].max()}")

    return df_vec, df_vnpy


def align_data(df_vec, df_vnpy):
    """
    对齐两个数据集（基于datetime）

    参数:
        df_vec: 向量化DataFrame
        df_vnpy: VnPy DataFrame

    返回:
        tuple: (对齐后的向量化DataFrame, 对齐后的VnPy DataFrame)
    """
    print("\n" + "=" * 80)
    print("[步骤2] 对齐数据")
    print("=" * 80)

    # 基于datetime进行内连接
    df_merged = pd.merge(
        df_vec,
        df_vnpy,
        on='datetime',
        suffixes=('_vec', '_vnpy'),
        how='inner'
    )

    print(f"\n对齐后记录数: {len(df_merged):,}")
    print(f"向量化数据保留率: {len(df_merged)/len(df_vec)*100:.2f}%")
    print(f"VnPy数据保留率: {len(df_merged)/len(df_vnpy)*100:.2f}%")

    return df_merged


def compare_signals(df_merged):
    """
    对比信号预测结果

    参数:
        df_merged: 对齐后的合并DataFrame

    返回:
        dict: 信号对比统计
    """
    print("\n" + "=" * 80)
    print("[步骤3] 对比信号")
    print("=" * 80)

    signal_vec = df_merged['signal_vec'].values
    signal_vnpy = df_merged['signal_vnpy'].values

    # 信号完全一致的数量
    match_count = (signal_vec == signal_vnpy).sum()
    match_rate = match_count / len(df_merged) * 100

    print(f"\n信号一致性:")
    print(f"  完全匹配: {match_count:,} / {len(df_merged):,} ({match_rate:.2f}%)")

    # 各类信号对比
    print(f"\n信号分布对比:")
    print(f"  {'信号':<10} {'向量化':<15} {'VnPy':<15} {'差异':<15}")
    print("-" * 60)

    for signal_val in [-1, 0, 1]:
        vec_count = (signal_vec == signal_val).sum()
        vnpy_count = (signal_vnpy == signal_val).sum()
        diff = vnpy_count - vec_count

        signal_name = {-1: '做空(-1)', 0: '持仓(0)', 1: '做多(1)'}[signal_val]

        print(f"  {signal_name:<10} {vec_count:<15,} {vnpy_count:<15,} {diff:<15,}")

    # 不匹配的详细分析
    mismatch_indices = np.where(signal_vec != signal_vnpy)[0]

    if len(mismatch_indices) > 0:
        print(f"\n不匹配详情（前10个）:")
        print(f"  {'时间':<20} {'向量化':<10} {'VnPy':<10}")
        print("-" * 60)

        for idx in mismatch_indices[:10]:
            dt = df_merged.iloc[idx]['datetime']
            vec_sig = signal_vec[idx]
            vnpy_sig = signal_vnpy[idx]
            print(f"  {dt!s:<20} {vec_sig:<10} {vnpy_sig:<10}")

    return {
        'match_count': match_count,
        'match_rate': match_rate,
        'total_count': len(df_merged),
        'mismatch_count': len(mismatch_indices)
    }


def compare_factors(df_merged):
    """
    对比因子值

    参数:
        df_merged: 对齐后的合并DataFrame

    返回:
        dict: 因子对比统计
    """
    print("\n" + "=" * 80)
    print("[步骤4] 对比因子值")
    print("=" * 80)

    # 找到所有因子列（除了datetime和signal）
    factor_cols_vec = [col for col in df_merged.columns
                       if col.endswith('_vec') and col not in ['signal_vec', 'datetime_vec']]

    factor_cols_vnpy = [col.replace('_vec', '_vnpy') for col in factor_cols_vec]

    print(f"\n共有因子列: {len(factor_cols_vec)}")

    # 计算每个因子的差异
    factor_stats = []

    for col_vec, col_vnpy in zip(factor_cols_vec, factor_cols_vnpy):
        # 提取因子名称
        factor_name = col_vec.replace('_vec', '')

        # 检查列是否存在
        if col_vnpy not in df_merged.columns:
            print(f"  [警告] VnPy数据中缺少列: {col_vnpy}")
            continue

        vec_values = df_merged[col_vec].values
        vnpy_values = df_merged[col_vnpy].values

        # 计算差异
        diff = vec_values - vnpy_values
        abs_diff = np.abs(diff)

        # 统计
        mean_abs_diff = np.mean(abs_diff)
        max_abs_diff = np.max(abs_diff)
        rmse = np.sqrt(np.mean(diff ** 2))

        # 相对误差（避免除零）
        mask = vnpy_values != 0
        if mask.sum() > 0:
            rel_error = np.mean(np.abs(diff[mask] / vnpy_values[mask])) * 100
        else:
            rel_error = 0

        factor_stats.append({
            'factor': factor_name,
            'mean_abs_diff': mean_abs_diff,
            'max_abs_diff': max_abs_diff,
            'rmse': rmse,
            'rel_error': rel_error
        })

    # 转换为DataFrame
    df_stats = pd.DataFrame(factor_stats)

    # 排序（按平均绝对差异）
    df_stats = df_stats.sort_values('mean_abs_diff', ascending=False)

    # 显示差异最大的10个因子
    print(f"\n差异最大的10个因子:")
    print(df_stats.head(10).to_string(index=False))

    # 整体统计
    print(f"\n整体因子一致性:")
    print(f"  平均绝对差异: {df_stats['mean_abs_diff'].mean():.6f}")
    print(f"  最大绝对差异: {df_stats['max_abs_diff'].max():.6f}")
    print(f"  平均RMSE: {df_stats['rmse'].mean():.6f}")
    print(f"  平均相对误差: {df_stats['rel_error'].mean():.2f}%")

    return {
        'factor_stats': df_stats,
        'mean_abs_diff': df_stats['mean_abs_diff'].mean(),
        'max_abs_diff': df_stats['max_abs_diff'].max()
    }


def generate_report(signal_stats, factor_stats, output_path):
    """
    生成验证报告

    参数:
        signal_stats: 信号对比统计
        factor_stats: 因子对比统计
        output_path: 报告输出路径
    """
    print("\n" + "=" * 80)
    print("[步骤5] 生成报告")
    print("=" * 80)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# 数据一致性验证报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        f.write("## 1. 信号一致性\n\n")
        f.write(f"- 总记录数: {signal_stats['total_count']:,}\n")
        f.write(f"- 完全匹配: {signal_stats['match_count']:,}\n")
        f.write(f"- 匹配率: {signal_stats['match_rate']:.2f}%\n")
        f.write(f"- 不匹配数: {signal_stats['mismatch_count']:,}\n\n")

        if signal_stats['match_rate'] >= 99.0:
            f.write("✅ **结论**: 信号一致性**优秀**（>99%）\n\n")
        elif signal_stats['match_rate'] >= 95.0:
            f.write("⚠️ **结论**: 信号一致性**良好**（>95%）\n\n")
        else:
            f.write("❌ **结论**: 信号一致性**较差**（<95%），需要调查原因\n\n")

        f.write("---\n\n")

        f.write("## 2. 因子值一致性\n\n")
        f.write(f"- 因子数量: {len(factor_stats['factor_stats'])}\n")
        f.write(f"- 平均绝对差异: {factor_stats['mean_abs_diff']:.6f}\n")
        f.write(f"- 最大绝对差异: {factor_stats['max_abs_diff']:.6f}\n\n")

        if factor_stats['mean_abs_diff'] < 1e-6:
            f.write("✅ **结论**: 因子值一致性**完美**（<1e-6）\n\n")
        elif factor_stats['mean_abs_diff'] < 1e-4:
            f.write("✅ **结论**: 因子值一致性**优秀**（<1e-4）\n\n")
        elif factor_stats['mean_abs_diff'] < 0.01:
            f.write("⚠️ **结论**: 因子值一致性**可接受**（<0.01）\n\n")
        else:
            f.write("❌ **结论**: 因子值一致性**较差**（>=0.01），需要调查原因\n\n")

        f.write("---\n\n")

        f.write("## 3. 差异最大的因子（Top 10）\n\n")
        f.write(factor_stats['factor_stats'].head(10).to_markdown(index=False))
        f.write("\n\n---\n\n")

        f.write("## 4. 总结\n\n")
        if signal_stats['match_rate'] >= 99.0 and factor_stats['mean_abs_diff'] < 1e-4:
            f.write("✅ **向量化计算与VnPy事件驱动完全一致**\n\n")
            f.write("可以放心使用向量化回测结果。\n")
        elif signal_stats['match_rate'] >= 95.0:
            f.write("⚠️ **存在少量差异，但总体可接受**\n\n")
            f.write("建议:\n")
            f.write("1. 检查不匹配的时间点\n")
            f.write("2. 验证因子计算逻辑\n")
        else:
            f.write("❌ **存在严重差异，需要修复**\n\n")
            f.write("请检查:\n")
            f.write("1. 因子计算是否完全相同\n")
            f.write("2. 模型输入是否一致\n")
            f.write("3. 数据时间戳是否对齐\n")

    print(f"\n报告已保存: {output_path}")


def main():
    """主函数"""
    print("=" * 80)
    print("数据一致性验证器")
    print("=" * 80)
    print()

    # 查找最新的CSV文件
    vectorized_files = sorted(Path('.').glob('VECTORIZED_FACTOR_DATA_*.csv'))
    vnpy_files = sorted(Path('.').glob('VNPY_FACTOR_LOG_*.csv'))

    if not vectorized_files:
        print("[ERROR] 未找到向量化数据文件，请先运行 extract_vectorized_factors.py")
        return

    if not vnpy_files:
        print("[ERROR] 未找到VnPy数据文件，请先运行 vnpy_strategy_sc00.py 回测")
        return

    vectorized_csv = str(vectorized_files[-1])
    vnpy_csv = str(vnpy_files[-1])

    print(f"向量化数据: {vectorized_csv}")
    print(f"VnPy数据: {vnpy_csv}\n")

    # 加载数据
    df_vec, df_vnpy = load_data(vectorized_csv, vnpy_csv)

    # 对齐数据
    df_merged = align_data(df_vec, df_vnpy)

    # 对比信号
    signal_stats = compare_signals(df_merged)

    # 对比因子
    factor_stats = compare_factors(df_merged)

    # 生成报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = f"CONSISTENCY_VALIDATION_REPORT_{timestamp}.md"

    generate_report(signal_stats, factor_stats, report_path)

    print("\n" + "=" * 80)
    print("验证完成！")
    print("=" * 80)


if __name__ == '__main__':
    main()
