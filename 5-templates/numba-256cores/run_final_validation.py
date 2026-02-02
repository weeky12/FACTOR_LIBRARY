#!/usr/bin/env python3
"""
最终验证测试 - Validation + VnPy回测

目的：验证GA最优个体的实际表现
流程：
1. 加载gen_0009.pkl最优个体
2. 验证期向量化回测
3. VnPy事件驱动回测
4. 一致性检查
"""

import sys
from pathlib import Path
import pickle
import pymysql
import pandas as pd
import numpy as np

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from validation_evaluator import ValidationEvaluator
from vnpy_batch_backtest_optimized import VnPyBatchBacktesterOptimized


def load_validation_data():
    """加载验证期数据"""
    print("\n" + "="*80)
    print("Step 1: 加载验证期数据")
    print("="*80)

    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='open_pwd',
        database='vnpy'
    )

    query = """
        SELECT datetime, open_price as open, high_price as high,
               low_price as low, close_price as close, volume
        FROM dbbardata
        WHERE symbol = 'FG00'
        AND datetime >= '2025-07-01'
        AND datetime <= '2025-12-31'
        ORDER BY datetime
    """

    val_data = pd.read_sql(query, conn)
    conn.close()

    print(f"  加载完成: {len(val_data)}条")
    return val_data


