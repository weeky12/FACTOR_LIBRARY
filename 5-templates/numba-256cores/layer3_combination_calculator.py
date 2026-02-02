"""
第三层组合因子计算引擎 - 配置驱动版本

功能：
1. 从 factor_config.json 读取 layer3_combination_factors 配置
2. 依赖第一层+第二层因子进行组合计算
3. 输出116列组合因子

因子类型：
- CCI快速穿越组合 (2列)
- J类因子交叉组合特征 (50列)
- K类市场状态识别 (30列)
- P0优先因子 (34列)

设计原则：
- 配置驱动：所有因子定义来自 JSON
- 依赖验证：检查Layer1和Layer2因子是否存在
- 高性能：向量化 + Numba JIT 加速
- Layer3不使用并行（因子数少，主要是向量化操作）

作者: Worker4
创建时间: 2026-01-31
"""

import json
import numpy as np
import pandas as pd
import time
import warnings

# 导入现有的Numba扩展模块
from indicators_numba_extended import (
    compute_j_class_factors,
    compute_k_class_factors
)

# 导入P0优先因子计算器
from layer3_p0_calculator import calculate_all_p0_factors


# ===================== 配置加载 =====================

def load_layer3_config(config_path='factor_config.json', use_manager=True):
    """
    加载第三层组合因子配置

    参数:
        config_path: JSON配置文件路径
        use_manager: 是否使用ConfigManager单例（推荐True）

    返回:
        dict: layer3_combination_factors配置
    """
    if use_manager:
        try:
            from config_manager import ConfigManager
            config = ConfigManager.get_instance()
            if not config.is_loaded:
                config.load(config_path)
            return config.get_layer3_config()
        except ImportError:
            pass  # 回退到直接加载

    # 直接加载（向后兼容）
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    return config['layer3_combination_factors']


# ===================== 依赖验证 =====================

def validate_layer3_dependencies(layer1_factors, layer2_factors, depends_on, suffix=''):
    """
    验证Layer3依赖因子是否存在

    参数:
        layer1_factors: Layer1因子DataFrame
        layer2_factors: Layer2因子DataFrame
        depends_on: 依赖配置字典（如 {"layer1": ["CCI"], "layer2": ["CCI_HIGH_LEVEL"]}）
        suffix: 因子后缀（如'_1m'）

    返回:
        bool: 是否所有依赖都满足
    """
    # 检查Layer1依赖
    if 'layer1' in depends_on:
        for factor_name in depends_on['layer1']:
            pattern = f"{factor_name.lower()}"
            matching_cols = [col for col in layer1_factors.columns
                           if pattern in col.lower() and suffix in col]
            if not matching_cols:
                warnings.warn(f"Layer3缺失Layer1依赖因子: {factor_name}{suffix}")
                return False

    # 检查Layer2依赖
    if 'layer2' in depends_on:
        for factor_name in depends_on['layer2']:
            pattern = f"{factor_name.lower()}"
            matching_cols = [col for col in layer2_factors.columns
                           if pattern in col.lower() and suffix in col]
            if not matching_cols:
                warnings.warn(f"Layer3缺失Layer2依赖因子: {factor_name}{suffix}")
                return False

    return True


# ===================== CCI快速穿越组合 =====================

def calculate_cci_rapid_cross(layer2_factors, suffix=''):
    """
    计算CCI快速穿越组合信号

    逻辑：
    - 多头信号: CCI从高位(>300)快速6周期内穿越100
    - 空头信号: CCI从低位(<-300)快速6周期内穿越-100

    参数:
        layer2_factors: Layer2因子DataFrame
        suffix: 因子后缀

    返回:
        dict: {列名: numpy数组}
    """
    result = {}

    # 从Layer2提取所需因子（使用正确的列名格式：包含周期参数14）
    cci_high_level = layer2_factors.get(f'cci_high_level_14{suffix}')
    cci_cross_100_recent = layer2_factors.get(f'cci_cross_100_recent_14{suffix}')
    cci_cross_neg100_recent = layer2_factors.get(f'cci_cross_neg100_recent_14{suffix}')

    if cci_high_level is None or cci_cross_100_recent is None or cci_cross_neg100_recent is None:
        warnings.warn(f"CCI快速穿越组合缺失必要的Layer2因子{suffix}")
        n = len(layer2_factors)
        result[f'cci_rapid_cross_up{suffix}'] = np.zeros(n)
        result[f'cci_rapid_cross_down{suffix}'] = np.zeros(n)
        return result

    # 多头信号: 高位标记为1（CCI>300）且 6周期内穿越了100
    cci_rapid_cross_up = (
        (cci_high_level.values == 1.0) &
        (cci_cross_100_recent.values == 1.0)
    ).astype(float)

    # 空头信号: 高位标记为-1（CCI<-300）且 6周期内穿越了-100
    cci_rapid_cross_down = (
        (cci_high_level.values == -1.0) &
        (cci_cross_neg100_recent.values == 1.0)
    ).astype(float)

    result[f'cci_rapid_cross_up{suffix}'] = cci_rapid_cross_up
    result[f'cci_rapid_cross_down{suffix}'] = cci_rapid_cross_down

    return result


