#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Layer3 P0优先因子计算器

包含34个P0优先级因子的Numba加速计算函数
P1-P8共8个类别，每个类别3-5个因子
P10-P11共2个强制信号组合因子（v2.0.1新增）

作者：AI Generated
日期：2026-01-31
版本：2.0.1
"""

import numpy as np
import pandas as pd
from numba import njit


# ============================================================================
# P1: DMA趋势因子（4个）
# ============================================================================

@njit
def calculate_dma_numba(close, short_period=10, long_period=50):
    """计算DMA和MADMA"""
    n = len(close)
    dma = np.empty(n)
    madma = np.empty(n)
    dma[:] = np.nan
    madma[:] = np.nan

    # 计算DMA = MA(short) - MA(long)
    for i in range(long_period - 1, n):
        short_ma = np.mean(close[i - short_period + 1:i + 1])
        long_ma = np.mean(close[i - long_period + 1:i + 1])
        dma[i] = short_ma - long_ma

    # 计算MADMA = MA(DMA, 10)
    ma_period = 10
    for i in range(long_period + ma_period - 2, n):
        madma[i] = np.mean(dma[i - ma_period + 1:i + 1])

    return dma, madma


def calculate_p1_dma_trend(close, dma_period=10, madma_period=50):
    """
    P1-DMA趋势因子（4个）

    返回:
        p1_dma_bullish: DMA在MADMA上方 = 1
        p1_dma_golden_cross: DMA上穿MADMA = 1
        p1_dma_death_cross: DMA下穿MADMA = 1
        p1_dma_strength: (DMA - MADMA) / close归一化距离
    """
    n = len(close)
    dma, madma = calculate_dma_numba(close, dma_period, madma_period)

    # P1.1 DMA多空状态
    p1_dma_bullish = (dma > madma).astype(np.float64)

    # P1.2 DMA金叉
    p1_dma_golden_cross = np.zeros(n)
    p1_dma_golden_cross[1:] = ((dma[1:] > madma[1:]) &
                                (dma[:-1] <= madma[:-1])).astype(np.float64)

    # P1.3 DMA死叉
    p1_dma_death_cross = np.zeros(n)
    p1_dma_death_cross[1:] = ((dma[1:] < madma[1:]) &
                               (dma[:-1] >= madma[:-1])).astype(np.float64)

    # P1.4 DMA强度
    p1_dma_strength = (dma - madma) / close

    return {
        'p1_dma_bullish': p1_dma_bullish,
        'p1_dma_golden_cross': p1_dma_golden_cross,
        'p1_dma_death_cross': p1_dma_death_cross,
        'p1_dma_strength': p1_dma_strength
    }


# ============================================================================
# P2: MACD背离因子（4个）
# ============================================================================

@njit
def rolling_max_numba(arr, window):
    """滚动最大值"""
    n = len(arr)
    result = np.empty(n)
    result[:] = np.nan

    for i in range(window - 1, n):
        result[i] = np.max(arr[i - window + 1:i + 1])

    return result


@njit
def rolling_min_numba(arr, window):
    """滚动最小值"""
    n = len(arr)
    result = np.empty(n)
    result[:] = np.nan

    for i in range(window - 1, n):
        result[i] = np.min(arr[i - window + 1:i + 1])

    return result


def calculate_p2_macd_divergence(close, macd_hist, lookback=20, divergence_window=5):
    """
    P2-MACD背离因子（4个）

    返回:
        p2_macd_divergence_high: 高位背离信号
        p2_macd_divergence_low: 低位背离信号
        p2_divergence_strength_high: 高位背离强度
        p2_divergence_strength_low: 低位背离强度
    """
    n = len(close)

    # 价格创新高/新低
    price_max = rolling_max_numba(close, lookback)
    price_min = rolling_min_numba(close, lookback)
    price_new_high = (close == price_max).astype(np.float64)
    price_new_low = (close == price_min).astype(np.float64)

    # MACD柱状图变化
    macd_declining = np.zeros(n)
    macd_rising = np.zeros(n)
    macd_declining[1:] = (macd_hist[1:] < macd_hist[:-1]).astype(np.float64)
    macd_rising[1:] = (macd_hist[1:] > macd_hist[:-1]).astype(np.float64)

    # P2.1 高位背离
    p2_macd_divergence_high = ((price_new_high == 1.0) & (macd_declining == 1.0)).astype(np.float64)

    # P2.2 低位背离
    p2_macd_divergence_low = ((price_new_low == 1.0) & (macd_rising == 1.0)).astype(np.float64)

    # P2.3 高位背离强度
    price_gain = np.zeros(n)
    macd_decline = np.zeros(n)
    price_gain[divergence_window:] = ((close[divergence_window:] - close[:-divergence_window]) /
                                       close[:-divergence_window])
    macd_decline[divergence_window:] = ((macd_hist[divergence_window:] - macd_hist[:-divergence_window]) /
                                         (np.abs(macd_hist[:-divergence_window]) + 1e-6))
    p2_divergence_strength_high = price_gain - macd_decline

    # P2.4 低位背离强度
    price_loss = price_gain.copy()
    macd_rise = macd_decline.copy()
    p2_divergence_strength_low = macd_rise - price_loss

    return {
        'p2_macd_divergence_high': p2_macd_divergence_high,
        'p2_macd_divergence_low': p2_macd_divergence_low,
        'p2_divergence_strength_high': p2_divergence_strength_high,
        'p2_divergence_strength_low': p2_divergence_strength_low
    }


# ============================================================================
# P3: DKX趋势因子（3个）
# ============================================================================

@njit
def calculate_dkx_numba(high, low, close, period=10):
    """计算DKX和MADKX"""
    n = len(close)
    dkx = np.empty(n)
    madkx = np.empty(n)
    dkx[:] = np.nan
    madkx[:] = np.nan

    # DKX = (3*C + H + L + O) / 6的移动平均
    # 简化为 (2*C + H + L) / 4
    typical_price = (2 * close + high + low) / 4.0

    for i in range(period - 1, n):
        dkx[i] = np.mean(typical_price[i - period + 1:i + 1])

    # MADKX = MA(DKX, period)
    for i in range(2 * period - 2, n):
        madkx[i] = np.mean(dkx[i - period + 1:i + 1])

    return dkx, madkx


def calculate_p3_dkx_trend(high, low, close, dkx_period=10, madkx_period=50):
    """
    P3-DKX趋势因子（3个）

    返回:
        p3_dkx_bullish: DKX在MADKX上方 = 1
        p3_dkx_golden_cross: DKX上穿MADKX = 1
        p3_dkx_death_cross: DKX下穿MADKX = 1
    """
    n = len(close)
    dkx, madkx = calculate_dkx_numba(high, low, close, dkx_period)

    # P3.1 DKX多空状态
    p3_dkx_bullish = (dkx > madkx).astype(np.float64)

    # P3.2 DKX金叉
    p3_dkx_golden_cross = np.zeros(n)
    p3_dkx_golden_cross[1:] = ((dkx[1:] > madkx[1:]) &
                                (dkx[:-1] <= madkx[:-1])).astype(np.float64)

    # P3.3 DKX死叉
    p3_dkx_death_cross = np.zeros(n)
    p3_dkx_death_cross[1:] = ((dkx[1:] < madkx[1:]) &
                               (dkx[:-1] >= madkx[:-1])).astype(np.float64)

    return {
        'p3_dkx_bullish': p3_dkx_bullish,
        'p3_dkx_golden_cross': p3_dkx_golden_cross,
        'p3_dkx_death_cross': p3_dkx_death_cross
    }


# ============================================================================
# P4: sKDJ极值因子（4个）
# ============================================================================

@njit
def calculate_kdj_numba(high, low, close, kperiod=9, dperiod=3):
    """计算KDJ指标"""
    n = len(close)
    k = np.empty(n)
    d = np.empty(n)
    k[:] = 50.0  # 初始值
    d[:] = 50.0

    for i in range(kperiod - 1, n):
        highest = np.max(high[i - kperiod + 1:i + 1])
        lowest = np.min(low[i - kperiod + 1:i + 1])

        if highest != lowest:
            rsv = 100.0 * (close[i] - lowest) / (highest - lowest)
        else:
            rsv = 50.0

        k[i] = (2.0 / 3.0) * k[i - 1] + (1.0 / 3.0) * rsv
        d[i] = (2.0 / 3.0) * d[i - 1] + (1.0 / 3.0) * k[i]

    return k, d


def calculate_p4_skdj_extreme(high, low, close, kperiod=9, dperiod=3,
                              overbought=80, oversold=20):
    """
    P4-sKDJ极值因子（4个）

    返回:
        p4_skdj_k_overbought: K > 80
        p4_skdj_k_oversold: K < 20
        p4_skdj_d_overbought: D > 80
        p4_skdj_d_oversold: D < 20
    """
    k, d = calculate_kdj_numba(high, low, close, kperiod, dperiod)

    return {
        'p4_skdj_k_overbought': (k > overbought).astype(np.float64),
        'p4_skdj_k_oversold': (k < oversold).astype(np.float64),
        'p4_skdj_d_overbought': (d > overbought).astype(np.float64),
        'p4_skdj_d_oversold': (d < oversold).astype(np.float64)
    }


# ============================================================================
# P5: KDJ金叉死叉因子（4个）
# ============================================================================

def calculate_p5_kdj_cross(high, low, close, kperiod=9, dperiod=3):
    """
    P5-KDJ金叉死叉因子（4个）

    返回:
        p5_kdj_golden_cross: K上穿D
        p5_kdj_death_cross: K下穿D
        p5_kdj_golden_cross_low: K上穿D且K<20（低位金叉）
        p5_kdj_death_cross_high: K下穿D且K>80（高位死叉）
    """
    n = len(close)
    k, d = calculate_kdj_numba(high, low, close, kperiod, dperiod)

    # P5.1 普通金叉
    p5_kdj_golden_cross = np.zeros(n)
    p5_kdj_golden_cross[1:] = ((k[1:] > d[1:]) & (k[:-1] <= d[:-1])).astype(np.float64)

    # P5.2 普通死叉
    p5_kdj_death_cross = np.zeros(n)
    p5_kdj_death_cross[1:] = ((k[1:] < d[1:]) & (k[:-1] >= d[:-1])).astype(np.float64)

    # P5.3 低位金叉
    p5_kdj_golden_cross_low = p5_kdj_golden_cross * (k < 20).astype(np.float64)

    # P5.4 高位死叉
    p5_kdj_death_cross_high = p5_kdj_death_cross * (k > 80).astype(np.float64)

    return {
        'p5_kdj_golden_cross': p5_kdj_golden_cross,
        'p5_kdj_death_cross': p5_kdj_death_cross,
        'p5_kdj_golden_cross_low': p5_kdj_golden_cross_low,
        'p5_kdj_death_cross_high': p5_kdj_death_cross_high
    }


# ============================================================================
# P6: CCI极值因子（4个）
# ============================================================================

@njit
def calculate_cci_numba(high, low, close, period=14):
    """计算CCI指标"""
    n = len(close)
    cci = np.empty(n)
    cci[:] = np.nan

    typical_price = (high + low + close) / 3.0

    for i in range(period - 1, n):
        tp_mean = np.mean(typical_price[i - period + 1:i + 1])
        mean_deviation = np.mean(np.abs(typical_price[i - period + 1:i + 1] - tp_mean))

        if mean_deviation != 0:
            cci[i] = (typical_price[i] - tp_mean) / (0.015 * mean_deviation)
        else:
            cci[i] = 0.0

    return cci


def calculate_p6_cci_extreme(high, low, close, period=14,
                             extreme_high=200, extreme_low=-200):
    """
    P6-CCI极值因子（4个）

    返回:
        p6_cci_extreme_high: CCI > 200
        p6_cci_extreme_low: CCI < -200
        p6_cci_reversal_from_high: CCI从>200回落
        p6_cci_reversal_from_low: CCI从<-200回升
    """
    n = len(close)
    cci = calculate_cci_numba(high, low, close, period)

    # P6.1 CCI极端高值
    p6_cci_extreme_high = (cci > extreme_high).astype(np.float64)

    # P6.2 CCI极端低值
    p6_cci_extreme_low = (cci < extreme_low).astype(np.float64)

    # P6.3 CCI从高位反转
    p6_cci_reversal_from_high = np.zeros(n)
    p6_cci_reversal_from_high[1:] = ((cci[:-1] > extreme_high) &
                                      (cci[1:] <= extreme_high)).astype(np.float64)

    # P6.4 CCI从低位反转
    p6_cci_reversal_from_low = np.zeros(n)
    p6_cci_reversal_from_low[1:] = ((cci[:-1] < extreme_low) &
                                     (cci[1:] >= extreme_low)).astype(np.float64)

    return {
        'p6_cci_extreme_high': p6_cci_extreme_high,
        'p6_cci_extreme_low': p6_cci_extreme_low,
        'p6_cci_reversal_from_high': p6_cci_reversal_from_high,
        'p6_cci_reversal_from_low': p6_cci_reversal_from_low
    }


# ============================================================================
# P7: SAR转向因子（4个）
# ============================================================================

@njit
def calculate_sar_numba(high, low, close, acceleration=0.02, maximum=0.2):
    """计算SAR指标"""
    n = len(close)
    sar = np.empty(n)
    sar[:] = np.nan

    if n < 2:
        return sar

    # 初始化
    sar[0] = low[0]
    af = acceleration
    ep = high[0]
    trend = 1  # 1=上升, -1=下降

    for i in range(1, n):
        # 更新SAR
        sar[i] = sar[i - 1] + af * (ep - sar[i - 1])

        # 检查转向
        if trend == 1:  # 上升趋势
            if low[i] < sar[i]:
                # 转为下降
                trend = -1
                sar[i] = ep
                ep = low[i]
                af = acceleration
            else:
                if high[i] > ep:
                    ep = high[i]
                    af = min(af + acceleration, maximum)
        else:  # 下降趋势
            if high[i] > sar[i]:
                # 转为上升
                trend = 1
                sar[i] = ep
                ep = high[i]
                af = acceleration
            else:
                if low[i] < ep:
                    ep = low[i]
                    af = min(af + acceleration, maximum)

    return sar


def calculate_p7_sar_reversal(high, low, close, acceleration=0.02, maximum=0.2):
    """
    P7-SAR转向因子（4个）

    返回:
        p7_sar_bullish: SAR在价格下方（多头）
        p7_sar_reversal_up: SAR从上方转到下方（转多）
        p7_sar_reversal_down: SAR从下方转到上方（转空）
        p7_sar_distance: (close - sar) / close归一化距离
    """
    n = len(close)
    sar = calculate_sar_numba(high, low, close, acceleration, maximum)

    # P7.1 SAR多空状态
    p7_sar_bullish = (close > sar).astype(np.float64)

    # P7.2 SAR转多信号
    p7_sar_reversal_up = np.zeros(n)
    p7_sar_reversal_up[1:] = ((close[1:] > sar[1:]) &
                               (close[:-1] <= sar[:-1])).astype(np.float64)

    # P7.3 SAR转空信号
    p7_sar_reversal_down = np.zeros(n)
    p7_sar_reversal_down[1:] = ((close[1:] < sar[1:]) &
                                 (close[:-1] >= sar[:-1])).astype(np.float64)

    # P7.4 SAR距离
    p7_sar_distance = (close - sar) / close

    return {
        'p7_sar_bullish': p7_sar_bullish,
        'p7_sar_reversal_up': p7_sar_reversal_up,
        'p7_sar_reversal_down': p7_sar_reversal_down,
        'p7_sar_distance': p7_sar_distance
    }


# ============================================================================
# P8: 信号组合因子（5个）
# ============================================================================

@njit
def calculate_rsi_numba(close, period=14):
    """计算RSI"""
    n = len(close)
    rsi = np.empty(n)
    rsi[:] = 50.0

    gains = np.zeros(n)
    losses = np.zeros(n)

    for i in range(1, n):
        delta = close[i] - close[i - 1]
        if delta > 0:
            gains[i] = delta
        else:
            losses[i] = -delta

    for i in range(period, n):
        avg_gain = np.mean(gains[i - period + 1:i + 1])
        avg_loss = np.mean(losses[i - period + 1:i + 1])

        if avg_loss != 0:
            rs = avg_gain / avg_loss
            rsi[i] = 100.0 - (100.0 / (1.0 + rs))
        else:
            rsi[i] = 100.0 if avg_gain > 0 else 50.0

    return rsi


def calculate_p8_signal_combination(high, low, close, rsi_period=14,
                                    macd_hist=None, kdj_k=None):
    """
    P8-信号组合因子（5个）

    参数:
        macd_hist: MACD柱状图（如果为None则计算）
        kdj_k: KDJ的K值（如果为None则计算）

    返回:
        p8_triple_overbought: RSI>70 & MACD>0 & KDJ>80 三重超买
        p8_triple_oversold: RSI<30 & MACD<0 & KDJ<20 三重超卖
        p8_bullish_consensus: 三个指标均看多
        p8_bearish_consensus: 三个指标均看空
        p8_signal_strength: 信号强度（-3到+3）
    """
    n = len(close)

    # 计算RSI
    rsi = calculate_rsi_numba(close, rsi_period)

    # 如果未提供MACD，简单计算
    if macd_hist is None:
        ema12 = pd.Series(close).ewm(span=12).mean().values
        ema26 = pd.Series(close).ewm(span=26).mean().values
        macd = ema12 - ema26
        signal = pd.Series(macd).ewm(span=9).mean().values
        macd_hist = macd - signal

    # 如果未提供KDJ，计算K值
    if kdj_k is None:
        kdj_k, _ = calculate_kdj_numba(high, low, close)

    # P8.1 三重超买
    p8_triple_overbought = ((rsi > 70) & (macd_hist > 0) & (kdj_k > 80)).astype(np.float64)

    # P8.2 三重超卖
    p8_triple_oversold = ((rsi < 30) & (macd_hist < 0) & (kdj_k < 20)).astype(np.float64)

    # P8.3 多头共振
    rsi_bullish = (rsi > 50)
    macd_bullish = (macd_hist > 0)
    kdj_bullish = (kdj_k > 50)
    p8_bullish_consensus = (rsi_bullish & macd_bullish & kdj_bullish).astype(np.float64)

    # P8.4 空头共振
    rsi_bearish = (rsi < 50)
    macd_bearish = (macd_hist < 0)
    kdj_bearish = (kdj_k < 50)
    p8_bearish_consensus = (rsi_bearish & macd_bearish & kdj_bearish).astype(np.float64)

    # P8.5 信号强度（-3到+3）
    p8_signal_strength = (rsi_bullish.astype(int) - rsi_bearish.astype(int) +
                          macd_bullish.astype(int) - macd_bearish.astype(int) +
                          kdj_bullish.astype(int) - kdj_bearish.astype(int)).astype(np.float64)

    return {
        'p8_triple_overbought': p8_triple_overbought,
        'p8_triple_oversold': p8_triple_oversold,
        'p8_bullish_consensus': p8_bullish_consensus,
        'p8_bearish_consensus': p8_bearish_consensus,
        'p8_signal_strength': p8_signal_strength
    }


# ============================================================================
# P10-P11: 强制信号组合因子（2个）- v2.0.1新增
# ============================================================================

def calculate_p10_p11_signal_combo(high, low, close):
    """
    P10-P11-强制信号组合因子（2个）

    返回:
        p10_long_signal_combo: DKX金叉 AND sKDJ的K>80
        p11_short_signal_combo: DKX死叉 AND sKDJ的K<20
    """
    n = len(close)

    # 计算DKX
    dkx, madkx = calculate_dkx_numba(high, low, close)

    # 计算KDJ
    k, d = calculate_kdj_numba(high, low, close)

    # P10: 做多信号组合（DKX金叉 AND KDJ>80）
    dkx_golden_cross = np.zeros(n)
    dkx_golden_cross[1:] = ((dkx[1:] > madkx[1:]) &
                             (dkx[:-1] <= madkx[:-1])).astype(np.float64)

    p10_long_signal_combo = (dkx_golden_cross * (k > 80).astype(np.float64))

    # P11: 做空信号组合（DKX死叉 AND KDJ<20）
    dkx_death_cross = np.zeros(n)
    dkx_death_cross[1:] = ((dkx[1:] < madkx[1:]) &
                            (dkx[:-1] >= madkx[:-1])).astype(np.float64)

    p11_short_signal_combo = (dkx_death_cross * (k < 20).astype(np.float64))

    return {
        'p10_long_signal_combo': p10_long_signal_combo,
        'p11_short_signal_combo': p11_short_signal_combo
    }


# ============================================================================
# 主计算函数
# ============================================================================

def calculate_all_p0_factors(df):
    """
    计算所有P0优先因子（34个）

    参数:
        df: DataFrame with columns ['open', 'high', 'low', 'close', 'volume']

    返回:
        DataFrame with 34 P0 factor columns
    """
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values

    results = {}

    # P1: DMA趋势因子（4个）
    p1 = calculate_p1_dma_trend(close)
    results.update(p1)

    # P2: MACD背离因子（4个） - 需要先计算MACD
    ema12 = pd.Series(close).ewm(span=12).mean().values
    ema26 = pd.Series(close).ewm(span=26).mean().values
    macd = ema12 - ema26
    signal = pd.Series(macd).ewm(span=9).mean().values
    macd_hist = macd - signal
    p2 = calculate_p2_macd_divergence(close, macd_hist)
    results.update(p2)

    # P3: DKX趋势因子（3个）
    p3 = calculate_p3_dkx_trend(high, low, close)
    results.update(p3)

    # P4: sKDJ极值因子（4个）
    p4 = calculate_p4_skdj_extreme(high, low, close)
    results.update(p4)

    # P5: KDJ金叉死叉因子（4个）
    p5 = calculate_p5_kdj_cross(high, low, close)
    results.update(p5)

    # P6: CCI极值因子（4个）
    p6 = calculate_p6_cci_extreme(high, low, close)
    results.update(p6)

    # P7: SAR转向因子（4个）
    p7 = calculate_p7_sar_reversal(high, low, close)
    results.update(p7)

    # P8: 信号组合因子（5个）
    kdj_k, _ = calculate_kdj_numba(high, low, close)
    p8 = calculate_p8_signal_combination(high, low, close, macd_hist=macd_hist, kdj_k=kdj_k)
    results.update(p8)

    # P10-P11: 强制信号组合因子（2个）
    p10_p11 = calculate_p10_p11_signal_combo(high, low, close)
    results.update(p10_p11)

    return pd.DataFrame(results, index=df.index)
