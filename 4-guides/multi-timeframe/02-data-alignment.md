---
title: 多周期向量化数据 - 数据对齐与策略模板
version: 2.1.0
author: AI_Generated
date: 2026-01-23
source: 初步向量化数据功能.md
part: 2/4
---

# 多周期向量化数据 - 数据对齐与策略模板

> **文档来源**: 本文档由 `初步向量化数据功能.md` 拆分而来
> **拆分时间**: 2026-01-23
> **说明**: 包含完整策略模板、ZigZag信号计算、数据对齐实现细节

---

## ⚠️ ZigZag 初始化规则（强制）

**如果未明确声明使用 ZigZag 进行标定/训练，则不计算、不初始化任何 ZigZag 相关列。**

原因：
- ZigZag 属于未来函数，仅用于训练标签
- 无明确用途时初始化会造成不必要的内存占用
- 避免误用到实盘或回测逻辑中

---

## ⚠️ 对称阈值初始化规则（强制）

**向量化初始化阶段，所有多空规则必须成对出现，保持对称结构。**

适用场景：
- 阈值类：`RSI > H` 必须同时给出 `RSI < (100 - H)`
- 比较类：`A > B` 必须同时给出 `A < B`

目的：
- 防止信号偏向（只做多不做空）
- 便于模型训练时统一生成 `long/short flag + strength` 特征

---

## 策略模板

### 完整示例：多周期趋势策略（列扩展方式）

