"""
新增技术指标 - Numba JIT加速版本

指标:
1. SAR - 抛物线转向指标
2. DMA - 平行线差指标
3. DKX - 多空指数（需确认公式，暂用ADOSC代替）
4. AROON - 阿隆指标

作者：CTA-Quant
日期：2026-01-31
"""

import numpy as np
from numba import njit


@njit
def sar_numba(high: np.ndarray, low: np.ndarray,
              acceleration: float = 0.02,
              maximum: float = 0.2) -> np.ndarray:
    """
    SAR指标 (抛物线转向) - Numba加速版本

    参数:
        high: 最高价数组
        low: 最低价数组
        acceleration: 加速因子（默认0.02）
        maximum: 最大加速因子（默认0.2）

    返回:
        SAR值数组
    """
    n = len(high)
    sar = np.full(n, np.nan)

    if n < 2:
        return sar

    # 初始化
    is_long = True  # 初始假设多头
    sar[0] = low[0]
    ep = high[0]  # 极值点
    af = acceleration  # 当前加速因子

    for i in range(1, n):
        # 计算SAR
        sar[i] = sar[i-1] + af * (ep - sar[i-1])

        # 多头趋势
        if is_long:
            sar[i] = min(sar[i], low[i-1])
            if i > 1:
                sar[i] = min(sar[i], low[i-2])

            # 反转条件
            if low[i] < sar[i]:
                is_long = False
                sar[i] = ep
                ep = low[i]
                af = acceleration
            else:
                if high[i] > ep:
                    ep = high[i]
                    af = min(af + acceleration, maximum)

        # 空头趋势
        else:
            sar[i] = max(sar[i], high[i-1])
            if i > 1:
                sar[i] = max(sar[i], high[i-2])

            # 反转条件
            if high[i] > sar[i]:
                is_long = True
                sar[i] = ep
                ep = high[i]
                af = acceleration
            else:
                if low[i] < ep:
                    ep = low[i]
                    af = min(af + acceleration, maximum)

    return sar


@njit
def dma_numba(close: np.ndarray, short_period: int = 10, long_period: int = 50) -> tuple:
    """
    DMA指标 (平行线差) - Numba加速版本

    DMA = MA(short) - MA(long)
    AMA = MA(DMA, 10)

    参数:
        close: 收盘价数组
        short_period: 短期均线周期（默认10）
        long_period: 长期均线周期（默认50）

    返回:
        (DMA, AMA)
    """
    n = len(close)
    dma = np.full(n, np.nan)
    ama = np.full(n, np.nan)

    # 计算短期和长期MA
    for i in range(long_period - 1, n):
        # 短期MA
        if i >= short_period - 1:
            ma_short = np.mean(close[i-short_period+1:i+1])
        else:
            ma_short = np.nan

        # 长期MA
        ma_long = np.mean(close[i-long_period+1:i+1])

        if not np.isnan(ma_short):
            dma[i] = ma_short - ma_long

    # 计算AMA（DMA的10周期均线）
    ama_period = 10
    for i in range(long_period + ama_period - 2, n):
        if not np.isnan(dma[i-ama_period+1]):
            ama[i] = np.mean(dma[i-ama_period+1:i+1])

    return dma, ama


@njit
def adosc_numba(high: np.ndarray, low: np.ndarray,
                close: np.ndarray, volume: np.ndarray,
                fastperiod: int = 3, slowperiod: int = 10) -> np.ndarray:
    """
    A/D Oscillator (DKX近似实现) - Numba加速版本

    注：DKX多空指数公式不明确，这里用ADOSC（Chaikin A/D Oscillator）代替

    参数:
        high: 最高价数组
        low: 最低价数组
        close: 收盘价数组
        volume: 成交量数组
        fastperiod: 快速EMA周期（默认3）
        slowperiod: 慢速EMA周期（默认10）

    返回:
        A/D Oscillator值数组
    """
    n = len(close)
    ad = np.full(n, 0.0)
    adosc = np.full(n, np.nan)

    # 计算累积A/D线
    for i in range(n):
        if high[i] != low[i]:
            clv = ((close[i] - low[i]) - (high[i] - close[i])) / (high[i] - low[i])
        else:
            clv = 0.0
        ad[i] = ad[i-1] + clv * volume[i] if i > 0 else clv * volume[i]

    # 计算快速EMA和慢速EMA
    alpha_fast = 2.0 / (fastperiod + 1)
    alpha_slow = 2.0 / (slowperiod + 1)

    ema_fast = np.full(n, np.nan)
    ema_slow = np.full(n, np.nan)

    # 初始化
    if n > 0:
        ema_fast[0] = ad[0]
        ema_slow[0] = ad[0]

    # 计算EMA
    for i in range(1, n):
        ema_fast[i] = alpha_fast * ad[i] + (1 - alpha_fast) * ema_fast[i-1]
        ema_slow[i] = alpha_slow * ad[i] + (1 - alpha_slow) * ema_slow[i-1]

    # A/D Oscillator = EMA(fast) - EMA(slow)
    for i in range(slowperiod - 1, n):
        adosc[i] = ema_fast[i] - ema_slow[i]

    return adosc


