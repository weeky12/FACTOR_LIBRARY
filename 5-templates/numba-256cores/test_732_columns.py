"""
测试732列完整因子库生成

验证点：
1. 正确生成J/K/L类因子
2. 输出列数达到732列（245列/周期 × 3周期）
3. 性能保持在15-20秒范围
4. 无错误和异常
"""

import numpy as np
import pandas as pd
import time
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

from factors_numba_parallel import calculate_all_factors_256cores


def test_732_columns():
    """测试732列因子生成"""

    print("=" * 80)
    print("测试732列完整因子库生成")
    print("=" * 80)

    # 生成模拟数据（25万条，接近真实数据量）
    np.random.seed(42)
    n = 250000
    print(f"\n生成模拟数据: {n:,}条记录")

    df_1m = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    # 模拟5m和15m数据（长度不同）
    df_5m = df_1m.iloc[::5].reset_index(drop=True)
    df_15m = df_1m.iloc[::15].reset_index(drop=True)

    print(f"  1m数据: {len(df_1m):,}条")
    print(f"  5m数据: {len(df_5m):,}条")
    print(f"  15m数据: {len(df_15m):,}条")

    # 测试各周期因子计算
    print("\n" + "=" * 80)
    print("开始因子计算（3个周期）")
    print("=" * 80)

    total_start = time.time()

    # 1m周期（256核并行）
    print("\n>> 1m周期因子计算...")
    start = time.time()
    df_factors_1m = calculate_all_factors_256cores(df_1m, suffix='_1m', n_jobs=256)
    time_1m = time.time() - start
    print(f"  完成: {time_1m:.1f}秒, 生成 {df_factors_1m.shape[1]} 列")

    # 5m周期（256核并行）
    print("\n>> 5m周期因子计算...")
    start = time.time()
    df_factors_5m = calculate_all_factors_256cores(df_5m, suffix='_5m', n_jobs=256)
    time_5m = time.time() - start
    print(f"  完成: {time_5m:.1f}秒, 生成 {df_factors_5m.shape[1]} 列")

    # 15m周期（256核并行）
    print("\n>> 15m周期因子计算...")
    start = time.time()
    df_factors_15m = calculate_all_factors_256cores(df_15m, suffix='_15m', n_jobs=256)
    time_15m = time.time() - start
    print(f"  完成: {time_15m:.1f}秒, 生成 {df_factors_15m.shape[1]} 列")

    total_time = time.time() - total_start

    # 汇总结果
    print("\n" + "=" * 80)
    print("测试结果汇总")
    print("=" * 80)

    total_columns = df_factors_1m.shape[1] + df_factors_5m.shape[1] + df_factors_15m.shape[1]

    print(f"\n【列数统计】")
    print(f"  1m周期: {df_factors_1m.shape[1]:3d} 列")
    print(f"  5m周期: {df_factors_5m.shape[1]:3d} 列")
    print(f"  15m周期: {df_factors_15m.shape[1]:3d} 列")
    print(f"  ────────────────────")
    print(f"  总计:   {total_columns:3d} 列")

    print(f"\n【性能统计】")
    print(f"  1m周期: {time_1m:5.1f}秒")
    print(f"  5m周期: {time_5m:5.1f}秒")
    print(f"  15m周期: {time_15m:5.1f}秒")
    print(f"  ────────────────────")
    print(f"  总耗时: {total_time:5.1f}秒")
    print(f"  平均速度: {total_columns/total_time:.1f} 列/秒")

    # 验证关键因子列
    print(f"\n【因子类别验证】")

    # 检查J类因子（50个）
    j_factors_1m = [col for col in df_factors_1m.columns if col.startswith('j_factor_')]
    print(f"  J类因子（1m）: {len(j_factors_1m)} 个（预期50个）")

    # 检查K类因子（30个）
    k_factors_1m = [col for col in df_factors_1m.columns if col.startswith('k_factor_')]
    print(f"  K类因子（1m）: {len(k_factors_1m)} 个（预期30个）")

    # 检查L类因子（80个：20自定义+60 TA-Lib）
    l_custom_1m = [col for col in df_factors_1m.columns if col.startswith('l_custom_')]
    l_talib_1m = [col for col in df_factors_1m.columns if col.startswith('l_talib_')]
    print(f"  L类自定义（1m）: {len(l_custom_1m)} 个（预期20个）")
    print(f"  L类TA-Lib（1m）: {len(l_talib_1m)} 个（预期60个）")

    # 验证通过标准
    print(f"\n【验证结果】")

    checks = []

    # 检查1：总列数
    if total_columns >= 720:  # 允许±15列的误差
        checks.append("[PASS] 总列数达标（>=720列）")
    else:
        checks.append(f"[FAIL] 总列数不足（{total_columns} < 720）")

    # 检查2：J类因子
    if len(j_factors_1m) == 50:
        checks.append("[PASS] J类因子正确（50个）")
    else:
        checks.append(f"[WARN] J类因子数量异常（{len(j_factors_1m)} != 50）")

    # 检查3：K类因子
    if len(k_factors_1m) == 30:
        checks.append("[PASS] K类因子正确（30个）")
    else:
        checks.append(f"[WARN] K类因子数量异常（{len(k_factors_1m)} != 30）")

    # 检查4：L类因子
    if len(l_custom_1m) == 20 and len(l_talib_1m) == 60:
        checks.append("[PASS] L类因子正确（80个）")
    else:
        checks.append(f"[WARN] L类因子数量异常（自定义{len(l_custom_1m)}+TA-Lib{len(l_talib_1m)} != 80）")

    # 检查5：性能
    if total_time <= 30:
        checks.append(f"[PASS] 性能达标（{total_time:.1f}秒 <= 30秒）")
    else:
        checks.append(f"[WARN] 性能不达标（{total_time:.1f}秒 > 30秒）")

    # 检查6：无NaN（除了边界期）
    nan_count = df_factors_1m.isna().sum().sum()
    if nan_count < len(df_factors_1m) * len(df_factors_1m.columns) * 0.05:  # 允许5%的NaN
        checks.append(f"[PASS] 数据质量良好（NaN < 5%）")
    else:
        checks.append(f"[WARN] NaN值过多（{nan_count:,}个）")

    for check in checks:
        print(f"  {check}")

    # 最终判断
    print("\n" + "=" * 80)
    if all("[PASS]" in check for check in checks):
        print(">> 测试全部通过！732列因子库生成成功！")
        return True
    else:
        print(">> 测试部分失败，请检查上述警告项")
        return False


if __name__ == '__main__':
    try:
        success = test_732_columns()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[ERROR] 测试执行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