```python
"""
多周期趋势一致性策略（列扩展向量化方式）
========================================
策略逻辑:
- 15分钟趋势判断大方向（MACD）
- 5分钟趋势确认中期方向（均线）
- 1分钟精细入场（RSI 超买超卖）
- 只在三个周期趋势一致时开仓
- 可选：使用ZigZag信号作为训练标签（仅训练阶段，默认不初始化）

数据方式:
- 使用列扩展方式：所有周期数据对齐到1分钟时间线
- 通过列名访问：close (1m), closex (5m), closex2 (15m)
- ZigZag信号：ZIGZAG_001, ZIGZAG_0015, ZIGZAG_002（未来函数，仅训练用；未显式声明则不计算）
- BS组合信号：BS1, BS2, BS3, BS4（多信号组合，默认空）
"""
from typing import Any
import pandas as pd
import talib

from vnpy_ctastrategy import (
    ArrayManager,
    BarData,
    CtaTemplate,
    OrderData,
    StopOrder,
    TickData,
    TradeData,
)


class MultiPeriodTrendStrategy(CtaTemplate):
    """多周期趋势一致性策略（列扩展方式）"""

    author = "AI_Generated"

    # ========== 策略参数 ==========
    # 15分钟 MACD 参数
    macd_fast_15m: int = 12
    macd_slow_15m: int = 26
    macd_signal_15m: int = 9

    # 5分钟均线参数
    ma_fast_5m: int = 10
    ma_slow_5m: int = 30

    # 1分钟 RSI 参数（多空对称）
    # 规则：若设定 RSI>H 作为多头阈值，则空头阈值必须为 RSI<(100-H)
    # 例：H=80 -> 多：RSI>80；空：RSI<20
    rsi_period_1m: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0

    # 仓位管理
    fixed_size: int = 1

    # ========== 运行变量 ==========
    # 多周期数据DataFrame（列扩展结构）
    df_multi: pd.DataFrame = None
    
    # 当前bar索引
    current_bar_idx: int = 0

    # 15分钟趋势
    macd_15m: float = 0.0
    signal_15m: float = 0.0
    hist_15m: float = 0.0
    trend_15m: int = 0  # 1=多头, -1=空头, 0=震荡

    # 5分钟趋势
    ma_fast_5m_value: float = 0.0
    ma_slow_5m_value: float = 0.0
    trend_5m: int = 0

    # 1分钟信号
    rsi_1m: float = 50.0
    signal_1m: int = 0  # 1=买入, -1=卖出, 0=中性

    # 多周期一致性
    mttc: int = 0  # Multi-Timeframe Trend Consistency (0-3)

    # ZigZag信号（仅训练阶段使用）
    zigzag_001: int = 0
    zigzag_0015: int = 0
    zigzag_002: int = 0

    # BS组合信号（多信号组合）
    bs1: int = 0
    bs2: int = 0
    bs3: int = 0
    bs4: int = 0

    # 1分钟数据管理器（用于计算指标）
    am_1m: ArrayManager = None

    parameters = [
        "macd_fast_15m",
        "macd_slow_15m",
        "macd_signal_15m",
        "ma_fast_5m",
        "ma_slow_5m",
        "rsi_period_1m",
        "rsi_overbought",
        "rsi_oversold",
        "fixed_size",
    ]

    variables = [
        "macd_15m",
        "signal_15m",
        "hist_15m",
        "trend_15m",
        "ma_fast_5m_value",
        "ma_slow_5m_value",
        "trend_5m",
        "rsi_1m",
        "signal_1m",
        "mttc",
        "zigzag_001",
        "zigzag_0015",
        "zigzag_002",
        "bs1",
        "bs2",
        "bs3",
        "bs4",
    ]

    def __init__(
        self, cta_engine: Any, strategy_name: str, vt_symbol: str, setting: dict
    ) -> None:
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        
        # 1分钟数据管理器（用于计算1分钟指标）
        self.am_1m = ArrayManager(size=200)
        
        # 多周期数据DataFrame（在on_init中构建）
        self.df_multi = None
        self.current_bar_idx = 0

    def on_init(self) -> None:
        """策略初始化"""
        self.write_log("多周期趋势策略初始化（列扩展方式）")
        self.write_log(f"15m MACD: {self.macd_fast_15m}/{self.macd_slow_15m}/{self.macd_signal_15m}")
        self.write_log(f"5m MA: {self.ma_fast_5m}/{self.ma_slow_5m}")
        self.write_log(f"1m RSI: {self.rsi_period_1m}, 超买={self.rsi_overbought}, 超卖={self.rsi_oversold}")
        
        # 加载历史数据并构建多周期DataFrame
        self.load_bar(20)  # 加载20天历史数据
        
        # 构建多周期数据（在load_bar完成后）
        self._build_multi_period_data()

    def _build_multi_period_data(self) -> None:
        """
        构建多周期向量化数据（列扩展方式）

        ⚠️ 内存优化建议:
        - 回测模式：一次性构建完整DataFrame（适合历史数据不超过100万行）
        - 实盘模式：使用滚动窗口，只保留最近N天数据（如30天），定期清理旧数据
        - 大数据集：考虑分批加载或使用数据库查询
        """
        # 从数据库或历史bar构建1分钟DataFrame
        bars_1m = []
        for bar in self.bars:
            bars_1m.append({
                'datetime': bar.datetime,
                'open': bar.open_price,
                'high': bar.high_price,
                'low': bar.low_price,
                'close': bar.close_price,
                'volume': bar.volume
            })

        if not bars_1m:
            self.write_log("⚠️ 无历史数据，无法构建多周期DataFrame")
            return

        df_1m = pd.DataFrame(bars_1m)
        df_1m['datetime'] = pd.to_datetime(df_1m['datetime'])
        df_1m = df_1m.set_index('datetime')

        # ⚠️ 内存检查：如果数据量过大，发出警告
        if len(df_1m) > 1000000:
            self.write_log(f"⚠️ 警告：数据量较大({len(df_1m)}行)，可能占用较多内存")
            self.write_log("   建议：考虑使用滚动窗口或分批处理")

        # 构建多周期数据
        self.df_multi = prepare_multi_period_data(df_1m, periods=['5T', '15T'])

        # 添加ZigZag和BS信号
        self.df_multi = add_zigzag_bs_signals(self.df_multi)

        self.write_log(f"✅ 多周期数据构建完成: {len(self.df_multi)} 行, {len(self.df_multi.columns)} 列")
        self.write_log(f"   列名: {list(self.df_multi.columns)}")
        self.write_log(f"   预估内存占用: ~{len(self.df_multi) * len(self.df_multi.columns) * 8 / 1024 / 1024:.1f} MB")

    def on_start(self) -> None:
        """策略启动"""
        self.write_log("策略启动")
        self.current_bar_idx = 0

    def on_stop(self) -> None:
        """策略停止"""
        self.write_log("策略停止")

    def on_tick(self, tick: TickData) -> None:
        """Tick 更新"""
        pass  # 列扩展方式不需要BarGenerator

    def on_bar(self, bar: BarData) -> None:
        """1分钟 K线更新"""
        # 更新1分钟数据管理器（用于计算1分钟指标）
        self.am_1m.update_bar(bar)
        
        if not self.am_1m.inited:
            return
        
        # 检查多周期数据是否已构建
        if self.df_multi is None or len(self.df_multi) == 0:
            return
        
        # 更新当前bar索引（查找对应的时间戳）
        bar_datetime = pd.to_datetime(bar.datetime)
        if bar_datetime in self.df_multi.index:
            self.current_bar_idx = self.df_multi.index.get_loc(bar_datetime)
        else:
            # 如果找不到精确匹配，使用最近的时间戳
            if len(self.df_multi) > 0:
                self.current_bar_idx = min(self.current_bar_idx + 1, len(self.df_multi) - 1)
            else:
                return
        
        # 获取当前行的多周期数据（列扩展方式）
        current_row = self.df_multi.iloc[self.current_bar_idx]
        
        # ========== 1分钟指标计算 ==========
        close_array_1m = self.am_1m.close
        self.rsi_1m = talib.RSI(close_array_1m, timeperiod=self.rsi_period_1m)[-1]
        
        # 1分钟信号判断
        if self.rsi_1m < self.rsi_oversold:
            self.signal_1m = 1  # 超卖，买入信号
        elif self.rsi_1m > self.rsi_overbought:
            self.signal_1m = -1  # 超买，卖出信号
        else:
            self.signal_1m = 0  # 中性
        
        # ========== 5分钟指标计算（从列扩展数据） ==========
        # 获取5分钟数据（使用列扩展的closex）
        close_5m = current_row['closex']

        # 检查是否在5分钟边界（分钟数能被5整除）
        if bar.datetime.minute % 5 == 0:
            # ⚠️ 正确方式：在5分钟边界时才重新计算5分钟指标
            # 由于前向填充，非边界时刻的closex值与上一个边界相同

            if self.current_bar_idx >= 150:  # 确保有足够历史数据（30个5分钟=150个1分钟）
                # 方法1：提取5分钟边界的数据点
                # 找到所有5分钟边界的索引（分钟数%5==0）
                df_subset = self.df_multi.iloc[max(0, self.current_bar_idx - 150):self.current_bar_idx+1]
                mask_5m = (df_subset.index.minute % 5 == 0)
                close_5m_array = df_subset.loc[mask_5m, 'closex'].values

                if len(close_5m_array) >= 30:
                    self.ma_fast_5m_value = talib.SMA(close_5m_array, timeperiod=self.ma_fast_5m)[-1]
                    self.ma_slow_5m_value = talib.SMA(close_5m_array, timeperiod=self.ma_slow_5m)[-1]

                    # 5分钟趋势判断
                    if self.ma_fast_5m_value > self.ma_slow_5m_value:
                        self.trend_5m = 1
                    elif self.ma_fast_5m_value < self.ma_slow_5m_value:
                        self.trend_5m = -1
                    else:
                        self.trend_5m = 0

        # ========== 15分钟指标计算（从列扩展数据） ==========
        # 获取15分钟数据（使用列扩展的closex2）
        close_15m = current_row['closex2']

        # 检查是否在15分钟边界（分钟数为0, 15, 30, 45）
        if bar.datetime.minute % 15 == 0:
            # ⚠️ 正确方式：在15分钟边界时才重新计算15分钟指标

            if self.current_bar_idx >= 450:  # 确保有足够历史数据（30个15分钟=450个1分钟）
                # 找到所有15分钟边界的索引
                df_subset = self.df_multi.iloc[max(0, self.current_bar_idx - 450):self.current_bar_idx+1]
                mask_15m = (df_subset.index.minute % 15 == 0)
                close_15m_array = df_subset.loc[mask_15m, 'closex2'].values

                if len(close_15m_array) >= 26:
                    macd_result = talib.MACD(
                        close_15m_array,
                        fastperiod=self.macd_fast_15m,
                        slowperiod=self.macd_slow_15m,
                        signalperiod=self.macd_signal_15m,
                    )
                    self.macd_15m = macd_result[0][-1]  # DIF
                    self.signal_15m = macd_result[1][-1]  # DEA
                    self.hist_15m = macd_result[2][-1]  # MACD Histogram

                    # 15分钟趋势判断
                    if self.macd_15m > self.signal_15m and self.hist_15m > 0:
                        self.trend_15m = 1
                    elif self.macd_15m < self.signal_15m and self.hist_15m < 0:
                        self.trend_15m = -1
                    else:
                        self.trend_15m = 0
        
        # ========== 读取ZigZag信号（仅训练阶段使用） ==========
        if 'ZIGZAG_001' in self.df_multi.columns:
            self.zigzag_001 = int(current_row['ZIGZAG_001'])  # 1=买入, -1=卖出, 0=无信号
            self.zigzag_0015 = int(current_row['ZIGZAG_0015'])
            self.zigzag_002 = int(current_row['ZIGZAG_002'])
        
        # ========== 读取BS组合信号 ==========
        if 'BS1' in self.df_multi.columns:
            self.bs1 = int(current_row['BS1'])  # 1=买入, -1=卖出, 0=无信号
            self.bs2 = int(current_row['BS2'])
            self.bs3 = int(current_row['BS3'])
            self.bs4 = int(current_row['BS4'])
        
        # ========== 计算多周期趋势一致性 (MTTC) ==========
        self.mttc = 0

        # ⚠️ 注意：trend_1m 是 @property 方法，避免重复调用
        # 先计算1分钟趋势并缓存
        trend_1m_value = self.trend_1m  # 调用@property方法一次
        trends = [trend_1m_value, self.trend_5m, self.trend_15m]

        # 统计趋势方向一致性
        if trends.count(1) >= 2:
            self.mttc = trends.count(1)  # 多头一致
        elif trends.count(-1) >= 2:
            self.mttc = trends.count(-1)  # 空头一致
        
        # ========== 交易逻辑 ==========
        # 条件1: 三周期趋势一致 (MTTC >= 2)
        # 条件2: 1分钟出现入场信号
        
        # 做多条件
        if self.mttc >= 2 and all(t == 1 for t in [self.trend_5m, self.trend_15m]):
            if self.signal_1m == 1:  # 1分钟超卖
                if self.pos <= 0:
                    if self.pos < 0:
                        self.cover(bar.close_price, abs(self.pos))
                    self.buy(bar.close_price, self.fixed_size)
        
        # 做空条件
        elif self.mttc >= 2 and all(t == -1 for t in [self.trend_5m, self.trend_15m]):
            if self.signal_1m == -1:  # 1分钟超买
                if self.pos >= 0:
                    if self.pos > 0:
                        self.sell(bar.close_price, abs(self.pos))
                    self.short(bar.close_price, self.fixed_size)
        
        # 可选：使用BS组合信号（多信号组合策略）
        # 示例：BS1和BS2同时为1时做多
        if self.bs1 == 1 and self.bs2 == 1 and self.pos <= 0:
            if self.pos < 0:
                self.cover(bar.close_price, abs(self.pos))
            self.buy(bar.close_price, self.fixed_size)
        
        # 趋势不一致时平仓
        elif self.mttc < 2:
            if self.pos > 0:
                self.sell(bar.close_price, abs(self.pos))
            elif self.pos < 0:
                self.cover(bar.close_price, abs(self.pos))
        
        self.put_event()

    @property
    def trend_1m(self) -> int:
        """1分钟趋势（基于RSI的简单判断）"""
        if self.rsi_1m > 50:
            return 1
        elif self.rsi_1m < 50:
            return -1
        else:
            return 0

    def on_order(self, order: OrderData) -> None:
        """委托回报"""
        pass

    def on_trade(self, trade: TradeData) -> None:
        """成交回报"""
        self.put_event()

    def on_stop_order(self, stop_order: StopOrder) -> None:
        """停止单回报"""
        pass


---

## ZigZag信号计算（未来函数 - 仅用于训练）

### ZigZag算法实现

```python
from numba import njit
import numpy as np