# ===================== J类因子计算 =====================

def calculate_j_class_factors(df, suffix=''):
    """
    计算J类因子交叉组合特征（50个）

    参数:
        df: OHLCV原始数据DataFrame
        suffix: 因子后缀

    返回:
        dict: {列名: numpy数组}
    """
    # 提取OHLCV数据
    open_arr = df['open'].values
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values
    volume = df['volume'].values

    # 调用Numba函数计算J类因子
    j_features = compute_j_class_factors(open_arr, high, low, close, volume)

    # 转换为字典
    result = {}
    for i in range(50):
        result[f'j{i+1}{suffix}'] = j_features[:, i]

    return result


# ===================== K类因子计算 =====================

def calculate_k_class_factors(df, suffix=''):
    """
    计算K类市场状态识别特征（30个）

    参数:
        df: OHLCV原始数据DataFrame
        suffix: 因子后缀

    返回:
        dict: {列名: numpy数组}
    """
    # 提取OHLCV数据
    open_arr = df['open'].values
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values
    volume = df['volume'].values

    # 调用Numba函数计算K类因子
    k_features = compute_k_class_factors(open_arr, high, low, close, volume)

    # 转换为字典
    result = {}
    for i in range(30):
        result[f'k{i+1}{suffix}'] = k_features[:, i]

    return result


# ===================== 主计算函数 =====================

def calculate_layer3_factors(df: pd.DataFrame,
                             layer1_factors: pd.DataFrame,
                             layer2_factors: pd.DataFrame,
                             config: dict,
                             suffix: str = '') -> pd.DataFrame:
    """
    计算第三层组合因子

    参数:
        df: OHLCV原始数据（J/K类因子需要）
        layer1_factors: 第一层因子DataFrame
        layer2_factors: 第二层因子DataFrame
        config: layer3配置（从factor_config.json加载）
        suffix: 因子后缀（如'_1m', '_5m'）

    返回:
        组合因子DataFrame（116列）
    """
    print(f"\n{'='*60}")
    print(f"第三层组合因子计算 (Layer3)")
    print(f"{'='*60}")
    print(f"数据长度: {len(df)}")
    print(f"Layer1因子: {layer1_factors.shape[1]} 列")
    print(f"Layer2因子: {layer2_factors.shape[1]} 列")
    print(f"后缀: {suffix}")

    start_time = time.time()

    all_results = {}

    # ===== 1. CCI快速穿越组合 (2列) =====
    print("\n[步骤1] 计算CCI快速穿越组合...")

    cci_config = config['factors'].get('CCI_RAPID_CROSS')
    if cci_config:
        depends_on = cci_config.get('depends_on', {})
        if validate_layer3_dependencies(layer1_factors, layer2_factors, depends_on, suffix):
            cci_results = calculate_cci_rapid_cross(layer2_factors, suffix)
            all_results.update(cci_results)
            print(f"  [OK] CCI快速穿越组合: {len(cci_results)} 列")
        else:
            print(f"  [SKIP] CCI快速穿越组合: 依赖验证失败")

    # ===== 2. J类因子 (50列) =====
    print("\n[步骤2] 计算J类因子交叉组合特征...")

    j_config = config['factors'].get('J_CLASS_FACTORS')
    if j_config:
        # J类因子直接从OHLCV计算，不需要严格验证Layer1依赖
        # 因为compute_j_class_factors内部会自行计算所需指标
        j_results = calculate_j_class_factors(df, suffix)
        all_results.update(j_results)
        print(f"  [OK] J类因子: {len(j_results)} 列")

    # ===== 3. K类因子 (30列) =====
    print("\n[步骤3] 计算K类市场状态识别特征...")

    k_config = config['factors'].get('K_CLASS_FACTORS')
    if k_config:
        # K类因子直接从OHLCV计算，不需要严格验证Layer1依赖
        # 因为compute_k_class_factors内部会自行计算所需指标
        k_results = calculate_k_class_factors(df, suffix)
        all_results.update(k_results)

    # ===== 4. P0优先因子 (34列) =====
    print("\n[步骤4] 计算P0优先因子...")

    try:
        # P0因子直接从OHLCV计算
        p0_results = calculate_all_p0_factors(df)
        # 添加后缀
        p0_results_with_suffix = {}
        for col in p0_results.columns:
            p0_results_with_suffix[f'{col}{suffix}'] = p0_results[col].values
        all_results.update(p0_results_with_suffix)
        print(f"  [OK] P0优先因子: {len(p0_results_with_suffix)} 列")
    except Exception as e:
        print(f"  [ERROR] P0因子计算失败: {e}")
        import traceback
        traceback.print_exc()

        print(f"  [OK] K类因子: {len(k_results)} 列")

    # ===== 5. 转换为DataFrame =====
    print("\n[步骤5] 合并计算结果...")
    layer3_df = pd.DataFrame(all_results, index=df.index)

    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"[OK] Layer3计算完成")
    print(f"  输出列数: {layer3_df.shape[1]}")
    print(f"  耗时: {elapsed:.2f}秒")
    print(f"{'='*60}\n")

    return layer3_df


