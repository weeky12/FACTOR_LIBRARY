"""
Layer2因子修复验证测试脚本（本地版）

功能：
1. 生成5000条测试数据
2. 调用calculate_all_factors_3layer()计算因子
3. 验证Layer2因子数量是否为37列
4. 检查EMA/SMA金叉死叉因子是否存在
5. 统计NaN/Inf值
6. 打印详细结果

作者: Claude
创建时间: 2026-01-31
"""

import pandas as pd
import numpy as np
import time
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入三层因子计算主函数
from factors_3layer_main import calculate_all_factors_3layer


# ===================== 测试配置 =====================

TEST_CONFIG = {
    'data_rows': 5000,          # 测试数据行数
    'n_jobs': 8,                # 本地并行核心数（8核）
    'warmup_periods': 100,      # 预热期长度
    'multiperiod': False,       # 单周期模式（仅1m）
    'random_seed': 42,          # 随机种子
}


# ===================== 数据生成 =====================

def generate_test_data(n_rows=5000, seed=42):
    """
    生成测试用OHLCV数据

    参数:
        n_rows: 数据行数
        seed: 随机种子

    返回:
        DataFrame: 包含datetime, open, high, low, close, volume
    """
    print(f"\n{'='*60}")
    print("生成测试数据")
    print(f"{'='*60}")

    np.random.seed(seed)

    # 生成随机OHLCV数据
    base_price = 100
    price_std = 10

    close_prices = np.random.randn(n_rows) * price_std + base_price
    close_prices = np.abs(close_prices)  # 确保价格为正

    open_prices = close_prices + np.random.randn(n_rows) * 2
    high_prices = np.maximum(open_prices, close_prices) + np.abs(np.random.randn(n_rows) * 3)
    low_prices = np.minimum(open_prices, close_prices) - np.abs(np.random.randn(n_rows) * 3)
    volumes = np.abs(np.random.randn(n_rows) * 1000 + 5000)

    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n_rows, freq='1min'),
        'open': open_prices,
        'high': high_prices,
        'low': low_prices,
        'close': close_prices,
        'volume': volumes
    })

    print(f"  数据行数: {len(df):,}")
    print(f"  时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")
    print(f"  价格范围: {df['close'].min():.2f} ~ {df['close'].max():.2f}")
    print(f"  成交量范围: {df['volume'].min():.0f} ~ {df['volume'].max():.0f}")

    return df


# ===================== Layer2因子验证 =====================