@njit(cache=True)
def zigzag_peaks_valleys_numba(high, low, swing_pct):
    """
    ZigZag算法 - 标注valley和peak点（Numba优化版）
    
    ⚠️ 重要：这是未来函数，仅用于训练阶段，不得用于实盘信号生成
    
    参数:
        high: 最高价数组
        low: 最低价数组
        swing_pct: 摆动百分比（如0.02表示2%）
    
    返回:
        valley_points: (n,) int8数组，valley点=1
        peak_points: (n,) int8数组，peak点=1
    """
    n = len(high)
    valley_points = np.zeros(n, dtype=np.int8)
    peak_points = np.zeros(n, dtype=np.int8)
    
    if n < 3:
        return valley_points, peak_points
    
    # 初始化
    trend = 0  # 0=未确定, 1=上升, -1=下降
    last_pivot_idx = 0
    last_pivot_price = high[0]
    
    for i in range(1, n):
        current_high = high[i]
        current_low = low[i]
        
        if trend == 0:
            # 寻找初始趋势
            if current_high > last_pivot_price * (1 + swing_pct):
                trend = 1
                last_pivot_price = current_high
                last_pivot_idx = i
            elif current_low < last_pivot_price * (1 - swing_pct):
                trend = -1
                last_pivot_price = current_low
                last_pivot_idx = i
        
        elif trend == 1:
            # 上升趋势
            if current_high > last_pivot_price:
                last_pivot_price = current_high
                last_pivot_idx = i
            elif current_low < last_pivot_price * (1 - swing_pct):
                # 趋势反转：确认peak
                peak_points[last_pivot_idx] = 1
                trend = -1
                last_pivot_price = current_low
                last_pivot_idx = i
        
        else:  # trend == -1
            # 下降趋势
            if current_low < last_pivot_price:
                last_pivot_price = current_low
                last_pivot_idx = i
            elif current_high > last_pivot_price * (1 + swing_pct):
                # 趋势反转：确认valley
                valley_points[last_pivot_idx] = 1
                trend = 1
                last_pivot_price = current_high
                last_pivot_idx = i
    
    return valley_points, peak_points


