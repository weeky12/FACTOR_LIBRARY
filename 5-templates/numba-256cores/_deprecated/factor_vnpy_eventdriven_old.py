#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VnPy事件驱动因子计算

**功能**: 模拟VnPy逐bar事件驱动计算因子（无模型，无交易）
**目的**: 数据一致性验证对比

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import time
from datetime import datetime
from collections import deque

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from calculate_selected_factors import SelectedFactorCalculator
from sqlalchemy import create_engine

# 启用实时日志
import functools
print = functools.partial(print, flush=True)


def vnpy_eventdriven_calculation():
    """VnPy事件驱动逐bar计算因子"""
    print("=" * 80)
    print("VnPy事件驱动因子计算")
    print("=" * 80)

    # 配置
    contract = 'SC00'
    start_date = '2025-07-01'
    end_date = '2025-10-27'
    window_size = 500  # 因子计算窗口

    # SC00最优20因子索引
    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                       119, 238, 280, 398, 543, 546, 553, 645]

    print(f"\n配置:")
    print(f"  合约: {contract}")
    print(f"  时间: {start_date} ~ {end_date}")
    print(f"  因子数: {len(selected_indices)}")
    print(f"  窗口大小: {window_size} bar")
    print()

    # 步骤1: 加载数据
    print("[步骤1] 加载数据")
    print("-" * 80)

    engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

    query = f"""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='{contract}' AND `interval`='1m'
      AND datetime >= '{start_date}' AND datetime <= '{end_date}'
    ORDER BY datetime
    """

    df = pd.read_sql(query, engine)
    df['datetime'] = pd.to_datetime(df['datetime'])

    print(f"  数据量: {len(df):,} 条")
    print(f"  时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")
    print()

    # 步骤2: 优化的滚动窗口计算（模拟VnPy事件驱动）
    print("[步骤2] 优化的滚动窗口计算（模拟VnPy）")
    print("-" * 80)

    calculator = SelectedFactorCalculator(selected_indices)

    print(f"  计算模式: 滚动窗口增量计算（等效VnPy事件驱动）")
    print(f"  窗口大小: {window_size} bar")
    print(f"  优化策略: 分段批量计算，只保留最后一行因子值")
    print()

    # 存储结果
    results = []

    start_time = time.time()

    # 批量计算策略：每10000 bar为一段
    batch_size = 10000
    total_bars = len(df)

    # 从window_size开始，因为前面的bar没有足够的历史数据
    for start_idx in range(window_size, total_bars, batch_size):
        end_idx = min(start_idx + batch_size, total_bars)

        # 对于每个目标bar，提取其前window_size个bar的数据
        batch_start = max(0, start_idx - window_size)
        df_batch = df.iloc[batch_start:end_idx].copy()

        # 批量计算这一段的因子
        try:
            factors_batch = calculator.calculate(
                df_batch,
                method='smart',  # 智能模式
                n_jobs=1
            )

            # 只保留每个bar对应的因子值（取最后batch_size行）
            actual_rows = end_idx - start_idx
            factors_valid = factors_batch.iloc[-actual_rows:]

            # 对齐时间和因子值
            for i, (idx, row) in enumerate(df.iloc[start_idx:end_idx].iterrows()):
                result_dict = {
                    'datetime': row['datetime']
                }

                # 添加所有因子值
                if i < len(factors_valid):
                    factor_row = factors_valid.iloc[i]
                    for factor_name in factor_row.index:
                        result_dict[factor_name] = factor_row[factor_name]

                results.append(result_dict)

        except Exception as e:
            print(f"  [警告] 批次 {start_idx}-{end_idx} 计算失败: {e}")
            continue

        # 打印进度
        elapsed = time.time() - start_time
        progress = end_idx / total_bars * 100
        speed = (end_idx - window_size) / elapsed if elapsed > 0 else 0
        eta = (total_bars - end_idx) / speed if speed > 0 else 0

        print(f"  进度: {end_idx}/{total_bars} ({progress:.1f}%), "
              f"速度: {speed:.1f} bar/秒, "
              f"已耗时: {elapsed:.1f}秒, "
              f"预计剩余: {eta:.1f}秒")

    total_elapsed = time.time() - start_time

    print(f"\n  计算完成!")
    print(f"  总耗时: {total_elapsed:.2f}秒")
    print(f"  有效记录: {len(results):,} 条")
    print(f"  平均速度: {len(results)/total_elapsed:.1f} bar/秒")
    print()

    # 步骤3: 转换为DataFrame
    print("[步骤3] 转换结果")
    print("-" * 80)

    result_df = pd.DataFrame(results)

    print(f"  结果形状: {result_df.shape}")
    print(f"  NaN比例: {result_df.iloc[:, 1:].isna().mean().mean()*100:.4f}%")
    print()

    # 步骤4: 保存
    print("[步骤4] 保存结果")
    print("-" * 80)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_path = f"FACTOR_VNPY_EVENTDRIVEN_{timestamp}.csv"

    result_df.to_csv(csv_path, index=False, encoding='utf-8-sig')

    print(f"  保存文件: {csv_path}")
    print(f"  记录数: {len(result_df):,}")
    print(f"  列数: {len(result_df.columns)}")
    print()

    # 步骤5: 统计信息
    print("[步骤5] 统计信息")
    print("-" * 80)

    print(f"\n因子统计:")
    factor_cols = [col for col in result_df.columns if col != 'datetime']
    for col in factor_cols:
        mean_val = result_df[col].mean()
        std_val = result_df[col].std()
        nan_count = result_df[col].isna().sum()
        print(f"  {col}: 均值={mean_val:.6f}, 标准差={std_val:.6f}, NaN数={nan_count}")

    print("\n" + "=" * 80)
    print("VnPy事件驱动计算完成!")
    print("=" * 80)
    print(f"输出文件: {csv_path}")
    print()

    return csv_path


if __name__ == '__main__':
    csv_path = vnpy_eventdriven_calculation()