# ===================== 主函数 =====================

def main():
    """
    测试主函数
    """
    import os

    print("="*80)
    print("第三层组合因子计算引擎测试")
    print("="*80)

    # 检查配置文件
    config_path = 'factor_config.json'
    if not os.path.exists(config_path):
        print(f"\n[ERROR] 错误: 配置文件不存在 ({config_path})")
        return

    # 加载配置
    print("\n[1] 加载配置文件...")
    config = load_layer3_config(config_path)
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

    # 生成模拟Layer2因子
    print("\n[4] 生成模拟Layer2因子...")
    from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config

    layer2_config = load_layer2_config(config_path)
    layer2_factors = calculate_layer2_factors(
        df, layer1_factors, layer2_config, suffix='_1m', consecutive_periods=6, n_jobs=4
    )
    print(f"  [OK] Layer2因子: {layer2_factors.shape[1]} 列")

    # 计算Layer3因子
    print("\n[5] 计算Layer3因子...")
    layer3_factors = calculate_layer3_factors(
        df, layer1_factors, layer2_factors, config, suffix='_1m'
    )

    # 显示结果统计
    print("\n[6] 结果统计:")
    print(f"  总列数: {layer3_factors.shape[1]}")
    print(f"  数据长度: {len(layer3_factors)}")
    print(f"\n  前10列:")
    for col in layer3_factors.columns[:10]:
        non_nan = (~layer3_factors[col].isna()).sum()
        non_zero = (layer3_factors[col] != 0).sum()
        print(f"    {col}: {non_nan}/{len(layer3_factors)} 非空, {non_zero} 非零")

    print(f"\n  CCI快速穿越组合统计:")
    if 'cci_rapid_cross_up_1m' in layer3_factors.columns:
        up_signals = (layer3_factors['cci_rapid_cross_up_1m'] == 1.0).sum()
        down_signals = (layer3_factors['cci_rapid_cross_down_1m'] == 1.0).sum()
        print(f"    多头信号数: {up_signals}")
        print(f"    空头信号数: {down_signals}")

    print(f"\n  J类因子统计 (前5个):")
    for i in range(1, 6):
        col_name = f'j{i}_1m'
        if col_name in layer3_factors.columns:
            mean_val = layer3_factors[col_name].mean()
            std_val = layer3_factors[col_name].std()
            print(f"    {col_name}: 均值={mean_val:.4f}, 标准差={std_val:.4f}")

    print(f"\n  K类因子统计 (前5个):")
    for i in range(1, 6):
        col_name = f'k{i}_1m'
        if col_name in layer3_factors.columns:
            mean_val = layer3_factors[col_name].mean()
            std_val = layer3_factors[col_name].std()
            print(f"    {col_name}: 均值={mean_val:.4f}, 标准差={std_val:.4f}")

    print("\n[SUCCESS] 测试完成")


if __name__ == '__main__':
    main()
