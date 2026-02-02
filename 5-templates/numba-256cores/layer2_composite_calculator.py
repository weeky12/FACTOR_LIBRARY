"""
第二层复合因子计算引擎 - 配置驱动版本

功能：
1. 从 factor_config.json 读取 layer2_composite_factors 配置
2. 依赖第一层因子进行复合计算
3. 支持256核并行计算
4. 输出37列复合因子

因子类型：
- DMA复合指标 (2列)
- 金叉死叉信号 (8列)
- CCI高位穿越事件 (3列)
- KDJK连续周期检测 (24列)

设计原则：
- 配置驱动：所有因子定义来自 JSON
- 依赖验证：检查Layer1因子是否存在
- 模块化：使用现有的 Numba 实现
- 高性能：向量化 + Numba JIT 加速

作者: Worker3
创建时间: 2026-01-31
"""

import json
import numpy as np
import pandas as pd
from multiprocessing import Pool, cpu_count
import time
import warnings

# 导入现有的Numba指标模块
from indicators_new import dma_numba
from indicators_derived import (
    detect_cross_above,
    detect_cross_below,
    cci_high_cross_events,
    kdj_consecutive_periods
)


# ===================== 配置加载 =====================

def load_layer2_config(config_path='factor_config.json', use_manager=True):
    """
    加载第二层复合因子配置

    参数:
        config_path: JSON配置文件路径
        use_manager: 是否使用ConfigManager单例（推荐True）

    返回:
        dict: layer2_composite_factors配置
    """
    if use_manager:
        try:
            from config_manager import ConfigManager
            config = ConfigManager.get_instance()
            if not config.is_loaded:
                config.load(config_path)
            return config.get_layer2_config()
        except ImportError:
            pass  # 回退到直接加载

    # 直接加载（向后兼容）
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    return config['layer2_composite_factors']


# ===================== 因子计算函数映射表 =====================

FUNCTION_MAP = {
    'dma_numba': dma_numba,
    'detect_cross_above': detect_cross_above,
    'detect_cross_below': detect_cross_below,
    'cci_high_cross_events': cci_high_cross_events,
    'kdj_consecutive_periods': kdj_consecutive_periods,
}


# ===================== 依赖验证 =====================

def validate_dependencies(layer1_factors, depends_on, suffix=''):
    """
    验证Layer1依赖因子是否存在

    参数:
        layer1_factors: Layer1因子DataFrame
        depends_on: 依赖配置字典（如 {"layer1": ["RSI", "EMA"]}）
        suffix: 因子后缀（如'_1m'）

    返回:
        bool: 是否所有依赖都满足
    """
    if 'layer1' in depends_on:
        for factor_name in depends_on['layer1']:
            # 检查是否有该因子的列存在
            pattern = f"{factor_name.lower()}"
            matching_cols = [col for col in layer1_factors.columns
                           if pattern in col.lower() and suffix in col]
            if not matching_cols:
                warnings.warn(f"缺失Layer1依赖因子: {factor_name}{suffix}")
                return False

    return True


# ===================== 单个因子计算任务 =====================

