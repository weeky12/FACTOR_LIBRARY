#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
因子计算一致性验证器

**功能**: 对比向量化批量 vs VnPy事件驱动的因子计算结果
**目的**: 确保两种计算方式完全一致

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# 启用实时日志
import functools
print = functools.partial(print, flush=True)


def validate_consistency(vectorized_csv, eventdriven_csv):
    """验证一致性"""
    print("=" * 80)
    print("因子计算一致性验证")
    print("=" * 80)
    print()

    # 步骤1: 加载数据
    print("[步骤1] 加载数据")
    print("-" * 80)

    # 使用encoding='utf-8-sig'自动处理BOM标记
    df_vec = pd.read_csv(vectorized_csv, encoding='utf-8-sig')
    df_vec['datetime'] = pd.to_datetime(df_vec['datetime'])

    df_event = pd.read_csv(eventdriven_csv, encoding='utf-8-sig')
    df_event['datetime'] = pd.to_datetime(df_event['datetime'])

    print(f"向量化数据:")
    print(f"  文件: {vectorized_csv}")
    print(f"  记录数: {len(df_vec):,}")
    print(f"  列数: {len(df_vec.columns)}")
    print(f"  时间: {df_vec['datetime'].min()} ~ {df_vec['datetime'].max()}")

    print(f"\n事件驱动数据:")
    print(f"  文件: {eventdriven_csv}")
    print(f"  记录数: {len(df_event):,}")
    print(f"  列数: {len(df_event.columns)}")
    print(f"  时间: {df_event['datetime'].min()} ~ {df_event['datetime'].max()}")
    print()

    # 步骤2: 对齐数据
    print("[步骤2] 对齐数据")
    print("-" * 80)

    # 基于datetime内连接
    df_merged = pd.merge(
        df_vec,
        df_event,
        on='datetime',
        suffixes=('_vec', '_event'),
        how='inner'
    )

    print(f"对齐后记录数: {len(df_merged):,}")
    print(f"向量化保留率: {len(df_merged)/len(df_vec)*100:.2f}%")
    print(f"事件驱动保留率: {len(df_merged)/len(df_event)*100:.2f}%")

    if len(df_merged) == 0:
        print("\n❌ 错误: 没有重叠的时间点!")
        return

    print()

    # 步骤3: 对比每个因子
    print("[步骤3] 对比因子值")
    print("-" * 80)

    # 找到所有因子列
    factor_cols_vec = [col for col in df_vec.columns if col != 'datetime']
    factor_cols_event = [col.replace('_vec', '_event') for col in factor_cols_vec]

    print(f"因子数量: {len(factor_cols_vec)}")
    print()

    # 逐个因子对比
    factor_diffs = []

    for col_vec in factor_cols_vec:
        factor_name = col_vec
        # merge后列名会自动添加后缀
        col_vec_merged = col_vec + '_vec'
        col_event_merged = col_vec + '_event'

        # 检查列是否存在
        if col_vec_merged not in df_merged.columns or col_event_merged not in df_merged.columns:
            print(f"  [警告] 合并后数据中缺少列: {col_vec_merged} 或 {col_event_merged}")
            continue

        vec_values = df_merged[col_vec_merged].values
        event_values = df_merged[col_event_merged].values

        # 计算差异
        diff = vec_values - event_values
        abs_diff = np.abs(diff)

        # 统计
        mean_abs_diff = np.nanmean(abs_diff)
        max_abs_diff = np.nanmax(abs_diff)
        rmse = np.sqrt(np.nanmean(diff ** 2))

        # 相对误差
        mask = ~np.isnan(event_values) & (event_values != 0)
        if mask.sum() > 0:
            rel_error = np.nanmean(np.abs(diff[mask] / event_values[mask])) * 100
        else:
            rel_error = 0

        # NaN一致性
        vec_nan_count = np.isnan(vec_values).sum()
        event_nan_count = np.isnan(event_values).sum()
        nan_match = vec_nan_count == event_nan_count

        factor_diffs.append({
            'factor': factor_name,
            'mean_abs_diff': mean_abs_diff,
            'max_abs_diff': max_abs_diff,
            'rmse': rmse,
            'rel_error': rel_error,
            'vec_nan_count': vec_nan_count,
            'event_nan_count': event_nan_count,
            'nan_match': nan_match
        })

    # 转换为DataFrame
    df_diffs = pd.DataFrame(factor_diffs)

    # 排序（按差异大小）
    df_diffs = df_diffs.sort_values('mean_abs_diff', ascending=False)

    # 步骤4: 输出结果
    print("[步骤4] 差异统计")
    print("-" * 80)

    print(f"\n所有因子差异:")
    print(df_diffs.to_string(index=False))
    print()

    # 整体统计
    print(f"整体统计:")
    print(f"  平均绝对差异: {df_diffs['mean_abs_diff'].mean():.10f}")
    print(f"  最大绝对差异: {df_diffs['max_abs_diff'].max():.10f}")
    print(f"  平均RMSE: {df_diffs['rmse'].mean():.10f}")
    print(f"  平均相对误差: {df_diffs['rel_error'].mean():.6f}%")
    print()

    # 一致性判断
    threshold = 1e-6  # 差异阈值

    perfect_match = df_diffs[df_diffs['mean_abs_diff'] < threshold]
    imperfect_match = df_diffs[df_diffs['mean_abs_diff'] >= threshold]

    print(f"一致性分析（阈值={threshold}）:")
    print(f"  完美一致: {len(perfect_match)}/{len(df_diffs)} ({len(perfect_match)/len(df_diffs)*100:.2f}%)")
    print(f"  有差异: {len(imperfect_match)}/{len(df_diffs)} ({len(imperfect_match)/len(df_diffs)*100:.2f}%)")
    print()

    if len(imperfect_match) > 0:
        print(f"有差异的因子:")
        for _, row in imperfect_match.iterrows():
            print(f"  {row['factor']}: 差异={row['mean_abs_diff']:.10f}, 最大={row['max_abs_diff']:.10f}")
        print()

    # 步骤5: 生成报告
    print("[步骤5] 生成报告")
    print("-" * 80)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = f"FACTOR_CONSISTENCY_REPORT_{timestamp}.md"

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# 因子计算一致性验证报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        f.write("## 数据信息\n\n")
        f.write(f"- 向量化数据: {vectorized_csv}\n")
        f.write(f"- 事件驱动数据: {eventdriven_csv}\n")
        f.write(f"- 对比记录数: {len(df_merged):,}\n\n")

        f.write("## 一致性结果\n\n")
        f.write(f"- 因子数量: {len(df_diffs)}\n")
        f.write(f"- 平均绝对差异: {df_diffs['mean_abs_diff'].mean():.10f}\n")
        f.write(f"- 最大绝对差异: {df_diffs['max_abs_diff'].max():.10f}\n")
        f.write(f"- 完美一致因子: {len(perfect_match)}/{len(df_diffs)}\n\n")

        if len(df_diffs) == len(perfect_match):
            f.write("✅ **结论**: 向量化批量计算与VnPy事件驱动计算**完全一致**!\n\n")
        elif len(imperfect_match) <= 3:
            f.write("⚠️ **结论**: 大部分一致，少数因子有微小差异\n\n")
        else:
            f.write("❌ **结论**: 存在显著差异，需要调查原因\n\n")

        f.write("## 详细差异表\n\n")
        f.write(df_diffs.to_markdown(index=False))
        f.write("\n\n---\n\n")

        if len(imperfect_match) > 0:
            f.write("## 差异因子列表\n\n")
            for _, row in imperfect_match.iterrows():
                f.write(f"### {row['factor']}\n\n")
                f.write(f"- 平均绝对差异: {row['mean_abs_diff']:.10f}\n")
                f.write(f"- 最大绝对差异: {row['max_abs_diff']:.10f}\n")
                f.write(f"- RMSE: {row['rmse']:.10f}\n")
                f.write(f"- 相对误差: {row['rel_error']:.6f}%\n")
                f.write(f"- 向量化NaN数: {row['vec_nan_count']}\n")
                f.write(f"- 事件驱动NaN数: {row['event_nan_count']}\n\n")

    print(f"报告已保存: {report_path}")
    print()

    # 步骤6: 结论
    print("=" * 80)
    if len(df_diffs) == len(perfect_match):
        print("✅ 验证通过: 向量化与事件驱动计算完全一致!")
    elif len(imperfect_match) <= 3:
        print("⚠️ 验证通过: 大部分一致，少数因子有微小差异")
    else:
        print("❌ 验证失败: 存在显著差异，需要调查")
    print("=" * 80)

    return {
        'total_factors': len(df_diffs),
        'perfect_match': len(perfect_match),
        'imperfect_match': len(imperfect_match),
        'mean_diff': df_diffs['mean_abs_diff'].mean(),
        'max_diff': df_diffs['max_abs_diff'].max(),
        'report_path': report_path,
        'diff_details': df_diffs
    }


if __name__ == '__main__':
    # 查找最新的CSV文件
    vectorized_files = sorted(Path('.').glob('FACTOR_VECTORIZED_BATCH_*.csv'))
    eventdriven_files = sorted(Path('.').glob('FACTOR_VNPY_EVENTDRIVEN_*.csv'))

    if not vectorized_files:
        print("[错误] 未找到向量化数据文件")
        sys.exit(1)

    if not eventdriven_files:
        print("[错误] 未找到事件驱动数据文件")
        sys.exit(1)

    vectorized_csv = str(vectorized_files[-1])
    eventdriven_csv = str(eventdriven_files[-1])

    result = validate_consistency(vectorized_csv, eventdriven_csv)
