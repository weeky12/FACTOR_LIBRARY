"""
VnPy批量回测框架

功能:
1. 批量回测多个策略（10个候选）
2. 生成对比表格
3. 选出VnPy表现最优的策略
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, List
from datetime import datetime

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from vnpy_ctastrategy import (
    CtaTemplate,
    BarData,
    BarGenerator,
    ArrayManager,
)
from vnpy_ctastrategy.backtesting import BacktestingEngine
from vnpy.trader.constant import Direction, Interval

from factors_3layer_main import calculate_all_factors_3layer


class DynamicFactorStrategy(CtaTemplate):
    """动态因子策略（可配置因子索引）"""

    author = "CTA-Quant Team"

    # 策略参数（会被外部覆盖）
    long_threshold = 0.5
    short_threshold = -0.5
    exit_long_threshold = 0.3
    exit_short_threshold = -0.3
    fixed_size = 1
    recalc_interval = 5
    factor_window = 500

    # 动态设置
    factor_indices = []

    parameters = [
        "long_threshold",
        "short_threshold",
        "exit_long_threshold",
        "exit_short_threshold",
        "fixed_size",
        "recalc_interval",
        "factor_window"
    ]

    variables = ["factor_score", "bar_count"]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        self.bg = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_1min_bar)
        self.am = ArrayManager(size=600)

        self.factor_score = 0.0
        self.bar_count = 0

    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")
        self.write_log(f"  选中因子数: {len(self.factor_indices)}")

    def on_start(self):
        """策略启动"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止"""
        self.write_log("策略停止")

    def on_bar(self, bar: BarData):
        """1分钟K线更新"""
        self.bg.update_bar(bar)

    def on_1min_bar(self, bar: BarData):
        """1分钟窗口K线回调"""
        self.am.update_bar(bar)
        self.bar_count += 1

        if not self.am.inited or len(self.am.close_array) < 200:
            return

        # 定期重新计算因子
        if self.bar_count % self.recalc_interval == 0:
            try:
                self.factor_score = self.calculate_factor_score()
            except Exception as e:
                self.write_log(f"因子计算错误: {e}")
                return

        # 生成交易信号
        self.generate_signals(bar)
        self.put_event()

    def calculate_factor_score(self) -> float:
        """计算因子得分"""
        data_length = min(len(self.am.close_array), self.factor_window)

        df = pd.DataFrame({
            'datetime': [datetime.now()] * data_length,
            'open': self.am.open_array[-data_length:],
            'high': self.am.high_array[-data_length:],
            'low': self.am.low_array[-data_length:],
            'close': self.am.close_array[-data_length:],
            'volume': self.am.volume_array[-data_length:]
        })

        # 计算所有因子
        result = calculate_all_factors_3layer(df, n_jobs=1, multiperiod=True)
        factors_df = result[0] if isinstance(result, tuple) else result

        # 提取选中因子
        latest_factors = factors_df.iloc[-1, self.factor_indices]
        latest_factors = latest_factors.fillna(0)

        # 简单平均
        score = latest_factors.mean()

        return float(score)

    def generate_signals(self, bar: BarData):
        """生成交易信号"""
        if self.pos == 0:
            if self.factor_score > self.long_threshold:
                self.buy(bar.close_price, self.fixed_size)
            elif self.factor_score < self.short_threshold:
                self.short(bar.close_price, self.fixed_size)

        elif self.pos > 0:
            if self.factor_score < self.exit_long_threshold:
                self.sell(bar.close_price, abs(self.pos))
            elif self.factor_score < self.short_threshold:
                self.sell(bar.close_price, abs(self.pos))
                self.short(bar.close_price, self.fixed_size)

        elif self.pos < 0:
            if self.factor_score > self.exit_short_threshold:
                self.cover(bar.close_price, abs(self.pos))
            elif self.factor_score > self.long_threshold:
                self.cover(bar.close_price, abs(self.pos))
                self.buy(bar.close_price, self.fixed_size)


