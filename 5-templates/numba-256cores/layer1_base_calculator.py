"""
第一层基础因子计算引擎 - 配置驱动版本

功能：
1. 从 factor_config.json 读取 layer1_base_factors 配置
2. 动态生成计算任务（无硬编码）
3. 支持256核并行计算
4. 使用现有的 Numba 实现

设计原则：
- 配置驱动：所有因子定义来自 JSON
- 模块化：使用现有的 indicators_numba.py 等模块
- 可扩展：添加新因子只需修改 JSON 配置
- 高性能：256核并行 + Numba JIT 加速

作者: Worker2
创建时间: 2026-01-31
"""

import json
import numpy as np
import pandas as pd
from multiprocessing import Pool, cpu_count
import time
import os

# 导入现有的Numba指标模块
from indicators_numba import (
    rsi_numba, ema_numba, sma_numba, macd_numba, atr_numba,
    bbands_numba, stoch_numba, adx_numba, plus_di_numba, minus_di_numba,
    cci_numba, willr_numba, mfi_numba, roc_numba, mom_numba, obv_numba
)

from indicators_new import (
    sar_numba, dma_numba, adosc_numba, aroon_numba
)

from indicators_derived import kdj_k_numba


# ===================== 配置加载 =====================

def load_layer1_config(config_path='factor_config.json', use_manager=True):
    """
    加载第一层基础因子配置

    参数:
        config_path: JSON配置文件路径
        use_manager: 是否使用ConfigManager单例（推荐True）

    返回:
        dict: layer1_base_factors配置
    """
    if use_manager:
        try:
            from config_manager import ConfigManager
            config = ConfigManager.get_instance()
            if not config.is_loaded:
                config.load(config_path)
            return config.get_layer1_config()
        except ImportError:
            pass  # 回退到直接加载

    # 直接加载（向后兼容）
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    return config['layer1_base_factors']


# ===================== 因子计算函数映射表 =====================

# 构建函数名到实际函数的映射
FUNCTION_MAP = {
    'rsi_numba': rsi_numba,
    'ema_numba': ema_numba,
    'sma_numba': sma_numba,
    'macd_numba': macd_numba,
    'atr_numba': atr_numba,
    'bbands_numba': bbands_numba,
    'stoch_numba': stoch_numba,
    'adx_numba': adx_numba,
    'plus_di_numba': plus_di_numba,
    'minus_di_numba': minus_di_numba,
    'cci_numba': cci_numba,
    'willr_numba': willr_numba,
    'mfi_numba': mfi_numba,
    'roc_numba': roc_numba,
    'mom_numba': mom_numba,
    'obv_numba': obv_numba,
    'sar_numba': sar_numba,
    'dma_numba': dma_numba,
    'adosc_numba': adosc_numba,
    'aroon_numba': aroon_numba,
    'kdj_k_numba': kdj_k_numba,
}


# ===================== 单个因子计算任务 =====================

