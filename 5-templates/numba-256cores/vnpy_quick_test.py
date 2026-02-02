"""
VnPy策略快速测试 - 1个月数据

目的: 快速验证策略逻辑正确性
"""

import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from vnpy_strategy_sc00 import run_backtest

if __name__ == "__main__":
    # Windows multiprocessing支持
    from multiprocessing import freeze_support
    freeze_support()

    print("=" * 80)
    print("VnPy快速测试 - 1个月数据")
    print("=" * 80)

    # 运行3天回测（快速验证）
    try:
        engine, df, stats = run_backtest(
            start_date="2025-01-06",  # 周一
            end_date="2025-01-08",    # 周三（3天测试）
            capital=50000,
            rate=0.0002,
            slippage=2
        )

        print("\n" + "=" * 80)
        print("快速测试完成！")
        print("=" * 80)

    except Exception as e:
        print(f"\n[错误] 回测失败: {e}")
        import traceback
        traceback.print_exc()
