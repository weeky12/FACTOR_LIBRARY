"""
VnPy风格事件驱动回测脚本（逐bar记录）

功能:
- 读取 BACKTEST_SIGNALS_1MONTH.csv
- 实现逐bar事件驱动模拟（模拟VnPy的on_bar逻辑）
- 与Task #31向量化版本保持完全相同的参数和逻辑
- 逐bar记录详细状态到 VNPY_EVENTDRIVEN_BACKTEST_LOG.csv

参数:
- 初始资金: 50000
- 合约乘数: 20
- 手续费率: 0.0002
- 滑点: 2元

价格逻辑:
- 开仓价格: signal bar的next bar开盘价 + 滑点（做多）/ - 滑点（做空）
- 平仓价格: signal bar的next bar开盘价 - 滑点（平多）/ + 滑点（平空）

输出:
- VNPY_EVENTDRIVEN_BACKTEST_LOG.csv
- 执行摘要打印
"""

import pandas as pd
import numpy as np
import time
from pathlib import Path

# ========================
# 回测参数（与Task #31完全一致）
# ========================
CAPITAL = 50000  # 初始资金
MULTIPLIER = 20  # 合约乘数
COMMISSION_RATE = 0.0002  # 手续费率
SLIPPAGE = 2  # �ippage in points

# ========================
# 文件路径
# ========================
SIGNALS_FILE = "BACKTEST_SIGNALS_1MONTH.csv"
OUTPUT_LOG = "VNPY_EVENTDRIVEN_BACKTEST_LOG.csv"

# ========================
# VnPy风格事件驱动回测引擎
# ========================
class VnPyEventDrivenBacktest:
    """
    VnPy风格的事件驱动回测引擎

    模拟VnPy的on_bar逻辑，逐bar处理交易事件
    """

    def __init__(self, capital, multiplier, commission_rate, slippage):
        """
        初始化回测引擎

        参数:
            capital: 初始资金
            multiplier: 合约乘数
            commission_rate: 手续费率
            slippage: 滑点（点数）
        """
        # 参数
        self.capital = capital
        self.multiplier = multiplier
        self.commission_rate = commission_rate
        self.slippage = slippage

        # 状态变量
        self.position = 0  # 当前持仓：1=做多，-1=做空，0=空仓
        self.entry_price = 0.0  # 入场价格
        self.equity = capital  # 当前净值
        self.total_commission = 0.0  # 累计手续费
        self.total_pnl = 0.0  # 累计盈亏

        # 等待入场标记（信号在当前bar，实际入场在下一bar）
        self.pending_signal = 0  # 待执行的信号：1=做多，-1=做空，0=无

        # 记录每个bar的状态
        self.log = []

    def on_bar(self, bar_data):
        """
        处理单个bar数据（模拟VnPy的on_bar回调）

        参数:
            bar_data: dict，包含 datetime, open, close, signal 等字段

        逻辑:
        1. 如果有pending_signal，执行入场或换仓
        2. 记录当前bar状态
        3. 如果当前bar有新信号，设置pending_signal
        """
        datetime = bar_data['datetime']
        open_price = bar_data['open']
        close_price = bar_data['close']
        signal = bar_data['signal']

        # 初始化本bar的状态
        bar_commission = 0.0
        bar_pnl = 0.0

        # 步骤1: 执行上一bar的pending信号
        if self.pending_signal != 0:
            if self.position == 0:
                # 空仓 -> 开仓
                if self.pending_signal == 1:
                    # 做多开仓：使用open + slippage
                    self.entry_price = open_price + self.slippage
                    self.position = 1
                    bar_commission = self.entry_price * self.multiplier * self.commission_rate
                    self.total_commission += bar_commission
                    self.equity -= bar_commission

                elif self.pending_signal == -1:
                    # 做空开仓：使用open - slippage
                    self.entry_price = open_price - self.slippage
                    self.position = -1
                    bar_commission = self.entry_price * self.multiplier * self.commission_rate
                    self.total_commission += bar_commission
                    self.equity -= bar_commission

            elif self.position != 0:
                # 有仓位 -> 平仓或换仓
                if self.pending_signal == -self.position:
                    # 反向信号 -> 平仓
                    if self.position == 1:
                        # 平多：使用open - slippage
                        exit_price = open_price - self.slippage
                        bar_pnl = (exit_price - self.entry_price) * self.multiplier
                        bar_commission = exit_price * self.multiplier * self.commission_rate

                    elif self.position == -1:
                        # 平空：使用open + slippage
                        exit_price = open_price + self.slippage
                        bar_pnl = (self.entry_price - exit_price) * self.multiplier
                        bar_commission = exit_price * self.multiplier * self.commission_rate

                    # 更新净值
                    self.total_pnl += bar_pnl
                    self.total_commission += bar_commission
                    self.equity += bar_pnl - bar_commission

                    # 平仓后变为空仓
                    self.position = 0
                    self.entry_price = 0.0

                elif self.pending_signal == self.position:
                    # 同向信号 -> 忽略（已经持仓）
                    pass

            # 清除pending信号
            self.pending_signal = 0

        # 步骤2: 记录当前bar状态
        self.log.append({
            'datetime': datetime,
            'signal': signal,
            'position': self.position,
            'entry_price': self.entry_price if self.position != 0 else np.nan,
            'price': close_price,  # 记录收盘价
            'equity': self.equity,
            'commission': bar_commission,
            'pnl': bar_pnl
        })

        # 步骤3: 如果当前bar有新信号，设置pending_signal
        if signal != 0:
            self.pending_signal = signal

    def run(self, df):
        """
        运行回测

        参数:
            df: DataFrame，包含 datetime, open, close, signal 列
        """
        print("开始VnPy风格事件驱动回测...")
        start_time = time.time()

        # 逐bar处理
        for idx, row in df.iterrows():
            bar_data = {
                'datetime': row['datetime'],
                'open': row['open'],
                'close': row['close'],
                'signal': row['signal']
            }
            self.on_bar(bar_data)

        elapsed = time.time() - start_time
        print(f"回测完成，耗时: {elapsed:.2f}秒")

        return self.log

    def get_summary(self):
        """
        获取回测摘要
        """
        if not self.log:
            return {}

        # 计算统计指标
        final_equity = self.equity
        total_return = (final_equity - self.capital) / self.capital

        # 计算最大回撤
        equity_curve = [record['equity'] for record in self.log]
        max_drawdown = 0.0
        peak = equity_curve[0]
        for equity in equity_curve:
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        # 统计交易次数
        trades = [record for record in self.log if record['pnl'] != 0]
        trade_count = len(trades)
        win_trades = [t for t in trades if t['pnl'] > 0]
        win_rate = len(win_trades) / trade_count if trade_count > 0 else 0

        return {
            'initial_capital': self.capital,
            'final_equity': final_equity,
            'total_return': total_return,
            'total_pnl': self.total_pnl,
            'total_commission': self.total_commission,
            'trade_count': trade_count,
            'win_rate': win_rate,
            'max_drawdown': max_drawdown,
            'bar_count': len(self.log)
        }


