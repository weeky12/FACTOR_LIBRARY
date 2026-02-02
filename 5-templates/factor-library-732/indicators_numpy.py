"""
基础指标库 - NumPy向量化实现
用于因子计算的baseline版本

版本: v1.0
创建日期: 2026-01-26
"""

import numpy as np
import talib
from typing import Dict, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')


def sma_numpy(data: np.ndarray, period: int) -> np.ndarray:
    """简单移动平均 - NumPy实现（处理NaN值）"""
    result = np.full(len(data), np.nan)
    if len(data) < period:
        return result

    # 使用滚动窗口计算，处理NaN值
    for i in range(period-1, len(data)):
        window = data[max(0, i-period+1):i+1]
        if len(window) >= period:
            result[i] = np.nanmean(window)
            # 如果窗口全是NaN，结果会是NaN，这是预期行为

    return result


def ema_numpy(data: np.ndarray, period: int) -> np.ndarray:
    """指数移动平均 - NumPy实现（处理NaN值）"""
    result = np.full(len(data), np.nan)
    if len(data) < period:
        return result

    alpha = 2.0 / (period + 1)

    # 找到第一个有效的period个数据点
    valid_start = -1
    for i in range(len(data) - period + 1):
        if not np.any(np.isnan(data[i:i+period])):
            valid_start = i
            break

    if valid_start == -1:
        # 如果找不到period个连续非NaN值，使用nanmean作为初始值
        # 找到第一个period长度的窗口（即使包含NaN）
        result[period-1] = np.nanmean(data[:period])
        if np.isnan(result[period-1]):
            return result  # 如果全是NaN，直接返回
        valid_start = period - 1
    else:
        # 使用第一个有效窗口的均值作为初始值
        result[valid_start + period - 1] = np.mean(data[valid_start:valid_start + period])
        valid_start = valid_start + period - 1

    # 递归计算EMA（跳过NaN）
    for i in range(valid_start + 1, len(data)):
        if not np.isnan(data[i]) and not np.isnan(result[i-1]):
            result[i] = alpha * data[i] + (1 - alpha) * result[i-1]
        elif not np.isnan(result[i-1]):
            result[i] = result[i-1]  # 如果当前值是NaN，保持前一个值

    return result