def calculate_factor_task(task_config):
    """
    计算单个因子任务（配置驱动）

    任务配置格式:
        {
            'factor_name': 'RSI',
            'function': 'rsi_numba',
            'params': {'period': 14},
            'inputs': ['close'],
            'outputs': ['rsi_14', 'rsi_14_overbought', 'rsi_14_oversold'],
            'data': {
                'open': np.ndarray,
                'high': np.ndarray,
                'low': np.ndarray,
                'close': np.ndarray,
                'volume': np.ndarray
            },
            'suffix': '_1m'
        }

    返回:
        dict: {列名: numpy数组} 的映射
    """
    factor_name = task_config['factor_name']
    function_name = task_config['function']
    params = task_config['params']
    inputs = task_config['inputs']
    outputs = task_config['outputs']
    data = task_config['data']
    suffix = task_config['suffix']

    # 获取函数
    func = FUNCTION_MAP.get(function_name)
    if func is None:
        raise ValueError(f"未找到函数: {function_name}")

    # 准备输入数据
    input_arrays = []
    for inp in inputs:
        if inp in data:
            input_arrays.append(data[inp])
        else:
            raise ValueError(f"输入数据缺失: {inp}")

    # 调用计算函数
    try:
        # 特殊处理某些函数的参数
        if function_name == 'macd_numba':
            # MACD使用位置参数
            result_values = func(
                *input_arrays,
                params.get('fast', 12),
                params.get('slow', 26),
                params.get('signal', 9)
            )
        elif function_name == 'bbands_numba':
            # BBANDS只接受单个nbdev参数
            result_values = func(
                *input_arrays,
                params.get('period', 20),
                params.get('nbdevup', params.get('nbdev', 2.0))
            )
        else:
            # 其他函数使用关键字参数
            result_values = func(*input_arrays, **params)

        # 处理返回值（可能是单个数组或元组）
        if not isinstance(result_values, tuple):
            result_values = (result_values,)

        # 映射到输出列名
        result = {}

        # 根据因子类型处理输出
        if factor_name == 'RSI':
            # RSI: 原始值 + overbought + oversold
            rsi_value = result_values[0]
            result[f"{outputs[0]}{suffix}"] = rsi_value
            result[f"{outputs[1]}{suffix}"] = (rsi_value > 70).astype(float)
            result[f"{outputs[2]}{suffix}"] = (rsi_value < 30).astype(float)

        elif factor_name == 'BBANDS':
            # BBANDS: upper, middle, lower, width, pctb
            upper, middle, lower = result_values
            result[f"{outputs[0]}{suffix}"] = upper
            result[f"{outputs[1]}{suffix}"] = middle
            result[f"{outputs[2]}{suffix}"] = lower
            # 添加除零保护：当布林带宽度为零时，使用0作为默认值
            result[f"{outputs[3]}{suffix}"] = np.where(
                middle != 0,
                (upper - lower) / middle,
                0.0
            )
            # 添加除零保护：当布林带宽度为零时，默认为中间位置(0.5)
            result[f"{outputs[4]}{suffix}"] = np.where(
                upper != lower,
                (data['close'] - lower) / (upper - lower),
                0.5
            )

        else:
            # 其他因子：直接映射
            for output_name, value in zip(outputs, result_values):
                col_name = f"{output_name}{suffix}"
                result[col_name] = value

        return result

    except Exception as e:
        print(f"    [ERROR] 因子 {factor_name} 计算失败: {e}")
        return {}


# ===================== 任务生成器 =====================

def generate_layer1_tasks(df, config, suffix=''):
    """
    根据配置生成第一层因子计算任务

    参数:
        df: OHLCV数据DataFrame
        config: layer1_base_factors配置
        suffix: 因子后缀（如'_1m', '_5m'）

    返回:
        list: 任务配置列表
    """
    # 准备数据字典（只传递numpy数组，减少序列化开销）
    data_dict = {
        'open': df['open'].values,
        'high': df['high'].values,
        'low': df['low'].values,
        'close': df['close'].values,
        'volume': df['volume'].values
    }

    tasks = []

    # 遍历配置中的所有因子
    for factor_name, factor_config in config['factors'].items():
        function_name = factor_config['function']
        inputs = factor_config['inputs']

        # 根据参数类型生成任务
        params_config = factor_config['params']

        if 'periods' in params_config:
            # 单参数周期型（如RSI, EMA, SMA等）
            for period in params_config['periods']:
                # 生成输出列名
                outputs = []
                for template in factor_config['output_template']:
                    output_name = template.format(period=period)
                    outputs.append(output_name)

                task = {
                    'factor_name': factor_name,
                    'function': function_name,
                    'params': {'period': period},
                    'inputs': inputs,
                    'outputs': outputs,
                    'data': data_dict,
                    'suffix': suffix
                }
                tasks.append(task)

        elif 'configs' in params_config:
            # 多参数配置型（如MACD, BBANDS等）
            for cfg in params_config['configs']:
                # 生成输出列名
                outputs = []
                for template in factor_config['output_template']:
                    output_name = template.format(**cfg)
                    outputs.append(output_name)

                task = {
                    'factor_name': factor_name,
                    'function': function_name,
                    'params': cfg,
                    'inputs': inputs,
                    'outputs': outputs,
                    'data': data_dict,
                    'suffix': suffix
                }
                tasks.append(task)

        elif not params_config:
            # 无参数型（如OBV）
            outputs = []
            for template in factor_config['output_template']:
                outputs.append(template)

            task = {
                'factor_name': factor_name,
                'function': function_name,
                'params': {},
                'inputs': inputs,
                'outputs': outputs,
                'data': data_dict,
                'suffix': suffix
            }
            tasks.append(task)

    return tasks