# ========================
# 主函数
# ========================
def main():
    """
    主函数：执行VnPy风格事件驱动回测
    """
    print("=" * 80)
    print("VnPy风格事件驱动回测（逐bar记录）")
    print("=" * 80)
    print()

    # 步骤1: 加载信号数据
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

    engine = VnPyEventDrivenBacktest(
        capital=CAPITAL,
        multiplier=MULTIPLIER,
        commission_rate=COMMISSION_RATE,
        slippage=SLIPPAGE
    )

    log = engine.run(df)

    # 步骤3: 保存逐bar日志
    print(f"\n保存逐bar日志到: {OUTPUT_LOG}")
    log_df = pd.DataFrame(log)
    log_df.to_csv(OUTPUT_LOG, index=False, encoding='utf-8-sig')
    print(f"日志保存完成: {len(log_df)} 条记录")
    print()

    # 步骤4: 打印回测摘要
    summary = engine.get_summary()
    print("=" * 80)
    print("回测摘要")
    print("=" * 80)
    print(f"初始资金: {summary['initial_capital']:.2f}")
    print(f"最终净值: {summary['final_equity']:.2f}")
    print(f"总收益率: {summary['total_return']:.2%}")
    print(f"总盈亏: {summary['total_pnl']:.2f}")
    print(f"总手续费: {summary['total_commission']:.2f}")
    print(f"交易次数: {summary['trade_count']}")
    print(f"胜率: {summary['win_rate']:.2%}")
    print(f"最大回撤: {summary['max_drawdown']:.2%}")
    print(f"总bar数: {summary['bar_count']}")
    print("=" * 80)
    print()

    print("✅ VnPy风格事件驱动回测完成！")
    print()
    print("输出文件:")
    print(f"  - {OUTPUT_LOG}")
    print()


if __name__ == "__main__":
    main()
