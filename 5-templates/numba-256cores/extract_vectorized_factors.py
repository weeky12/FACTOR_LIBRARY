#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量化因子数据提取器

**功能**:
1. 批量计算指定时期的所有因子
2. 使用XGBoost模型预测信号
3. 保存到CSV供数据一致性验证

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
import time
from datetime import datetime

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

# 导入
from calculate_selected_factors import SelectedFactorCalculator
from sqlalchemy import create_engine

# 启用实时日志输出
import functools
print = functools.partial(print, flush=True)


def extract_vectorized_data(
    model_path: str,
    start_date: str,
    end_date: str,
    contract: str = 'SC00'
):
    """
    提取向量化因子数据

    参数:
        model_path: XGBoost模型路径
        start_date: 开始日期
        end_date: 结束日期
        contract: 合约代码

    返回:
        DataFrame: 包含datetime, 因子值, 信号的完整数据
    """
    print("=" * 80)
    print("向量化因子数据提取")
    print("=" * 80)

    # 加载数据
    print(f"\n[步骤1] 加载数据: {start_date} ~ {end_date}")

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
    print(f"  时间: {df['datetime'].min()} ~ {df['datetime'].max()}")

    # 加载模型
    print(f"\n[步骤2] 加载模型")

    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)

    model = model_data['model']
    selected_indices = model_data['selected_indices']

    print(f"  模型文件: {Path(model_path).name}")
    print(f"  因子数量: {len(selected_indices)}")

    # 批量计算因子
    print(f"\n[步骤3] 批量计算因子")

    calculator = SelectedFactorCalculator(selected_indices)

    start_time = time.time()
    factors = calculator.calculate(df, method='full', n_jobs=1)
    elapsed = time.time() - start_time

    print(f"  计算完成: {elapsed:.1f}秒")
    print(f"  因子形状: {factors.shape}")
    print(f"  NaN比例: {factors.isna().mean().mean()*100:.2f}%")

    # 填充NaN
    factors_filled = factors.fillna(0)

    # 对齐数据长度
    min_len = min(len(df), len(factors_filled))
    df_aligned = df.iloc[-min_len:].reset_index(drop=True)
    factors_aligned = factors_filled.iloc[-min_len:].reset_index(drop=True)

    # 预测信号
    print(f"\n[步骤4] 预测信号")

    X = factors_aligned.values
    signals_raw = model.predict(X)  # 输出: 0, 1, 2

    # 映射回原始信号: 0→-1, 1→0, 2→1
    signals = signals_raw - 1

    # 统计信号分布
    long_count = (signals == 1).sum()
    short_count = (signals == -1).sum()
    hold_count = (signals == 0).sum()

    print(f"  做多信号(1): {long_count} ({long_count/len(signals)*100:.2f}%)")
    print(f"  做空信号(-1): {short_count} ({short_count/len(signals)*100:.2f}%)")
    print(f"  持仓信号(0): {hold_count} ({hold_count/len(signals)*100:.2f}%)")

    # 合并数据
    print(f"\n[步骤5] 合并数据")

    result = df_aligned[['datetime']].copy()
    result['signal'] = signals

    # 添加所有因子列
    for col in factors_aligned.columns:
        result[col] = factors_aligned[col].values

    print(f"  最终数据形状: {result.shape}")
    print(f"  列数: {len(result.columns)} (datetime + signal + {len(factors_aligned.columns)}因子)")

    return result


def main():
    """主函数"""
    print("=" * 80)
    print("向量化因子数据提取器")
    print("=" * 80)
    print()

    # 配置
    contract = 'SC00'

    # 选择一个较短的测试周期（3个月）以便对比
    test_start = '2025-07-01'
    test_end = '2025-10-27'

    # 查找最新模型
    model_files = list(Path('.').glob('SC00_SignalDriven_*.pkl'))
    if not model_files:
        print("[ERROR] 未找到模型文件，请先运行 train_sc00_signal_driven.py")
        return

    model_path = max(model_files, key=lambda p: p.stat().st_mtime)
    print(f"使用模型: {model_path}\n")

    # 提取数据
    result = extract_vectorized_data(
        model_path=str(model_path),
        start_date=test_start,
        end_date=test_end,
        contract=contract
    )

    # 保存CSV
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_path = f"VECTORIZED_FACTOR_DATA_{timestamp}.csv"

    result.to_csv(csv_path, index=False, encoding='utf-8-sig')

    print(f"\n[完成] 数据已保存: {csv_path}")
    print(f"  记录数: {len(result):,}")
    print(f"  列数: {len(result.columns)}")
    print(f"  时间范围: {result['datetime'].min()} ~ {result['datetime'].max()}")

    # 显示前几行
    print("\n前5行数据:")
    print(result.head().to_string())

    print("\n" + "=" * 80)
    print("提取完成！")
    print("=" * 80)


if __name__ == '__main__':
    main()