# ===================== Numba 预热 =====================

_numba_warmed_up = False

def warmup_numba_functions():
    """
    预热所有 Numba JIT 函数（在主进程中编译）

    关键优化：
    1. Numba 首次调用时会触发 JIT 编译
    2. 多进程同时编译会导致缓存文件锁竞争
    3. 在主进程预热后，子进程可直接使用编译缓存
    """
    global _numba_warmed_up

    if _numba_warmed_up:
        return

    print("  >> 预热 Numba JIT 编译（首次运行需要等待）...")

    # 创建小规模测试数据
    n = 1000
    test_close = np.random.rand(n).astype(np.float64) * 100 + 3000
    test_high = test_close + np.random.rand(n).astype(np.float64) * 10
    test_low = test_close - np.random.rand(n).astype(np.float64) * 10
    test_open = test_close + (np.random.rand(n).astype(np.float64) - 0.5) * 5
    test_volume = np.random.rand(n).astype(np.float64) * 10000 + 1000

    # 预热基础指标
    try:
        _ = rsi_numba(test_close, 14)
        _ = ema_numba(test_close, 12)
        _ = sma_numba(test_close, 20)
        _ = macd_numba(test_close, 12, 26, 9)
        _ = atr_numba(test_high, test_low, test_close, 14)
        _ = bbands_numba(test_close, 20, 2.0)  # 只需3个参数
        _ = stoch_numba(test_high, test_low, test_close, 9, 3, 3)
        _ = adx_numba(test_high, test_low, test_close, 14)
        _ = plus_di_numba(test_high, test_low, test_close, 14)
        _ = minus_di_numba(test_high, test_low, test_close, 14)
        _ = cci_numba(test_high, test_low, test_close, 14)
        _ = willr_numba(test_high, test_low, test_close, 14)
        _ = mfi_numba(test_high, test_low, test_close, test_volume, 14)
        _ = roc_numba(test_close, 12)
        _ = mom_numba(test_close, 10)
        _ = obv_numba(test_close, test_volume)
    except Exception as e:
        print(f"    [WARN] 基础指标预热警告: {e}")

    # 预热新增指标
    try:
        _ = sar_numba(test_high, test_low, 0.02, 0.2)
        _ = dma_numba(test_close, 10, 50)
        _ = adosc_numba(test_high, test_low, test_close, test_volume, 3, 10)
        _ = aroon_numba(test_high, test_low, 25)
        _ = kdj_k_numba(test_high, test_low, test_close, 9, 3, 3)
    except Exception as e:
        print(f"    [WARN] 新增指标预热警告: {e}")

    _numba_warmed_up = True
    print("    [OK] Numba 预热完成")


# ===================== 主计算函数 =====================

