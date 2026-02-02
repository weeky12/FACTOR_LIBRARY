"""
基于Numba的因子计算模块 - 256核并行版本

===============================================================================
三层因子计算架构（自动加载，无需手动指定）
===============================================================================

**第1层：基础TA指标**（85个/周期）
  - 使用TA-Lib/Numba计算原生技术指标
  - 一次性计算所有基础因子
  - 包括：RSI、EMA、SMA、MACD、ATR、BBANDS、STOCH、ADX、CCI、WILLR、MFI、ROC、MOM、OBV

**第2层：J/K类复合因子**（80个/周期）
  - J类（50个）：因子交叉组合、动量趋势、微观结构、多尺度特征
  - K类（30个）：市场状态识别（趋势/震荡/突破）
  - 基于第1层结果，避免重复计算

**第3层：组合因子**（待实现）
  - 多条件组合状态
  - 信号共振识别

**因子总数**：165个/周期 × 3周期 = 495个
**L类K线形态**：已移除（80个/周期），减少计算复杂度

参考文档：4-guides/factor-computation-optimization.md
===============================================================================

策略：
1. 将所有指标计算拆分成独立任务
2. 每个任务计算一个指标+一个参数组合
3. 使用Pool(256)并行执行所有任务
4. 完全释放GIL，真正的256核并行

优势：
- 从3核利用率提升到256核利用率（85倍提升）
- 因子计算从2-4分钟降到10-20秒（10-20倍加速）
"""

import numpy as np
import pandas as pd
from multiprocessing import Pool, cpu_count
from functools import partial
import time

# 导入Numba指标
from indicators_numba import (
    rsi_numba, ema_numba, sma_numba, macd_numba, atr_numba,
    bbands_numba, stoch_numba, adx_numba, plus_di_numba, minus_di_numba,
    cci_numba, willr_numba, mfi_numba, roc_numba, mom_numba, obv_numba
)

# 导入扩展因子（J/K类，L类已移除）
from indicators_numba_extended import (
    compute_j_class_factors,
    compute_k_class_factors
)


# ===================== 单个指标计算任务 =====================

