#!/usr/bin/env python3
"""
服务器验证脚本 - 1代GA优化

目的：快速验证服务器256核GA优化是否正常工作
配置：1000个体 × 1代
"""

import sys
from pathlib import Path
from datetime import datetime
import pymysql
import pandas as pd
import numpy as np

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from ga_optimizer.ga_main import run_optimization


def server_quick_test():
    """服务器快速验证测试"""

    print("="*80)
    print("服务器GA优化验证测试")
    print("="*80)
    print("\n配置:")
    print("  合约: FG00")
    print("  种群: 1000个体")
    print("  代数: 1代（快速验证）")
    print("  核心: 256核")
    print("  训练期: 2023-01-01 ~ 2025-06-30")
    print()

    # GA优化配置
    config = {
        'symbol': 'FG00',
        'start_date': '2023-01-01',
        'end_date': '2025-06-30',
        'population_size': 1000,
        'n_generations': 1,  # 只运行1代验证
        'combination_count': 20,
        'n_workers': 256,
        'checkpoint_dir': 'checkpoints_test',
        'p0_ratio': 0.6
    }

    print("开始GA优化...")
    print(f"预计耗时: 约2-3分钟（256核）")
    print()

    try:
        # 运行GA优化
        best_individual, stats = run_optimization(config)

        print("\n" + "="*80)
        print("验证成功！")
        print("="*80)

        print("\n最优个体:")
        if hasattr(best_individual, 'p0_factor_indices'):
            print(f"  P0因子: {len(best_individual.p0_factor_indices)}个")
            print(f"  非P0因子: {len(best_individual.nonp0_factor_indices)}个")
        print(f"  训练期Sharpe: {best_individual.train_sharpe:.2f}")
        print(f"  训练期收益: {best_individual.train_return:.2f}%")
        print(f"  训练期回撤: {best_individual.train_max_drawdown:.2f}%")
        print(f"  训练期胜率: {best_individual.train_win_rate:.2f}%")

        print("\nGA统计:")
        print(f"  有效个体: {stats.get('valid_individuals', 0)}/{config['population_size']}")
        print(f"  最优适应度: {stats.get('best_fitness', 0):.4f}")
        print(f"  平均适应度: {stats.get('mean_fitness', 0):.4f}")

        print("\n下一步:")
        print("  1. 验证通过 → 运行完整GA优化（10,000×10代）")
        print("  2. 每代验证期筛选（前5名→验证期测试）")
        print("  3. 最终VnPy批量回测")

        return True

    except Exception as e:
        print(f"\n[错误] 验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()

    success = server_quick_test()
    sys.exit(0 if success else 1)
