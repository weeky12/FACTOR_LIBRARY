#!/usr/bin/env python3
"""
改进的GA优化主程序 - 集成验证期筛选

核心改进:
1. 每代训练期评估完成后，选出fitness Top5个体
2. 在验证期测试Top5，选择验证期Sharpe最高的作为该代最佳
3. 保存每代最佳到checkpoints_sc00_improved/

流程:
  每一代:
  ├── 训练期评估20,000个体
  ├── 选出fitness Top5
  ├── 验证期测试Top5
  ├── 验证期Sharpe最高→该代最佳
  └── 保存checkpoint

作者: CTA-Quant Team
创建时间: 2026-02-01
"""

import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
import platform

sys.path.insert(0, str(Path(__file__).parent))

from ga_optimizer.config import load_config
from ga_optimizer.ga_main import GAOptimizer
from factors_3layer_main import calculate_all_factors_3layer
from validation_evaluator import ValidationEvaluator
import pandas as pd
import numpy as np
import pymysql
import pickle


def load_data_from_db(symbol='SC00', start_date='2023-01-01', end_date='2025-12-31', verbose=True):
    """从数据库加载K线数据"""
    password = 'open_pwd'

    if verbose:
        print(f"\n{'='*80}")
        print(f"[数据加载] 连接数据库")
        print(f"{'='*80}")
        print(f"  合约: {symbol}")
        print(f"  日期范围: {start_date} ~ {end_date}")

    try:
        conn = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password=password,
            database='vnpy'
        )

        query = f"""
            SELECT datetime, open_price as open, high_price as high,
                   low_price as low, close_price as close, volume
            FROM dbbardata
            WHERE symbol = '{symbol}'
            AND datetime >= '{start_date}'
            AND datetime <= '{end_date}'
            ORDER BY datetime
        """

        df = pd.read_sql(query, conn)
        conn.close()

        if len(df) == 0:
            raise RuntimeError(f"未查询到任何数据！合约={symbol}, 日期={start_date}~{end_date}")

        if verbose:
            print(f"  ✓ 成功加载 {len(df):,} 条数据")
            print(f"  时间跨度: {df['datetime'].min()} ~ {df['datetime'].max()}")

        return df

    except Exception as e:
        raise RuntimeError(f"数据库查询失败: {e}")


def calculate_factors_with_progress(df, verbose=True):
    """计算684列因子"""
    if verbose:
        print(f"\n{'='*80}")
        print(f"[因子计算] 开始计算684列因子")
        print(f"{'='*80}")
        print(f"  数据长度: {len(df):,} 条")
        print(f"  并行核心: 256")
        print(f"  多周期: 1分钟 + 5分钟 + 15分钟")

    factors_df = calculate_all_factors_3layer(df, n_jobs=256, multiperiod=True)

    if verbose:
        print(f"  ✓ 因子计算完成")
        print(f"  因子列数: {factors_df.shape[1]}")
        print(f"  数据行数: {factors_df.shape[0]}")

    return factors_df