def calculate_indicator_task(task_config):
    """
    计算单个指标任务

    task_config: (indicator_name, params, data_dict, suffix)
    """
    indicator_name, params, data_dict, suffix = task_config

    # 解包数据
    open_arr = data_dict['open']
    high_arr = data_dict['high']
    low_arr = data_dict['low']
    close_arr = data_dict['close']
    volume_arr = data_dict['volume']

    result = {}

    try:
        # 根据指标类型调用相应函数
        if indicator_name == 'RSI':
            period = params['period']
            rsi = rsi_numba(close_arr, period)
            result[f'rsi_{period}{suffix}'] = rsi
            result[f'rsi_{period}_overbought{suffix}'] = (rsi > 70).astype(float)
            result[f'rsi_{period}_oversold{suffix}'] = (rsi < 30).astype(float)

        elif indicator_name == 'EMA':
            period = params['period']
            ema = ema_numba(close_arr, period)
            result[f'ema_{period}{suffix}'] = ema

        elif indicator_name == 'SMA':
            period = params['period']
            sma = sma_numba(close_arr, period)
            result[f'sma_{period}{suffix}'] = sma

        elif indicator_name == 'MACD':
            fast = params.get('fast', 12)
            slow = params.get('slow', 26)
            signal_period = params.get('signal', 9)
            macd, signal, hist = macd_numba(close_arr, fast, slow, signal_period)

            result[f'macd_{fast}_{slow}_{signal_period}{suffix}'] = macd
            result[f'macd_signal_{fast}_{slow}_{signal_period}{suffix}'] = signal
            result[f'macd_hist_{fast}_{slow}_{signal_period}{suffix}'] = hist

            # 金叉死叉（向量化）
            result[f'macd_golden_cross{suffix}'] = (
                (macd > signal) & (np.roll(macd, 1) <= np.roll(signal, 1))
            ).astype(float)
            result[f'macd_death_cross{suffix}'] = (
                (macd < signal) & (np.roll(macd, 1) >= np.roll(signal, 1))
            ).astype(float)

        elif indicator_name == 'ATR':
            period = params['period']
            atr = atr_numba(high_arr, low_arr, close_arr, period)
            result[f'atr_{period}{suffix}'] = atr
            result[f'atr_{period}_pct{suffix}'] = atr / close_arr

        elif indicator_name == 'BBANDS':
            period = params.get('period', 20)
            nbdev = params.get('nbdev', 2.0)
            upper, middle, lower = bbands_numba(close_arr, period, nbdev)

            result[f'bb_upper_{period}{suffix}'] = upper
            result[f'bb_middle_{period}{suffix}'] = middle
            result[f'bb_lower_{period}{suffix}'] = lower
            result[f'bb_width_{period}{suffix}'] = (upper - lower) / middle
            result[f'bb_position_{period}{suffix}'] = (close_arr - lower) / (upper - lower)

        elif indicator_name == 'STOCH':
            fastk = params.get('fastk', 5)
            slowk = params.get('slowk', 3)
            slowd = params.get('slowd', 3)
            k, d = stoch_numba(high_arr, low_arr, close_arr, fastk, slowk, slowd)

            result[f'stoch_k_{fastk}{suffix}'] = k
            result[f'stoch_d_{fastk}{suffix}'] = d
            result[f'stoch_golden_cross{suffix}'] = (
                (k > d) & (np.roll(k, 1) <= np.roll(d, 1))
            ).astype(float)

        elif indicator_name == 'ADX':
            period = params['period']
            adx = adx_numba(high_arr, low_arr, close_arr, period)
            result[f'adx_{period}{suffix}'] = adx
            result[f'adx_{period}_strong{suffix}'] = (adx > 25).astype(float)

        elif indicator_name == 'PLUS_DI':
            period = params['period']
            plus_di = plus_di_numba(high_arr, low_arr, close_arr, period)
            result[f'plus_di_{period}{suffix}'] = plus_di

        elif indicator_name == 'MINUS_DI':
            period = params['period']
            minus_di = minus_di_numba(high_arr, low_arr, close_arr, period)
            result[f'minus_di_{period}{suffix}'] = minus_di

        elif indicator_name == 'CCI':
            period = params['period']
            cci = cci_numba(high_arr, low_arr, close_arr, period)
            result[f'cci_{period}{suffix}'] = cci
            result[f'cci_{period}_overbought{suffix}'] = (cci > 100).astype(float)
            result[f'cci_{period}_oversold{suffix}'] = (cci < -100).astype(float)

        elif indicator_name == 'WILLR':
            period = params['period']
            willr = willr_numba(high_arr, low_arr, close_arr, period)
            result[f'willr_{period}{suffix}'] = willr

        elif indicator_name == 'MFI':
            period = params['period']
            mfi = mfi_numba(high_arr, low_arr, close_arr, volume_arr, period)
            result[f'mfi_{period}{suffix}'] = mfi

        elif indicator_name == 'ROC':
            period = params['period']
            roc = roc_numba(close_arr, period)
            result[f'roc_{period}{suffix}'] = roc

        elif indicator_name == 'MOM':
            period = params['period']
            mom = mom_numba(close_arr, period)
            result[f'mom_{period}{suffix}'] = mom

        elif indicator_name == 'OBV':
            obv = obv_numba(close_arr, volume_arr)
            result[f'obv{suffix}'] = obv

        # ===================== 第2层：J/K类因子 =====================

        elif indicator_name == 'J_CLASS':
            # J类：因子交叉组合特征（50个）
            j_features = compute_j_class_factors(open_arr, high_arr, low_arr, close_arr, volume_arr)
            for i in range(50):
                result[f'j_factor_{i+1}{suffix}'] = j_features[:, i]

        elif indicator_name == 'K_CLASS':
            # K类：市场状态识别特征（30个）
            k_features = compute_k_class_factors(open_arr, high_arr, low_arr, close_arr, volume_arr)
            for i in range(30):
                result[f'k_factor_{i+1}{suffix}'] = k_features[:, i]

    except Exception as e:
        print(f"[WARN] 指标计算失败: {indicator_name}, 参数: {params}, 错误: {e}")

    return result


# ===================== 任务生成器 =====================



def print_factor_architecture():
    """打印三层因子计算架构（自动调用）"""
    print("\n" + "="*80)
    print("三层因子计算架构")
    print("="*80)
    print("第1层：基础TA指标         85个/周期  | RSI、EMA、SMA、MACD、ATR、BBANDS等")
    print("第2层：J类因子交叉组合   50个/周期  | 多均线、动量趋势、微观结构")
    print("第2层：K类市场状态识别   30个/周期  | 趋势/震荡/突破状态")
    print("-"*80)
    print("单周期总数：165个  |  总因子数：495个（165 × 3周期）")
    print("="*80 + "\n")

