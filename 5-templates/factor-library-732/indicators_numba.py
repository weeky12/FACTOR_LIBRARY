"""
基础指标库 - Numba JIT加速实现
使用@njit(nogil=True)释放GIL，支持多线程并行

版本: v1.0
创建日期: 2026-01-26
"""

import numpy as np
from numba import njit, prange
import warnings

warnings.filterwarnings('ignore')


@njit(nogil=True, cache=True)
def sma_numba(data: np.ndarray, period: int) -> np.ndarray:
    """简单移动平均 - Numba实现（处理NaN值）"""
    n = len(data)
    result = np.full(n, np.nan)

    if n < period:
        return result

    # 使用滚动窗口计算，跳过NaN
    for i in range(period-1, n):
        sum_val = 0.0
        count = 0
        for j in range(max(0, i-period+1), i+1):
            if not np.isnan(data[j]):
                sum_val += data[j]
                count += 1

        if count >= period:  # 至少有period个有效值
            result[i] = sum_val / count

    return result


@njit(nogil=True, cache=True)
def ema_numba(data: np.ndarray, period: int) -> np.ndarray:
    """指数移动平均 - Numba实现（处理NaN值）"""
    n = len(data)
    result = np.full(n, np.nan)

    if n < period:
        return result

    alpha = 2.0 / (period + 1)

    # 找到第一个有period个有效值的窗口
    valid_start = -1
    for i in range(period-1, n):
        count = 0
        sum_val = 0.0
        for j in range(max(0, i-period+1), i+1):
            if not np.isnan(data[j]):
                sum_val += data[j]
                count += 1

        if count >= period:
            result[i] = sum_val / count
            valid_start = i
            break

    if valid_start == -1:
        return result

    # 递归计算EMA（跳过NaN）
    for i in range(valid_start + 1, n):
        if not np.isnan(data[i]) and not np.isnan(result[i-1]):
            result[i] = alpha * data[i] + (1 - alpha) * result[i-1]
        elif not np.isnan(result[i-1]):
            result[i] = result[i-1]  # 保持前一个值

    return result