def validate_layer2_factors(factors_df):
    """
    验证Layer2因子是否符合预期

    检查项:
    1. Layer2因子总数是否为37列
    2. EMA/SMA金叉死叉因子是否存在（8列）
    3. DMA复合指标是否存在（2列）
    4. CCI高位穿越事件是否存在（3列）
    5. KDJK连续周期检测是否存在（24列）

    参数:
        factors_df: 完整因子DataFrame

    返回:
        dict: 验证结果
    """
    print(f"\n{'='*60}")
    print("Layer2因子验证")
    print(f"{'='*60}")

    # 提取Layer2因子（查找不在Layer1和Layer3中的因子）
    layer2_cols = []

    # Layer2因子特征：
    # 1. DMA系列（dma_10_50_1m, dma_ama_10_50_1m）
    # 2. 金叉死叉系列（ema_cross_above_sma_1m等）
    # 3. CCI高位系列（cci_high_level_1m等）
    # 4. KDJK连续系列（kdjk_consecutive_high_*_1m等）

    layer2_patterns = [
        'dma_',
        'ema_cross_',
        'sma_cross_',
        'sar_cross_',
        'macd_cross_',
        'aroon_cross_',
        'cci_high_',
        'kdjk_consecutive_'
    ]

    for col in factors_df.columns:
        for pattern in layer2_patterns:
            if pattern in col and '_1m' in col:
                layer2_cols.append(col)
                break

    print(f"\n[检查1] Layer2因子总数")
    print(f"  检测到: {len(layer2_cols)} 列")
    print(f"  预期: 37 列")
    print(f"  结果: {'✅ PASS' if len(layer2_cols) == 37 else '❌ FAIL'}")

    # 分类统计
    dma_cols = [col for col in layer2_cols if 'dma_' in col]
    cross_cols = [col for col in layer2_cols if 'cross_' in col]
    cci_cols = [col for col in layer2_cols if 'cci_high_' in col]
    kdjk_cols = [col for col in layer2_cols if 'kdjk_consecutive_' in col]

    print(f"\n[检查2] Layer2因子分类")
    print(f"  DMA复合指标: {len(dma_cols)} 列（预期2列）{'✅' if len(dma_cols) == 2 else '❌'}")
    print(f"  金叉死叉信号: {len(cross_cols)} 列（预期8列）{'✅' if len(cross_cols) == 8 else '❌'}")
    print(f"  CCI高位事件: {len(cci_cols)} 列（预期3列）{'✅' if len(cci_cols) == 3 else '❌'}")
    print(f"  KDJK连续检测: {len(kdjk_cols)} 列（预期24列）{'✅' if len(kdjk_cols) == 24 else '❌'}")

    # 详细列出金叉死叉因子
    print(f"\n[检查3] 金叉死叉因子详细列表")
    expected_cross_factors = [
        'ema_cross_above_sma_1m',
        'ema_cross_below_sma_1m',
        'sar_cross_above_close_1m',
        'sar_cross_below_close_1m',
        'macd_cross_above_signal_1m',
        'macd_cross_below_signal_1m',
        'dma_cross_above_ama_1m',
        'dma_cross_below_ama_1m',
    ]

    found_cross = []
    missing_cross = []

    for factor in expected_cross_factors:
        if factor in factors_df.columns:
            found_cross.append(factor)
            print(f"  ✅ {factor}")
        else:
            missing_cross.append(factor)
            print(f"  ❌ {factor} [缺失]")

    print(f"\n  找到: {len(found_cross)}/{len(expected_cross_factors)}")
    print(f"  结果: {'✅ PASS' if len(found_cross) == len(expected_cross_factors) else '❌ FAIL'}")

    # 检查NaN值
    print(f"\n[检查4] Layer2因子NaN统计")
    layer2_df = factors_df[layer2_cols]
    nan_counts = layer2_df.isna().sum()
    nan_ratio = (nan_counts / len(layer2_df) * 100).round(2)

    total_nan = nan_counts.sum()
    total_values = len(layer2_df) * len(layer2_cols)
    total_nan_ratio = (total_nan / total_values * 100)

    print(f"  总NaN数: {total_nan:,} / {total_values:,} ({total_nan_ratio:.2f}%)")

    # 显示NaN最多的前5个因子
    top_nan = nan_counts.nlargest(5)
    if top_nan.sum() > 0:
        print(f"\n  NaN最多的前5个因子:")
        for col, count in top_nan.items():
            ratio = (count / len(layer2_df) * 100)
            print(f"    {col}: {count} ({ratio:.2f}%)")
    else:
        print(f"  ✅ 无NaN值")

    # 检查Inf值
    print(f"\n[检查5] Layer2因子Inf统计")
    inf_counts = np.isinf(layer2_df).sum()
    total_inf = inf_counts.sum()

    print(f"  总Inf数: {total_inf:,}")
    if total_inf > 0:
        print(f"  ❌ 存在Inf值，需检查计算逻辑")
        top_inf = inf_counts[inf_counts > 0].nlargest(5)
        for col, count in top_inf.items():
            print(f"    {col}: {count}")
    else:
        print(f"  ✅ 无Inf值")

    # 返回验证结果
    result = {
        'total_layer2_cols': len(layer2_cols),
        'expected_layer2_cols': 37,
        'dma_cols': len(dma_cols),
        'cross_cols': len(cross_cols),
        'cci_cols': len(cci_cols),
        'kdjk_cols': len(kdjk_cols),
        'found_cross': len(found_cross),
        'missing_cross': missing_cross,
        'total_nan': total_nan,
        'total_nan_ratio': total_nan_ratio,
        'total_inf': total_inf,
        'layer2_columns': layer2_cols,
    }

    return result


# ===================== 完整因子统计 =====================

def print_factor_summary(factors_df):
    """
    打印完整因子统计信息

    参数:
        factors_df: 因子DataFrame
    """
    print(f"\n{'='*60}")
    print("完整因子统计")
    print(f"{'='*60}")

    print(f"\n[总览]")
    print(f"  总因子数: {factors_df.shape[1]} 列")
    print(f"  数据行数: {factors_df.shape[0]:,} 条")

    # 按周期分类
    cols_1m = [col for col in factors_df.columns if '_1m' in col]
    cols_5m = [col for col in factors_df.columns if '_5m' in col]
    cols_15m = [col for col in factors_df.columns if '_15m' in col]

    print(f"\n[周期分布]")
    print(f"  1分钟: {len(cols_1m)} 列")
    print(f"  5分钟: {len(cols_5m)} 列")
    print(f"  15分钟: {len(cols_15m)} 列")

    # 按层级分类（仅1m）
    layer1_patterns = ['rsi_', 'ema_', 'sma_', 'boll_', 'macd_', 'kdj_', 'cci_', 'sar_', 'atr_', 'adx_', 'aroon_']
    layer2_patterns = ['dma_', '_cross_', 'cci_high_', 'kdjk_consecutive_']
    layer3_patterns = ['_diff_', '_ratio_', '_product_']

    layer1_cols = [col for col in cols_1m if any(p in col for p in layer1_patterns) and not any(p in col for p in layer2_patterns + layer3_patterns)]
    layer2_cols = [col for col in cols_1m if any(p in col for p in layer2_patterns)]
    layer3_cols = [col for col in cols_1m if any(p in col for p in layer3_patterns)]

    print(f"\n[层级分布（1m）]")
    print(f"  Layer1（基础因子）: {len(layer1_cols)} 列")
    print(f"  Layer2（复合因子）: {len(layer2_cols)} 列")
    print(f"  Layer3（组合因子）: {len(layer3_cols)} 列")

    # NaN统计
    nan_counts = factors_df.isna().sum().sum()
    total_values = factors_df.shape[0] * factors_df.shape[1]
    nan_ratio = (nan_counts / total_values * 100)

    print(f"\n[数据质量]")
    print(f"  总NaN数: {nan_counts:,} / {total_values:,} ({nan_ratio:.2f}%)")

    # Inf统计
    inf_counts = np.isinf(factors_df.select_dtypes(include=[np.number])).sum().sum()
    print(f"  总Inf数: {inf_counts:,}")