def run_improved_ga(config_path, train_start, train_end, val_start, val_end, symbol='SC00'):
    """运行改进的GA优化（带验证期筛选）"""

    print("\n" + "="*80)
    print("SC00改进GA优化 - 训练期+验证期筛选")
    print("="*80)
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"配置文件: {config_path}")
    print(f"合约: {symbol}")
    print(f"训练期: {train_start} ~ {train_end}")
    print(f"验证期: {val_start} ~ {val_end}")
    print("="*80)

    # 加载配置
    config = load_config(config_path)
    print(f"\n[配置] 种群={config.population_size}, 代数={config.n_generations}, 因子={config.n_factors}")

    # Step 1: 加载训练期数据
    train_data = load_data_from_db(symbol, train_start, train_end)
    train_factors = calculate_factors_with_progress(train_data)

    # Step 2: 加载验证期数据
    val_data = load_data_from_db(symbol, val_start, val_end)

    # Step 3: 创建验证期评估器（预计算因子）
    print(f"\n{'='*80}")
    print("[验证期评估器] 初始化")
    print("="*80)
    val_evaluator = ValidationEvaluator(val_data, symbol=symbol)
    print("  ✓ 验证期因子预计算完成")

    # Step 4: 创建GA优化器
    print(f"\n{'='*80}")
    print("[GA优化器] 初始化")
    print("="*80)
    optimizer = GAOptimizer(
        factors_df=train_factors,
        open_prices=train_data['open'].values,
        close_prices=train_data['close'].values,
        config=config
    )
    print("  ✓ GA优化器初始化完成")

    # Step 5: 修改优化循环，集成验证期筛选
    print(f"\n{'='*80}")
    print("[GA优化] 开始训练（每代验证期筛选Top5）")
    print("="*80)

    # 创建checkpoint目录
    checkpoint_dir = Path(config.checkpoint_dir)
    checkpoint_dir.mkdir(exist_ok=True, parents=True)

    # 运行GA优化并在每代后进行验证期筛选
    for generation in range(config.n_generations):
        print(f"\n{'='*80}")
        print(f"第 {generation + 1}/{config.n_generations} 代")
        print("="*80)

        # 训练期评估
        print(f"  [训练期] 评估 {config.population_size} 个体...")
        if generation == 0:
            optimizer._evaluate_population(optimizer.population)
        else:
            # 繁殖下一代
            offspring = optimizer._create_offspring()
            optimizer.population = offspring
            optimizer._evaluate_population(optimizer.population)

        # 选出训练期Top5
        population_with_fitness = [(ind, ind.fitness.values[0]) for ind in optimizer.population]
        population_with_fitness.sort(key=lambda x: x[1], reverse=True)
        top5_train = [ind for ind, _ in population_with_fitness[:5]]

        print(f"  [训练期] Top5 fitness:")
        for i, (ind, fit) in enumerate(population_with_fitness[:5], 1):
            print(f"    #{i}: fitness={fit:.4f}, Sharpe={ind.train_sharpe:.2f}, Return={ind.train_return:.2f}%")

        # 验证期测试Top5
        print(f"  [验证期] 测试Top5...")
        val_results = []
        for i, ind in enumerate(top5_train, 1):
            result = val_evaluator.evaluate_individual(ind)
            val_results.append((ind, result))
            print(f"    #{i}: Sharpe={result['sharpe_ratio']:.2f}, Return={result['return_pct']:.2f}%, "
                  f"Drawdown={result['max_drawdown']:.2f}%, WinRate={result['win_rate']:.2f}%, "
                  f"Trades={result['trade_count']}")

        # 选择验证期Sharpe最高的作为该代最佳
        val_results.sort(key=lambda x: x[1]['sharpe_ratio'], reverse=True)
        best_ind, best_val_result = val_results[0]

        print(f"\n  [该代最佳] 验证期Sharpe={best_val_result['sharpe_ratio']:.2f}")
        print(f"    训练期: Sharpe={best_ind.train_sharpe:.2f}, Return={best_ind.train_return:.2f}%")
        print(f"    验证期: Sharpe={best_val_result['sharpe_ratio']:.2f}, Return={best_val_result['return_pct']:.2f}%")

        # 保存该代最佳checkpoint
        checkpoint_path = checkpoint_dir / f"gen_{generation:04d}.pkl"
        checkpoint_data = {
            'generation': generation,
            'best_individual': best_ind,
            'train_fitness': best_ind.fitness.values[0],
            'train_sharpe': best_ind.train_sharpe,
            'train_return': best_ind.train_return,
            'val_sharpe': best_val_result['sharpe_ratio'],
            'val_return': best_val_result['return_pct'],
            'val_max_drawdown': best_val_result['max_drawdown'],
            'val_win_rate': best_val_result['win_rate'],
            'val_trade_count': best_val_result['trade_count'],
            'top5_train': top5_train,
            'top5_val_results': val_results
        }

        with open(checkpoint_path, 'wb') as f:
            pickle.dump(checkpoint_data, f)

        print(f"  ✓ Checkpoint已保存: {checkpoint_path.name}")

    print(f"\n{'='*80}")
    print("GA优化完成！")
    print("="*80)
    print(f"  保存目录: {checkpoint_dir}")
    print(f"  Checkpoint数量: {config.n_generations}")
    print(f"  完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    return checkpoint_dir


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='改进的GA优化（带验证期筛选）')
    parser.add_argument('--config', type=str, default='ga_config_sc00_improved.json',
                        help='配置文件路径')
    parser.add_argument('--symbol', type=str, default='SC00',
                        help='合约代码')
    parser.add_argument('--train-start', type=str, default='2023-01-01',
                        help='训练期开始日期')
    parser.add_argument('--train-end', type=str, default='2025-06-30',
                        help='训练期结束日期')
    parser.add_argument('--val-start', type=str, default='2025-07-01',
                        help='验证期开始日期')
    parser.add_argument('--val-end', type=str, default='2025-10-27',
                        help='验证期结束日期')

    args = parser.parse_args()

    try:
        checkpoint_dir = run_improved_ga(
            config_path=args.config,
            train_start=args.train_start,
            train_end=args.train_end,
            val_start=args.val_start,
            val_end=args.val_end,
            symbol=args.symbol
        )

        print(f"\n✅ 所有任务完成！")
        print(f"Checkpoint目录: {checkpoint_dir}")

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()
    main()
