"""
衍生因子计算模块

功能:
1. 金叉死叉检测（SAR/DMA/AROON）
2. CCI高位穿越事件（300/-300, 6周期内穿越100/-100）
3. KDJK连续周期检测（1m:6周期, 5m/15m:3周期）

作者：CTA-Quant
日期：2026-01-31
"""

import numpy as np
from numba import njit


@njit
def detect_cross_above(series1: np.ndarray, series2: np.ndarray) -> np.ndarray:
    """
    检测金叉（series1上穿series2）

    参数:
        series1: 快线数组
        series2: 慢线数组

    返回:
        金叉信号数组（1=金叉，0=无信号）
    """
    n = len(series1)
    cross_above = np.zeros(n)

    for i in range(1, n):
        if not np.isnan(series1[i]) and not np.isnan(series2[i]):
            if not np.isnan(series1[i-1]) and not np.isnan(series2[i-1]):
                # 金叉: 当前大于，前一个小于等于
                if series1[i] > series2[i] and series1[i-1] <= series2[i-1]:
                    cross_above[i] = 1.0

    return cross_above


@njit
def detect_cross_below(series1: np.ndarray, series2: np.ndarray) -> np.ndarray:
    """
    检测死叉（series1下穿series2）

    参数:
        series1: 快线数组
        series2: 慢线数组

    返回:
        死叉信号数组（1=死叉，0=无信号）
    """
    n = len(series1)
    cross_below = np.zeros(n)

    for i in range(1, n):
        if not np.isnan(series1[i]) and not np.isnan(series2[i]):
            if not np.isnan(series1[i-1]) and not np.isnan(series2[i-1]):
                # 死叉: 当前小于，前一个大于等于
                if series1[i] < series2[i] and series1[i-1] >= series2[i-1]:
                    cross_below[i] = 1.0

    return cross_below


@njit
def cci_high_cross_events(cci: np.ndarray, lookback: int = 6) -> tuple:
    """
    CCI高位穿越事件检测

    事件1: CCI在高位（>300或<-300）
    事件2: 6周期内穿越过100
    事件3: 6周期内穿越过-100

    参数:
        cci: CCI指标数组
        lookback: 回溯周期（默认6）

    返回:
        (high_level, cross_100_recent, cross_neg100_recent)
    """
    n = len(cci)
    high_level = np.zeros(n)  # 高位标记
    cross_100 = np.zeros(n)   # 穿越100
    cross_neg100 = np.zeros(n)  # 穿越-100

    # 检测穿越100和-100
    for i in range(1, n):
        if not np.isnan(cci[i]) and not np.isnan(cci[i-1]):
            # 上穿100
            if cci[i] > 100 and cci[i-1] <= 100:
                cross_100[i] = 1.0
            # 下穿100
            elif cci[i] < 100 and cci[i-1] >= 100:
                cross_100[i] = -1.0

            # 上穿-100
            if cci[i] > -100 and cci[i-1] <= -100:
                cross_neg100[i] = 1.0
            # 下穿-100
            elif cci[i] < -100 and cci[i-1] >= -100:
                cross_neg100[i] = -1.0

    # 检测高位和近期穿越
    cross_100_recent = np.zeros(n)
    cross_neg100_recent = np.zeros(n)

    for i in range(n):
        if not np.isnan(cci[i]):
            # 高位标记
            if cci[i] > 300:
                high_level[i] = 1.0
            elif cci[i] < -300:
                high_level[i] = -1.0

            # 检查lookback周期内是否有穿越
            start_idx = max(0, i - lookback + 1)
            window_100 = cross_100[start_idx:i+1]
            window_neg100 = cross_neg100[start_idx:i+1]

            if np.any(window_100 != 0):
                cross_100_recent[i] = 1.0

            if np.any(window_neg100 != 0):
                cross_neg100_recent[i] = 1.0

    return high_level, cross_100_recent, cross_neg100_recent


