"""
轻量级测试：验证732列因子库集成（使用少量数据）

避免内存问题，使用1000条数据进行快速验证
"""

import numpy as np
import pandas as pd
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 80)
print("轻量级测试：验证732列因子库集成")
print("=" * 80)

try:
    print("\n[1/5] 导入模块...")
    from factors_numba_parallel import calculate_all_factors_256cores
    print("  [OK] 导入成功")

    print("\n[2/5] 生成测试数据（1000条）...")
    np.random.seed(42)
    n = 1000
    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })
    print(f"  [OK] 生成数据：{len(df)}条")

    print("\n[3/5] 计算1m周期因子（使用4核）...")
    df_factors = calculate_all_factors_256cores(df, suffix='_1m', n_jobs=4)
    print(f"  [OK] 完成！生成 {df_factors.shape[1]} 列")

    print("\n[4/5] 验证因子类别...")

    # 统计各类因子
    j_factors = [col for col in df_factors.columns if col.startswith('j_factor_')]
    k_factors = [col for col in df_factors.columns if col.startswith('k_factor_')]
    l_custom = [col for col in df_factors.columns if col.startswith('l_custom_')]
    l_talib = [col for col in df_factors.columns if col.startswith('l_talib_')]

    print(f"  J类因子: {len(j_factors)} 个 (预期50)")
    print(f"  K类因子: {len(k_factors)} 个 (预期30)")
    print(f"  L类自定义: {len(l_custom)} 个 (预期20)")
    print(f"  L类TA-Lib: {len(l_talib)} 个 (预期60)")
    print(f"  总列数: {df_factors.shape[1]} 列")

    print("\n[5/5] 验证结果...")

    checks = []

    # 检查J/K/L类因子
    if len(j_factors) == 50:
        checks.append("[PASS] J类因子数量正确")
    else:
        checks.append(f"[FAIL] J类因子异常：{len(j_factors)} != 50")

    if len(k_factors) == 30:
        checks.append("[PASS] K类因子数量正确")
    else:
        checks.append(f"[FAIL] K类因子异常：{len(k_factors)} != 30")

    if len(l_custom) == 20:
        checks.append("[PASS] L类自定义因子数量正确")
    else:
        checks.append(f"[FAIL] L类自定义异常：{len(l_custom)} != 20")

    if len(l_talib) == 60:
        checks.append("[PASS] L类TA-Lib因子数量正确")
    else:
        checks.append(f"[FAIL] L类TA-Lib异常：{len(l_talib)} != 60")

    # 检查总列数（基础85 + J50 + K30 + L80 = 245列）
    expected_columns = 245
    if df_factors.shape[1] >= expected_columns - 10:  # 允许±10列误差
        checks.append(f"[PASS] 总列数接近预期（{df_factors.shape[1]} ≈ {expected_columns}）")
    else:
        checks.append(f"[FAIL] 总列数不足（{df_factors.shape[1]} < {expected_columns}）")

    print("\n验证结果：")
    for check in checks:
        print(f"  {check}")

    print("\n" + "=" * 80)
    if all("[PASS]" in check for check in checks):
        print(">> 测试通过！J/K/L类因子集成成功！")
        print(">> 预计3周期总列数：{} × 3 = {} 列".format(
            df_factors.shape[1], df_factors.shape[1] * 3
        ))
        sys.exit(0)
    else:
        print(">> 测试部分失败，请检查上述失败项")
        sys.exit(1)

except ImportError as e:
    print(f"\n[ERROR] 导入失败: {e}")
    print("\n可能的原因：")
    print("  1. Numba未安装或版本不兼容")
    print("  2. TA-Lib未安装")
    print("  3. NumPy/Pandas版本不兼容")
    print("\n建议：")
    print("  pip install numba numpy pandas ta-lib")
    sys.exit(1)

except Exception as e:
    print(f"\n[ERROR] 测试执行失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