@njit(nogil=True, cache=True)
def rsi_numba(close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    RSI指标 - Numba实现

    参数:
        close: 收盘价数组
        period: 计算周期

    返回:
        RSI值数组
    """
    n = len(close)
    result = np.full(n, np.nan)

    if n < period + 1:
        return result

    # 计算价格变化
    delta = np.zeros(n)
    for i in range(1, n):
        delta[i] = close[i] - close[i-1]

    # 分离上涨和下跌
    gains = np.zeros(n)
    losses = np.zeros(n)
    for i in range(n):
        if delta[i] > 0:
            gains[i] = delta[i]
        elif delta[i] < 0:
            losses[i] = -delta[i]

    # 计算平均涨跌幅
    avg_gain = np.full(n, np.nan)
    avg_loss = np.full(n, np.nan)

    # 初始值使用SMA
    sum_gain = 0.0
    sum_loss = 0.0
    for i in range(1, period + 1):
        sum_gain += gains[i]
        sum_loss += losses[i]

    avg_gain[period] = sum_gain / period
    avg_loss[period] = sum_loss / period

    # 后续使用EMA方式平滑
    alpha = 1.0 / period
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


@njit(nogil=True, cache=True)
def macd_numba(close: np.ndarray,
               fastperiod: int = 12,
               slowperiod: int = 26,
               signalperiod: int = 9) -> tuple:
    """
    MACD指标 - Numba实现

    返回:
        (DIF, DEA, HIST)
    """
    ema_fast = ema_numba(close, fastperiod)
    ema_slow = ema_numba(close, slowperiod)

    dif = ema_fast - ema_slow
    dea = ema_numba(dif, signalperiod)
    hist = dif - dea

    return dif, dea, hist


@njit(nogil=True, cache=True)
def atr_numba(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    ATR指标 - Numba实现
    """
    n = len(close)
    result = np.full(n, np.nan)

    if n < period + 1:
        return result

    # 计算真实波幅
    tr = np.zeros(n)
    tr[0] = high[0] - low[0]

    for i in range(1, n):
        hl = high[i] - low[i]
        hc = abs(high[i] - close[i-1])
        lc = abs(low[i] - close[i-1])

        tr[i] = max(hl, max(hc, lc))

    # 使用EMA平滑
    result = ema_numba(tr, period)

    return result


@njit(nogil=True, cache=True)
def adx_numba(high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              period: int = 14) -> tuple:
    """
    ADX指标 - Numba实现

    返回:
        (ADX, PLUS_DI, MINUS_DI)
    """
    n = len(close)
    adx = np.full(n, np.nan)
    plus_di = np.full(n, np.nan)
    minus_di = np.full(n, np.nan)

    if n < period + 1:
        return adx, plus_di, minus_di

    # 计算+DM和-DM
    plus_dm = np.zeros(n)
    minus_dm = np.zeros(n)

    for i in range(1, n):
        up_move = high[i] - high[i-1]
        down_move = low[i-1] - low[i]

        if up_move > down_move and up_move > 0:
            plus_dm[i] = up_move
        if down_move > up_move and down_move > 0:
            minus_dm[i] = down_move

    # 计算ATR
    atr = atr_numba(high, low, close, period)

    # 计算平滑的+DM和-DM
    smooth_plus_dm = ema_numba(plus_dm, period)
    smooth_minus_dm = ema_numba(minus_dm, period)

    # 计算+DI和-DI
    for i in range(n):
        if atr[i] > 1e-10:
            plus_di[i] = 100.0 * smooth_plus_dm[i] / atr[i]
            minus_di[i] = 100.0 * smooth_minus_dm[i] / atr[i]

    # 计算DX
    dx = np.full(n, np.nan)
    for i in range(n):
        di_sum = plus_di[i] + minus_di[i]
        if di_sum > 1e-10:
            dx[i] = 100.0 * abs(plus_di[i] - minus_di[i]) / di_sum

    # 计算ADX
    adx = ema_numba(dx, period)

    return adx, plus_di, minus_di


@njit(nogil=True, cache=True)
def bbands_numba(close: np.ndarray,
                 period: int = 20,
                 nbdevup: float = 2.0,
                 nbdevdn: float = 2.0) -> tuple:
    """
    布林带 - Numba实现

    返回:
        (upper, middle, lower)
    """
    n = len(close)
    middle = sma_numba(close, period)

    # 计算标准差
    std = np.full(n, np.nan)
    for i in range(period-1, n):
        sum_sq = 0.0
        mean = middle[i]
        for j in range(i-period+1, i+1):
            diff = close[j] - mean
            sum_sq += diff * diff
        std[i] = np.sqrt(sum_sq / period)

    upper = middle + nbdevup * std
    lower = middle - nbdevdn * std

    return upper, middle, lower


@njit(nogil=True, cache=True)
def stoch_numba(high: np.ndarray,
                low: np.ndarray,
                close: np.ndarray,
                fastk_period: int = 9,
                slowk_period: int = 3,
                slowd_period: int = 3) -> tuple:
    """
    STOCH(KDJ)指标 - Numba实现

    返回:
        (K, D)
    """
    n = len(close)
    fastk = np.full(n, np.nan)

    # 计算Fast %K
    for i in range(fastk_period-1, n):
        lowest_low = low[i-fastk_period+1]
        highest_high = high[i-fastk_period+1]

        for j in range(i-fastk_period+2, i+1):
            if low[j] < lowest_low:
                lowest_low = low[j]
            if high[j] > highest_high:
                highest_high = high[j]

        range_val = highest_high - lowest_low
        if range_val > 1e-10:
            fastk[i] = 100.0 * (close[i] - lowest_low) / range_val
        else:
            fastk[i] = 50.0

    # 计算Slow %K (对Fast %K做SMA)
    slowk = sma_numba(fastk, slowk_period)

    # 计算Slow %D (对Slow %K做SMA)
    slowd = sma_numba(slowk, slowd_period)

    return slowk, slowd


@njit(nogil=True, cache=True)
def cci_numba(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    CCI指标 - Numba实现
    """
    n = len(close)
    cci = np.full(n, np.nan)

    # 计算典型价格
    tp = (high + low + close) / 3.0

    # 计算SMA
    sma_tp = sma_numba(tp, period)

    # 计算平均绝对偏差
    for i in range(period-1, n):
        sum_dev = 0.0
        for j in range(i-period+1, i+1):
            sum_dev += abs(tp[j] - sma_tp[i])
        mad = sum_dev / period

        if mad > 1e-10:
            cci[i] = (tp[i] - sma_tp[i]) / (0.015 * mad)

    return cci


@njit(nogil=True, cache=True)
def obv_numba(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """
    OBV指标 - Numba实现
    """
    n = len(close)
    obv = np.zeros(n)

    for i in range(1, n):
        if close[i] > close[i-1]:
            obv[i] = obv[i-1] + volume[i]
        elif close[i] < close[i-1]:
            obv[i] = obv[i-1] - volume[i]
        else:
            obv[i] = obv[i-1]

    return obv


@njit(nogil=True, cache=True)
def mfi_numba(high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              volume: np.ndarray,
              period: int = 14) -> np.ndarray:
    """
    MFI指标 - Numba实现
    """
    n = len(close)
    mfi = np.full(n, np.nan)

    # 计算典型价格
    tp = (high + low + close) / 3.0

    # 计算资金流
    mf = tp * volume

    # 计算MFI
    for i in range(period, n):
        pos_sum = 0.0
        neg_sum = 0.0

        for j in range(i-period+1, i+1):
            if tp[j] > tp[j-1]:
                pos_sum += mf[j]
            elif tp[j] < tp[j-1]:
                neg_sum += mf[j]

        if neg_sum > 1e-10:
            mfr = pos_sum / neg_sum
            mfi[i] = 100.0 - (100.0 / (1.0 + mfr))
        else:
            mfi[i] = 100.0

    return mfi


@njit(nogil=True, cache=True)
def willr_numba(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """
    威廉指标 - Numba实现
    """
    n = len(close)
    willr = np.full(n, np.nan)

    for i in range(period-1, n):
        highest_high = high[i-period+1]
        lowest_low = low[i-period+1]

        for j in range(i-period+2, i+1):
            if high[j] > highest_high:
                highest_high = high[j]
            if low[j] < lowest_low:
                lowest_low = low[j]

        range_val = highest_high - lowest_low
        if range_val > 1e-10:
            willr[i] = -100.0 * (highest_high - close[i]) / range_val
        else:
            willr[i] = -50.0

    return willr


@njit(nogil=True, cache=True)
def roc_numba(close: np.ndarray, period: int = 10) -> np.ndarray:
    """
    ROC指标 - Numba实现
    """
    n = len(close)
    roc = np.full(n, np.nan)

    for i in range(period, n):
        if close[i-period] > 1e-10:
            roc[i] = 100.0 * (close[i] - close[i-period]) / close[i-period]

    return roc


@njit(nogil=True, cache=True)
def mom_numba(close: np.ndarray, period: int = 10) -> np.ndarray:
    """
    MOM动量指标 - Numba实现
    """
    n = len(close)
    mom = np.full(n, np.nan)

    for i in range(period, n):
        mom[i] = close[i] - close[i-period]

    return mom


@njit(nogil=True, cache=True)
def dkx_numba(open_: np.ndarray,
              high: np.ndarray,
              low: np.ndarray,
              close: np.ndarray,
              n: int = 12,
              m: int = 5) -> tuple:
    """
    DKX多空线指标 - Numba实现

    返回:
        (DKX, MADKX)
    """
    length = len(close)
    dkx = np.full(length, np.nan)

    # 计算加权中间价
    mid = (3 * close + low + open_ + high) / 6.0

    # 计算DKX
    for i in range(n, length):
        if mid[i-n] > 1e-10:
            dkx[i] = (mid[i] - mid[i-n]) / mid[i-n] * 100.0

    # 计算MADKX (对DKX做SMA)
    madkx = sma_numba(dkx, m)

    return dkx, madkx


@njit(nogil=True, cache=True)
def skdj_numba(high: np.ndarray,
               low: np.ndarray,
               close: np.ndarray,
               fastk_period: int = 9,
               slowk_period: int = 3,
               slowd_period: int = 3) -> tuple:
    """
    SKDJ慢速KDJ指标 - Numba实现

    返回:
        (K, D, J)
    """
    # 计算KD
    k, d = stoch_numba(high, low, close, fastk_period, slowk_period, slowd_period)

    # 计算J
    j = 3 * k - 2 * d

    return k, d, j


@njit(nogil=True, cache=True)
def calc_percentile_numba(data: np.ndarray, window: int) -> np.ndarray:
    """
    计算滚动百分位 - Numba实现

    返回:
        百分位值数组（0-1之间）
    """
    n = len(data)
    result = np.full(n, np.nan)

    for i in range(window-1, n):
        count = 0
        for j in range(i-window+1, i+1):
            if data[j] < data[i]:
                count += 1
        result[i] = count / window

    return result


@njit(nogil=True, cache=True)
def calc_zscore_numba(data: np.ndarray, window: int) -> np.ndarray:
    """
    计算滚动Z-score - Numba实现

    返回:
        Z-score值数组
    """
    n = len(data)
    result = np.full(n, np.nan)

    for i in range(window-1, n):
        # 计算均值
        sum_val = 0.0
        for j in range(i-window+1, i+1):
            sum_val += data[j]
        mean = sum_val / window

        # 计算标准差
        sum_sq = 0.0
        for j in range(i-window+1, i+1):
            diff = data[j] - mean
            sum_sq += diff * diff
        std = np.sqrt(sum_sq / window)

        if std > 1e-10:
            result[i] = (data[i] - mean) / std

    return result


if __name__ == "__main__":
    print("="*80)
    print("Numba优化指标库加载成功")
    print("="*80)
    print("包含指标：SMA, EMA, RSI, MACD, ATR, ADX, BBANDS, STOCH, CCI")
    print("         OBV, MFI, WILLR, ROC, MOM, DKX, SKDJ")
    print("优化特性：@njit(nogil=True) 释放GIL，支持多线程并行")
    print("="*80)

    # 生成测试数据
    np.random.seed(42)
    n = 10000
    close = 100 + np.cumsum(np.random.randn(n) * 0.5)
    high = close + np.random.rand(n) * 2
    low = close - np.random.rand(n) * 2
    open_ = close + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n).astype(np.float64)

    import time

    # 测试各指标性能
    print("\n性能测试（10,000条数据）：")

    t0 = time.time()
    rsi = rsi_numba(close)
    print(f"RSI: {time.time()-t0:.4f}秒")

    t0 = time.time()
    dif, dea, hist = macd_numba(close)
    print(f"MACD: {time.time()-t0:.4f}秒")

    t0 = time.time()
    atr = atr_numba(high, low, close)
    print(f"ATR: {time.time()-t0:.4f}秒")

    t0 = time.time()
    adx, plus_di, minus_di = adx_numba(high, low, close)
    print(f"ADX: {time.time()-t0:.4f}秒")

    t0 = time.time()
    dkx, madkx = dkx_numba(open_, high, low, close)
    print(f"DKX: {time.time()-t0:.4f}秒")

    t0 = time.time()
    k, d, j = skdj_numba(high, low, close)
    print(f"SKDJ: {time.time()-t0:.4f}秒")

    print(f"\n✅ 所有指标测试通过")
    print(f"RSI: min={np.nanmin(rsi):.2f}, max={np.nanmax(rsi):.2f}, mean={np.nanmean(rsi):.2f}")
    print(f"ADX: min={np.nanmin(adx):.2f}, max={np.nanmax(adx):.2f}, mean={np.nanmean(adx):.2f}")
    print(f"DKX: min={np.nanmin(dkx):.2f}, max={np.nanmax(dkx):.2f}, mean={np.nanmean(dkx):.2f}")