def run_validation():
    """运行完整验证流程"""

    print("="*80)
    print("FG00 GA优化最终验证测试")
    print("="*80)

    # Step 1: 加载数据
    val_data = load_validation_data()

    # Step 2: 创建验证期评估器
    print("\n" + "="*80)
    print("Step 2: 创建验证期评估器（预计算因子）")
    print("="*80)

    evaluator = ValidationEvaluator(val_data, symbol="FG00")

    # Step 3: 加载最优个体
    print("\n" + "="*80)
    print("Step 3: 加载最优个体（gen_0009.pkl）")
    print("="*80)

    checkpoint_path = Path(__file__).parent / "checkpoints_fg00" / "gen_0009.pkl"

    with open(checkpoint_path, 'rb') as f:
        checkpoint = pickle.load(f)

    if isinstance(checkpoint, dict):
        best_individual = checkpoint.get('best_individual')
        if best_individual is None:
            population = checkpoint.get('population', [])
            if population:
                best_individual = population[0]
    else:
        best_individual = checkpoint

    print(f"  最优个体加载成功")
    print(f"  训练期Sharpe: {best_individual.train_sharpe:.2f}")
    print(f"  训练期收益: {best_individual.train_return:.2f}%")

    # Step 4: 验证期向量化回测
    print("\n" + "="*80)
    print("Step 4: 验证期向量化回测")
    print("="*80)

    val_metrics = evaluator.evaluate_individual(best_individual)

    print(f"\n验证期表现（向量化）:")
    print(f"  收益率: {val_metrics['return_pct']:.2f}%")
    print(f"  夏普比率: {val_metrics['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {val_metrics['max_drawdown']:.2f}%")
    print(f"  胜率: {val_metrics['win_rate']:.2f}%")
    print(f"  交易次数: {val_metrics['trade_count']}")

    # Step 5: VnPy事件驱动回测
    print("\n" + "="*80)
    print("Step 5: VnPy事件驱动回测（优化版）")
    print("="*80)

    batcher = VnPyBatchBacktesterOptimized(
        symbol="FG00.CZCE",
        start="2025-07-01",
        end="2025-12-31",
        capital=10000
    )

    # 提取因子索引
    factor_indices = np.concatenate([
        best_individual.p0_factor_indices,
        best_individual.nonp0_factor_indices
    ])

    # 使用配置文件中的阈值（因为checkpoint中为空）
    thresholds = {
        'long_threshold': 0.6,
        'short_threshold': -0.6,
        'exit_long_threshold': -0.3,
        'exit_short_threshold': 0.3
    }

    strategies = [
        {
            'name': 'ga_best_gen9',
            'factors': factor_indices,
            'thresholds': thresholds
        }
    ]

    vnpy_results = batcher.batch_backtest(strategies)

    # Step 6: 一致性检查
    print("\n" + "="*80)
    print("Step 6: 向量化 vs VnPy一致性检查")
    print("="*80)

    vnpy_stats = vnpy_results[0]['stats']

    print(f"\n{'指标':<20} {'向量化回测':<15} {'VnPy回测':<15} {'差异':<15}")
    print("-" * 70)
    print(f"{'总收益%':<20} {val_metrics['return_pct']:<15.2f} {vnpy_stats['total_return']:<15.2f} {abs(val_metrics['return_pct']-vnpy_stats['total_return']):<15.2f}")
    print(f"{'夏普比率':<20} {val_metrics['sharpe_ratio']:<15.2f} {vnpy_stats['sharpe_ratio']:<15.2f} {abs(val_metrics['sharpe_ratio']-vnpy_stats['sharpe_ratio']):<15.2f}")
    print(f"{'最大回撤%':<20} {val_metrics['max_drawdown']:<15.2f} {vnpy_stats['max_drawdown']:<15.2f} {abs(val_metrics['max_drawdown']-vnpy_stats['max_drawdown']):<15.2f}")
    print(f"{'胜率%':<20} {val_metrics['win_rate']:<15.2f} {vnpy_stats['win_rate']:<15.2f} {abs(val_metrics['win_rate']-vnpy_stats['win_rate']):<15.2f}")

    # 判断一致性
    if val_metrics['sharpe_ratio'] != 0:
        sharpe_diff_pct = abs(val_metrics['sharpe_ratio'] - vnpy_stats['sharpe_ratio']) / abs(val_metrics['sharpe_ratio']) * 100
    else:
        sharpe_diff_pct = 100.0

    print(f"\n{'='*80}")
    print("一致性检查结果:")
    if sharpe_diff_pct < 15:
        print(f"  ✅ 通过 - 夏普比率差异 {sharpe_diff_pct:.1f}% (< 15%)")
        print("  向量化回测与VnPy回测结果基本一致")
        passed = True
    else:
        print(f"  ⚠️  警告 - 夏普比率差异 {sharpe_diff_pct:.1f}% (>= 15%)")
        print("  需要检查逻辑一致性")
        passed = False
    print("=" * 80)

    # 生成报告
    report = f"""
# FG00 GA优化最终验证报告

**生成时间**: {pd.Timestamp.now()}
**合约**: FG00.CZCE
**训练期**: 2023-01-01 ~ 2025-06-30
**验证期**: 2025-07-01 ~ 2025-12-31

## 1. GA优化结果

**配置**:
- 种群: 20,000个体
- 代数: 10代
- 核心: 256核
- 因子: 20个（684列中选择）

**最优个体演进**:
- 第1代: 适应度 0.1382（Sharpe 0.23）
- 第2代: 适应度 0.2487（Sharpe 0.28）
- 第4代: 适应度 1.0167（Sharpe 1.35）
- 第9代: 适应度 1.2120 ⭐最终最优

**训练期表现**:
- Sharpe比率: {best_individual.train_sharpe:.2f}
- 收益率: {best_individual.train_return:.2f}%
- 最大回撤: {best_individual.train_max_drawdown:.2f}%
- 胜率: {best_individual.train_win_rate:.2f}%

## 2. 验证期回测对比

| 指标 | 向量化回测 | VnPy回测 | 差异 |
|------|-----------|---------|------|
| 总收益% | {val_metrics['return_pct']:.2f} | {vnpy_stats['total_return']:.2f} | {abs(val_metrics['return_pct']-vnpy_stats['total_return']):.2f} |
| 夏普比率 | {val_metrics['sharpe_ratio']:.2f} | {vnpy_stats['sharpe_ratio']:.2f} | {abs(val_metrics['sharpe_ratio']-vnpy_stats['sharpe_ratio']):.2f} |
| 最大回撤% | {val_metrics['max_drawdown']:.2f} | {vnpy_stats['max_drawdown']:.2f} | {abs(val_metrics['max_drawdown']-vnpy_stats['max_drawdown']):.2f} |
| 胜率% | {val_metrics['win_rate']:.2f} | {vnpy_stats['win_rate']:.2f} | {abs(val_metrics['win_rate']-vnpy_stats['win_rate']):.2f} |
| 交易次数 | {val_metrics['trade_count']} | {vnpy_stats['total_trade_count']} | {abs(val_metrics['trade_count']-vnpy_stats['total_trade_count'])} |

## 3. 一致性检查

**夏普比率差异**: {sharpe_diff_pct:.1f}%

**结论**: {"✅ 通过（<15%）" if passed else "⚠️ 未通过（>=15%）"}

## 4. 因子组合

**P0因子**: {list(best_individual.p0_factor_indices)}
**非P0因子**: {list(best_individual.nonp0_factor_indices)}

**阈值参数**:
{best_individual.thresholds}

## 5. 下一步建议

{"- ✅ 可以部署实盘测试" if passed else "- ⚠️ 需要进一步调查差异原因"}
- 建议小资金验证3-6个月
- 监控实盘与回测的偏差
"""

    # 保存报告
    report_path = Path(__file__).parent / "FINAL_VALIDATION_REPORT.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"\n报告已保存: {report_path}")

    return passed


if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()

    try:
        passed = run_validation()
        sys.exit(0 if passed else 1)
    except Exception as e:
        print(f"\n[错误] 验证失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
