"""
获取因子名称列表
从数据库加载少量数据，计算因子，获取列名
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))

from run_optimization import load_data
from factors_3layer_main import calculate_all_factors_3layer


def get_factor_names(symbol='sc00', start_date='2025-01-01', end_date='2025-01-10'):
    """
    获取因子名称列表

    参数:
        symbol: 合约代码
        start_date: 开始日期
        end_date: 结束日期（仅需少量数据）
    """
    print("正在加载数据...")
    df = load_data(start_date, end_date, verbose=True)

    print(f"数据加载完成: {len(df)} 条")

    print("\n正在计算因子...")
    factor_df, factor_columns = calculate_all_factors_3layer(df)

    print(f"因子计算完成: {factor_df.shape[1]} 列")

    print(f"\n因子总数: {len(factor_columns)}")
    print(f"前10个因子: {factor_columns[:10]}")

    # 保存因子列表
    output_file = Path(__file__).parent / "best_factors" / "all_factor_names.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        for i, name in enumerate(factor_columns):
            f.write(f"{i}: {name}\n")

    print(f"\n因子列表已保存到: {output_file}")

    return factor_columns


if __name__ == "__main__":
    factor_names = get_factor_names()

    # 读取选中的因子索引
    selected_indices = np.load("best_factors/all_factor_indices.npy")

    print(f"\n选中的因子索引: {selected_indices}")
    print(f"\n选中的因子名称:")

    for idx in selected_indices:
        print(f"  {idx}: {factor_names[idx]}")