def calculate_composite_task(task_config):
    """
    计算单个复合因子任务（配置驱动）

    任务配置格式:
        {
            'factor_name': 'DMA',
            'factor_type': 'composite',
            'function': 'dma_numba',
            'params': {'short_period': 10, 'long_period': 50},
            'inputs': ['close'],
            'outputs': ['dma_10_50', 'dma_ama_10_50'],
            'data': {
                'close': np.ndarray,
                'layer1': dict  # Layer1因子
                'layer2': dict  # Layer2中间因子（用于DMA金叉死叉）
            },
            'suffix': '_1m'
        }

    返回:
        dict: {列名: numpy数组} 的映射
    """
    factor_name = task_config['factor_name']
    factor_type = task_config['factor_type']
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

    result = {}

    try:
        # 根据因子类型执行计算
        if factor_type == 'composite':
            # ===== DMA复合指标 =====
            if factor_name == 'DMA':
                dma, ama = func(
                    data['close'],
                    short_period=params['short_period'],
                    long_period=params['long_period']
                )
                result[f"{outputs[0]}{suffix}"] = dma
                result[f"{outputs[1]}{suffix}"] = ama

        elif factor_type == 'signal':
            # ===== 金叉死叉信号 =====
            # 获取输入序列
            input_arrays = []
            for inp in inputs:
                if inp == 'close':
                    input_arrays.append(data['close'])
                elif inp == 'sar':
                    # 从Layer1获取SAR
                    sar_col = [col for col in data['layer1'].keys()
                              if 'sar_' in col and suffix in col][0]
                    input_arrays.append(data['layer1'][sar_col])
                elif inp == 'macd':
                    # 从Layer1获取MACD
                    macd_col = [col for col in data['layer1'].keys()
                               if col.startswith('macd_') and 'signal' not in col and suffix in col][0]
                    input_arrays.append(data['layer1'][macd_col])
                elif inp == 'macd_signal':
                    # 从Layer1获取MACD Signal
                    signal_col = [col for col in data['layer1'].keys()
                                 if 'macd_signal_' in col and suffix in col][0]
                    input_arrays.append(data['layer1'][signal_col])
                elif inp == 'dma':
                    # 从Layer2获取DMA
                    dma_col = f"dma_{params.get('short_period', 10)}_{params.get('long_period', 50)}{suffix}"
                    if dma_col in data['layer2']:
                        input_arrays.append(data['layer2'][dma_col])
                    else:
                        raise ValueError(f"Layer2缺失依赖: {dma_col}")
                elif inp == 'dma_ama':
                    # 从Layer2获取DMA AMA
                    ama_col = f"dma_ama_{params.get('short_period', 10)}_{params.get('long_period', 50)}{suffix}"
                    if ama_col in data['layer2']:
                        input_arrays.append(data['layer2'][ama_col])
                    else:
                        raise ValueError(f"Layer2缺失依赖: {ama_col}")
                elif inp == 'aroon_up':
                    # 从Layer1获取AROON UP
                    aroon_up_col = [col for col in data['layer1'].keys()
                                   if 'aroon_up_' in col and suffix in col][0]
                    input_arrays.append(data['layer1'][aroon_up_col])
                elif inp == 'aroon_down':
                    # 从Layer1获取AROON DOWN
                    aroon_down_col = [col for col in data['layer1'].keys()
                                     if 'aroon_down_' in col and suffix in col][0]
                    input_arrays.append(data['layer1'][aroon_down_col])
                else:
                    # 通用处理：从Layer1获取任意因子（如ema_5, sma_10等）
                    # 直接使用输入名称加后缀查找
                    target_col = f"{inp}{suffix}"
                    if target_col in data['layer1']:
                        input_arrays.append(data['layer1'][target_col])
                    else:
                        raise ValueError(f"Layer1缺失依赖因子: {target_col}")

            # 执行交叉检测
            if len(input_arrays) == 2:
                signal = func(input_arrays[0], input_arrays[1])
                result[f"{outputs[0]}{suffix}"] = signal
            else:
                raise ValueError(f"信号检测需要2个输入序列，实际: {len(input_arrays)}")

        elif factor_type == 'derived':
            # ===== CCI高位穿越事件 =====
            if factor_name == 'CCI_HIGH_LEVEL':
                # 从Layer1获取CCI
                cci_period = params['cci_period']
                cci_col = f"cci_{cci_period}{suffix}"

                if cci_col not in data['layer1']:
                    raise ValueError(f"Layer1缺失CCI: {cci_col}")

                cci = data['layer1'][cci_col]
                lookback = params['lookback']

                high_level, cross_100, cross_neg100 = func(cci, lookback)

                result[f"{outputs[0]}{suffix}"] = high_level
                result[f"{outputs[1]}{suffix}"] = cross_100
                result[f"{outputs[2]}{suffix}"] = cross_neg100

            # ===== KDJK连续周期检测 =====
            elif 'KDJK_CONSECUTIVE' in factor_name:
                # 从Layer1获取KDJ_K
                kdj_col = f"kdj_k_9{suffix}"

                if kdj_col not in data['layer1']:
                    raise ValueError(f"Layer1缺失KDJ_K: {kdj_col}")

                kdj_k = data['layer1'][kdj_col]
                threshold_high = params['threshold_high']
                threshold_low = params['threshold_low']
                periods = params['periods']

                consecutive_above, consecutive_below = func(
                    kdj_k, threshold_high, threshold_low, periods
                )

                result[f"{outputs[0]}{suffix}"] = consecutive_above
                result[f"{outputs[1]}{suffix}"] = consecutive_below

        return result

    except Exception as e:
        print(f"    [ERROR] 复合因子 {factor_name} 计算失败: {e}")
        import traceback
        traceback.print_exc()
        return {}


# ===================== 任务生成器 =====================

