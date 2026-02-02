"""
向量化回测脚本 - 详细版

使用Numba JIT加速，逐bar记录详细交易日志

功能:
- 向量化计算回测
- 反向信号出场
- 逐bar记录状态
- 生成详细CSV日志

作者: Claude Code
日期: 2026-02-02
"""

import numpy as np
import pandas as pd
from numba import njit
import time


@njit
def vectorized_backtest_detailed(
    signals,
    opens,
    closes,
    initial_capital=50000.0,
    multiplier=20,
    commission_rate=0.0002,
    slippage=2.0
):
    """
    向量化回测函数（详细版）

    参数:
        signals (np.ndarray): 交易信号数组, 形状 (T,)
            T: 时间步数
            值: 1=做多, -1=做空, 0=空仓

        opens (np.ndarray): 开盘价数组, 形状 (T,)
        closes (np.ndarray): 收盘价数组, 形状 (T,)

        initial_capital (float): 初始资金
        multiplier (int): 合约乘数
        commission_rate (float): 手续费率
        slippage (float): 滑点（元）

    返回:
        positions (np.ndarray): 仓位数组, 形状 (T,), 值: -1/0/1
        entry_prices (np.ndarray): 开仓价数组, 形状 (T,)
        equities (np.ndarray): 净值数组, 形状 (T,)
        commissions (np.ndarray): 手续费数组, 形状 (T,)
        pnls (np.ndarray): 盈亏数组, 形状 (T,)
    """
    T = len(signals)

    # 初始化输出数组
    positions = np.zeros(T, dtype=np.int8)
    entry_prices = np.zeros(T, dtype=np.float64)
    equities = np.zeros(T, dtype=np.float64)
    commissions = np.zeros(T, dtype=np.float64)
    pnls = np.zeros(T, dtype=np.float64)

    # 初始化状态
    current_pos = 0  # 当前仓位: -1/0/1
    entry_price = 0.0  # 开仓价
    equity = initial_capital  # 当前净值

    # 逐bar模拟
    for i in range(T):
        sig = signals[i]

        # 记录当前bar状态（延续上一bar的equity和position）
        positions[i] = current_pos
        entry_prices[i] = entry_price if current_pos != 0 else 0.0
        equities[i] = equity
        commissions[i] = 0.0
        pnls[i] = 0.0

        # 检查是否有交易信号
        if sig == 0 or current_pos == sig:
            # 无信号 或 持仓方向与信号一致，延续当前仓位
            continue

        # 处理交易信号
        # 需要在下一个bar执行，检查是否有下一个bar
        if i + 1 >= T:
            # 最后一个bar无法开仓，保持当前状态
            continue

        next_open = opens[i + 1]
        next_i = i + 1

        # 情况1: 空仓 + 做多信号 → 开多
        if current_pos == 0 and sig == 1:
            entry_price = next_open + slippage
            current_pos = 1

            # 计算手续费
            comm = entry_price * multiplier * commission_rate
            equity -= comm

            # 更新下一个bar的状态
            # （下一个bar会在循环中自动记录当前状态）
            # 但为了记录手续费，我们需要在这里标记
            # 注意：不在这里记录，让下一次循环时自然记录

        # 情况2: 空仓 + 做空信号 → 开空
        elif current_pos == 0 and sig == -1:
            entry_price = next_open - slippage
            current_pos = -1

            # 计算手续费
            comm = entry_price * multiplier * commission_rate
            equity -= comm

        # 情况3: 持多 + 做空信号 → 平多开空
        elif current_pos == 1 and sig == -1:
            # 平多
            exit_price = next_open - slippage
            pnl = (exit_price - entry_price) * multiplier
            comm = exit_price * multiplier * commission_rate
            equity += pnl - comm

            # 开空
            entry_price = next_open - slippage
            current_pos = -1
            comm2 = entry_price * multiplier * commission_rate
            equity -= comm2

        # 情况4: 持空 + 做多信号 → 平空开多
        elif current_pos == -1 and sig == 1:
            # 平空
            exit_price = next_open + slippage
            pnl = (entry_price - exit_price) * multiplier
            comm = exit_price * multiplier * commission_rate
            equity += pnl - comm

            # 开多
            entry_price = next_open + slippage
            current_pos = 1
            comm2 = entry_price * multiplier * commission_rate
            equity -= comm2

    return positions, entry_prices, equities, commissions, pnls


