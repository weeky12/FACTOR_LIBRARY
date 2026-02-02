"""
VnPy事件驱动回测策略 - GA优化因子组合

**最优个体表现**:
- 训练收益率: 3.31%
- 训练夏普比率: 24.47
- 训练最大回撤: 0.00%
- 训练胜率: 100%

**因子组合**:
- 总因子数: 20
- P0因子数: 12
- 非P0因子数: 8

**因子索引**:
All: [16, 2, 76, 48, 69, 13, 58, 62, 73, 81, 45, 49, 398, 543, 238, 553, 546, 280, 119, 645]
P0: [16, 2, 76, 48, 69, 13, 58, 62, 73, 81, 45, 49]
Non-P0: [398, 543, 238, 553, 546, 280, 119, 645]

**阈值参数** (默认值):
- 多头阈值: 0.5
- 空头阈值: -0.5
- 平多阈值: 0.3
- 平空阈值: -0.3

创建时间: 2026-02-01
"""

from vnpy.app.cta_strategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    BarGenerator,
    ArrayManager,
)
from vnpy.trader.object import Direction
import numpy as np
import pandas as pd
from typing import Dict, List


class GAFactorStrategy(CtaTemplate):
    """
    遗传算法优化的因子组合策略

    使用20个精选因子生成交易信号
    """

    author = "CTA-Quant Team"

    # 策略参数
    long_threshold = 0.5        # 多头阈值
    short_threshold = -0.5      # 空头阈值
    exit_long_threshold = 0.3   # 平多阈值
    exit_short_threshold = -0.3  # 平空阈值

    fixed_size = 1              # 固定手数

    # 策略变量
    current_pos = 0             # 当前持仓
    factor_score = 0.0          # 最新因子得分

    parameters = [
        "long_threshold",
        "short_threshold",
        "exit_long_threshold",
        "exit_short_threshold",
        "fixed_size"
    ]

    variables = [
        "current_pos",
        "factor_score"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """构造函数"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # 初始化Bar生成器和数组管理器
        self.bg = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_1min_bar)
        self.am = ArrayManager(size=1000)  # 保存1000根K线用于因子计算

        # 因子索引（从checkpoint提取）
        self.factor_indices = [16, 2, 76, 48, 69, 13, 58, 62, 73, 81, 45, 49,
                              398, 543, 238, 553, 546, 280, 119, 645]

        # TODO: 填充因子名称列表（需要从factors_3layer_main获取）
        # 临时占位，实际使用时需要替换为真实因子名称
        self.factor_names = [
            f"factor_{idx}" for idx in self.factor_indices
        ]

        print(f"策略初始化完成")
        print(f"  因子数量: {len(self.factor_indices)}")
        print(f"  多头阈值: {self.long_threshold}")
        print(f"  空头阈值: {self.short_threshold}")

    def on_init(self):
        """策略初始化回调"""
        self.write_log("策略初始化")
        self.load_bar(10)  # 加载10天历史数据

    def on_start(self):
        """策略启动回调"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止回调"""
        self.write_log("策略停止")

    def on_tick(self, tick: TickData):
        """Tick数据更新回调"""
        self.bg.update_tick(tick)

    def on_bar(self, bar: BarData):
        """1分钟K线更新回调"""
        self.bg.update_bar(bar)

    def on_1min_bar(self, bar: BarData):
        """1分钟窗口K线回调"""
        # 更新数组管理器
        self.am.update_bar(bar)

        if not self.am.inited:
            return

        # 计算因子得分
        self.factor_score = self.calculate_factor_score()

        # 生成交易信号
        self.generate_signals(bar)

        # 同步数据到图表
        self.put_event()

    def calculate_factor_score(self) -> float:
        """
        计算因子得分

        注意: 这里需要实现完整的因子计算逻辑
        包括Layer1/Layer2/Layer3的计算

        返回:
            float: 因子得分（-1到1之间）
        """
        # TODO: 实现完整的因子计算
        # 1. 从am中提取OHLCV数据
        # 2. 计算所有684个因子
        # 3. 提取选中的20个因子
        # 4. 计算加权得分

        # 临时示例（使用RSI作为占位）
        close = self.am.close_array

        if len(close) < 50:
            return 0.0

        # 简单示例：使用RSI作为因子得分
        rsi = self.calculate_rsi(close, 14)

        # 归一化到-1到1
        normalized_score = (rsi - 50) / 50.0

        return normalized_score

    def calculate_rsi(self, close: np.ndarray, period: int = 14) -> float:
        """计算RSI指标（示例）"""
        if len(close) < period + 1:
            return 50.0

        delta = np.diff(close[-period-1:])
        gains = np.where(delta > 0, delta, 0)
        losses = np.where(delta < 0, -delta, 0)

        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def generate_signals(self, bar: BarData):
        """
        生成交易信号

        逻辑:
        - factor_score > long_threshold: 开多
        - factor_score < short_threshold: 开空
        - 多头持仓 + factor_score < exit_long_threshold: 平多
        - 空头持仓 + factor_score > exit_short_threshold: 平空
        """
        # 获取当前持仓
        pos = self.pos

        # 多头信号
        if self.factor_score > self.long_threshold:
            if pos == 0:
                # 开多
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(f"开多信号: 因子得分={self.factor_score:.4f}")
            elif pos < 0:
                # 先平空
                self.cover(bar.close_price, abs(pos))
                # 再开多
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(f"反手开多: 因子得分={self.factor_score:.4f}")

        # 空头信号
        elif self.factor_score < self.short_threshold:
            if pos == 0:
                # 开空
                self.short(bar.close_price, self.fixed_size)
                self.write_log(f"开空信号: 因子得分={self.factor_score:.4f}")
            elif pos > 0:
                # 先平多
                self.sell(bar.close_price, pos)
                # 再开空
                self.short(bar.close_price, self.fixed_size)
                self.write_log(f"反手开空: 因子得分={self.factor_score:.4f}")

        # 平多信号
        elif pos > 0 and self.factor_score < self.exit_long_threshold:
            self.sell(bar.close_price, pos)
            self.write_log(f"平多信号: 因子得分={self.factor_score:.4f}")

        # 平空信号
        elif pos < 0 and self.factor_score > self.exit_short_threshold:
            self.cover(bar.close_price, abs(pos))
            self.write_log(f"平空信号: 因子得分={self.factor_score:.4f}")

    def on_order(self, order: OrderData):
        """订单更新回调"""
        pass

    def on_trade(self, trade: TradeData):
        """成交更新回调"""
        self.write_log(f"成交: {trade.direction.value} {trade.volume}@{trade.price}")
        self.put_event()

    def on_stop_order(self, stop_order: StopOrder):
        """停止单更新回调"""
        pass


# ===================== 回测脚本 =====================

def run_backtest():
    """
    运行VnPy回测

    对比向量化回测结果:
    - 训练收益率: 3.31%
    - 训练夏普比率: 24.47
    - 训练最大回撤: 0.00%
    - 训练胜率: 100%
    """
    from vnpy.trader.optimize import OptimizationSetting
    from vnpy.app.cta_strategy.backtesting import BacktestingEngine
    from datetime import datetime

    # 创建回测引擎
    engine = BacktestingEngine()

    # 设置回测参数
    engine.set_parameters(
        vt_symbol="IF888.CFFEX",
        interval="1m",
        start=datetime(2023, 1, 1),
        end=datetime(2025, 12, 31),
        rate=0.0002,        # 手续费
        slippage=2,         # 滑点
        size=20,            # 合约乘数
        pricetick=0.01,     # 最小价格变动
        capital=50000,      # 初始资金
    )

    # 添加策略
    engine.add_strategy(GAFactorStrategy, {})

    # 加载数据
    print("开始加载数据...")
    engine.load_data()

    # 运行回测
    print("开始回测...")
    engine.run_backtesting()

    # 计算绩效
    print("计算绩效...")
    df = engine.calculate_result()
    stats = engine.calculate_statistics()

    # 打印结果
    print("\n" + "=" * 80)
    print("VnPy回测结果")
    print("=" * 80)
    for key, value in stats.items():
        print(f"{key}: {value}")

    # 对比向量化回测
    print("\n" + "=" * 80)
    print("对比向量化回测")
    print("=" * 80)
    print(f"向量化回测收益率: 3.31%")
    print(f"VnPy回测收益率: {stats.get('total_return', 0):.2f}%")
    print(f"")
    print(f"向量化回测夏普: 24.47")
    print(f"VnPy回测夏普: {stats.get('sharpe_ratio', 0):.2f}")
    print(f"")
    print(f"向量化回测最大回撤: 0.00%")
    print(f"VnPy回测最大回撤: {stats.get('max_drawdown', 0):.2f}%")

    # 显示图表
    engine.show_chart()

    return engine, df, stats


if __name__ == "__main__":
    # 运行回测
    engine, df, stats = run_backtest()

    print("\n回测完成！")
