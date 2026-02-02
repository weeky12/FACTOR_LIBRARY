"""
VnPy CTA 策略模板
基于 fg00_14a.py 核心架构简化

版本：v1.0
日期：2026-01-31
作者：CTA-Quant

参考架构：
- C:\Users\Administrator\strategies\fg00_14a.py（多周期数据管理）

特点：
- 模块化设计，易于扩展
- 多周期数据支持（1m/5m/15m）
- 清晰的信号生成框架
- 完整的调试日志
- 反向信号出场逻辑

适用场景：
- 传统技术指标组合策略
- 趋势跟踪策略
- 需要反向信号出场的策略

使用方法：
1. 在 calculate_indicators() 中添加技术指标计算
2. 在 generate_signals() 中实现信号逻辑
3. 在 execute_trade() 中自定义交易执行规则

⚠️ 注意：
- 如果使用XGBoost模型，推荐使用 vnpy_xgboost_fixed_holding_template.py
- 该模板使用反向信号出场，不适合匹配固定持仓期的训练逻辑
"""

import numpy as np
import talib
from datetime import time
from vnpy_ctastrategy import (
    CtaTemplate,
    BarData,
    BarGenerator,
    ArrayManager,
)


class SimpleCtaTemplate(CtaTemplate):
    """
    简化的CTA策略模板

    核心功能：
    - 多周期数据管理
    - 技术指标计算
    - 信号生成与过滤
    - 交易执行与风控
    """

    author = "CTA-Quant Template v1.0"

    # ========== 策略参数 ==========
    # 交易参数
    fixed_size = 1          # 固定手数
    max_pos = 5             # 最大持仓

    # 指标参数（示例）
    fast_period = 10        # 快速均线周期
    slow_period = 30        # 慢速均线周期
    rsi_period = 14         # RSI周期
    rsi_overbought = 70     # RSI超买阈值
    rsi_oversold = 30       # RSI超卖阈值

    # 时间参数
    xbar_period = 5         # 多周期K线周期（分钟）

    # ========== 策略变量 ==========
    current_pos = 0         # 当前持仓
    entry_price = 0.0       # 入场价格
    signal_name = ""        # 信号名称

    # 参数列表（用于优化）
    parameters = [
        "fixed_size", "max_pos",
        "fast_period", "slow_period",
        "rsi_period", "rsi_overbought", "rsi_oversold",
        "xbar_period"
    ]

    # 变量列表（用于监控）
    variables = [
        "current_pos", "entry_price", "signal_name"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """初始化策略"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # 1分钟K线生成器和数据管理
        self.bg1min = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_bar_1min)
        self.am1min = ArrayManager(size=500)  # 保存500根K线

        # 多周期K线生成器（如5分钟）
        self.bgxmin = BarGenerator(self.on_bar, window=self.xbar_period, on_window_bar=self.on_bar_xmin)
        self.amxmin = ArrayManager(size=200)

        # 交易时间段（可选）
        self.trading_hours = [
            (time(9, 0), time(11, 30)),
            (time(13, 30), time(15, 0)),
            (time(21, 0), time(23, 0)),
        ]

    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")
        self.load_bar(10)  # 加载10天历史数据

    def on_start(self):
        """策略启动"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止"""
        self.write_log("策略停止")

    # ========== K线数据处理 ==========

    def on_bar(self, bar: BarData):
        """
        1分钟K线回调
        核心逻辑入口
        """
        # 更新K线生成器
        self.bg1min.update_bar(bar)
        self.bgxmin.update_bar(bar)

    def on_bar_1min(self, bar: BarData):
        """1分钟K线处理"""
        # 更新数据管理器
        self.am1min.update_bar(bar)

        # 数据未初始化，跳过
        if not self.am1min.inited:
            return

        # 调用主策略逻辑
        self.execute_strategy(bar, self.am1min, '1m')

    def on_bar_xmin(self, bar: BarData):
        """多周期K线处理"""
        # 更新数据管理器
        self.amxmin.update_bar(bar)

        # 数据未初始化，跳过
        if not self.amxmin.inited:
            return

        # 调用主策略逻辑
        self.execute_strategy(bar, self.amxmin, f'{self.xbar_period}m')

    # ========== 核心策略逻辑 ==========

    def execute_strategy(self, bar: BarData, am: ArrayManager, period: str):
        """
        执行策略主逻辑

        参数:
            bar: 当前K线
            am: 数据管理器
            period: 周期标识（'1m', '5m' 等）
        """
        # 1. 检查交易时间
        if not self.check_trading_time(bar):
            return

        # 2. 计算技术指标
        indicators = self.calculate_indicators(am, period)

        # 3. 生成交易信号
        signal = self.generate_signals(indicators, am, period)

        # 4. 执行交易
        if signal != 0:
            self.execute_trade(signal, bar, indicators)

        # 5. 更新持仓状态
        self.update_position_status()

        # 6. 发布事件（更新UI）
        self.put_event()

    def check_trading_time(self, bar: BarData) -> bool:
        """
        检查是否在交易时间内

        返回:
            bool: True=允许交易, False=禁止交易
        """
        current_time = bar.datetime.time()

        for start_time, end_time in self.trading_hours:
            if start_time <= current_time <= end_time:
                return True

        return False

    def calculate_indicators(self, am: ArrayManager, period: str) -> dict:
        """
        计算技术指标

        参数:
            am: 数据管理器
            period: 周期标识

        返回:
            dict: 指标字典
        """
        indicators = {}

        # 获取价格数据
        close = am.close_array
        high = am.high_array
        low = am.low_array
        volume = am.volume_array

        # ========== 趋势指标 ==========
        # 均线
        indicators['ma_fast'] = talib.SMA(close, self.fast_period)
        indicators['ma_slow'] = talib.SMA(close, self.slow_period)

        # MACD
        macd_dif, macd_dea, macd_hist = talib.MACD(close, 12, 26, 9)
        indicators['macd_dif'] = macd_dif
        indicators['macd_dea'] = macd_dea
        indicators['macd_hist'] = macd_hist

        # ========== 动量指标 ==========
        # RSI
        indicators['rsi'] = talib.RSI(close, self.rsi_period)

        # KDJ
        slowk, slowd = talib.STOCH(high, low, close, 9, 3, 3)
        indicators['kdj_k'] = slowk
        indicators['kdj_d'] = slowd

        # ========== 波动率指标 ==========
        # ATR
        indicators['atr'] = talib.ATR(high, low, close, 14)

        # 布林带
        upper, middle, lower = talib.BBANDS(close, 20, 2, 2)
        indicators['bb_upper'] = upper
        indicators['bb_middle'] = middle
        indicators['bb_lower'] = lower

        # ========== 成交量指标 ==========
        indicators['volume_ma'] = talib.SMA(volume, 20)

        # ========== 自定义指标（示例：DKX） ==========
        # DKX = (3*C + L + O + H) / 6
        opens = am.open_array
        dkx = (3 * close + low + opens + high) / 6.0
        indicators['dkx'] = dkx
        indicators['dkx_ma'] = talib.SMA(dkx, 10)

        return indicators

    def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
        """
        生成交易信号

        参数:
            indicators: 技术指标字典
            am: 数据管理器
            period: 周期标识

        返回:
            int: 1=做多信号, -1=做空信号, 0=无信号
        """
        # ========== 信号逻辑示例 ==========

        # 获取最新指标值
        ma_fast = indicators['ma_fast'][-1]
        ma_slow = indicators['ma_slow'][-1]
        rsi = indicators['rsi'][-1]
        kdj_k = indicators['kdj_k'][-1]
        macd_dif = indicators['macd_dif'][-1]
        macd_dea = indicators['macd_dea'][-1]

        # ========== 做多信号 ==========
        buy_signal = False

        # 条件1：快线上穿慢线（金叉）
        ma_golden_cross = (ma_fast > ma_slow and
                          indicators['ma_fast'][-2] <= indicators['ma_slow'][-2])

        # 条件2：RSI超卖反弹
        rsi_oversold_bounce = (rsi > self.rsi_oversold and
                              indicators['rsi'][-2] <= self.rsi_oversold)

        # 条件3：MACD金叉
        macd_golden_cross = (macd_dif > macd_dea and
                            indicators['macd_dif'][-2] <= indicators['macd_dea'][-2])

        # 组合信号（可自定义）
        buy_signal = ma_golden_cross or (rsi_oversold_bounce and macd_dif > 0)

        # ========== 做空信号 ==========
        sell_signal = False

        # 条件1：快线下穿慢线（死叉）
        ma_death_cross = (ma_fast < ma_slow and
                         indicators['ma_fast'][-2] >= indicators['ma_slow'][-2])

        # 条件2：RSI超买回落
        rsi_overbought_fall = (rsi < self.rsi_overbought and
                              indicators['rsi'][-2] >= self.rsi_overbought)

        # 条件3：MACD死叉
        macd_death_cross = (macd_dif < macd_dea and
                           indicators['macd_dif'][-2] >= indicators['macd_dea'][-2])

        # 组合信号
        sell_signal = ma_death_cross or (rsi_overbought_fall and macd_dif < 0)

        # ========== 信号过滤（可选） ==========
        # 例如：只在趋势明确时交易
        trend_filter = abs(ma_fast - ma_slow) > am.close[-1] * 0.002  # 均线差距 > 0.2%

        if buy_signal and trend_filter:
            self.signal_name = f"买入信号_{period}"
            return 1
        elif sell_signal and trend_filter:
            self.signal_name = f"卖出信号_{period}"
            return -1
        else:
            return 0

    def execute_trade(self, signal: int, bar: BarData, indicators: dict):
        """
        执行交易

        参数:
            signal: 交易信号（1=做多, -1=做空）
            bar: 当前K线
            indicators: 技术指标
        """
        # 获取当前持仓
        pos = self.pos

        # ========== 反向信号出场逻辑 ==========

        # 持有多头，出现做空信号 → 平多
        if pos > 0 and signal == -1:
            self.sell(bar.close_price, abs(pos))
            self.write_log(f"反向信号平多: {self.signal_name}, 价格: {bar.close_price}")
            return

        # 持有空头，出现做多信号 → 平空
        if pos < 0 and signal == 1:
            self.cover(bar.close_price, abs(pos))
            self.write_log(f"反向信号平空: {self.signal_name}, 价格: {bar.close_price}")
            return

        # ========== 开仓逻辑 ==========

        # 当前无持仓
        if pos == 0:
            if signal == 1:
                # 做多开仓
                self.buy(bar.close_price, self.fixed_size)
                self.entry_price = bar.close_price
                self.write_log(f"做多开仓: {self.signal_name}, 价格: {bar.close_price}")

            elif signal == -1:
                # 做空开仓
                self.short(bar.close_price, self.fixed_size)
                self.entry_price = bar.close_price
                self.write_log(f"做空开仓: {self.signal_name}, 价格: {bar.close_price}")

        # ========== 加仓逻辑（可选） ==========
        elif abs(pos) < self.max_pos:
            # 持有多头，做多信号 → 加多
            if pos > 0 and signal == 1:
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(f"加多仓: {self.signal_name}, 价格: {bar.close_price}")

            # 持有空头，做空信号 → 加空
            elif pos < 0 and signal == -1:
                self.short(bar.close_price, self.fixed_size)
                self.write_log(f"加空仓: {self.signal_name}, 价格: {bar.close_price}")

    def update_position_status(self):
        """更新持仓状态"""
        self.current_pos = self.pos

    # ========== 订单和成交回调 ==========

    def on_order(self, order):
        """订单状态更新"""
        pass

    def on_trade(self, trade):
        """成交回调"""
        # 记录成交信息
        self.write_log(
            f"成交: {trade.direction.value} "
            f"{trade.volume}手 @ {trade.price}"
        )

    def on_stop_order(self, stop_order):
        """停止单回调"""
        pass


# ========== 使用示例 ==========

if __name__ == "__main__":
    """
    策略使用示例

    在 VnPy 中加载此策略：
    1. 将文件放到 strategies 目录
    2. 在 CTA 策略引擎中添加策略实例
    3. 配置参数后启动
    """
    print("VnPy CTA 策略模板 v1.0")
    print("请在 VnPy 中加载此策略")