def generate_all_indicator_tasks(df, suffix=''):
    """
    生成所有指标计算任务（三层架构）

    ===================================================================
    三层因子计算架构（自动执行）
    ===================================================================

    **第1层：基础TA指标**
      - ~49个任务 → 85列因子
      - RSI、EMA、SMA、MACD、ATR、BBANDS、STOCH、ADX、CCI等

    **第2层：J/K类复合因子**
      - J类：1个任务 → 50列（因子交叉组合）
      - K类：1个任务 → 30列（市场状态识别）

    **总计**：~51个任务 → 165列/周期 × 3周期 = 495列

    **已移除**：L类K线形态（80列/周期）

    ===================================================================
    """
    # 准备数据字典（只传递必要数据，减少序列化开销）
    data_dict = {
        'open': df['open'].values,
        'high': df['high'].values,
        'low': df['low'].values,
        'close': df['close'].values,
        'volume': df['volume'].values
    }

    tasks = []

    # RSI系列（多个周期）
    for period in [6, 12, 14, 21, 28]:
        tasks.append(('RSI', {'period': period}, data_dict, suffix))

    # EMA系列
    for period in [5, 10, 12, 20, 26, 30, 60]:
        tasks.append(('EMA', {'period': period}, data_dict, suffix))

    # SMA系列
    for period in [5, 10, 20, 30, 60]:
        tasks.append(('SMA', {'period': period}, data_dict, suffix))

    # MACD系列（多个参数组合）
    macd_configs = [
        {'fast': 12, 'slow': 26, 'signal': 9},
        {'fast': 6, 'slow': 13, 'signal': 5},
        {'fast': 19, 'slow': 39, 'signal': 9},
    ]
    for config in macd_configs:
        tasks.append(('MACD', config, data_dict, suffix))

    # ATR系列
    for period in [7, 14, 21]:
        tasks.append(('ATR', {'period': period}, data_dict, suffix))

    # 布林带系列
    for period in [10, 20, 30]:
        for nbdev in [1.5, 2.0, 2.5]:
            tasks.append(('BBANDS', {'period': period, 'nbdev': nbdev}, data_dict, suffix))

    # STOCH系列
    stoch_configs = [
        {'fastk': 5, 'slowk': 3, 'slowd': 3},
        {'fastk': 14, 'slowk': 3, 'slowd': 3},
    ]
    for config in stoch_configs:
        tasks.append(('STOCH', config, data_dict, suffix))

    # ADX系列
    for period in [14, 20]:
        tasks.append(('ADX', {'period': period}, data_dict, suffix))
        tasks.append(('PLUS_DI', {'period': period}, data_dict, suffix))
        tasks.append(('MINUS_DI', {'period': period}, data_dict, suffix))

    # CCI系列
    for period in [14, 20]:
        tasks.append(('CCI', {'period': period}, data_dict, suffix))

    # WILLR系列
    for period in [14, 28]:
        tasks.append(('WILLR', {'period': period}, data_dict, suffix))

    # MFI系列
    for period in [14]:
        tasks.append(('MFI', {'period': period}, data_dict, suffix))

    # ROC系列
    for period in [10, 20]:
        tasks.append(('ROC', {'period': period}, data_dict, suffix))

    # MOM系列
    for period in [10]:
        tasks.append(('MOM', {'period': period}, data_dict, suffix))

    # OBV
    tasks.append(('OBV', {}, data_dict, suffix))

    # ===================== 第2层：J/K类因子任务 =====================

    # J类：因子交叉组合特征（50个因子）
    tasks.append(('J_CLASS', {}, data_dict, suffix))

    # K类：市场状态识别特征（30个因子）
    tasks.append(('K_CLASS', {}, data_dict, suffix))



    return tasks


# ===================== Numba 预热函数 =====================

_numba_warmed_up = False

def warmup_numba_functions():
    """
    预热所有 Numba JIT 函数（在主进程中编译）

    这是解决多进程卡死的关键：
    1. Numba 首次调用时会触发 JIT 编译
    2. 多进程同时编译会导致缓存文件锁竞争
    3. 在主进程预热后，子进程可直接使用编译缓存
    """
    global _numba_warmed_up

    if _numba_warmed_up:
        return

    print("  >> 预热 Numba JIT 编译（首次运行需要等待）...")

    # 创建小规模测试数据（1000条足够触发编译）
    n = 1000
    test_close = np.random.rand(n).astype(np.float64) * 100 + 3000
    test_high = test_close + np.random.rand(n).astype(np.float64) * 10
    test_low = test_close - np.random.rand(n).astype(np.float64) * 10
    test_open = test_close + (np.random.rand(n).astype(np.float64) - 0.5) * 5
    test_volume = np.random.rand(n).astype(np.float64) * 10000 + 1000

    # 预热基础指标函数
    try:
        _ = rsi_numba(test_close, 14)
        _ = ema_numba(test_close, 12)
        _ = sma_numba(test_close, 20)
        _ = macd_numba(test_close, 12, 26, 9)
        _ = atr_numba(test_high, test_low, test_close, 14)
        _ = bbands_numba(test_close, 20, 2.0)
        _ = stoch_numba(test_high, test_low, test_close, 5, 3, 3)
        _ = adx_numba(test_high, test_low, test_close, 14)
        _ = plus_di_numba(test_high, test_low, test_close, 14)
        _ = minus_di_numba(test_high, test_low, test_close, 14)
        _ = cci_numba(test_high, test_low, test_close, 14)
        _ = willr_numba(test_high, test_low, test_close, 14)
        _ = mfi_numba(test_high, test_low, test_close, test_volume, 14)
        _ = roc_numba(test_close, 10)
        _ = mom_numba(test_close, 10)
        _ = obv_numba(test_close, test_volume)
    except Exception as e:
        print(f"    [WARN] 基础指标预热警告: {e}")

    # 预热扩展因子函数（J/K类）
    try:
        _ = compute_j_class_factors(test_open, test_high, test_low, test_close, test_volume)
        _ = compute_k_class_factors(test_open, test_high, test_low, test_close, test_volume)
        # L类因子已移除，不再预热
    except Exception as e:
        print(f"    [WARN] 扩展因子预热警告: {e}")

    _numba_warmed_up = True
    print("    [OK] Numba 预热完成")