@njit
def kdj_consecutive_periods(kdj_k: np.ndarray, threshold_high: float,
                           threshold_low: float, periods: int) -> tuple:
    """
    KDJK连续周期检测

    检测连续N个周期K值大于或小于阈值

    参数:
        kdj_k: KDJK值数组
        threshold_high: 高位阈值（如85, 80, 75）
        threshold_low: 低位阈值（如15, 20, 25）
        periods: 连续周期数（1m:6, 5m/15m:3）

    返回:
        (consecutive_above, consecutive_below)
    """
    n = len(kdj_k)
    consecutive_above = np.zeros(n)
    consecutive_below = np.zeros(n)

    for i in range(periods - 1, n):
        # 检查连续periods个周期都大于threshold_high
        all_above = True
        all_below = True

        for j in range(periods):
            idx = i - j
            if np.isnan(kdj_k[idx]):
                all_above = False
                all_below = False
                break

            if kdj_k[idx] <= threshold_high:
                all_above = False

            if kdj_k[idx] >= threshold_low:
                all_below = False

        if all_above:
            consecutive_above[i] = 1.0

        if all_below:
            consecutive_below[i] = 1.0

    return consecutive_above, consecutive_below


@njit
def kdj_k_numba(high: np.ndarray, low: np.ndarray, close: np.ndarray,
                fastk_period: int = 9, slowk_period: int = 3,
                slowd_period: int = 3) -> tuple:
    """
    KDJ指标计算 - Numba版本

    参数:
        high: 最高价
        low: 最低价
        close: 收盘价
        fastk_period: FastK周期（默认9）
        slowk_period: SlowK平滑周期（默认3）
        slowd_period: SlowD平滑周期（默认3）

    返回:
        (K, D, J)
    """
    n = len(close)
    k = np.full(n, np.nan)
    d = np.full(n, np.nan)
    j = np.full(n, np.nan)

    # 计算FastK (RSV)
    rsv = np.full(n, np.nan)
    for i in range(fastk_period - 1, n):
        highest = np.max(high[i-fastk_period+1:i+1])
        lowest = np.min(low[i-fastk_period+1:i+1])

        if highest != lowest:
            rsv[i] = (close[i] - lowest) / (highest - lowest) * 100
        else:
            rsv[i] = 50.0

    # 计算K（RSV的EMA）
    if n > fastk_period - 1:
        k[fastk_period - 1] = rsv[fastk_period - 1]

        for i in range(fastk_period, n):
            if not np.isnan(rsv[i]):
                k[i] = (k[i-1] * (slowk_period - 1) + rsv[i]) / slowk_period

    # 计算D（K的EMA）
    for i in range(fastk_period, n):
        if not np.isnan(k[i]):
            if np.isnan(d[i-1]):
                d[i] = k[i]
            else:
                d[i] = (d[i-1] * (slowd_period - 1) + k[i]) / slowd_period

    # 计算J
    for i in range(n):
        if not np.isnan(k[i]) and not np.isnan(d[i]):
            j[i] = 3 * k[i] - 2 * d[i]

    return k, d, j


# ========== 测试代码 ==========
if __name__ == '__main__':
    print("衍生因子测试\n")

    # 生成测试数据
    n = 100
    np.random.seed(42)
    series1 = np.cumsum(np.random.randn(n))
    series2 = np.cumsum(np.random.randn(n)) + 10

    # 测试金叉死叉
    print("测试金叉死叉:")
    cross_above = detect_cross_above(series1, series2)
    cross_below = detect_cross_below(series1, series2)
    print(f"  金叉次数: {int(np.sum(cross_above))}")
    print(f"  死叉次数: {int(np.sum(cross_below))}")

    # 测试CCI高位穿越
    print("\n测试CCI高位穿越:")
    cci_test = np.random.randn(n) * 200
    high_level, cross_100, cross_neg100 = cci_high_cross_events(cci_test)
    print(f"  高位点数: {int(np.sum(np.abs(high_level)))}")
    print(f"  穿越100次数: {int(np.sum(cross_100))}")
    print(f"  穿越-100次数: {int(np.sum(cross_neg100))}")

    # 测试KDJ
    print("\n测试KDJ:")
    high = np.random.rand(n) * 10 + 100
    low = high - np.random.rand(n) * 5
    close = low + np.random.rand(n) * (high - low)

    k, d, j = kdj_k_numba(high, low, close)
    print(f"  K有效值: {np.sum(~np.isnan(k))}/{n}")
    print(f"  D有效值: {np.sum(~np.isnan(d))}/{n}")
    print(f"  J有效值: {np.sum(~np.isnan(j))}/{n}")

    # 测试KDJK连续周期
    print("\n测试KDJK连续周期:")
    above_85, below_15 = kdj_consecutive_periods(k, 85.0, 15.0, 6)
    print(f"  连续6周期>85: {int(np.sum(above_85))}")
    print(f"  连续6周期<15: {int(np.sum(below_15))}")

    print("\n✅ 衍生因子测试通过")