class VnPyBatchBacktester:
    """VnPy批量回测器"""

    def __init__(self, symbol: str, start: str, end: str, capital: float = 10000):
        """
        初始化批量回测器

        参数:
            symbol: 合约代码 (如 "FG00.CZCE")
            start: 开始日期 (如 "2025-07-01")
            end: 结束日期 (如 "2025-12-31")
            capital: 初始资金
        """
        self.symbol = symbol
        self.start = datetime.strptime(start, "%Y-%m-%d")
        self.end = datetime.strptime(end, "%Y-%m-%d")
        self.capital = capital

    def backtest_single(self, strategy_name: str, factors: np.ndarray, thresholds: Dict) -> Dict:
        """
        回测单个策略

        参数:
            strategy_name: 策略名称
            factors: 因子索引数组
            thresholds: 阈值参数

        返回:
            result: 回测结果字典
        """
        print(f"\n{'='*80}")
        print(f"VnPy回测: {strategy_name}")
        print(f"{'='*80}")

        # 创建回测引擎
        engine = BacktestingEngine()

        # 设置参数
        engine.set_parameters(
            vt_symbol=self.symbol,
            interval=Interval.MINUTE,
            start=self.start,
            end=self.end,
            rate=0.0001,  # 万1手续费
            slippage=1,   # 1跳滑点
            size=20,      # 合约乘数
            pricetick=1,  # 最小变动
            capital=self.capital
        )

        # 策略设置
        setting = {
            'long_threshold': thresholds.get('long_threshold', 0.5),
            'short_threshold': thresholds.get('short_threshold', -0.5),
            'exit_long_threshold': thresholds.get('exit_long_threshold', 0.3),
            'exit_short_threshold': thresholds.get('exit_short_threshold', -0.3),
            'fixed_size': 1,
            'recalc_interval': 5
        }

        # 设置因子索引（通过类属性）
        DynamicFactorStrategy.factor_indices = factors.tolist()

        # 添加策略
        engine.add_strategy(DynamicFactorStrategy, setting)

        # 加载数据
        print("加载数据...")
        engine.load_data()

        # 运行回测
        print("运行回测...")
        engine.run_backtesting()

        # 计算绩效
        print("计算绩效...")
        df = engine.calculate_result()
        stats = engine.calculate_statistics()

        print(f"\n回测完成!")
        print(f"  总收益: {stats['total_return']:.2f}%")
        print(f"  夏普比率: {stats['sharpe_ratio']:.2f}")
        print(f"  最大回撤: {stats['max_drawdown']:.2f}%")
        print(f"  胜率: {stats['win_rate']:.2f}%")
        print(f"  交易次数: {stats['total_trade_count']}")

        return {
            'name': strategy_name,
            'stats': stats,
            'trades': df
        }

    def batch_backtest(self, strategies: List[Dict]) -> List[Dict]:
        """
        批量回测多个策略

        参数:
            strategies: 策略列表，每个包含:
                - name: 策略名称
                - factors: 因子索引
                - thresholds: 阈值参数

        返回:
            results: 回测结果列表
        """
        print(f"\n{'='*80}")
        print(f"VnPy批量回测开始")
        print(f"{'='*80}")
        print(f"  合约: {self.symbol}")
        print(f"  周期: {self.start.date()} ~ {self.end.date()}")
        print(f"  策略数: {len(strategies)}")

        results = []

        for i, strategy in enumerate(strategies, 1):
            print(f"\n[{i}/{len(strategies)}] 回测: {strategy['name']}")

            result = self.backtest_single(
                strategy_name=strategy['name'],
                factors=strategy['factors'],
                thresholds=strategy['thresholds']
            )

            results.append(result)

        return results

    def generate_comparison_table(self, results: List[Dict]):
        """生成对比表格"""
        print(f"\n{'='*80}")
        print("VnPy回测对比结果")
        print(f"{'='*80}\n")

        # 表头
        headers = ['策略名称', '总收益%', '夏普比率', '最大回撤%', '胜率%', '交易次数']
        col_widths = [15, 12, 12, 12, 10, 10]

        # 打印表头
        header_line = '  '.join([h.ljust(w) for h, w in zip(headers, col_widths)])
        print(header_line)
        print('-' * len(header_line))

        # 打印数据
        for r in results:
            stats = r['stats']
            row = [
                r['name'].ljust(col_widths[0]),
                f"{stats['total_return']:.2f}".rjust(col_widths[1]),
                f"{stats['sharpe_ratio']:.2f}".rjust(col_widths[2]),
                f"{stats['max_drawdown']:.2f}".rjust(col_widths[3]),
                f"{stats['win_rate']:.2f}".rjust(col_widths[4]),
                f"{stats['total_trade_count']}".rjust(col_widths[5])
            ]
            print('  '.join(row))

        # 找出最优
        best_idx = np.argmax([r['stats']['sharpe_ratio'] for r in results])
        best = results[best_idx]

        print(f"\n{'='*80}")
        print(f"✨ 最优策略: {best['name']}")
        print(f"  VnPy Sharpe: {best['stats']['sharpe_ratio']:.2f}")
        print(f"  VnPy收益: {best['stats']['total_return']:.2f}%")
        print(f"  VnPy回撤: {best['stats']['max_drawdown']:.2f}%")
        print(f"  VnPy胜率: {best['stats']['win_rate']:.2f}%")
        print(f"{'='*80}")

        return best


if __name__ == '__main__':
    # 测试示例
    batcher = VnPyBatchBacktester(
        symbol="FG00.CZCE",
        start="2025-07-01",
        end="2025-07-08",  # 测试7天
        capital=10000
    )

    # 模拟策略
    test_strategies = [
        {
            'name': 'gen1_best',
            'factors': np.array([16, 2, 76, 48, 69, 13, 58, 62, 73, 81,
                                45, 49, 398, 543, 238, 553, 546, 280, 119, 645]),
            'thresholds': {
                'long_threshold': 0.5,
                'short_threshold': -0.5,
                'exit_long_threshold': 0.3,
                'exit_short_threshold': -0.3
            }
        }
    ]

    results = batcher.batch_backtest(test_strategies)
    batcher.generate_comparison_table(results)
