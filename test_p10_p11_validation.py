"""
P10-P11因子补全验证测试脚本

验证内容：
1. P0因子独立测试（应为34列）
2. 单周期因子测试（应为230列）
3. 多周期因子测试（应为690列）
4. P10-P11因子存在性检查
"""

import pandas as pd
import numpy as np
import sys
from pathlib import Path

def main():
    # 设置UTF-8编码输出
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    # 添加项目路径
    project_path = Path(__file__).parent
    numba_path = project_path / "5-templates" / "numba-256cores"
    sys.path.insert(0, str(numba_path))

    from factors_3layer_main import calculate_all_factors_3layer
    from layer3_p0_calculator import calculate_all_p0_factors

    print("=" * 80)
    print("P10-P11因子补全验证测试")
    print("=" * 80)

    # 生成测试数据
    print("\n生成测试数据...")
    np.random.seed(42)
    n = 500
    df = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
        'open': np.random.rand(n)*10+100,
        'high': np.random.rand(n)*10+105,
        'low': np.random.rand(n)*10+95,
        'close': np.random.rand(n)*10+100,
        'volume': np.random.rand(n)*1000+500
    })
    print(f"测试数据行数: {len(df)}")

    # 测试1: P0因子独立测试
    print("\n" + "-" * 80)
    print("测试1: P0因子独立测试")
    print("-" * 80)
    try:
        p0_factors = calculate_all_p0_factors(df)
        print(f"[OK] P0因子计算成功")
        print(f"   P0因子数量: {p0_factors.shape[1]} (期望值: 34)")

        # 检查P10-P11是否存在
        p10_exists = 'p10_long_signal_combo' in p0_factors.columns
        p11_exists = 'p11_short_signal_combo' in p0_factors.columns
        print(f"   P10因子存在: {'[OK]' if p10_exists else '[FAIL]'} (p10_long_signal_combo)")
        print(f"   P11因子存在: {'[OK]' if p11_exists else '[FAIL]'} (p11_short_signal_combo)")

        # 打印P10-P11的统计信息
        if p10_exists:
            p10_signal_count = p0_factors['p10_long_signal_combo'].sum()
            print(f"   P10信号触发次数: {p10_signal_count}")
            print(f"   P10信号触发率: {p10_signal_count/len(p0_factors)*100:.2f}%")

        if p11_exists:
            p11_signal_count = p0_factors['p11_short_signal_combo'].sum()
            print(f"   P11信号触发次数: {p11_signal_count}")
            print(f"   P11信号触发率: {p11_signal_count/len(p0_factors)*100:.2f}%")

        # 列出所有P0因子名称
        p0_columns = [col for col in p0_factors.columns]
        print(f"\n   P0因子列表 ({len(p0_columns)}列):")
        for i, col in enumerate(p0_columns, 1):
            print(f"   {i:2d}. {col}")

        test1_pass = (p0_factors.shape[1] == 34) and p10_exists and p11_exists
        print(f"\n{'[OK] 测试1通过' if test1_pass else '[FAIL] 测试1失败'}")

    except Exception as e:
        print(f"[FAIL] P0因子计算失败: {e}")
        test1_pass = False

    # 测试2: 单周期因子测试
    print("\n" + "-" * 80)
    print("测试2: 单周期因子测试")
    print("-" * 80)
    try:
        factors_single = calculate_all_factors_3layer(df, n_jobs=8, multiperiod=False, warmup_periods=0)
        print(f"[OK] 单周期因子计算成功")
        print(f"   单周期因子数量: {factors_single.shape[1]} (期望值: 230)")

        # 检查P10-P11是否存在（单周期使用_1m后缀）
        p10_in_single = 'p10_long_signal_combo_1m' in factors_single.columns
        p11_in_single = 'p11_short_signal_combo_1m' in factors_single.columns
        print(f"   P10在单周期中: {'[OK]' if p10_in_single else '[FAIL]'} (p10_long_signal_combo_1m)")
        print(f"   P11在单周期中: {'[OK]' if p11_in_single else '[FAIL]'} (p11_short_signal_combo_1m)")

        test2_pass = (factors_single.shape[1] == 230) and p10_in_single and p11_in_single
        print(f"\n{'[OK] 测试2通过' if test2_pass else '[FAIL] 测试2失败'}")

    except Exception as e:
        print(f"[FAIL] 单周期因子计算失败: {e}")
        import traceback
        traceback.print_exc()
        test2_pass = False

    # 测试3: 多周期因子测试
    print("\n" + "-" * 80)
    print("测试3: 多周期因子测试")
    print("-" * 80)
    try:
        factors_multi = calculate_all_factors_3layer(df, n_jobs=8, multiperiod=True, warmup_periods=0)
        print(f"[OK] 多周期因子计算成功")
        print(f"   多周期因子数量: {factors_multi.shape[1]} (期望值: 690)")

        # 检查P10-P11在多周期中的存在
        p10_1m = 'p10_long_signal_combo_1m' in factors_multi.columns
        p10_5m = 'p10_long_signal_combo_5m' in factors_multi.columns
        p10_15m = 'p10_long_signal_combo_15m' in factors_multi.columns

        p11_1m = 'p11_short_signal_combo_1m' in factors_multi.columns
        p11_5m = 'p11_short_signal_combo_5m' in factors_multi.columns
        p11_15m = 'p11_short_signal_combo_15m' in factors_multi.columns

        print(f"   P10_1m存在: {'[OK]' if p10_1m else '[FAIL]'}")
        print(f"   P10_5m存在: {'[OK]' if p10_5m else '[FAIL]'}")
        print(f"   P10_15m存在: {'[OK]' if p10_15m else '[FAIL]'}")
        print(f"   P11_1m存在: {'[OK]' if p11_1m else '[FAIL]'}")
        print(f"   P11_5m存在: {'[OK]' if p11_5m else '[FAIL]'}")
        print(f"   P11_15m存在: {'[OK]' if p11_15m else '[FAIL]'}")

        # 统计各周期P10-P11信号数量
        if p10_1m:
            print(f"\n   P10信号统计:")
            print(f"     1m周期: {factors_multi['p10_long_signal_combo_1m'].sum()} 次")
            print(f"     5m周期: {factors_multi['p10_long_signal_combo_5m'].sum()} 次")
            print(f"     15m周期: {factors_multi['p10_long_signal_combo_15m'].sum()} 次")

        if p11_1m:
            print(f"\n   P11信号统计:")
            print(f"     1m周期: {factors_multi['p11_short_signal_combo_1m'].sum()} 次")
            print(f"     5m周期: {factors_multi['p11_short_signal_combo_5m'].sum()} 次")
            print(f"     15m周期: {factors_multi['p11_short_signal_combo_15m'].sum()} 次")

        all_p10_exist = p10_1m and p10_5m and p10_15m
        all_p11_exist = p11_1m and p11_5m and p11_15m

        test3_pass = (factors_multi.shape[1] == 690) and all_p10_exist and all_p11_exist
        print(f"\n{'[OK] 测试3通过' if test3_pass else '[FAIL] 测试3失败'}")

    except Exception as e:
        print(f"[FAIL] 多周期因子计算失败: {e}")
        import traceback
        traceback.print_exc()
        test3_pass = False

    # 最终总结
    print("\n" + "=" * 80)
    print("验证总结")
    print("=" * 80)
    all_pass = test1_pass and test2_pass and test3_pass
    print(f"测试1 (P0因子独立): {'[OK] 通过' if test1_pass else '[FAIL] 失败'}")
    print(f"测试2 (单周期因子): {'[OK] 通过' if test2_pass else '[FAIL] 失败'}")
    print(f"测试3 (多周期因子): {'[OK] 通过' if test3_pass else '[FAIL] 失败'}")
    print("\n" + ("[OK] 所有测试通过！P10-P11因子补全成功！" if all_pass else "[FAIL] 部分测试失败，请检查代码！"))
    print("=" * 80)

    return all_pass


if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    success = main()
    sys.exit(0 if success else 1)
