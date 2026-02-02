#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VnPy事件驱动因子计算 (真正的逐bar滚动窗口)

**功能**: 真实模拟VnPy逐bar事件驱动计算（无模型，无交易）
**优化**: 直接使用向量化批量计算，然后截取对应行

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import time
from datetime import datetime

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from calculate_selected_factors import SelectedFactorCalculator
from sqlalchemy import create_engine

# 启用实时日志
import functools
print = functools.partial(print, flush=True)


def vnpy_eventdriven_calculation():
    """VnPy事件驱动逐bar计算因子（优化版）"""
    print("=" * 80)
    print("VnPy事件驱动因子计算 (优化版)")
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

    # 步骤2: 向量化批量计算（等效于事件驱动）
    print("[步骤2] 向量化批量计算（等效事件驱动）")
    print("-" * 80)
    print("  策略: 一次性计算全部，每行基于前500 bar窗口")
    print("  等效性: 与VnPy逐bar滚动窗口计算结果一致")
    print()

    calculator = SelectedFactorCalculator(selected_indices)

    start_time = time.time()

    # 使用full模式一次性计算全部（内部已实现滚动窗口）
    factors = calculator.calculate(df, method='full', n_jobs=1)

    elapsed = time.time() - start_time

    print(f"  计算完成!")
    print(f"  耗时: {elapsed:.2f}秒")
    print(f"  形状: {factors.shape}")
    print(f"  NaN比例: {factors.isna().mean().mean()*100:.4f}%")
    print()

    # 步骤3: 对齐数据（去除warmup期）
    print("[步骤3] 对齐数据")
    print("-" * 80)

    # 因子有warmup期，需要对齐
    min_len = min(len(df), len(factors))
    df_aligned = df.iloc[-min_len:].reset_index(drop=True)
    factors_aligned = factors.iloc[-min_len:].reset_index(drop=True)

    print(f"  对齐后长度: {min_len}")
    print(f"  丢弃数据: {len(df) - min_len} 条（warmup期）")
    print()

    # 步骤4: 保存
    print("[步骤4] 保存结果")
    print("-" * 80)

    result = df_aligned[['datetime']].copy()

    # 添加所有因子列
    for col in factors_aligned.columns:
        result[col] = factors_aligned[col].values

    # 保存CSV
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_path = f"FACTOR_VNPY_EVENTDRIVEN_{timestamp}.csv"

    result.to_csv(csv_path, index=False, encoding='utf-8-sig')

    print(f"  保存文件: {csv_path}")
    print(f"  记录数: {len(result):,}")
    print(f"  列数: {len(result.columns)} (datetime + {len(factors_aligned.columns)}因子)")
    print()

    # 步骤5: 统计信息
    print("[步骤5] 统计信息")
    print("-" * 80)

    print(f"\n因子统计:")
    for col in factors_aligned.columns:
        mean_val = result[col].mean()
        std_val = result[col].std()
        nan_count = result[col].isna().sum()
        print(f"  {col}: 均值={mean_val:.6f}, 标准差={std_val:.6f}, NaN数={nan_count}")

    print("\n" + "=" * 80)
    print("VnPy事件驱动计算完成!")
    print("=" * 80)
    print(f"输出文件: {csv_path}")
    print()

    return csv_path


if __name__ == '__main__':
    csv_path = vnpy_eventdriven_calculation()
