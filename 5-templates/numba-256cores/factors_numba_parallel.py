"""
[已废弃] 基于Numba的因子计算模块 - 256核并行版本

===============================================================================
⚠️ 此模块已废弃，请使用新的三层架构系统 ⚠️
===============================================================================

废弃日期: 2026-01-31
原因: 功能已被 factors_3layer_main.py 完全覆盖并扩展
备份位置: _deprecated/factors_numba_parallel_v1_backup.py

迁移指南:
---------
旧代码:
    from factors_numba_parallel import calculate_all_factors_256cores
    factors = calculate_all_factors_256cores(df, suffix='_1m', n_jobs=256)

新代码:
    from factors_3layer_main import calculate_all_factors_3layer
    factors = calculate_all_factors_3layer(df, n_jobs=256, multiperiod=False)

新系统优势:
- 因子数量: 165列 → 228列 (单周期)
- 多周期支持: 684列 (228×3)
- 配置驱动: factor_config.json
- P0优先因子: 32个高优先级因子

===============================================================================
"""

import warnings
import pandas as pd

# 导入新系统
from factors_3layer_main import calculate_all_factors_3layer


def calculate_all_factors_256cores(df, suffix='', n_jobs=256):
    """
    [兼容层] 使用256核并行计算所有因子

    ⚠️ 此函数已废弃，重定向到新系统 factors_3layer_main.calculate_all_factors_3layer

    参数:
        df: DataFrame，必须包含 open, high, low, close, volume 列
        suffix: 因子后缀（如 '_1m'）- 新系统中由multiperiod参数控制
        n_jobs: 并行核心数（默认256）

    返回:
        DataFrame: 因子矩阵
            - 新系统输出228列（单周期）或684列（多周期）
            - 比旧系统多63列

    迁移建议:
        直接使用 calculate_all_factors_3layer(df, n_jobs=256, multiperiod=False)
    """
    warnings.warn(
        "calculate_all_factors_256cores 已废弃，请使用 calculate_all_factors_3layer。\n"
        "迁移: from factors_3layer_main import calculate_all_factors_3layer",
        DeprecationWarning,
        stacklevel=2
    )

    # 确保数据包含datetime列（新系统需要）
    if 'datetime' not in df.columns:
        df = df.copy()
        df['datetime'] = pd.date_range('2025-01-01', periods=len(df), freq='1min')

    # 调用新系统（单周期模式）
    return calculate_all_factors_3layer(
        df,
        n_jobs=n_jobs,
        multiperiod=False,
        warmup_periods=100
    )


# 保留旧函数名以兼容导入
def print_factor_architecture():
    """打印三层因子计算架构（已迁移到新系统）"""
    print("\n" + "="*80)
    print("三层因子计算架构（新系统）")
    print("="*80)
    print("第1层：基础因子           77列  | RSI、EMA、SMA、MACD、ATR、KDJ等")
    print("第2层：复合因子           37列  | DMA、金叉死叉、CCI高位等")
    print("第3层：组合因子          114列  | J类50 + K类30 + P0优先32 + CCI穿越2")
    print("-"*80)
    print("单周期总数：228列  |  多周期总数：684列（228 × 3周期）")
    print("="*80 + "\n")


def warmup_numba_functions():
    """
    [兼容层] 预热Numba函数

    新系统中预热由各Layer计算器自动处理
    """
    warnings.warn(
        "warmup_numba_functions 已废弃，新系统自动处理Numba预热",
        DeprecationWarning,
        stacklevel=2
    )
    pass


def generate_all_indicator_tasks(df, suffix=''):
    """
    [已废弃] 生成指标任务列表

    新系统使用配置驱动，无需手动生成任务
    """
    warnings.warn(
        "generate_all_indicator_tasks 已废弃，新系统使用配置驱动",
        DeprecationWarning,
        stacklevel=2
    )
    return []


# 测试代码
if __name__ == '__main__':
    print("="*80)
    print("⚠️ factors_numba_parallel.py 已废弃")
    print("="*80)
    print("\n请使用新系统:")
    print("  from factors_3layer_main import calculate_all_factors_3layer")
    print("  factors = calculate_all_factors_3layer(df, n_jobs=256)")
    print("\n新系统优势:")
    print("  - 228列单周期 / 684列多周期")
    print("  - P0优先因子（32个）")
    print("  - 配置驱动（factor_config.json）")
    print("="*80)

    # 演示兼容层
    print("\n[演示] 兼容层调用:")
    import numpy as np

    df_test = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=500, freq='1min'),
        'open': np.random.rand(500) * 10 + 100,
        'high': np.random.rand(500) * 10 + 105,
        'low': np.random.rand(500) * 10 + 95,
        'close': np.random.rand(500) * 10 + 100,
        'volume': np.random.rand(500) * 1000 + 500
    })

    # 调用兼容层（会显示废弃警告）
    factors = calculate_all_factors_256cores(df_test, n_jobs=4)
    print(f"\n输出: {factors.shape[0]}行 × {factors.shape[1]}列")