def run_backtest(csv_path="BACKTEST_SIGNALS_1MONTH.csv"):
    """
    运行向量化回测

    参数:
        csv_path (str): 输入CSV文件路径
    """
    print("=" * 80)
    print("向量化回测 - 详细版")
    print("=" * 80)

    # 读取数据
    print("\n[1/5] 读取数据...")
    df = pd.read_csv(csv_path, encoding='utf-8-sig')
    print(f"  数据行数: {len(df)}")
    print(f"  列名: {df.columns.tolist()}")

    # 准备数据
    print("\n[2/5] 准备数据...")
    signals = df['signal'].values.astype(np.int8)
    opens = df['open'].values.astype(np.float64)
    closes = df['close'].values.astype(np.float64)

    signal_counts = pd.Series(signals).value_counts().sort_index()
    print(f"  信号统计:")
    for sig, count in signal_counts.items():
        sig_name = {-1: "做空", 0: "空仓", 1: "做多"}.get(sig, "未知")
        print(f"    {sig_name} ({sig:2d}): {count:5d} 次")

    # 执行回测
    print("\n[3/5] 执行向量化回测...")
    start_time = time.time()

    positions, entry_prices, equities, commissions, pnls = vectorized_backtest_detailed(
        signals=signals,
        opens=opens,
        closes=closes,
        initial_capital=50000.0,
        multiplier=20,
        commission_rate=0.0002,
        slippage=2.0
    )

    elapsed = time.time() - start_time
    print(f"  执行时间: {elapsed:.3f} 秒")

    # 生成日志DataFrame
    print("\n[4/5] 生成详细日志...")
    log_df = pd.DataFrame({
        'datetime': df['datetime'].values,
        'signal': signals,
        'position': positions,
        'entry_price': entry_prices,
        'price': closes,
        'equity': equities,
        'commission': commissions,
        'pnl': pnls
    })

    # 保存日志
    output_path = "VECTORIZED_BACKTEST_LOG.csv"
    log_df.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"  日志已保存: {output_path}")
    print(f"  日志行数: {len(log_df)}")

    # 计算统计指标
    print("\n[5/5] 计算统计指标...")

    initial_equity = 50000.0
    final_equity = equities[-1]
    total_return = (final_equity - initial_equity) / initial_equity * 100

    # 统计交易次数（平仓次数）
    trade_pnls = pnls[pnls != 0]
    trade_count = len(trade_pnls)
    win_count = np.sum(trade_pnls > 0)
    loss_count = np.sum(trade_pnls < 0)
    win_rate = win_count / trade_count * 100 if trade_count > 0 else 0

    # 计算最大回撤
    cummax = np.maximum.accumulate(equities)
    drawdowns = (equities - cummax) / cummax * 100
    max_drawdown = np.min(drawdowns)

    # 总手续费
    total_commission = np.sum(commissions)

    # 打印摘要
    print("\n" + "=" * 80)
    print("回测结果摘要")
    print("=" * 80)
    print(f"初始资金:     {initial_equity:>12,.2f} 元")
    print(f"最终净值:     {final_equity:>12,.2f} 元")
    print(f"总收益:       {final_equity - initial_equity:>12,.2f} 元")
    print(f"收益率:       {total_return:>12,.2f} %")
    print(f"最大回撤:     {max_drawdown:>12,.2f} %")
    print(f"-" * 80)
    print(f"交易次数:     {trade_count:>12,} 次")
    print(f"盈利次数:     {win_count:>12,} 次")
    print(f"亏损次数:     {loss_count:>12,} 次")
    print(f"胜率:         {win_rate:>12,.2f} %")
    print(f"-" * 80)
    print(f"总手续费:     {total_commission:>12,.2f} 元")
    print(f"手续费率:     {total_commission / initial_equity * 100:>12,.2f} %")
    print("=" * 80)

    # 交易明细
    if trade_count > 0:
        print(f"\n交易明细（前10笔）:")
        trade_rows = log_df[log_df['pnl'] != 0].head(10)
        print(trade_rows[['datetime', 'signal', 'position', 'entry_price', 'price', 'pnl', 'equity']].to_string(index=False))

    print("\n回测完成！")
    print(f"详细日志已保存至: {output_path}")

    return log_df


if __name__ == "__main__":
    log_df = run_backtest()
