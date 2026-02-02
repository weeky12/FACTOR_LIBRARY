"""
验证期评估模块

功能:
1. 在验证期数据上评估个体表现
2. 返回完整指标（收益/夏普/回撤/胜率/交易数）
3. 支持批量评估前5名个体
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from datetime import datetime
import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from factors_3layer_main import calculate_all_factors_3layer
from ga_optimizer.fitness import backtest_reverse_signal_exit


class ValidationEvaluator:
    """验证期评估器"""

    def __init__(self, val_data: pd.DataFrame, symbol: str = "FG00"):
        """
        初始化验证期评估器

        参数:
            val_data: 验证期OHLCV数据
            symbol: 合约代码
        """
        self.val_data = val_data
        self.symbol = symbol

        # 预先计算验证期因子（提升效率）
        print(f"[ValidationEvaluator] 预计算验证期因子...")
        print(f"  数据长度: {len(val_data)}")

        self.val_factors_df = calculate_all_factors_3layer(
            val_data,
            n_jobs=8,  # 使用多核加速
            multiperiod=True
        )

        print(f"  因子维度: {self.val_factors_df.shape}")
        print(f"  预计算完成！")

    def evaluate_individual(self, individual, detailed: bool = False) -> Dict:
        """
        评估单个个体在验证期的表现

        参数:
            individual: GA个体对象（FactorChromosome类型）
            detailed: 是否返回详细交易记录

        返回:
            dict: 评估指标
                - return_pct: 总收益率(%)
                - sharpe_ratio: 夏普比率
                - max_drawdown: 最大回撤(%)
                - win_rate: 胜率(%)
                - trade_count: 交易次数
                - trade_details: 交易明细（如果detailed=True）
        """
        try:
            # 提取因子索引和阈值（支持FactorChromosome类型）
            if hasattr(individual, 'p0_factor_indices') and hasattr(individual, 'nonp0_factor_indices'):
                # FactorChromosome类型：合并P0和非P0因子索引
                factor_indices = np.concatenate([
                    individual.p0_factor_indices,
                    individual.nonp0_factor_indices
                ])
            elif hasattr(individual, 'factors'):
                factor_indices = individual.factors
            else:
                factor_indices = individual[0]  # 如果是tuple

            if hasattr(individual, 'thresholds'):
                thresholds = individual.thresholds
            else:
                thresholds = {
                    'long_threshold': 0.5,
                    'short_threshold': -0.5,
                    'exit_long_threshold': 0.3,
                    'exit_short_threshold': -0.3
                }

            # 提取选中因子
            selected_factors = self.val_factors_df.iloc[:, factor_indices]

            # 计算因子得分（简单平均）
            scores = selected_factors.mean(axis=1).fillna(0)

            # 生成信号
            signals = self._generate_signals(scores, thresholds)

            # 向量化回测
            result = backtest_reverse_signal_exit(
                signals=signals.values,
                open_prices=self.val_data['open'].values,
                close_prices=self.val_data['close'].values,
                multiplier=20,  # FG00合约乘数
                commission=0.0001,
                slippage=1,
                initial_capital=10000
            )

            # 构建返回结果
            metrics = {
                'return_pct': result['total_pnl'] / 10000 * 100,  # 转换为百分比
                'sharpe_ratio': result['sharpe_ratio'],
                'max_drawdown': abs(result['max_drawdown']) * 100,
                'win_rate': result['win_rate'] * 100,
                'trade_count': result['trade_count']
            }

            if detailed:
                metrics['trade_details'] = result.get('trades', [])

            return metrics

        except Exception as e:
            print(f"[WARNING] 个体评估失败: {e}")
            return {
                'return_pct': 0.0,
                'sharpe_ratio': 0.0,
                'max_drawdown': 100.0,
                'win_rate': 0.0,
                'trade_count': 0
            }

    def _generate_signals(self, scores: pd.Series, thresholds: Dict) -> pd.Series:
        """
        根据因子得分生成交易信号

        参数:
            scores: 因子得分序列
            thresholds: 阈值参数

        返回:
            signals: 信号序列（1=做多, -1=做空, 0=空仓）
        """
        signals = pd.Series(0, index=scores.index)

        # 做多信号
        signals[scores > thresholds['long_threshold']] = 1

        # 做空信号
        signals[scores < thresholds['short_threshold']] = -1

        # 反向信号出场逻辑
        position = 0
        for i in range(len(signals)):
            if position > 0:  # 持多
                if scores.iloc[i] < thresholds['exit_long_threshold']:
                    signals.iloc[i] = 0
                    position = 0
                elif signals.iloc[i] == -1:  # 反向信号
                    position = -1
                else:
                    signals.iloc[i] = 1

            elif position < 0:  # 持空
                if scores.iloc[i] > thresholds['exit_short_threshold']:
                    signals.iloc[i] = 0
                    position = 0
                elif signals.iloc[i] == 1:  # 反向信号
                    position = 1
                else:
                    signals.iloc[i] = -1
            else:
                if signals.iloc[i] == 1:
                    position = 1
                elif signals.iloc[i] == -1:
                    position = -1

        return signals

    def evaluate_top5(self, top5_individuals: List) -> List[Dict]:
        """
        批量评估前5名个体

        参数:
            top5_individuals: 前5名个体列表

        返回:
            results: 评估结果列表
        """
        print(f"\n{'='*80}")
        print(f"[ValidationEvaluator] 验证期评估前5名")
        print(f"{'='*80}")

        results = []
        for i, individual in enumerate(top5_individuals):
            print(f"\n评估第{i+1}名...")
            metrics = self.evaluate_individual(individual, detailed=False)

            print(f"  收益率: {metrics['return_pct']:.2f}%")
            print(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
            print(f"  最大回撤: {metrics['max_drawdown']:.2f}%")
            print(f"  胜率: {metrics['win_rate']:.2f}%")
            print(f"  交易次数: {metrics['trade_count']}")

            results.append({
                'rank': i + 1,
                'individual': individual,
                'metrics': metrics
            })

        return results

    def select_best_by_sharpe(self, results: List[Dict]) -> Dict:
        """
        从评估结果中选出验证期夏普比率最高的

        参数:
            results: 评估结果列表

        返回:
            best: 最优个体及其指标
        """
        sharpe_ratios = [r['metrics']['sharpe_ratio'] for r in results]
        best_idx = np.argmax(sharpe_ratios)

        best = results[best_idx]

        print(f"\n{'='*80}")
        print(f"验证期最优: 第{best['rank']}名")
        print(f"  验证期Sharpe: {best['metrics']['sharpe_ratio']:.2f}")
        print(f"  验证期收益: {best['metrics']['return_pct']:.2f}%")
        print(f"{'='*80}")

        return best


def test_validation_evaluator():
    """测试验证期评估器"""
    import pymysql

    # 加载验证期数据
    print("加载验证期数据...")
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

    print(f"验证期数据: {len(val_data)}条")

    # 创建评估器
    evaluator = ValidationEvaluator(val_data, symbol="FG00")

    # 模拟个体
    class MockIndividual:
        def __init__(self):
            self.factors = np.array([16, 2, 76, 48, 69, 13, 58, 62, 73, 81,
                                    45, 49, 398, 543, 238, 553, 546, 280, 119, 645])
            self.thresholds = {
                'long_threshold': 0.5,
                'short_threshold': -0.5,
                'exit_long_threshold': 0.3,
                'exit_short_threshold': -0.3
            }

    individual = MockIndividual()

    # 评估
    print("\n测试单个体评估...")
    metrics = evaluator.evaluate_individual(individual)

    print(f"\n评估结果:")
    print(f"  收益率: {metrics['return_pct']:.2f}%")
    print(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {metrics['max_drawdown']:.2f}%")
    print(f"  胜率: {metrics['win_rate']:.2f}%")
    print(f"  交易次数: {metrics['trade_count']}")


if __name__ == '__main__':
    test_validation_evaluator()
