#!/usr/bin/env python3
"""
Layer2修复验证脚本

用途：验证Layer2复合因子Bug修复是否生效
预期：Layer2生成37列因子（修复前19列）

运行方式：
    python verify_layer2_fix.py

作者: Agent 6
日期: 2026-01-31
"""

import pandas as pd
import numpy as np
import sys
import os
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from layer1_base_calculator import calculate_layer1_factors
from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config


def generate_test_data(num_rows=1000):
    """
    生成测试用的OHLCV数据

    参数:
        num_rows: 数据行数

    返回:
        DataFrame: OHLCV数据
    """
    print(f"[1/5] 生成测试数据（{num_rows}行）...")

    np.random.seed(42)

    # 生成随机价格数据
    base_price = 3000
    price_changes = np.random.randn(num_rows).cumsum() * 10
    close = base_price + price_changes

    # 生成OHLC
    high = close + np.random.rand(num_rows) * 20
    low = close - np.random.rand(num_rows) * 20
    open_price = close + (np.random.rand(num_rows) - 0.5) * 10

    # 生成成交量
    volume = np.random.randint(1000, 10000, num_rows)

    df = pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    print(f"    ✅ 生成数据: {len(df)}行 × {len(df.columns)}列")
    return df


def verify_layer2_fix():
    """
    验证Layer2修复是否生效

    验证项：
    1. Layer2总列数是否为37列
    2. EMA金叉死叉是否生成（6列）
    3. SMA金叉死叉是否生成（6列）
    4. CCI扩展是否生成（6列）
    """
    print("\n" + "="*70)
    print("Layer2复合因子Bug修复验证")
    print("="*70)

    # 1. 生成测试数据
    df = generate_test_data(num_rows=1000)

    # 2. 计算Layer1因子
    print("\n[2/5] 计算Layer1基础因子...")
    try:
        layer1 = calculate_layer1_factors(df, suffix='_1m', n_jobs=1)
        print(f"    ✅ Layer1计算完成: {len(layer1.columns)}列")
    except Exception as e:
        print(f"    ❌ Layer1计算失败: {e}")
        return False

    # 3. 加载Layer2配置
    print("\n[3/5] 加载Layer2配置...")
    try:
        config = load_layer2_config()
        print(f"    ✅ 配置加载成功")
    except Exception as e:
        print(f"    ❌ 配置加载失败: {e}")
        return False

    # 4. 计算Layer2因子
    print("\n[4/5] 计算Layer2复合因子...")
    try:
        layer2 = calculate_layer2_factors(df, layer1, config, suffix='_1m', n_jobs=1)
        print(f"    ✅ Layer2计算完成: {len(layer2.columns)}列")
    except Exception as e:
        print(f"    ❌ Layer2计算失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    # 5. 验证结果
    print("\n[5/5] 验证修复效果...")
    print("-" * 70)

    all_passed = True

    # 验证1: 总列数
    expected_total = 37
    actual_total = len(layer2.columns)
    if actual_total == expected_total:
        print(f"✅ 验证1: Layer2总列数 = {actual_total}列 (预期{expected_total}列)")
    else:
        print(f"❌ 验证1: Layer2总列数 = {actual_total}列 (预期{expected_total}列)")
        all_passed = False

    # 验证2: EMA金叉死叉
    ema_cross_cols = [c for c in layer2.columns if 'ema_' in c and 'cross' in c]
    expected_ema = 6
    actual_ema = len(ema_cross_cols)
    if actual_ema == expected_ema:
        print(f"✅ 验证2: EMA金叉死叉 = {actual_ema}列 (预期{expected_ema}列)")
        for col in sorted(ema_cross_cols):
            print(f"         - {col}")
    else:
        print(f"❌ 验证2: EMA金叉死叉 = {actual_ema}列 (预期{expected_ema}列)")
        if actual_ema > 0:
            for col in sorted(ema_cross_cols):
                print(f"         - {col}")
        all_passed = False

    # 验证3: SMA金叉死叉
    sma_cross_cols = [c for c in layer2.columns if 'sma_' in c and 'cross' in c]
    expected_sma = 6
    actual_sma = len(sma_cross_cols)
    if actual_sma == expected_sma:
        print(f"✅ 验证3: SMA金叉死叉 = {actual_sma}列 (预期{expected_sma}列)")
        for col in sorted(sma_cross_cols):
            print(f"         - {col}")
    else:
        print(f"❌ 验证3: SMA金叉死叉 = {actual_sma}列 (预期{expected_sma}列)")
        if actual_sma > 0:
            for col in sorted(sma_cross_cols):
                print(f"         - {col}")
        all_passed = False

    # 验证4: CCI扩展（period 20和28）
    cci_20_cols = [c for c in layer2.columns if 'cci_' in c and '_20' in c]
    cci_28_cols = [c for c in layer2.columns if 'cci_' in c and '_28' in c]
    expected_cci = 6  # 3列×2个周期
    actual_cci = len(cci_20_cols) + len(cci_28_cols)
    if actual_cci == expected_cci:
        print(f"✅ 验证4: CCI扩展因子 = {actual_cci}列 (预期{expected_cci}列)")
        for col in sorted(cci_20_cols + cci_28_cols):
            print(f"         - {col}")
    else:
        print(f"❌ 验证4: CCI扩展因子 = {actual_cci}列 (预期{expected_cci}列)")
        if actual_cci > 0:
            for col in sorted(cci_20_cols + cci_28_cols):
                print(f"         - {col}")
        all_passed = False

    # 验证5: 检查是否有NaN值
    print("\n[额外检查] 验证数据质量...")
    nan_counts = layer2.isna().sum()
    cols_with_nan = nan_counts[nan_counts > 0]
    if len(cols_with_nan) == 0:
        print(f"✅ 数据质量: 所有列无NaN值")
    else:
        print(f"⚠️  数据质量: {len(cols_with_nan)}列包含NaN值")
        for col, count in cols_with_nan.items():
            print(f"         - {col}: {count}个NaN")

    # 输出所有列名
    print("\n[完整列表] Layer2所有因子列名:")
    print("-" * 70)
    for i, col in enumerate(sorted(layer2.columns), 1):
        print(f"{i:2d}. {col}")

    # 总结
    print("\n" + "="*70)
    if all_passed:
        print("🎉 验证通过！Layer2修复成功，所有预期因子已生成。")
        print("="*70)
        return True
    else:
        print("⚠️  验证失败！部分因子未生成，请检查代码修复是否正确。")
        print("="*70)
        return False


if __name__ == '__main__':
    success = verify_layer2_fix()
    sys.exit(0 if success else 1)
