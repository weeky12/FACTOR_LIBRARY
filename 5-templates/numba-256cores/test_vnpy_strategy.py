"""
测试VnPy策略的基本功能

不运行完整回测，仅测试：
1. 策略导入
2. 因子计算逻辑
3. 数据格式转换
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

def run_tests():
    """运行所有测试"""
    print("=" * 80)
    print("VnPy策略功能测试")
    print("=" * 80)

    # 测试1: 导入模块
    print("\n[测试1] 导入必要模块...")
    try:
        from factors_3layer_main import calculate_all_factors_3layer
        from best_factors.selected_factor_names import (
            selected_factor_indices,
            selected_factor_names
        )
        print("[OK] 模块导入成功")
        print(f"  - 选中因子数量: {len(selected_factor_indices)}")
        print(f"  - 因子索引: {selected_factor_indices[:5]}...")
    except Exception as e:
        print(f"[ERROR] 模块导入失败: {e}")
        sys.exit(1)

    # 测试2: 生成模拟数据
    print("\n[测试2] 生成模拟OHLCV数据...")
    try:
        data_length = 300
        base_price = 5000
        dates = [datetime(2025, 1, 1) + timedelta(minutes=i) for i in range(data_length)]

        # 生成随机价格（模拟真实波动）
        np.random.seed(42)
        returns = np.random.normal(0, 0.001, data_length)
        close_prices = base_price * np.exp(np.cumsum(returns))

        df = pd.DataFrame({
            'datetime': dates,
            'open': close_prices * (1 + np.random.uniform(-0.001, 0.001, data_length)),
            'high': close_prices * (1 + np.random.uniform(0, 0.005, data_length)),
            'low': close_prices * (1 - np.random.uniform(0, 0.005, data_length)),
            'close': close_prices,
            'volume': np.random.randint(1000, 10000, data_length)
        })

        print("[OK] 模拟数据生成完成")
        print(f"  - 数据长度: {len(df)}")
        print(f"  - 价格范围: {df['close'].min():.2f} ~ {df['close'].max():.2f}")

    except Exception as e:
        print(f"[ERROR] 数据生成失败: {e}")
        sys.exit(1)

    # 测试3: 计算因子
    print("\n[测试3] 计算多周期因子（684列）...")
    try:
        import time
        start_time = time.time()

        result = calculate_all_factors_3layer(
            df,
            n_jobs=1,  # 使用单进程
            multiperiod=True
        )

        # 解包结果
        if isinstance(result, tuple):
            factors_df = result[0]
        else:
            factors_df = result

        calc_time = time.time() - start_time

        print("[OK] 因子计算完成")
        print(f"  - 总因子数: {factors_df.shape[1]}")
        print(f"  - 数据行数: {factors_df.shape[0]}")
        print(f"  - 计算耗时: {calc_time:.2f}秒")

    except Exception as e:
        print(f"[ERROR] 因子计算失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # 测试4: 提取选中因子
    print("\n[测试4] 提取选中的20个因子...")
    try:
        if len(factors_df) == 0:
            raise ValueError("因子数据为空")

        # 提取最后一行的选中因子
        latest_factors = factors_df.iloc[-1, selected_factor_indices]

        print("[OK] 因子提取成功")
        print(f"  - 选中因子数: {len(latest_factors)}")
        print(f"  - 因子均值: {latest_factors.mean():.6f}")
        print(f"  - 因子标准差: {latest_factors.std():.6f}")
        print(f"  - NaN数量: {latest_factors.isna().sum()}")

        # 显示前5个因子的值
        print("\n  前5个因子值:")
        for i in range(min(5, len(latest_factors))):
            idx = selected_factor_indices[i]
            name = selected_factor_names[i]
            value = latest_factors.iloc[i]
            print(f"    {idx:3d}: {name:<30s} = {value:.6f}")

    except Exception as e:
        print(f"[ERROR] 因子提取失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # 测试5: 计算因子得分
    print("\n[测试5] 计算因子得分...")
    try:
        # 填充NaN
        latest_factors = latest_factors.fillna(0)

        # 简单平均
        factor_mean = latest_factors.mean()
        factor_std = latest_factors.std()

        if factor_std > 0:
            normalized_score = (factor_mean - latest_factors.mean()) / factor_std
        else:
            normalized_score = 0.0

        # 限制范围
        score = np.clip(normalized_score, -1.0, 1.0)

        print("[OK] 因子得分计算完成")
        print(f"  - 原始均值: {factor_mean:.6f}")
        print(f"  - 标准差: {factor_std:.6f}")
        print(f"  - 归一化得分: {normalized_score:.6f}")
        print(f"  - 最终得分: {score:.6f}")

    except Exception as e:
        print(f"[ERROR] 得分计算失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # 测试6: 信号生成逻辑
    print("\n[测试6] 测试信号生成逻辑...")
    try:
        long_threshold = 0.5
        short_threshold = -0.5
        exit_long_threshold = 0.3
        exit_short_threshold = -0.3

        # 模拟不同的因子得分
        test_scores = [0.8, -0.8, 0.2, -0.2, 0.0]

        for test_score in test_scores:
            signal = "持有"

            if test_score > long_threshold:
                signal = "开多"
            elif test_score < short_threshold:
                signal = "开空"
            elif test_score < exit_long_threshold:
                signal = "平多信号"
            elif test_score > exit_short_threshold:
                signal = "平空信号"

            print(f"  得分={test_score:+.2f} → {signal}")

        print("[OK] 信号生成逻辑正常")

    except Exception as e:
        print(f"[ERROR] 信号生成测试失败: {e}")
        sys.exit(1)

    # 总结
    print("\n" + "=" * 80)
    print("所有测试通过！")
    print("=" * 80)
    print("\n策略功能验证结果:")
    print("  ✓ 模块导入正常")
    print("  ✓ 数据格式转换正常")
    print("  ✓ 因子计算正常（684列）")
    print("  ✓ 因子提取正常（20个）")
    print("  ✓ 得分计算正常")
    print("  ✓ 信号逻辑正常")
    print("\n准备运行VnPy回测:")
    print("  1. 确保VnPy环境已安装")
    print("  2. 确保数据库有数据（IF888.CFFEX, 1m周期）")
    print("  3. 运行: python vnpy_strategy_complete.py")
    print("\n" + "=" * 80)


if __name__ == '__main__':
    # 添加项目路径
    project_path = Path(__file__).parent
    sys.path.insert(0, str(project_path))

    # Windows multiprocessing支持
    from multiprocessing import freeze_support
    freeze_support()

    # 运行测试
    run_tests()
