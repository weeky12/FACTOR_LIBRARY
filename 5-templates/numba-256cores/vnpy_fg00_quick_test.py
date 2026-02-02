"""
VnPy FG00快速测试 - 3天数据

目的: 快速验证策略逻辑和性能
合约: FG00.CZCE（玻璃期货）
周期: 2025-01-06 至 2025-01-08（3天）
"""

import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from vnpy_strategy_fg00 import run_backtest

if __name__ == "__main__":
    # Windows multiprocessing支持
    from multiprocessing import freeze_support
    freeze_support()

    print("=" * 80)
    print("VnPy FG00快速测试 - 3天数据")
    print("=" * 80)

    # 运行3天回测（2025-01-06至2025-01-08）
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

        # 显示关键统计
        if stats:
            print("\n关键指标:")
            print(f"  总收益: {stats.get('total_return', 0):.2f}%")
            print(f"  夏普比率: {stats.get('sharpe_ratio', 0):.2f}")
            print(f"  最大回撤: {stats.get('max_drawdown', 0):.2f}%")
            print(f"  交易次数: {stats.get('total_trade_count', 0)}")

    except Exception as e:
        print(f"\n[错误] 回测失败: {e}")
        import traceback
        traceback.print_exc()
