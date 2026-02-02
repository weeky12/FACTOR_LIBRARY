#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SC00 VnPy回测 - 预计算因子版本

**性能优化**:
1. 预先批量计算所有因子（2分钟）
2. 回测时直接使用预计算的因子（5分钟）
3. 总耗时: 约7分钟（vs 实时计算8小时）

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
import pickle

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

# 导入
from calculate_selected_factors import SelectedFactorCalculator
from sqlalchemy import create_engine


# ==============================================================================
# 步骤1: 预计算因子
# ==============================================================================

def precompute_factors(start_date, end_date, contract='SC00'):
    """预计算指定时期的所有因子"""
    print("=" * 80)
    print(f"[步骤1] 预计算因子 - {start_date} ~ {end_date}")
    print("=" * 80)

    # 加载数据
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

    # 计算因子
    selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                       119, 238, 280, 398, 543, 546, 553, 645]

    calculator = SelectedFactorCalculator(selected_indices)

    print("\n  开始批量计算因子...")
    import time
    start_time = time.time()

    factors = calculator.calculate(df, method='full', n_jobs=1)

    elapsed = time.time() - start_time
    print(f"  计算完成: {elapsed:.1f}秒")
    print(f"  因子形状: {factors.shape}")

    # 填充NaN
    factors_filled = factors.fillna(0)

    # 对齐数据长度（因子有warmup期，长度可能不同）
    min_len = min(len(df), len(factors_filled))
    df_aligned = df.iloc[-min_len:].reset_index(drop=True)
    factors_aligned = factors_filled.iloc[-min_len:].reset_index(drop=True)

    # 合并数据和因子
    result = df_aligned.copy()
    for col in factors_aligned.columns:
        result[col] = factors_aligned[col].values

    print(f"  最终数据: {result.shape}")

    return result


# ==============================================================================
# 步骤2: 向量化回测
# ==============================================================================