def generate_layer2_tasks(df, layer1_factors, config, suffix='', consecutive_periods=6):
    """
    根据配置生成第二层因子计算任务

    参数:
        df: OHLCV数据DataFrame
        layer1_factors: 第一层因子DataFrame
        config: layer2_composite_factors配置
        suffix: 因子后缀（如'_1m', '_5m'）
        consecutive_periods: KDJK连续周期数（1m:6, 5m/15m:3）

    返回:
        list: 任务配置列表
    """
    # 准备数据字典
    data_dict = {
        'close': df['close'].values,
        'layer1': {col: layer1_factors[col].values for col in layer1_factors.columns},
        'layer2': {}  # 用于存储Layer2中间结果（如DMA）
    }

    tasks = []

    # 遍历配置中的所有因子
    for factor_name, factor_config in config['factors'].items():
        # 检查timeframe约束
        if 'timeframe' in factor_config:
            expected_timeframe = factor_config['timeframe']
            # 根据suffix判断当前时间周期
            if suffix == '_1m' and expected_timeframe != '1m':
                continue
            elif suffix == '_5m' and expected_timeframe != '5m':
                continue
            elif suffix == '_15m' and expected_timeframe != '15m':
                continue

        # 验证依赖
        depends_on = factor_config.get('depends_on', {})
        if not validate_dependencies(layer1_factors, depends_on, suffix):
            print(f"    [SKIP] {factor_name}: 依赖验证失败")
            continue

        factor_type = factor_config['type']
        function_name = factor_config['function']
        inputs = factor_config['inputs']

        # 根据参数类型生成任务
        params_config = factor_config['params']

        if 'configs' in params_config:
            # 多参数配置型（如DMA）
            for cfg in params_config['configs']:
                # 生成输出列名
                outputs = []
                for template in factor_config['output_template']:
                    output_name = template.format(**cfg)
                    outputs.append(output_name)

                task = {
                    'factor_name': factor_name,
                    'factor_type': factor_type,
                    'function': function_name,
                    'params': cfg,
                    'inputs': inputs,
                    'outputs': outputs,
                    'data': data_dict,
                    'suffix': suffix
                }
                tasks.append(task)

        elif 'signal_pairs' in params_config:
            # 信号对型（如金叉死叉）
            for pair in params_config['signal_pairs']:
                outputs = factor_config['output_template']

                task = {
                    'factor_name': factor_name,
                    'factor_type': factor_type,
                    'function': function_name,
                    'params': pair,
                    'inputs': inputs,
                    'outputs': outputs,
                    'data': data_dict,
                    'suffix': suffix
                }
                tasks.append(task)

        else:
            # 无参数型（如CCI_HIGH_LEVEL）或特殊处理
            if factor_name == 'CCI_HIGH_LEVEL':
                for cfg in params_config['configs']:
                    outputs = factor_config['output_template']

                    task = {
                        'factor_name': factor_name,
                        'factor_type': factor_type,
                        'function': function_name,
                        'params': cfg,
                        'inputs': inputs,
                        'outputs': outputs,
                        'data': data_dict,
                        'suffix': suffix
                    }
                    tasks.append(task)

            elif 'KDJK_CONSECUTIVE' in factor_name:
                # KDJK连续周期检测
                for cfg in params_config['configs']:
                    # 根据timeframe调整periods
                    if 'timeframe' in factor_config:
                        if factor_config['timeframe'] == '1m':
                            cfg['periods'] = 6
                        else:  # 5m/15m
                            cfg['periods'] = 3
                    else:
                        cfg['periods'] = consecutive_periods

                    outputs = []
                    for template in factor_config['output_template']:
                        output_name = template.format(**cfg)
                        outputs.append(output_name)

                    task = {
                        'factor_name': factor_name,
                        'factor_type': factor_type,
                        'function': function_name,
                        'params': cfg,
                        'inputs': inputs,
                        'outputs': outputs,
                        'data': data_dict,
                        'suffix': suffix
                    }
                    tasks.append(task)

    return tasks


# ===================== 并行计算入口 =====================

