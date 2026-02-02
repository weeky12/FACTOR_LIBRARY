"""
向量化回测脚本（逐bar记录，与VnPy逻辑完全一致）

功能:
- 读取 BACKTEST_SIGNALS_1MONTH.csv
- 使用与VnPy完全相同的逻辑（pending signal机制）
- 使用循环实现（但逻辑一致，便于后续向量化优化）
- 逐bar记录详细状态到 VECTORIZED_BACKTEST_LOG.csv

参数:
- 初始资金: 50000
- 合约乘数: 20
- 手续费率: 0.0002
- 滑点: 2元

价格逻辑:
- 开仓价格: signal bar的next bar开盘价 + 滑点（做多）/ - 滑点（做空）
- 平仓价格: signal bar的next bar开盘价 - 滑点（平多）/ + 滑点（平空）

输出:
- VECTORIZED_BACKTEST_LOG.csv
- 执行摘要打印
"""

import pandas as pd
import numpy as np
import time

# ========================
# 回测参数
# ========================
CAPITAL = 50000
MULTIPLIER = 20
COMMISSION_RATE = 0.0002
SLIPPAGE = 2

# ========================
# 文件路径
# ========================
SIGNALS_FILE = "BACKTEST_SIGNALS_1MONTH.csv"
OUTPUT_LOG = "VECTORIZED_BACKTEST_LOG.csv"


def vectorized_backtest_with_pending(signals, opens, closes, datetimes,
                                     initial_capital, multiplier, commission_rate, slippage):
    """
    向量化回测（使用pending signal机制，与VnPy逻辑完全一致）

    参数:
        signals: 信号数组
        opens: 开盘价数组
        closes: 收盘价数组
        datetimes: 时间数组
        initial_capital: 初始资金
        multiplier: 合约乘数
        commission_rate: 手续费率
        slippage: 滑点

    返回:
        log: DataFrame，包含每个bar的详细状态
    """
    T = len(signals)

    # 状态变量
    position = 0  # 当前持仓
    entry_price = 0.0  # 入场价格
    equity = initial_capital  # 当前净值
    pending_signal = 0  # 待执行的信号

    # 记录日志
    log = []

    # 逐bar处理
    for i in range(T):
        sig = signals[i]
        open_price = opens[i]
        close_price = closes[i]
        datetime = datetimes[i]

        # 初始化本bar的状态
        bar_commission = 0.0
        bar_pnl = 0.0

        # 步骤1: 执行上一bar的pending信号
        if pending_signal != 0:
            if position == 0:
                # 空仓 -> 开仓
                if pending_signal == 1:
                    # 做多开仓
                    entry_price = open_price + slippage
                    position = 1
                    bar_commission = entry_price * multiplier * commission_rate
                    equity -= bar_commission

                elif pending_signal == -1:
                    # 做空开仓
                    entry_price = open_price - slippage
                    position = -1
                    bar_commission = entry_price * multiplier * commission_rate
                    equity -= bar_commission

            elif position != 0:
                # 有仓位 -> 平仓或换仓
                if pending_signal == -position:
                    # 反向信号 -> 平仓
                    if position == 1:
                        # 平多
                        exit_price = open_price - slippage
                        bar_pnl = (exit_price - entry_price) * multiplier
                        bar_commission = exit_price * multiplier * commission_rate

                    elif position == -1:
                        # 平空
                        exit_price = open_price + slippage
                        bar_pnl = (entry_price - exit_price) * multiplier
                        bar_commission = exit_price * multiplier * commission_rate

                    # 更新净值
                    equity += bar_pnl - bar_commission

                    # 平仓后变为空仓
                    position = 0
                    entry_price = 0.0

                elif pending_signal == position:
                    # 同向信号 -> 忽略
                    pass

            # 清除pending信号
            pending_signal = 0

        # 步骤2: 记录当前bar状态
        log.append({
            'datetime': datetime,
            'signal': sig,
            'position': position,
            'entry_price': entry_price if position != 0 else np.nan,
            'price': close_price,
            'equity': equity,
            'commission': bar_commission,
            'pnl': bar_pnl
        })

        # 步骤3: 如果当前bar有新信号，设置pending_signal
        if sig != 0:
            pending_signal = sig

    return pd.DataFrame(log)


def main():
    """
    主函数
    """
    print("=" * 80)
    print("向量化回测（与VnPy逻辑完全一致）")
    print("=" * 80)
    print()

    # 步骤1: 加载数据
    print(f"正在加载信号数据: {SIGNALS_FILE}")
    df = pd.read_csv(SIGNALS_FILE, encoding='utf-8-sig')
    print(f"数据加载完成: {len(df)} 条记录")
    print(f"时间范围: {df['datetime'].iloc[0]} ~ {df['datetime'].iloc[-1]}")
    print()

    # 步骤2: 运行回测
    print("回测参数:")
    print(f"  初始资金: {CAPITAL}")
    print(f"  合约乘数: {MULTIPLIER}")
    print(f"  手续费率: {COMMISSION_RATE}")
    print(f"  滑点: {SLIPPAGE} 元")
    print()

    print("开始回测...")
    start_time = time.time()

    log_df = vectorized_backtest_with_pending(
        signals=df['signal'].values,
        opens=df['open'].values,
        closes=df['close'].values,
        datetimes=df['datetime'].values,
        initial_capital=CAPITAL,
        multiplier=MULTIPLIER,
        commission_rate=COMMISSION_RATE,
        slippage=SLIPPAGE
    )

    elapsed = time.time() - start_time
    print(f"回测完成，耗时: {elapsed:.2f}秒")
    print()

    # 步骤3: 保存日志
    print(f"保存日志到: {OUTPUT_LOG}")
    log_df.to_csv(OUTPUT_LOG, index=False, encoding='utf-8-sig')
    print(f"日志保存完成: {len(log_df)} 条记录")
    print()

    # 步骤4: 打印摘要
    final_equity = log_df['equity'].iloc[-1]
    total_return = (final_equity - CAPITAL) / CAPITAL
    trades = log_df[log_df['pnl'] != 0]
    trade_count = len(trades)
    total_pnl = trades['pnl'].sum()
    total_commission = log_df['commission'].sum()
    win_trades = trades[trades['pnl'] > 0]
    win_rate = len(win_trades) / trade_count if trade_count > 0 else 0

    # 计算最大回撤
    equity_curve = log_df['equity'].values
    max_drawdown = 0.0
    peak = equity_curve[0]
    for equity in equity_curve:
        if equity > peak:
            peak = equity
        drawdown = (peak - equity) / peak
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    print("=" * 80)
    print("回测摘要")
    print("=" * 80)
    print(f"初始资金: {CAPITAL:.2f}")
    print(f"最终净值: {final_equity:.2f}")
    print(f"总收益率: {total_return:.2%}")
    print(f"总盈亏: {total_pnl:.2f}")
    print(f"总手续费: {total_commission:.2f}")
    print(f"交易次数: {trade_count}")
    print(f"胜率: {win_rate:.2%}")
    print(f"最大回撤: {max_drawdown:.2%}")
    print(f"总bar数: {len(log_df)}")
    print("=" * 80)
    print()

    print("回测完成！")
    print()
    print("输出文件:")
    print(f"  - {OUTPUT_LOG}")
    print()


if __name__ == "__main__":
    main()
