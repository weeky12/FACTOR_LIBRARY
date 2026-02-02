#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成回测信号CSV

功能：加载训练好的模型，生成指定时间段的预测信号
作者：Claude Sonnet 4.5
日期：2026-02-02
"""

import sys
import pickle
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
from sqlalchemy import create_engine

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from calculate_selected_factors import SelectedFactorCalculator

# 启用实时日志
import functools
print = functools.partial(print, flush=True)


def generate_signals(model_path, start_date, end_date, output_csv):
    """生成回测信号"""
    print("=" * 80)
    print("生成回测信号")
    print("=" * 80)
    print(f"模型: {model_path}")
    print(f"时间: {start_date} ~ {end_date}")
    print()

    # 步骤1: 加载模型
    print("[步骤1] 加载模型")
    print("-" * 80)

    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)

    model = model_data['model']
    selected_indices = model_data['selected_indices']
    config = model_data['config']

    print(f"  模型类型: {model_data.get('strategy_type', 'unknown')}")
    print(f"  因子数: {len(selected_indices)}")
    print(f"  配置: {config.get('long_threshold', 'N/A')*100:.2f}% / {config.get('short_threshold', 'N/A')*100:.2f}%")
    print()

    # 步骤2: 加载数据
    print("[步骤2] 加载数据")
    print("-" * 80)

    engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

    query = f"""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='SC00' AND `interval`='1m'
      AND datetime >= '{start_date}' AND datetime <= '{end_date}'
    ORDER BY datetime
    """

    df = pd.read_sql(query, engine)
    df['datetime'] = pd.to_datetime(df['datetime'])

    print(f"  数据量: {len(df):,} 条")
    print(f"  时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")
    print()

    # 步骤3: 计算因子
    print("[步骤3] 计算因子")
    print("-" * 80)

    calculator = SelectedFactorCalculator(selected_indices)
    factors = calculator.calculate(df, method='full', n_jobs=1)

    # 对齐
    min_len = min(len(df), len(factors))
    df_aligned = df.iloc[-min_len:].reset_index(drop=True)
    factors_aligned = factors.iloc[-min_len:].reset_index(drop=True)

    print(f"  因子计算完成: {factors_aligned.shape}")
    print(f"  NaN比例: {factors_aligned.isna().mean().mean()*100:.2f}%")
    print()

    # 步骤4: 预测信号
    print("[步骤4] 预测信号")
    print("-" * 80)

    # 处理NaN
    X = factors_aligned.fillna(0).values

    # 预测（三分类）
    signal_mapped = model.predict(X)  # 0, 1, 2
    signals = signal_mapped - 1  # -1, 0, 1

    # 统计
    long_count = (signals == 1).sum()
    short_count = (signals == -1).sum()
    hold_count = (signals == 0).sum()

    print(f"  预测信号分布:")
    print(f"    做多(1): {long_count:,} ({long_count/len(signals)*100:.2f}%)")
    print(f"    做空(-1): {short_count:,} ({short_count/len(signals)*100:.2f}%)")
    print(f"    持仓(0): {hold_count:,} ({hold_count/len(signals)*100:.2f}%)")
    print()

    # 步骤5: 保存信号
    print("[步骤5] 保存信号")
    print("-" * 80)

    result = pd.DataFrame({
        'datetime': df_aligned['datetime'],
        'open': df_aligned['open'],
        'high': df_aligned['high'],
        'low': df_aligned['low'],
        'close': df_aligned['close'],
        'volume': df_aligned['volume'],
        'signal': signals
    })

    result.to_csv(output_csv, index=False, encoding='utf-8-sig')

    print(f"  保存文件: {output_csv}")
    print(f"  记录数: {len(result):,}")
    print()

    print("=" * 80)
    print("信号生成完成!")
    print("=" * 80)

    return output_csv


if __name__ == '__main__':
    # 配置
    model_path = 'SC00_SignalDriven_20260202_105301.pkl'
    start_date = '2025-10-01'
    end_date = '2025-10-27'
    output_csv = 'BACKTEST_SIGNALS_1MONTH.csv'

    generate_signals(model_path, start_date, end_date, output_csv)