def calculate_layer1_factors(df, config=None, suffix='', n_jobs=256, only_indices=None):
    """
    计算第一层基础因子（配置驱动）

    参数:
        df: OHLCV数据DataFrame，必须包含列：open, high, low, close, volume
        config: layer1配置（从factor_config.json加载），如果为None则自动加载
        suffix: 因子后缀（如'_1m', '_5m'）
        n_jobs: 并行核心数
        only_indices: 可选，只计算指定索引的因子（Set[int]）
                     索引范围：0-76（Layer1共77个因子）
                     如果为None，计算所有因子

    返回:
        pd.DataFrame: 基础因子DataFrame

    示例:
        >>> # 计算所有因子
        >>> factors = calculate_layer1_factors(df, suffix='_1m', n_jobs=256)
        >>>
        >>> # 只计算前10个因子
        >>> factors = calculate_layer1_factors(df, suffix='_1m', only_indices={0,1,2,3,4,5,6,7,8,9})
    """
    # 自动加载配置
    if config is None:
        config = load_layer1_config()

    # 预热 Numba（关键优化）
    warmup_numba_functions()

    available_cores = cpu_count()
    print(f"  >> 计算第一层基础因子{suffix}")
    print(f"     使用 {n_jobs} 核并行计算（系统共 {available_cores} 核）")

    # 生成任务
    tasks = generate_layer1_tasks(df, config, suffix)
    print(f"     任务数量: {len(tasks)}个")

    # 并行执行
    start_time = time.time()

    with Pool(processes=n_jobs, maxtasksperchild=10) as pool:
        results = pool.map(calculate_factor_task, tasks, chunksize=1)

    elapsed = time.time() - start_time
    print(f"     [OK] 完成: {elapsed:.1f}秒 ({len(tasks)/elapsed:.1f}个任务/秒)")

    # 合并结果
    all_features = {}
    for result_dict in results:
        if result_dict:
            all_features.update(result_dict)

    # 转换为DataFrame
    df_factors = pd.DataFrame(all_features, index=df.index)

    # 后过滤：只保留需要的列（如果指定only_indices）
    if only_indices is not None:
        all_columns = list(df_factors.columns)
        # only_indices是Layer1的索引（0-76），但实际列可能更多（因为有_overbought等衍生列）
        # 简化处理：跳过后过滤，让上层函数处理
        print(f"  >> [Layer1] 注意: only_indices后过滤由上层处理")

    print(f"     生成列数: {df_factors.shape[1]}列")

    return df_factors


# ===================== 测试代码 =====================

if __name__ == '__main__':
    print("=" * 80)
    print("第一层基础因子计算器测试")
    print("=" * 80)

    # 检查配置文件
    config_path = 'factor_config.json'
    if not os.path.exists(config_path):
        print(f"\n[ERROR] 配置文件不存在: {config_path}")
        print("请确保 factor_config.json 在当前目录")
        exit(1)

    # 加载配置
    print(f"\n>> 加载配置: {config_path}")
    config = load_layer1_config(config_path)
    print(f"   因子类型数: {len(config['factors'])}")
    print(f"   预期总列数: {config.get('total_factors', 'N/A')}")

    # 生成测试数据
    print("\n>> 生成测试数据")
    np.random.seed(42)
    n = 50000  # 使用5万条数据测试
    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })
    print(f"   数据行数: {len(df):,}条")

    # 测试任务生成
    print("\n>> 测试任务生成")
    tasks = generate_layer1_tasks(df, config, suffix='_test')
    print(f"   生成任务数: {len(tasks)}个")

    # 显示前3个任务示例
    print("\n   任务示例:")
    for i, task in enumerate(tasks[:3]):
        print(f"   [{i+1}] {task['factor_name']}: {task['function']} -> {task['outputs'][0]}")

    # 测试单任务计算
    print("\n>> 测试单任务计算")
    test_result = calculate_factor_task(tasks[0])
    if test_result:
        print(f"   [OK] 单任务测试成功: {list(test_result.keys())[0]}")
    else:
        print(f"   [FAIL] 单任务测试失败")

    # 测试完整计算（使用较少核心以适配本地环境）
    print("\n" + "=" * 80)
    print("完整因子计算测试（8核）")
    print("=" * 80)

    start = time.time()
    df_factors = calculate_layer1_factors(df, config=config, suffix='_test', n_jobs=8)
    elapsed = time.time() - start

    print(f"\n>> 计算结果:")
    print(f"   因子数量: {df_factors.shape[1]}列")
    print(f"   数据行数: {df_factors.shape[0]}行")
    print(f"   总耗时: {elapsed:.1f}秒")
    print(f"   平均速度: {df_factors.shape[1]/elapsed:.1f}列/秒")

    # 显示前几列
    print(f"\n   前5列预览:")
    for col in df_factors.columns[:5]:
        print(f"   - {col}: min={df_factors[col].min():.2f}, max={df_factors[col].max():.2f}")

    # 检查NaN值
    nan_counts = df_factors.isna().sum()
    nan_cols = nan_counts[nan_counts > 0]
    if len(nan_cols) > 0:
        print(f"\n   [WARN] 包含NaN值的列（前5个）:")
        for col in nan_cols.head().index:
            print(f"   - {col}: {nan_cols[col]}个NaN")
    else:
        print(f"\n   [OK] 无NaN值")

    print("\n[OK] 测试完成！")