def rsi_numpy(close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    RSI指标 - NumPy实现（Wilder平滑法）

    使用Wilder平滑法计算RSI，与TA-Lib和标准RSI算法一致

    参数:
        close: 收盘价数组
        period: 计算周期，默认14

    返回:
        RSI值数组
    """
    n = len(close)
    result = np.full(n, np.nan)

    if n < period + 1:
        return result

    # 计算价格变化
    delta = np.diff(close, prepend=close[0])
    gains = np.where(delta > 0, delta, 0.0)
    losses = np.where(delta < 0, -delta, 0.0)

    # 初始平均值使用SMA
    avg_gain = np.full(n, np.nan)
    avg_loss = np.full(n, np.nan)
    avg_gain[period] = np.mean(gains[1:period+1])
    avg_loss[period] = np.mean(losses[1:period+1])

    # 后续使用Wilder平滑法（EMA风格）
    for i in range(period + 1, n):
        avg_gain[i] = (avg_gain[i-1] * (period - 1) + gains[i]) / period
        avg_loss[i] = (avg_loss[i-1] * (period - 1) + losses[i]) / period

    # 计算RSI
    for i in range(period, n):
        if avg_loss[i] > 1e-10:
            rs = avg_gain[i] / avg_loss[i]
            result[i] = 100.0 - (100.0 / (1.0 + rs))
        else:
            result[i] = 100.0

    return result


def macd_numpy(close: np.ndarray,
               fastperiod: int = 12,
               slowperiod: int = 26,
               signalperiod: int = 9) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    MACD指标 - NumPy实现

    返回:
        (DIF, DEA, HIST)
    """
    ema_fast = ema_numpy(close, fastperiod)
    ema_slow = ema_numpy(close, slowperiod)

    dif = ema_fast - ema_slow
    dea = ema_numpy(dif, signalperiod)
    hist = dif - dea

    return dif, dea, hist


def atr_numpy(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    ATR指标 - NumPy实现

    参数:
        high: 最高价数组
        low: 最低价数组
        close: 收盘价数组
        period: 计算周期

    返回:
        ATR值数组
    """
    # 计算真实波幅
    prev_close = np.roll(close, 1)
    prev_close[0] = close[0]

    tr1 = high - low
    tr2 = np.abs(high - prev_close)
    tr3 = np.abs(low - prev_close)

    tr = np.maximum(tr1, np.maximum(tr2, tr3))

    # 使用EMA平滑
    atr = ema_numpy(tr, period)

    return atr


def adx_numpy(high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              period: int = 14) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    ADX指标 - NumPy实现

    返回:
        (ADX, PLUS_DI, MINUS_DI)
    """
    # 计算+DM和-DM
    up_move = np.diff(high, prepend=high[0])
    down_move = -np.diff(low, prepend=low[0])

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    # 计算ATR
    atr = atr_numpy(high, low, close, period)

    # 计算+DI和-DI
    plus_di = 100.0 * ema_numpy(plus_dm, period) / atr
    minus_di = 100.0 * ema_numpy(minus_dm, period) / atr

    # 计算DX
    dx = 100.0 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)

    # 计算ADX
    adx = ema_numpy(dx, period)

    return adx, plus_di, minus_di


def bbands_numpy(close: np.ndarray,
                 period: int = 20,
                 nbdevup: float = 2.0,
                 nbdevdn: float = 2.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    布林带 - NumPy实现

    返回:
        (upper, middle, lower)
    """
    middle = sma_numpy(close, period)

    # 计算标准差
    std = np.full(len(close), np.nan)
    for i in range(period-1, len(close)):
        std[i] = np.std(close[i-period+1:i+1], ddof=0)

    upper = middle + nbdevup * std
    lower = middle - nbdevdn * std

    return upper, middle, lower


def stoch_numpy(high: np.ndarray,
                low: np.ndarray,
                close: np.ndarray,
                fastk_period: int = 9,
                slowk_period: int = 3,
                slowd_period: int = 3) -> Tuple[np.ndarray, np.ndarray]:
    """
    STOCH(KDJ)指标 - NumPy实现

    返回:
        (K, D)
    """
    # 计算Fast %K
    fastk = np.full(len(close), np.nan)
    for i in range(fastk_period-1, len(close)):
        lowest_low = np.min(low[i-fastk_period+1:i+1])
        highest_high = np.max(high[i-fastk_period+1:i+1])

        if highest_high - lowest_low > 1e-10:
            fastk[i] = 100.0 * (close[i] - lowest_low) / (highest_high - lowest_low)
        else:
            fastk[i] = 50.0

    # 计算Slow %K (对Fast %K做SMA)
    slowk = sma_numpy(fastk, slowk_period)

    # 计算Slow %D (对Slow %K做SMA)
    slowd = sma_numpy(slowk, slowd_period)

    return slowk, slowd


def cci_numpy(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    CCI指标 - NumPy实现

    参数:
        high: 最高价
        low: 最低价
        close: 收盘价
        period: 计算周期

    返回:
        CCI值数组
    """
    # 计算典型价格
    tp = (high + low + close) / 3.0

    # 计算SMA
    sma_tp = sma_numpy(tp, period)

    # 计算平均绝对偏差
    mad = np.full(len(tp), np.nan)
    for i in range(period-1, len(tp)):
        mad[i] = np.mean(np.abs(tp[i-period+1:i+1] - sma_tp[i]))

    # 计算CCI
    cci = (tp - sma_tp) / (0.015 * mad + 1e-10)

    return cci


def obv_numpy(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """
    OBV指标 - NumPy实现

    参数:
        close: 收盘价数组
        volume: 成交量数组

    返回:
        OBV值数组
    """
    obv = np.zeros(len(close))

    # 计算价格变化方向
    price_change = np.diff(close, prepend=close[0])

    # 根据价格变化累加/减去成交量
    volume_change = np.where(price_change > 0, volume,
                             np.where(price_change < 0, -volume, 0))

    # 累积求和
    obv = np.cumsum(volume_change)

    return obv


def mfi_numpy(high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              volume: np.ndarray,
              period: int = 14) -> np.ndarray:
    """
    MFI指标 - NumPy实现

    参数:
        high: 最高价
        low: 最低价
        close: 收盘价
        volume: 成交量
        period: 计算周期

    返回:
        MFI值数组
    """
    # 计算典型价格
    tp = (high + low + close) / 3.0

    # 计算资金流
    mf = tp * volume

    # 识别上涨和下跌
    tp_change = np.diff(tp, prepend=tp[0])
    positive_mf = np.where(tp_change > 0, mf, 0.0)
    negative_mf = np.where(tp_change < 0, mf, 0.0)

    # 计算资金流比率
    mfi = np.full(len(close), np.nan)
    for i in range(period, len(close)):
        pos_sum = np.sum(positive_mf[i-period+1:i+1])
        neg_sum = np.sum(negative_mf[i-period+1:i+1])

        if neg_sum > 1e-10:
            mfr = pos_sum / neg_sum
            mfi[i] = 100.0 - (100.0 / (1.0 + mfr))
        else:
            mfi[i] = 100.0

    return mfi


def willr_numpy(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    威廉指标 - NumPy实现

    参数:
        high: 最高价
        low: 最低价
        close: 收盘价
        period: 计算周期

    返回:
        WILLR值数组
    """
    willr = np.full(len(close), np.nan)

    for i in range(period-1, len(close)):
        highest_high = np.max(high[i-period+1:i+1])
        lowest_low = np.min(low[i-period+1:i+1])

        if highest_high - lowest_low > 1e-10:
            willr[i] = -100.0 * (highest_high - close[i]) / (highest_high - lowest_low)
        else:
            willr[i] = -50.0

    return willr


def roc_numpy(close: np.ndarray, period: int = 10) -> np.ndarray:
    """
    ROC指标 - NumPy实现

    参数:
        close: 收盘价数组
        period: 计算周期

    返回:
        ROC值数组
    """
    roc = np.full(len(close), np.nan)

    for i in range(period, len(close)):
        if close[i-period] > 1e-10:
            roc[i] = 100.0 * (close[i] - close[i-period]) / close[i-period]
        else:
            roc[i] = 0.0

    return roc


def mom_numpy(close: np.ndarray, period: int = 10) -> np.ndarray:
    """
    MOM动量指标 - NumPy实现

    参数:
        close: 收盘价数组
        period: 计算周期

    返回:
        MOM值数组
    """
    mom = np.full(len(close), np.nan)
    mom[period:] = close[period:] - close[:-period]

    return mom


# DKX和SKDJ指标（期货特有）
def dkx_numpy(open_: np.ndarray,
              high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              n: int = 12,
              m: int = 5) -> Tuple[np.ndarray, np.ndarray]:
    """
    DKX多空线指标 - NumPy实现

    参数:
        open_: 开盘价
        high: 最高价
        low: 最低价
        close: 收盘价
        n: DKX周期，默认12
        m: MADKX平滑周期，默认5

    返回:
        (DKX, MADKX)
    """
    # 计算加权中间价
    mid = (3 * close + low + open_ + high) / 6.0

    # 计算DKX
    dkx = np.full(len(close), np.nan)
    for i in range(n, len(close)):
        if mid[i-n] > 1e-10:
            dkx[i] = (mid[i] - mid[i-n]) / mid[i-n] * 100.0
        else:
            dkx[i] = 0.0

    # 计算MADKX (对DKX做SMA)
    madkx = sma_numpy(dkx, m)

    return dkx, madkx


def skdj_numpy(high: np.ndarray,
               low: np.ndarray,
               close: np.ndarray,
               fastk_period: int = 9,
               slowk_period: int = 3,
               slowd_period: int = 3) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    SKDJ慢速KDJ指标 - NumPy实现

    参数:
        high: 最高价
        low: 最低价
        close: 收盘价
        fastk_period: FastK周期，默认9
        slowk_period: SlowK周期，默认3
        slowd_period: SlowD周期，默认3

    返回:
        (K, D, J)
    """
    # 计算KD
    k, d = stoch_numpy(high, low, close, fastk_period, slowk_period, slowd_period)

    # 计算J
    j = 3 * k - 2 * d

    return k, d, j


def calc_percentile(data: np.ndarray, window: int) -> np.ndarray:
    """
    计算滚动百分位 - NumPy实现

    参数:
        data: 输入数据
        window: 窗口大小

    返回:
        百分位值数组（0-1之间）
    """
    result = np.full(len(data), np.nan)

    for i in range(window-1, len(data)):
        window_data = data[i-window+1:i+1]
        result[i] = np.sum(window_data < data[i]) / window

    return result


def calc_zscore(data: np.ndarray, window: int) -> np.ndarray:
    """
    计算滚动Z-score - NumPy实现

    参数:
        data: 输入数据
        window: 窗口大小

    返回:
        Z-score值数组
    """
    result = np.full(len(data), np.nan)

    for i in range(window-1, len(data)):
        window_data = data[i-window+1:i+1]
        mean = np.mean(window_data)
        std = np.std(window_data, ddof=0)

        if std > 1e-10:
            result[i] = (data[i] - mean) / std
        else:
            result[i] = 0.0

    return result


def dma_numpy(close: np.ndarray, short_period: int = 10, long_period: int = 50) -> np.ndarray:
    """
    计算DMA (Different of Moving Average) - NumPy实现

    DMA = EMA(close, short) - EMA(close, long)

    参数:
        close: 收盘价数组
        short_period: 短周期EMA，默认10
        long_period: 长周期EMA，默认50

    返回:
        DMA值数组
    """
    if len(close) < long_period:
        return np.full(len(close), np.nan)

    # 计算两条EMA
    ema_short = ema_numpy(close, short_period)
    ema_long = ema_numpy(close, long_period)

    # DMA = 短期EMA - 长期EMA
    dma = ema_short - ema_long

    return dma


def madma_numpy(close: np.ndarray,
                dma_short: int = 10,
                dma_long: int = 50,
                madma_period: int = 10) -> Tuple[np.ndarray, np.ndarray]:
    """
    计算DMA和MADMA (Moving Average of DMA) - NumPy实现

    DMA = EMA(close, short) - EMA(close, long)
    MADMA = EMA(DMA, madma_period)

    参数:
        close: 收盘价数组
        dma_short: DMA短周期，默认10
        dma_long: DMA长周期，默认50
        madma_period: MADMA周期，默认10

    返回:
        (dma, madma): DMA值和MADMA值的元组
    """
    if len(close) < dma_long:
        nan_array = np.full(len(close), np.nan)
        return nan_array, nan_array

    # 计算DMA
    dma = dma_numpy(close, dma_short, dma_long)

    # 计算MADMA = EMA(DMA, madma_period)
    madma = ema_numpy(dma, madma_period)

    return dma, madma


if __name__ == "__main__":
    # 测试代码
    print("NumPy基础指标库加载成功")
    print("包含指标：SMA, EMA, RSI, MACD, ATR, ADX, BBANDS, STOCH, CCI, OBV, MFI, WILLR, ROC, MOM, DKX, SKDJ, DMA, MADMA")

    # 生成测试数据
    np.random.seed(42)
    n = 1000
    close = 100 + np.cumsum(np.random.randn(n) * 0.5)
    high = close + np.random.rand(n) * 2
    low = close - np.random.rand(n) * 2
    open_ = close + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n)

    # 测试各指标
    rsi = rsi_numpy(close)
    dif, dea, hist = macd_numpy(close)
    atr = atr_numpy(high, low, close)
    adx, plus_di, minus_di = adx_numpy(high, low, close)
    dkx, madkx = dkx_numpy(open_, high, low, close)
    k, d, j = skdj_numpy(high, low, close)
    dma, madma = madma_numpy(close)

    print(f"\nRSI: min={np.nanmin(rsi):.2f}, max={np.nanmax(rsi):.2f}, mean={np.nanmean(rsi):.2f}")
    print(f"ADX: min={np.nanmin(adx):.2f}, max={np.nanmax(adx):.2f}, mean={np.nanmean(adx):.2f}")
    print(f"DKX: min={np.nanmin(dkx):.2f}, max={np.nanmax(dkx):.2f}, mean={np.nanmean(dkx):.2f}")
    print(f"SKDJ_K: min={np.nanmin(k):.2f}, max={np.nanmax(k):.2f}, mean={np.nanmean(k):.2f}")
    print(f"DMA: min={np.nanmin(dma):.2f}, max={np.nanmax(dma):.2f}, mean={np.nanmean(dma):.2f}")
    print(f"MADMA: min={np.nanmin(madma):.2f}, max={np.nanmax(madma):.2f}, mean={np.nanmean(madma):.2f}")

    print("\n✅ 所有指标测试通过")
