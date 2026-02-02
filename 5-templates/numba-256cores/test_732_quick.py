"""
快速测试脚本 - 验证732列因子计算是否会卡死

测试策略：
1. 使用较小数据集（1万条）快速验证
2. 逐步增加数据量
3. 监控每个阶段的耗时
"""

import numpy as np
import pandas as pd
import time
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))


def test_small_data():
    """小数据集测试（1万条）"""
    print("=" * 80)
    print("阶段1: 小数据集测试（1万条）")
    print("=" * 80)

    np.random.seed(42)
    n = 10000

    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"数据量: {len(df):,}条")

    # 导入并测试
    from factors_numba_parallel import calculate_all_factors_256cores

    start = time.time()
    # 本地测试可以使用较小的进程数
    df_factors = calculate_all_factors_256cores(df, suffix='_test', n_jobs=8)
    elapsed = time.time() - start

    print(f"\n结果: {df_factors.shape[1]}列, 耗时 {elapsed:.1f}秒")
    return elapsed < 60  # 1分钟内完成


def test_medium_data():
    """中等数据集测试（5万条）"""
    print("\n" + "=" * 80)
    print("阶段2: 中等数据集测试（5万条）")
    print("=" * 80)

    np.random.seed(42)
    n = 50000

    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"数据量: {len(df):,}条")

    from factors_numba_parallel import calculate_all_factors_256cores

    start = time.time()
    df_factors = calculate_all_factors_256cores(df, suffix='_test', n_jobs=8)
    elapsed = time.time() - start

    print(f"\n结果: {df_factors.shape[1]}列, 耗时 {elapsed:.1f}秒")
    return elapsed < 120  # 2分钟内完成


def test_full_data():
    """完整数据集测试（25万条）"""
    print("\n" + "=" * 80)
    print("阶段3: 完整数据集测试（25万条）")
    print("=" * 80)

    np.random.seed(42)
    n = 250000

    df = pd.DataFrame({
        'open': np.random.rand(n) * 100 + 3000,
        'high': np.random.rand(n) * 100 + 3100,
        'low': np.random.rand(n) * 100 + 2900,
        'close': np.random.rand(n) * 100 + 3000,
        'volume': np.random.rand(n) * 10000 + 1000
    })

    print(f"数据量: {len(df):,}条")

    from factors_numba_parallel import calculate_all_factors_256cores

    start = time.time()
    # 使用适量进程数（不超过任务数）
    df_factors = calculate_all_factors_256cores(df, suffix='_test', n_jobs=None)
    elapsed = time.time() - start

    print(f"\n结果: {df_factors.shape[1]}列, 耗时 {elapsed:.1f}秒")
    return elapsed < 300  # 5分钟内完成


if __name__ == '__main__':
    print("=" * 80)
    print("732列因子计算快速验证测试")
    print("=" * 80)
    print(f"Python: {sys.version}")
    print(f"NumPy: {np.__version__}")
    print(f"Pandas: {pd.__version__}")

    try:
        import numba
        print(f"Numba: {numba.__version__}")
    except:
        print("Numba: 未安装")

    print()

    # 逐步测试
    results = []

    # 阶段1
    try:
        ok = test_small_data()
        results.append(("小数据集(1万)", ok))
    except Exception as e:
        print(f"[ERROR] 小数据集测试失败: {e}")
        results.append(("小数据集(1万)", False))

    # 阶段2
    if results[-1][1]:
        try:
            ok = test_medium_data()
            results.append(("中等数据集(5万)", ok))
        except Exception as e:
            print(f"[ERROR] 中等数据集测试失败: {e}")
            results.append(("中等数据集(5万)", False))

    # 阶段3
    if len(results) >= 2 and results[-1][1]:
        try:
            ok = test_full_data()
            results.append(("完整数据集(25万)", ok))
        except Exception as e:
            print(f"[ERROR] 完整数据集测试失败: {e}")
            results.append(("完整数据集(25万)", False))

    # 汇总结果
    print("\n" + "=" * 80)
    print("测试结果汇总")
    print("=" * 80)

    for name, ok in results:
        status = "[OK] 通过" if ok else "[FAIL] 失败"
        print(f"  {name}: {status}")

    if all(ok for _, ok in results):
        print("\n>> 所有测试通过！修复成功！")
        sys.exit(0)
    else:
        print("\n>> 部分测试失败，请检查")
        sys.exit(1)