# ===================== 256核并行计算 =====================

def calculate_all_factors_256cores(df, suffix='', n_jobs=256):
    """
    使用256核并行计算所有因子

    策略：
    1. 预热 Numba JIT 编译（避免多进程编译冲突）⭐ 核心优化
    2. 生成独立指标任务
    3. 使用256进程池（符合服务器规范）
    4. 智能任务调度和负载均衡

    预期效果：
    - 服务器256核：CPU利用率 80-100%，10-20秒完成
    - 本地环境：可传入 n_jobs=8 等小值适配
    """
    # ⭐⭐⭐ 核心优化：在创建进程池之前预热 Numba
    # 这是解决卡死的关键：避免256个进程同时编译导致缓存冲突
    warmup_numba_functions()

    available_cores = cpu_count()
    print(f"  >> 使用 {n_jobs} 核并行计算因子{suffix}（系统共 {available_cores} 核）")

    # 生成所有任务
    tasks = generate_all_indicator_tasks(df, suffix)
    print(f"    任务数量: {len(tasks)}个指标")

    # 并行执行
    start_time = time.time()

    # 优化的进程池配置：
    # 1. maxtasksperchild=10: 防止内存泄漏
    # 2. chunksize=1: 任务较少时用1保证负载均衡
    with Pool(processes=n_jobs, maxtasksperchild=10) as pool:
        results = pool.map(calculate_indicator_task, tasks, chunksize=1)

    elapsed = time.time() - start_time
    print(f"    [OK] 完成: {elapsed:.1f}秒 ({len(tasks)/elapsed:.1f}个指标/秒)")

    # 合并结果
    all_features = {}
    for result_dict in results:
        if result_dict:
            all_features.update(result_dict)

    # 转换为DataFrame
    df_factors = pd.DataFrame(all_features, index=df.index)

    print(f"    生成列数: {df_factors.shape[1]}列")

    return df_factors


# ===================== 测试代码 =====================

if __name__ == '__main__':
    print("=" * 80)
    print("256核并行因子计算测试")
    print("=" * 80)

    # 生成测试数据（模拟250,941条真实数据）
    np.random.seed(42)
    n = 250000
    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"\n测试数据: {len(df):,}条")

    # 测试1：单进程（对比基准）
    print("\n" + "=" * 80)
    print("测试1: 单进程计算")
    print("=" * 80)

    start = time.time()
    df_factors_1 = calculate_all_factors_256cores(df, suffix='_test', n_jobs=1)
    time_single = time.time() - start

    print(f"\n单进程耗时: {time_single:.1f}秒")
    print(f"生成因子数: {df_factors_1.shape[1]}列")

    # 测试2：256核并行
    print("\n" + "=" * 80)
    print("测试2: 256核并行计算")
    print("=" * 80)

    start = time.time()
    df_factors_256 = calculate_all_factors_256cores(df, suffix='_test', n_jobs=256)
    time_256 = time.time() - start

    print(f"\n256核耗时: {time_256:.1f}秒")
    print(f"生成因子数: {df_factors_256.shape[1]}列")

    # 性能对比
    print("\n" + "=" * 80)
    print("性能对比")
    print("=" * 80)
    print(f"单进程: {time_single:.1f}秒")
    print(f"256核: {time_256:.1f}秒")
    print(f"加速比: {time_single / time_256:.1f}x")
    print(f"CPU利用率提升: {(time_single / time_256) * 100:.0f}%")

    print("\n[OK] 测试完成！")