def vectorized_backtest(data, xgb_model_path):
    """
    使用预计算的因子进行向量化回测

    **重要修复**:
    1. 固定10-bar持仓周期（匹配训练逻辑）
    2. 正确的佣金计算公式（基于交易额）
    """
    print("\n" + "=" * 80)
    print("[步骤2] 向量化回测（固定10-bar出场）")
    print("=" * 80)

    # 加载模型
    with open(xgb_model_path, 'rb') as f:
        model_data = pickle.load(f)

    model = model_data['model']
    selected_indices = model_data['selected_indices']

    print(f"  模型: {Path(xgb_model_path).name}")
    print(f"  因子数: {len(selected_indices)}")
    print(f"  出场策略: 固定10-bar持仓")

    # 提取因子列
    exclude_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
    factor_cols = [col for col in data.columns if col not in exclude_cols]

    print(f"  因子列数: {len(factor_cols)}")
    print(f"  前5列: {factor_cols[:5]}")

    # 检查因子数量
    if len(factor_cols) != len(selected_indices):
        print(f"  [警告] 因子数量不匹配: 预期{len(selected_indices)}，实际{len(factor_cols)}")

    X = data[factor_cols].values

    # 预测信号
    print("\n  生成交易信号...")
    signals_proba = model.predict_proba(X)[:, 1]

    # 使用percentile阈值而非0.5（处理样本不平衡）
    # 匹配训练样本分布：0.4%正样本 → percentile 99.6%
    percentile_threshold = 99.6  # 前0.4%（匹配训练分布）
    prob_threshold = np.percentile(signals_proba, percentile_threshold)
    signals = (signals_proba > prob_threshold).astype(int)

    print(f"  信号阈值策略: Percentile {percentile_threshold}%")
    print(f"  概率阈值: {prob_threshold:.6f}")
    print(f"  做多信号: {(signals == 1).sum()} ({(signals == 1).sum()/len(signals)*100:.2f}%)")
    print(f"  空仓信号: {(signals == 0).sum()} ({(signals == 0).sum()/len(signals)*100:.2f}%)")

    # 计算收益
    print("\n  计算回测收益...")

    close = data['close'].values
    open_price = data['open'].values

    # 初始化
    pnl = np.zeros(len(data))
    capital = 50000
    multiplier = 1000  # 原油期货乘数
    commission_rate = 0.0002
    slippage = 2
    holding_period = 10  # 固定10-bar持仓

    current_pos = 0
    entry_price_stored = 0  # 专门存储开仓价格（修复BUG）
    entry_bar = -1
    trades = []

    for i in range(1, len(data)):
        # 检查是否到达固定出场时间
        if current_pos > 0 and i - entry_bar >= holding_period:
            # 固定10-bar后强制平仓
            exit_price = open_price[i] - slippage
            pnl_trade = (exit_price - entry_price_stored) * multiplier * current_pos

            # 扣除平仓佣金
            commission_exit = exit_price * multiplier * current_pos * commission_rate

            pnl[i] += pnl_trade - commission_exit

            trades.append({
                'datetime': data['datetime'].iloc[i],
                'direction': 'sell',
                'price': exit_price,
                'entry_price': entry_price_stored,
                'pnl_before_cost': pnl_trade,
                'commission': commission_exit,
                'volume': current_pos,
                'holding_bars': i - entry_bar
            })
            current_pos = 0
            entry_price_stored = 0
            entry_bar = -1

        # 开仓逻辑
        elif signals[i-1] == 1 and current_pos == 0:
            # 开多
            entry_price = open_price[i] + slippage
            entry_price_stored = entry_price  # 存储开仓价格
            current_pos = 1
            entry_bar = i

            # 扣除开仓佣金
            commission_entry = entry_price * multiplier * commission_rate
            pnl[i] -= commission_entry

            trades.append({
                'datetime': data['datetime'].iloc[i],
                'direction': 'buy',
                'price': entry_price,
                'commission': commission_entry,
                'volume': 1,
                'holding_bars': 0
            })

    # 计算累计收益
    cumulative_pnl = np.cumsum(pnl)
    equity_curve = capital + cumulative_pnl

    # 统计指标
    total_return = (equity_curve[-1] - capital) / capital * 100
    max_dd = np.min(equity_curve - np.maximum.accumulate(equity_curve))
    max_dd_pct = max_dd / capital * 100

    # 交易统计
    total_trades = len([t for t in trades if t['direction'] == 'buy'])

    print("\n" + "=" * 80)
    print("回测结果")
    print("=" * 80)
    print(f"  起始资金: {capital:,.0f}")
    print(f"  结束资金: {equity_curve[-1]:,.0f}")
    print(f"  总收益: {total_return:.2f}%")
    print(f"  最大回撤: {max_dd_pct:.2f}%")
    print(f"  总交易次数: {total_trades}")
    print(f"  持仓策略: 固定{holding_period}-bar")

    return {
        'equity_curve': equity_curve,
        'cumulative_pnl': cumulative_pnl,
        'total_return': total_return,
        'max_drawdown_pct': max_dd_pct,
        'total_trades': total_trades,
        'trades': trades
    }


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """主测试流程"""
    print("=" * 80)
    print("SC00 VnPy回测 - 预计算因子版本")
    print("=" * 80)
    print()

    # 模型路径（使用最新训练的模型 - Phase 2）
    model_path = "SC00_XGBoost_Fast_20260202_082247.pkl"

    if not Path(model_path).exists():
        print(f"[错误] 模型文件不存在: {model_path}")
        print("请先运行 train_sc00_fast.py 训练模型")
        return

    try:
        # 训练期回测
        print("\n[阶段1] 训练期回测")
        train_data = precompute_factors("2023-01-01", "2025-06-30")
        train_results = vectorized_backtest(train_data, model_path)

        # 测试期回测
        print("\n\n[阶段2] 测试期回测")
        test_data = precompute_factors("2025-07-01", "2025-10-27")
        test_results = vectorized_backtest(test_data, model_path)

        # 对比
        print("\n" + "=" * 80)
        print("训练期 vs 测试期对比")
        print("=" * 80)
        print(f"{'指标':<20} {'训练期':<15} {'测试期':<15}")
        print("-" * 60)
        print(f"{'总收益%':<20} {train_results['total_return']:<15.2f} {test_results['total_return']:<15.2f}")
        print(f"{'最大回撤%':<20} {train_results['max_drawdown_pct']:<15.2f} {test_results['max_drawdown_pct']:<15.2f}")
        print(f"{'总交易次数':<20} {train_results['total_trades']:<15} {test_results['total_trades']:<15}")

        # 生成报告
        print("\n[阶段3] 生成报告")
        report_path = Path(__file__).parent / "VNPY_PRECOMPUTED_BACKTEST_REPORT.md"

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("# SC00 VnPy预计算因子回测报告\n\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")

            f.write("## 训练期结果\n\n")
            f.write(f"- 总收益: {train_results['total_return']:.2f}%\n")
            f.write(f"- 最大回撤: {train_results['max_drawdown_pct']:.2f}%\n")
            f.write(f"- 总交易: {train_results['total_trades']}\n\n")

            f.write("## 测试期结果\n\n")
            f.write(f"- 总收益: {test_results['total_return']:.2f}%\n")
            f.write(f"- 最大回撤: {test_results['max_drawdown_pct']:.2f}%\n")
            f.write(f"- 总交易: {test_results['total_trades']}\n\n")

            f.write("---\n\n**报告结束**\n")

        print(f"  报告已保存: {report_path}")

        print("\n" + "=" * 80)
        print("[OK] 预计算因子回测完成！")
        print("=" * 80)

    except Exception as e:
        print(f"\n[错误] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