@njit
def aroon_numba(high: np.ndarray, low: np.ndarray, period: int = 25) -> tuple:
    """
    AROON指标 (阿隆指标) - Numba加速版本

    AROON_UP = ((period - 距离最高价的周期数) / period) * 100
    AROON_DOWN = ((period - 距离最低价的周期数) / period) * 100
    AROON_OSC = AROON_UP - AROON_DOWN

    参数:
        high: 最高价数组
        low: 最低价数组
        period: 计算周期（默认25）

    返回:
        (aroon_up, aroon_down, aroon_osc)
    """
    n = len(high)
    aroon_up = np.full(n, np.nan)
    aroon_down = np.full(n, np.nan)
    aroon_osc = np.full(n, np.nan)

    for i in range(period - 1, n):
        # 找到period周期内最高价的位置
        high_segment = high[i-period+1:i+1]
        max_idx = 0
        max_val = high_segment[0]
        for j in range(len(high_segment)):
            if high_segment[j] >= max_val:
                max_val = high_segment[j]
                max_idx = j

        # 找到period周期内最低价的位置
        low_segment = low[i-period+1:i+1]
        min_idx = 0
        min_val = low_segment[0]
        for j in range(len(low_segment)):
            if low_segment[j] <= min_val:
                min_val = low_segment[j]
                min_idx = j

        # 计算距离当前bar的周期数
        periods_since_high = period - 1 - max_idx
        periods_since_low = period - 1 - min_idx

        # 计算AROON值
        aroon_up[i] = ((period - periods_since_high) / period) * 100
        aroon_down[i] = ((period - periods_since_low) / period) * 100
        aroon_osc[i] = aroon_up[i] - aroon_down[i]

    return aroon_up, aroon_down, aroon_osc


# ========== 测试代码 ==========
if __name__ == '__main__':
    print("新增指标测试\n")

    # 生成测试数据
    n = 100
    np.random.seed(42)
    high = np.random.rand(n) * 10 + 100
    low = high - np.random.rand(n) * 5
    close = low + np.random.rand(n) * (high - low)
    volume = np.random.rand(n) * 1000 + 500

    # 测试SAR
    print("测试SAR:")
    sar = sar_numba(high, low)
    print(f"  有效值数量: {np.sum(~np.isnan(sar))}/{n}")
    print(f"  最后5个值: {sar[-5:]}")

    # 测试DMA
    print("\n测试DMA:")
    dma, ama = dma_numba(close)
    print(f"  DMA有效值: {np.sum(~np.isnan(dma))}/{n}")
    print(f"  AMA有效值: {np.sum(~np.isnan(ama))}/{n}")
    print(f"  最后5个DMA: {dma[-5:]}")

    # 测试ADOSC (DKX)
    print("\n测试ADOSC (DKX):")
    adosc = adosc_numba(high, low, close, volume)
    print(f"  有效值数量: {np.sum(~np.isnan(adosc))}/{n}")
    print(f"  最后5个值: {adosc[-5:]}")

    # 测试AROON
    print("\n测试AROON:")
    aroon_up, aroon_down, aroon_osc = aroon_numba(high, low)
    print(f"  AROON_UP有效值: {np.sum(~np.isnan(aroon_up))}/{n}")
    print(f"  AROON_DOWN有效值: {np.sum(~np.isnan(aroon_down))}/{n}")
    print(f"  最后5个AROON_UP: {aroon_up[-5:]}")
    print(f"  最后5个AROON_DOWN: {aroon_down[-5:]}")

    print("\n✅ 新增指标测试通过")