def calculate_layer2_factors(df: pd.DataFrame,
                             layer1_factors: pd.DataFrame,
                             config: dict,
                             suffix: str = '',
                             consecutive_periods: int = 6,
                             n_jobs: int = 256) -> pd.DataFrame:
    """
    计算第二层复合因子

    参数:
        df: OHLCV原始数据
        layer1_factors: 第一层因子DataFrame
        config: layer2配置（从factor_config.json加载）
        suffix: 因子后缀（如'_1m', '_5m'）
        consecutive_periods: KDJK连续周期数（1m:6, 5m/15m:3）
        n_jobs: 并行核心数

    返回:
        复合因子DataFrame（37列）
    """
    print(f"\n{'='*60}")
    print(f"第二层复合因子计算 (Layer2)")
    print(f"{'='*60}")
    print(f"数据长度: {len(df)}")
    print(f"Layer1因子: {layer1_factors.shape[1]} 列")
    print(f"后缀: {suffix}")
    print(f"连续周期: {consecutive_periods}")
    print(f"并行核心: {n_jobs}")

    start_time = time.time()

    # ===== 第一步：计算DMA（Layer2依赖） =====
    print("\n[步骤1] 计算DMA复合指标...")
    dma_results = {}

    dma_config = config['factors'].get('DMA')
    if dma_config:
        for cfg in dma_config['params']['configs']:
            dma, ama = dma_numba(
                df['close'].values,
                short_period=cfg['short_period'],
                long_period=cfg['long_period']
            )
            dma_results[f"dma_{cfg['short_period']}_{cfg['long_period']}{suffix}"] = dma
            dma_results[f"dma_ama_{cfg['short_period']}_{cfg['long_period']}{suffix}"] = ama

    print(f"  [OK] DMA计算完成: {len(dma_results)} 列")

    # 将DMA结果添加到data_dict中
    data_dict = {
        'close': df['close'].values,
        'layer1': {col: layer1_factors[col].values for col in layer1_factors.columns},
        'layer2': dma_results
    }

    # ===== 第二步：生成其他Layer2任务 =====
    print("\n[步骤2] 生成Layer2计算任务...")
    tasks = generate_layer2_tasks(
        df, layer1_factors, config, suffix, consecutive_periods
    )
    print(f"  [OK] 生成任务数: {len(tasks)}")

    # 更新所有任务的data字段
    for task in tasks:
        task['data'] = data_dict

    # ===== 第三步：并行计算 =====
    print(f"\n[步骤3] 并行计算 ({n_jobs}核)...")

    if n_jobs == 1 or len(tasks) == 0:
        # 单线程模式
        results = [calculate_composite_task(task) for task in tasks]
    else:
        # 多线程模式
        with Pool(processes=min(n_jobs, cpu_count())) as pool:
            results = pool.map(calculate_composite_task, tasks)

    # ===== 第四步：合并结果 =====
    print("\n[步骤4] 合并计算结果...")
    all_results = dma_results.copy()

    for result_dict in results:
        all_results.update(result_dict)

    # 转换为DataFrame
    layer2_df = pd.DataFrame(all_results, index=df.index)

    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"[OK] Layer2计算完成")
    print(f"  输出列数: {layer2_df.shape[1]}")
    print(f"  耗时: {elapsed:.2f}秒")
    print(f"{'='*60}\n")

    return layer2_df


# ===================== 主函数 =====================

def main():
    """
    测试主函数
    """
    import os

    print("="*80)
    print("第二层复合因子计算引擎测试")
    print("="*80)

    # 检查配置文件
    config_path = 'factor_config.json'
    if not os.path.exists(config_path):
        print(f"\n[ERROR] 错误: 配置文件不存在 ({config_path})")
        return

    # 加载配置
    print("\n[1] 加载配置文件...")
    config = load_layer2_config(config_path)
    print(f"  [OK] 配置加载成功")
    print(f"  配置因子数: {len(config['factors'])}")

    # 生成测试数据
    print("\n[2] 生成测试数据...")
    n = 1000
    np.random.seed(42)

    df = pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n) * 10 + 100,
        'high': np.random.rand(n) * 10 + 105,
        'low': np.random.rand(n) * 10 + 95,
        'close': np.random.rand(n) * 10 + 100,
        'volume': np.random.rand(n) * 1000 + 500
    })
    print(f"  [OK] 测试数据: {len(df)} 行")

    # 生成模拟Layer1因子
    print("\n[3] 生成模拟Layer1因子...")
    from layer1_base_calculator import calculate_layer1_factors, load_layer1_config

    layer1_config = load_layer1_config(config_path)
    layer1_factors = calculate_layer1_factors(
        df, layer1_config, suffix='_1m', n_jobs=4
    )
    print(f"  [OK] Layer1因子: {layer1_factors.shape[1]} 列")

    # 计算Layer2因子
    print("\n[4] 计算Layer2因子...")
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )

    # 显示结果统计
    print("\n[5] 结果统计:")
    print(f"  总列数: {layer2_factors.shape[1]}")
    print(f"  数据长度: {len(layer2_factors)}")
    print(f"\n  前10列:")
    for col in layer2_factors.columns[:10]:
        non_nan = (~layer2_factors[col].isna()).sum()
        non_zero = (layer2_factors[col] != 0).sum()
        print(f"    {col}: {non_nan}/{len(layer2_factors)} 非空, {non_zero} 非零")

    print("\n[SUCCESS] 测试完成")


if __name__ == '__main__':
    main()