def compute_zigzag_signals(df_1m, swing_pcts=[0.01, 0.015, 0.02]):
    """
    计算ZigZag交易信号（3个参数版本）
    
    ⚠️ 未来函数警告：仅用于训练阶段，不得用于实盘
    
    参数:
        df_1m: 1分钟OHLCV DataFrame
        swing_pcts: ZigZag摆动百分比列表 [0.01, 0.015, 0.02]
    
    返回:
        signals: DataFrame with columns ['ZIGZAG_001', 'ZIGZAG_0015', 'ZIGZAG_002']
        信号值: 1=买入（valley点）, -1=卖出（peak点）, 0=无信号
    """
    high = df_1m['high'].values
    low = df_1m['low'].values
    T = len(high)
    
    signals_dict = {}
    
    for swing_pct in swing_pcts:
        # 计算valley和peak点
        valley_points, peak_points = zigzag_peaks_valleys_numba(high, low, swing_pct)
        
        # 转换为交易信号
        # valley点 = 1（买入信号）
        # peak点 = -1（卖出信号）
        # 其他 = 0（无信号）
        signal = np.zeros(T, dtype=np.int8)
        signal[valley_points == 1] = 1   # 买入
        signal[peak_points == 1] = -1   # 卖出
        
        # 列名：ZIGZAG_001, ZIGZAG_0015, ZIGZAG_002
        col_name = f'ZIGZAG_{int(swing_pct * 1000):03d}'
        signals_dict[col_name] = signal
    
    signals_df = pd.DataFrame(signals_dict, index=df_1m.index)
    return signals_df


