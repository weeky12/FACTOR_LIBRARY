#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证P0因子计算器返回34列因子

测试layer3_p0_calculator.py是否正确返回34列P0因子
包含P10-P11强制信号组合因子

作者：AI Generated
日期：2026-02-02
"""

import sys
import os
import numpy as np
import pandas as pd

# Windows控制台UTF-8编码设置
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')

# 导入P0因子计算器
from layer3_p0_calculator import calculate_all_p0_factors


def generate_test_data(n=1000):
    """生成测试数据"""
    np.random.seed(42)

    # 生成模拟价格数据
    dates = pd.date_range('2023-01-01', periods=n, freq='1min')
    close = 100 + np.cumsum(np.random.randn(n) * 0.5)
    open_price = close + np.random.randn(n) * 0.2
    high = np.maximum(open_price, close) + np.abs(np.random.randn(n) * 0.3)
    low = np.minimum(open_price, close) - np.abs(np.random.randn(n) * 0.3)
    volume = np.random.randint(100, 1000, n)

    df = pd.DataFrame({
        'datetime': dates,
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    return df


def test_p0_factors():
    """测试P0因子计算"""
    print("=" * 80)
    print("P0因子计算器验证测试")
    print("=" * 80)

    # 生成测试数据
    print("\n1. 生成测试数据...")
    df = generate_test_data(n=1000)
    print(f"   测试数据: {len(df)} 条")

    # 计算P0因子
    print("\n2. 计算P0因子...")
    try:
        p0_factors = calculate_all_p0_factors(df)
        print(f"   计算成功！")
    except Exception as e:
        print(f"   错误: {e}")
        return False

    # 验证因子数量
    print("\n3. 验证因子数量...")
    factor_count = len(p0_factors.columns)
    print(f"   返回因子数: {factor_count} 列")

    expected_count = 34
    if factor_count == expected_count:
        print(f"   ✅ 验证通过: 因子数量正确 ({expected_count} 列)")
    else:
        print(f"   ❌ 验证失败: 预期 {expected_count} 列，实际 {factor_count} 列")
        return False

    # 列出所有因子名称
    print("\n4. 因子列表:")
    for i, col in enumerate(p0_factors.columns, 1):
        print(f"   {i:2d}. {col}")

    # 验证P10-P11是否存在
    print("\n5. 验证P10-P11因子...")
    p10_exists = 'p10_long_signal_combo' in p0_factors.columns
    p11_exists = 'p11_short_signal_combo' in p0_factors.columns

    print(f"   p10_long_signal_combo: {'✅ 存在' if p10_exists else '❌ 缺失'}")
    print(f"   p11_short_signal_combo: {'✅ 存在' if p11_exists else '❌ 缺失'}")

    if not (p10_exists and p11_exists):
        print("   ❌ P10-P11因子缺失！")
        return False

    # 验证P10-P11数值有效性
    print("\n6. 验证P10-P11数值...")
    p10_values = p0_factors['p10_long_signal_combo'].values
    p11_values = p0_factors['p11_short_signal_combo'].values

    p10_signal_count = np.sum(p10_values > 0)
    p11_signal_count = np.sum(p11_values > 0)

    print(f"   P10做多信号触发次数: {p10_signal_count}")
    print(f"   P11做空信号触发次数: {p11_signal_count}")

    # 检查是否有NaN或Inf
    p10_nan_count = np.sum(np.isnan(p10_values))
    p10_inf_count = np.sum(np.isinf(p10_values))
    p11_nan_count = np.sum(np.isnan(p11_values))
    p11_inf_count = np.sum(np.isinf(p11_values))

    print(f"   P10 NaN数量: {p10_nan_count}")
    print(f"   P10 Inf数量: {p10_inf_count}")
    print(f"   P11 NaN数量: {p11_nan_count}")
    print(f"   P11 Inf数量: {p11_inf_count}")

    if p10_inf_count > 0 or p11_inf_count > 0:
        print("   ⚠️  警告: 发现Inf值，需要检查!")

    # 显示前5个信号触发点
    if p10_signal_count > 0:
        print("\n7. P10信号触发示例（前5个）:")
        p10_signals = np.where(p10_values > 0)[0][:5]
        for idx in p10_signals:
            print(f"   索引 {idx}: 值={p10_values[idx]:.4f}")

    if p11_signal_count > 0:
        print("\n8. P11信号触发示例（前5个）:")
        p11_signals = np.where(p11_values > 0)[0][:5]
        for idx in p11_signals:
            print(f"   索引 {idx}: 值={p11_values[idx]:.4f}")

    print("\n" + "=" * 80)
    print("✅ 所有验证通过！P0因子从32列成功扩展到34列")
    print("=" * 80)

    return True


if __name__ == '__main__':
    success = test_p0_factors()
    sys.exit(0 if success else 1)
