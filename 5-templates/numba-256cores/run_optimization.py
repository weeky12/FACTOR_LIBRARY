#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
遗传算法因子组合优化 - 主入口脚本

使用方法:
    python run_optimization.py --config ga_config.json
    python run_optimization.py --config ga_config.json --resume gen_0050.pkl
    python run_optimization.py --start-date 2023-01-01 --end-date 2025-12-31

功能:
    1. 命令行参数解析
    2. 自动加载数据库数据
    3. 计算684列因子（228×3周期）
    4. 运行遗传算法优化
    5. 支持断点续训
    6. 友好的进度提示

作者: CTA-Quant Team
创建时间: 2026-02-01
"""

import argparse
import sys
import os
import platform
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from ga_optimizer import GAConfig
from ga_optimizer.ga_main import GAOptimizer
from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd
import numpy as np


# ===================== 数据加载模块 =====================

def load_data(start_date='2022-01-01', end_date='2025-12-31', verbose=True):
    """
    从数据库加载K线数据

    参数:
        start_date: 开始日期（字符串，格式'YYYY-MM-DD'）
        end_date: 结束日期（字符串，格式'YYYY-MM-DD'）
        verbose: 是否打印详细信息

    返回:
        df: K线数据DataFrame
            列: datetime, symbol, interval, open_price, high_price,
                low_price, close_price, volume

    异常:
        RuntimeError: 数据库连接失败或查询失败
    """
    from sqlalchemy import create_engine

    # 自动检测数据库密码（Windows: 123456, Linux: open_pwd）
    password = '123456' if platform.system() == 'Windows' else 'open_pwd'

    if verbose:
        print(f"[数据加载] 连接数据库: localhost:3306/vnpy")
        print(f"[数据加载] 操作系统: {platform.system()}")
        print(f"[数据加载] 日期范围: {start_date} ~ {end_date}")

    try:
        # 创建数据库连接
        engine = create_engine(
            f'mysql+pymysql://root:{password}@localhost:3306/vnpy',
            echo=False
        )

        # 查询K线数据
        query = f"""
            SELECT * FROM dbbardata
            WHERE symbol='SC00'
            AND `interval`='1m'
            AND datetime >= '{start_date}'
            AND datetime <= '{end_date}'
            ORDER BY datetime
        """

        df = pd.read_sql(query, engine)

        if len(df) == 0:
            raise RuntimeError(f"未查询到任何数据！请检查日期范围: {start_date} ~ {end_date}")

        if verbose:
            print(f"[数据加载] ✓ 成功加载 {len(df):,} 条数据")
            print(f"[数据加载] 时间跨度: {df['datetime'].min()} ~ {df['datetime'].max()}")
            print(f"[数据加载] 数据列: {list(df.columns)}")

        return df

    except Exception as e:
        raise RuntimeError(f"数据库查询失败: {str(e)}")


# ===================== 因子计算模块 =====================

def calculate_factors(df, n_jobs=256, verbose=True):
    """
    计算684列因子（228列基础因子 × 3周期）

    参数:
        df: K线数据DataFrame
        n_jobs: 并行核心数（默认256）
        verbose: 是否打印详细信息

    返回:
        factors_df: 因子DataFrame
            - 包含684列因子（1分钟、5分钟、15分钟）
            - datetime列对齐到1分钟

    异常:
        RuntimeError: 因子计算失败
    """
    if verbose:
        print(f"\n[因子计算] 开始计算684列因子")
        print(f"[因子计算] 并行核心: {n_jobs}")
        print(f"[因子计算] 多周期: 1分钟 + 5分钟 + 15分钟")

    try:
        start_time = datetime.now()

        # 重命名列（数据库列名为open_price等）
        if 'open_price' in df.columns:
            df = df.rename(columns={
                'open_price': 'open',
                'high_price': 'high',
                'low_price': 'low',
                'close_price': 'close'
            })

        # 调用三层因子计算入口（multiperiod=True会自动计算3周期）
        factors_df = calculate_all_factors_3layer(
            df,
            n_jobs=n_jobs,
            multiperiod=True,
            warmup_periods=100  # 去掉前100行以减少NaN
        )

        elapsed = (datetime.now() - start_time).total_seconds()

        if verbose:
            print(f"[因子计算] ✓ 计算完成，耗时 {elapsed:.1f} 秒")
            print(f"[因子计算] 因子形状: {factors_df.shape}")
            print(f"[因子计算] 因子列数: {len([c for c in factors_df.columns if c not in ['datetime', 'symbol', 'interval']])} 列")

        return factors_df

    except Exception as e:
        raise RuntimeError(f"因子计算失败: {str(e)}")


# ===================== 数据准备模块 =====================

def prepare_data(factors_df, df, verbose=True):
    """
    准备优化所需数据格式

    参数:
        factors_df: 因子DataFrame（684列）
        df: 原始K线数据
        verbose: 是否打印详细信息

    返回:
        factor_data: numpy数组，形状(T, 684)
        prices: 价格数据字典
            - 'open': 开盘价数组
            - 'high': 最高价数组
            - 'low': 最低价数组
            - 'close': 收盘价数组
            - 'volume': 成交量数组
        factor_columns: 因子列名列表
    """
    if verbose:
        print(f"\n[数据准备] 提取因子和价格数据")

    # 提取因子列（排除元数据列）
    meta_columns = ['datetime', 'symbol', 'interval']
    factor_columns = [col for col in factors_df.columns if col not in meta_columns]

    # 转换为numpy数组
    factor_data = factors_df[factor_columns].values

    # 提取价格数据（需要对齐到factors_df的datetime）
    # 注意：因子计算可能会去掉前N行（warmup_periods），需要对齐
    aligned_df = df.iloc[-len(factors_df):].reset_index(drop=True)

    prices = {
        'open': aligned_df['open_price'].values,
        'high': aligned_df['high_price'].values,
        'low': aligned_df['low_price'].values,
        'close': aligned_df['close_price'].values,
        'volume': aligned_df['volume'].values
    }

    if verbose:
        print(f"[数据准备] ✓ 因子数据形状: {factor_data.shape}")
        print(f"[数据准备] ✓ 价格数据长度: {len(prices['open']):,}")
        print(f"[数据准备] ✓ 因子列数: {len(factor_columns)}")
        print(f"[数据准备] 因子NaN统计:")
        nan_counts = np.isnan(factor_data).sum(axis=0)
        print(f"  - 总计NaN: {nan_counts.sum():,} 个")
        print(f"  - 平均每列NaN: {nan_counts.mean():.1f} 个")
        print(f"  - 最大列NaN: {nan_counts.max()} 个")

    return factor_data, prices, factor_columns


# ===================== 优化执行模块 =====================

def run_optimization(config, factor_data, prices, factor_columns, resume_from=None, verbose=True):
    """
    运行遗传算法优化

    参数:
        config: GAConfig配置对象
        factor_data: 因子数据，形状(T, 684)
        prices: 价格数据字典
        factor_columns: 因子列名列表
        resume_from: 恢复检查点文件名（如'gen_0050.pkl'）
        verbose: 是否打印详细信息

    返回:
        best_individual: 最优个体（FactorChromosome对象）
    """
    if verbose:
        print(f"\n[优化执行] 初始化遗传算法")
        print(f"[优化执行] 种群大小: {config.population_size:,}")
        print(f"[优化执行] 进化代数: {config.n_generations}")
        print(f"[优化执行] 选择因子数: {config.n_factors}")
        print(f"[优化执行] 并行Worker: {config.n_workers}")
        print(f"[优化执行] 断点恢复: {resume_from if resume_from else '从头开始'}")

    # 准备回测参数
    backtest_params = {
        'multiplier': 20,      # SC00合约乘数
        'commission': 0.0001,  # 手续费万1
        'slippage': 1,         # 滑点1跳
        'capital': 10000       # 初始资金1万
    }

    # 创建优化器
    optimizer = GAOptimizer(config)

    # 运行优化
    best_individual = optimizer.optimize(
        factor_data=factor_data,
        factor_names=factor_columns,
        prices=prices,
        backtest_params=backtest_params,
        resume_from=resume_from
    )

    return best_individual


# ===================== 结果输出模块 =====================

def print_results(best_individual, factor_columns, verbose=True):
    """
    打印优化结果

    参数:
        best_individual: 最优个体
        factor_columns: 因子列名列表
        verbose: 是否打印详细信息
    """
    print(f"\n{'='*80}")
    print("优化结果摘要")
    print(f"{'='*80}")

    # 基本指标
    print(f"\n【性能指标】")
    print(f"  最优适应度: {best_individual.train_fitness:.4f}")
    print(f"  训练期收益: {best_individual.train_return:.2%}")
    print(f"  训练期Sharpe: {best_individual.train_sharpe:.2f}")
    print(f"  最大回撤: {best_individual.max_drawdown:.2%}")
    print(f"  胜率: {best_individual.win_rate:.2%}")

    # 选中因子
    selected_indices = best_individual.get_all_indices()
    print(f"\n【选中因子】")
    print(f"  因子数量: {len(selected_indices)} 个")
    print(f"  因子索引: {sorted(selected_indices)}")

    if verbose:
        print(f"\n【因子列表】")
        for idx in sorted(selected_indices):
            if idx < len(factor_columns):
                print(f"  [{idx:3d}] {factor_columns[idx]}")

    print(f"\n{'='*80}")


# ===================== 主入口函数 =====================

def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description='遗传算法因子组合优化器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_optimization.py --config ga_config.json
  python run_optimization.py --config ga_config.json --resume gen_0050.pkl
  python run_optimization.py --start-date 2023-01-01 --end-date 2025-12-31
        """
    )

    parser.add_argument(
        '--config', type=str, default='ga_config.json',
        help='配置文件路径（默认: ga_config.json）'
    )
    parser.add_argument(
        '--resume', type=str, default=None,
        help='恢复检查点文件名（如gen_0050.pkl）'
    )
    parser.add_argument(
        '--start-date', type=str, default='2022-01-01',
        help='数据开始日期（默认: 2022-01-01）'
    )
    parser.add_argument(
        '--end-date', type=str, default='2025-12-31',
        help='数据结束日期（默认: 2025-12-31）'
    )
    parser.add_argument(
        '--n-jobs', type=int, default=None,
        help='并行核心数（默认: 从配置文件读取）'
    )
    parser.add_argument(
        '--quiet', action='store_true',
        help='静默模式（不打印详细信息）'
    )

    args = parser.parse_args()
    verbose = not args.quiet

    # 打印启动信息
    if verbose:
        print("\n" + "="*80)
        print("遗传算法因子组合优化器")
        print("="*80)
        print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"配置文件: {args.config}")
        print(f"数据范围: {args.start_date} ~ {args.end_date}")
        print("="*80)

    try:
        # 步骤1: 加载配置
        if verbose:
            print(f"\n[1/5] 加载配置文件")
        config = GAConfig.load(args.config)
        config.validate()

        # 覆盖n_jobs参数（如果指定）
        if args.n_jobs is not None:
            config.n_workers = args.n_jobs

        if verbose:
            print(f"  ✓ 配置加载成功")
            print(f"  - 种群大小: {config.population_size:,}")
            print(f"  - 进化代数: {config.n_generations}")
            print(f"  - 选择因子: {config.n_factors} 个")
            print(f"  - 并行核心: {config.n_workers}")

        # 步骤2: 加载数据
        if verbose:
            print(f"\n[2/5] 加载K线数据")
        df = load_data(args.start_date, args.end_date, verbose=verbose)

        # 步骤3: 计算因子
        if verbose:
            print(f"\n[3/5] 计算因子")
        factors_df = calculate_factors(df, n_jobs=config.n_workers, verbose=verbose)

        # 步骤4: 准备数据
        if verbose:
            print(f"\n[4/5] 准备优化数据")
        factor_data, prices, factor_columns = prepare_data(factors_df, df, verbose=verbose)

        # 步骤5: 运行优化
        if verbose:
            print(f"\n[5/5] 运行遗传算法优化")
        best_individual = run_optimization(
            config=config,
            factor_data=factor_data,
            prices=prices,
            factor_columns=factor_columns,
            resume_from=args.resume,
            verbose=verbose
        )

        # 输出结果
        print_results(best_individual, factor_columns, verbose=verbose)

        # 保存最优个体
        output_path = Path(config.checkpoint_dir) / 'best_individual.pkl'
        best_individual.save(output_path)
        print(f"\n✓ 最优个体已保存: {output_path}")

        if verbose:
            print(f"\n{'='*80}")
            print(f"运行完成！")
            print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*80}\n")

        return 0

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