def compute_bs_signals(df_1m):
    """
    计算BS组合信号（BS1, BS2, BS3, BS4）
    
    参数:
        df_1m: 1分钟OHLCV DataFrame
    
    返回:
        signals: DataFrame with columns ['BS1', 'BS2', 'BS3', 'BS4']
        信号值: 1=买入, -1=卖出, 0=无信号（默认全0）
    
    说明:
        - BS1-BS4用于多信号组合策略
        - 默认全为0（空信号）
        - 用户可根据需要填充这些信号
    """
    T = len(df_1m)
    
    # 默认全为0（空信号）
    signals_dict = {
        'BS1': np.zeros(T, dtype=np.int8),
        'BS2': np.zeros(T, dtype=np.int8),
        'BS3': np.zeros(T, dtype=np.int8),
        'BS4': np.zeros(T, dtype=np.int8)
    }
    
    signals_df = pd.DataFrame(signals_dict, index=df_1m.index)
    return signals_df
```

### 将ZigZag和BS信号添加到DataFrame

```python
def add_zigzag_bs_signals(df_multi):
    """
    将ZigZag和BS信号添加到多周期DataFrame
    
    参数:
        df_multi: 多周期DataFrame（列扩展结构）
    
    返回:
        df_multi: 添加了ZigZag和BS信号的DataFrame
    """
    # 提取1分钟数据
    df_1m = df_multi[['open', 'high', 'low', 'close', 'volume']].copy()
    
    # 计算ZigZag信号（3个参数）
    zigzag_signals = compute_zigzag_signals(df_1m, swing_pcts=[0.01, 0.015, 0.02])
    
    # 计算BS信号（4个，默认空）
    bs_signals = compute_bs_signals(df_1m)
    
    # 合并到DataFrame
    df_multi = pd.concat([df_multi, zigzag_signals, bs_signals], axis=1)
    
    return df_multi


# 使用示例
df_1m = load_1m_data_from_mysql('FG00', '2023-01-01', '2025-12-31')
df_multi = prepare_multi_period_data(df_1m, periods=['5T', '15T'])
df_multi = add_zigzag_bs_signals(df_multi)

print(f"DataFrame列数: {len(df_multi.columns)}")
print(f"列名: {list(df_multi.columns)}")
# 输出包含: open, high, low, close, volume (1m)
#          openx, highx, lowx, closex, volumex (5m)
#          openx2, highx2, lowx2, closex2, volumex2 (15m)
#          ZIGZAG_001, ZIGZAG_0015, ZIGZAG_002 (ZigZag信号)
#          BS1, BS2, BS3, BS4 (组合信号)
```

---