# ===================== 主测试流程 =====================

def main():
    """
    主测试流程
    """
    print("="*80)
    print("Layer2因子修复验证测试（本地版）")
    print("="*80)

    print(f"\n[测试配置]")
    for key, value in TEST_CONFIG.items():
        print(f"  {key}: {value}")

    # ===== 步骤1: 生成测试数据 =====
    df_test = generate_test_data(
        n_rows=TEST_CONFIG['data_rows'],
        seed=TEST_CONFIG['random_seed']
    )

    # ===== 步骤2: 计算因子 =====
    print(f"\n{'='*60}")
    print("计算三层因子")
    print(f"{'='*60}")

    start_time = time.time()

    try:
        factors = calculate_all_factors_3layer(
            df_test,
            n_jobs=TEST_CONFIG['n_jobs'],
            multiperiod=TEST_CONFIG['multiperiod'],
            warmup_periods=TEST_CONFIG['warmup_periods']
        )

        elapsed = time.time() - start_time

        print(f"\n[计算完成]")
        print(f"  耗时: {elapsed:.1f}秒")
        print(f"  输出形状: {factors.shape}")

    except Exception as e:
        print(f"\n❌ 计算失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # ===== 步骤3: 验证Layer2因子 =====
    validation_result = validate_layer2_factors(factors)

    # ===== 步骤4: 打印完整统计 =====
    print_factor_summary(factors)

    # ===== 步骤5: 生成测试报告 =====
    print(f"\n{'='*80}")
    print("测试报告")
    print(f"{'='*80}")

    all_pass = True

    # 检查点1: Layer2因子数量
    if validation_result['total_layer2_cols'] == validation_result['expected_layer2_cols']:
        print(f"✅ Layer2因子数量: {validation_result['total_layer2_cols']} 列（符合预期）")
    else:
        print(f"❌ Layer2因子数量: {validation_result['total_layer2_cols']} 列（预期37列）")
        all_pass = False

    # 检查点2: 金叉死叉因子
    if validation_result['found_cross'] == 8:
        print(f"✅ 金叉死叉因子: {validation_result['found_cross']} 列（符合预期）")
    else:
        print(f"❌ 金叉死叉因子: {validation_result['found_cross']} 列（预期8列）")
        if validation_result['missing_cross']:
            print(f"   缺失因子: {', '.join(validation_result['missing_cross'])}")
        all_pass = False

    # 检查点3: DMA因子
    if validation_result['dma_cols'] == 2:
        print(f"✅ DMA复合指标: {validation_result['dma_cols']} 列（符合预期）")
    else:
        print(f"❌ DMA复合指标: {validation_result['dma_cols']} 列（预期2列）")
        all_pass = False

    # 检查点4: CCI因子
    if validation_result['cci_cols'] == 3:
        print(f"✅ CCI高位事件: {validation_result['cci_cols']} 列（符合预期）")
    else:
        print(f"❌ CCI高位事件: {validation_result['cci_cols']} 列（预期3列）")
        all_pass = False

    # 检查点5: KDJK因子
    if validation_result['kdjk_cols'] == 24:
        print(f"✅ KDJK连续检测: {validation_result['kdjk_cols']} 列（符合预期）")
    else:
        print(f"❌ KDJK连续检测: {validation_result['kdjk_cols']} 列（预期24列）")
        all_pass = False

    # 检查点6: NaN比例
    if validation_result['total_nan_ratio'] < 10.0:
        print(f"✅ NaN比例: {validation_result['total_nan_ratio']:.2f}%（低于10%）")
    else:
        print(f"⚠️  NaN比例: {validation_result['total_nan_ratio']:.2f}%（高于10%，建议检查）")

    # 检查点7: Inf值
    if validation_result['total_inf'] == 0:
        print(f"✅ Inf值数量: 0（无异常值）")
    else:
        print(f"❌ Inf值数量: {validation_result['total_inf']}（需修复）")
        all_pass = False

    # 最终结论
    print(f"\n{'='*80}")
    if all_pass:
        print("🎉 测试通过！Layer2因子修复成功！")
    else:
        print("⚠️  测试未完全通过，请检查上述失败项")
    print(f"{'='*80}\n")

    # ===== 步骤6: 保存Layer2因子列表 =====
    print(f"\n[Layer2因子完整列表]")
    for i, col in enumerate(validation_result['layer2_columns'], 1):
        print(f"  {i:2d}. {col}")

    return validation_result


# ===================== 程序入口 =====================

if __name__ == '__main__':
    try:
        result = main()
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
