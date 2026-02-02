#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SC00 信号触发回测脚本

**策略逻辑**:
- 做多信号(1): 当前空仓→开多，当前空头→平空开多
- 做空信号(-1): 当前空仓→开空，当前多头→平多开空
- 无信号(0): 保持当前仓位不变

**关键特性**:
1. 信号驱动进出场（非固定持仓周期）
2. 反向信号立即平仓并反手
3. 完整的交易成本计算（佣金+滑点）

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
import pickle
import time

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

# 导入
from calculate_selected_factors import SelectedFactorCalculator
from sqlalchemy import create_engine

# 启用实时日志输出
import functools
print = functools.partial(print, flush=True)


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
    start_time = time.time()

    factors = calculator.calculate(df, method='full', n_jobs=1)

    elapsed = time.time() - start_time
    print(f"  计算完成: {elapsed:.1f}秒")
    print(f"  因子形状: {factors.shape}")

    # 填充NaN
    factors_filled = factors.fillna(0)

    # 对齐数据长度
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
# 步骤2: 信号触发向量化回测
# ==============================================================================

def vectorized_backtest_signal_driven(data, xgb_model_path):
    """
    信号触发向量化回测

    **核心逻辑**:
    - 做多信号(1): 开多或平空开多
    - 做空信号(-1): 开空或平多开空
    - 无信号(0): 保持当前仓位

    **交易成本**:
    - 佣金: 0.0002 * 交易额（开仓+平仓各一次）
    - 滑点: 2点/手（开仓+2，平仓-2）
    """
    print("\n" + "=" * 80)
    print("[步骤2] 信号触发向量化回测")
    print("=" * 80)

    # 加载模型
    with open(xgb_model_path, 'rb') as f:
        model_data = pickle.load(f)

    model = model_data['model']
    selected_indices = model_data['selected_indices']

    print(f"  模型: {Path(xgb_model_path).name}")
    print(f"  因子数: {len(selected_indices)}")
    print(f"  出场策略: 信号触发")

    # 提取因子列
    exclude_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
    factor_cols = [col for col in data.columns if col not in exclude_cols]

    print(f"  因子列数: {len(factor_cols)}")

    # 检查因子数量
    if len(factor_cols) != len(selected_indices):
        print(f"  [警告] 因子数量不匹配: 预期{len(selected_indices)}，实际{len(factor_cols)}")

    X = data[factor_cols].values

    # 预测信号（三分类：0=做空, 1=持仓, 2=做多）
    print("\n  生成交易信号...")
    signals_raw = model.predict(X)  # 输出: 0, 1, 2

    # 映射回原始信号: 0→-1, 1→0, 2→1
    signals = signals_raw - 1  # 输出: -1, 0, 1

    # 统计信号分布
    long_signals = (signals == 1).sum()
    short_signals = (signals == -1).sum()
    hold_signals = (signals == 0).sum()

    print(f"  做多信号(1): {long_signals} ({long_signals/len(signals)*100:.2f}%)")
    print(f"  做空信号(-1): {short_signals} ({short_signals/len(signals)*100:.2f}%)")
    print(f"  持仓信号(0): {hold_signals} ({hold_signals/len(signals)*100:.2f}%)")

    # 回测参数
    multiplier = 1000  # SC00合约乘数
    commission_rate = 0.0002  # 佣金率
    slippage = 2  # 滑点（点）
    initial_capital = 50000  # 初始资金

    # 价格数据
    open_price = data['open'].values
    close_price = data['close'].values

    # 初始化
    n = len(data)
    pnl = np.zeros(n)  # 累计盈亏
    positions = np.zeros(n)  # 持仓状态
    trades = []  # 交易记录

    current_pos = 0  # 当前仓位: 1=多头, -1=空头, 0=空仓
    entry_price_stored = 0  # 开仓价格
    trade_count = 0
    total_commission = 0
    total_slippage_cost = 0

    print("\n  执行回测...")

    for i in range(1, n):
        signal = signals[i - 1]  # 使用上一根bar的信号

        # 处理信号
        if current_pos == 0:  # 当前空仓
            if signal == 1:  # 做多信号 → 开多
                entry_price_stored = open_price[i] + slippage
                current_pos = 1
                commission = entry_price_stored * multiplier * commission_rate
                total_commission += commission
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '开多',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': entry_price_stored,
                    'commission': commission
                })

            elif signal == -1:  # 做空信号 → 开空
                entry_price_stored = open_price[i] - slippage
                current_pos = -1
                commission = entry_price_stored * multiplier * commission_rate
                total_commission += commission
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '开空',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': entry_price_stored,
                    'commission': commission
                })

        elif current_pos == 1:  # 当前持有多头
            if signal == -1:  # 做空信号 → 平多开空
                # 平多
                exit_price = open_price[i] - slippage
                pnl_trade = (exit_price - entry_price_stored) * multiplier
                commission_exit = exit_price * multiplier * commission_rate
                pnl[i] += pnl_trade - commission_exit
                total_commission += commission_exit
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '平多',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': exit_price,
                    'pnl': pnl_trade - commission_exit,
                    'commission': commission_exit
                })

                # 开空
                entry_price_stored = open_price[i] - slippage
                current_pos = -1
                commission_entry = entry_price_stored * multiplier * commission_rate
                total_commission += commission_entry
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '开空',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': entry_price_stored,
                    'commission': commission_entry
                })

        elif current_pos == -1:  # 当前持有空头
            if signal == 1:  # 做多信号 → 平空开多
                # 平空
                exit_price = open_price[i] + slippage
                pnl_trade = (entry_price_stored - exit_price) * multiplier
                commission_exit = exit_price * multiplier * commission_rate
                pnl[i] += pnl_trade - commission_exit
                total_commission += commission_exit
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '平空',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': exit_price,
                    'pnl': pnl_trade - commission_exit,
                    'commission': commission_exit
                })

                # 开多
                entry_price_stored = open_price[i] + slippage
                current_pos = 1
                commission_entry = entry_price_stored * multiplier * commission_rate
                total_commission += commission_entry
                total_slippage_cost += slippage * multiplier
                trade_count += 1

                trades.append({
                    'type': '开多',
                    'bar': i,
                    'datetime': data.iloc[i]['datetime'],
                    'price': entry_price_stored,
                    'commission': commission_entry
                })

        # 记录持仓状态
        positions[i] = current_pos

    # 强制平仓（如果最后还有持仓）
    if current_pos != 0:
        i = n - 1
        if current_pos == 1:  # 平多
            exit_price = close_price[i] - slippage
            pnl_trade = (exit_price - entry_price_stored) * multiplier
            commission_exit = exit_price * multiplier * commission_rate
            pnl[i] += pnl_trade - commission_exit
            total_commission += commission_exit
            total_slippage_cost += slippage * multiplier
            trade_count += 1

            trades.append({
                'type': '平多(强制)',
                'bar': i,
                'datetime': data.iloc[i]['datetime'],
                'price': exit_price,
                'pnl': pnl_trade - commission_exit,
                'commission': commission_exit
            })
        else:  # 平空
            exit_price = close_price[i] + slippage
            pnl_trade = (entry_price_stored - exit_price) * multiplier
            commission_exit = exit_price * multiplier * commission_rate
            pnl[i] += pnl_trade - commission_exit
            total_commission += commission_exit
            total_slippage_cost += slippage * multiplier
            trade_count += 1

            trades.append({
                'type': '平空(强制)',
                'bar': i,
                'datetime': data.iloc[i]['datetime'],
                'price': exit_price,
                'pnl': pnl_trade - commission_exit,
                'commission': commission_exit
            })

    # 计算累计收益
    cumulative_pnl = np.cumsum(pnl)
    total_pnl = cumulative_pnl[-1]
    total_return = (total_pnl / initial_capital) * 100

    # 计算盈利交易
    trade_pnls = [t['pnl'] for t in trades if 'pnl' in t]
    win_count = sum(1 for p in trade_pnls if p > 0)
    win_rate = (win_count / len(trade_pnls) * 100) if trade_pnls else 0

    # 计算最大回撤
    cumulative_max = np.maximum.accumulate(cumulative_pnl)
    drawdown = cumulative_pnl - cumulative_max
    max_drawdown = abs(drawdown.min()) if len(drawdown) > 0 else 0
    max_drawdown_pct = (max_drawdown / initial_capital) * 100

    # 输出结果
    print(f"\n  总收益: {total_pnl:,.0f} 元 ({total_return:.2f}%)")
    print(f"  总交易: {trade_count} 笔")
    print(f"  胜率: {win_rate:.2f}%")
    print(f"  最大回撤: {max_drawdown:,.0f} 元 ({max_drawdown_pct:.2f}%)")
    print(f"  总佣金: {total_commission:,.0f} 元")
    print(f"  总滑点: {total_slippage_cost:,.0f} 元")
    print(f"  平均每笔成本: {(total_commission + total_slippage_cost) / trade_count:.0f} 元")

    return {
        'total_pnl': total_pnl,
        'total_return': total_return,
        'trade_count': trade_count,
        'win_rate': win_rate,
        'max_drawdown': max_drawdown,
        'max_drawdown_pct': max_drawdown_pct,
        'total_commission': total_commission,
        'total_slippage_cost': total_slippage_cost,
        'trades': trades,
        'cumulative_pnl': cumulative_pnl,
        'positions': positions
    }


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """主回测流程"""
    print("=" * 80)
    print("SC00信号触发回测")
    print("=" * 80)
    print("策略类型: 信号触发（做多/做空/持仓）")
    print()

    # 配置
    contract = 'SC00'
    train_start = '2023-01-01'
    train_end = '2025-06-30'
    val_start = '2025-07-01'
    val_end = '2025-10-27'

    # 模型路径（使用最新训练的模型）
    model_files = list(Path('.').glob('SC00_SignalDriven_*.pkl'))
    if not model_files:
        print("[ERROR] 未找到模型文件，请先运行 train_sc00_signal_driven.py")
        return

    model_path = max(model_files, key=lambda p: p.stat().st_mtime)
    print(f"使用模型: {model_path}\n")

    # 训练期回测
    print("\n" + "=" * 80)
    print("训练期回测")
    print("=" * 80)

    train_data = precompute_factors(train_start, train_end, contract)
    train_result = vectorized_backtest_signal_driven(train_data, str(model_path))

    # 测试期回测
    print("\n" + "=" * 80)
    print("测试期回测")
    print("=" * 80)

    val_data = precompute_factors(val_start, val_end, contract)
    val_result = vectorized_backtest_signal_driven(val_data, str(model_path))

    # 汇总报告
    print("\n" + "=" * 80)
    print("回测总结")
    print("=" * 80)

    print(f"\n【训练期】 {train_start} ~ {train_end}")
    print(f"  总收益: {train_result['total_pnl']:,.0f} 元 ({train_result['total_return']:.2f}%)")
    print(f"  交易次数: {train_result['trade_count']} 笔")
    print(f"  胜率: {train_result['win_rate']:.2f}%")
    print(f"  最大回撤: {train_result['max_drawdown_pct']:.2f}%")

    print(f"\n【测试期】 {val_start} ~ {val_end}")
    print(f"  总收益: {val_result['total_pnl']:,.0f} 元 ({val_result['total_return']:.2f}%)")
    print(f"  交易次数: {val_result['trade_count']} 笔")
    print(f"  胜率: {val_result['win_rate']:.2f}%")
    print(f"  最大回撤: {val_result['max_drawdown_pct']:.2f}%")

    # 保存详细交易记录
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = f"SIGNAL_DRIVEN_BACKTEST_{timestamp}.md"

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# SC00信号触发回测报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("## 回测配置\n\n")
        f.write(f"- 合约: {contract}\n")
        f.write(f"- 模型: {model_path.name}\n")
        f.write(f"- 策略: 信号触发（做多/做空/持仓）\n\n")

        f.write("## 训练期表现\n\n")
        f.write(f"- 时间: {train_start} ~ {train_end}\n")
        f.write(f"- 总收益: {train_result['total_pnl']:,.0f} 元 ({train_result['total_return']:.2f}%)\n")
        f.write(f"- 交易次数: {train_result['trade_count']} 笔\n")
        f.write(f"- 胜率: {train_result['win_rate']:.2f}%\n")
        f.write(f"- 最大回撤: {train_result['max_drawdown_pct']:.2f}%\n\n")

        f.write("## 测试期表现\n\n")
        f.write(f"- 时间: {val_start} ~ {val_end}\n")
        f.write(f"- 总收益: {val_result['total_pnl']:,.0f} 元 ({val_result['total_return']:.2f}%)\n")
        f.write(f"- 交易次数: {val_result['trade_count']} 笔\n")
        f.write(f"- 胜率: {val_result['win_rate']:.2f}%\n")
        f.write(f"- 最大回撤: {val_result['max_drawdown_pct']:.2f}%\n\n")

    print(f"\n详细报告已保存: {report_path}")
    print("=" * 80)


if __name__ == '__main__':
    main()
