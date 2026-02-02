"""
VnPy事件驱动回测策略 - GA优化20因子组合（完整实现版）

**最优个体表现**:
- 训练收益率: 3.31%
- 训练夏普比率: 24.47
- 训练最大回撤: 0.00%
- 训练胜率: 100%

**因子组合**: 20个精选因子（13个1m + 3个5m + 4个15m）

创建时间: 2026-02-01 17:15
"""

import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from vnpy_ctastrategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    BarGenerator,
    ArrayManager,
)
from vnpy.trader.constant import Direction
import numpy as np
import pandas as pd
from typing import Dict, List
from datetime import datetime

# 导入因子计算模块
from factors_3layer_main import calculate_all_factors_3layer
from best_factors.selected_factor_names import selected_factor_indices, selected_factor_names


class GAFactorStrategy(CtaTemplate):
    """
    遗传算法优化的20因子组合策略

    使用多周期因子（1m/5m/15m）生成交易信号
    """

    author = "CTA-Quant Team"

    # 策略参数
    long_threshold = 0.5        # 多头阈值
    short_threshold = -0.5      # 空头阈值
    exit_long_threshold = 0.3   # 平多阈值
    exit_short_threshold = -0.3  # 平空阈值

    fixed_size = 1              # 固定手数

    # 因子计算参数
    min_data_length = 300       # 最小数据长度（计算多周期因子需要）
    recalc_interval = 5         # 重新计算因子的间隔（每N根K线）

    # 策略变量
    current_pos = 0             # 当前持仓
    factor_score = 0.0          # 最新因子得分
    bar_count = 0               # K线计数器
    last_factors = None         # 缓存的因子值
    factor_update_time = None   # 因子更新时间

    parameters = [
        "long_threshold",
        "short_threshold",
        "exit_long_threshold",
        "exit_short_threshold",
        "fixed_size",
        "recalc_interval"
    ]

    variables = [
        "current_pos",
        "factor_score",
        "bar_count"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """构造函数"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # 初始化Bar生成器和数组管理器
        self.bg = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_1min_bar)
        self.am = ArrayManager(size=500)  # 保存500根K线（多周期需要更多数据）

        # 因子索引和名称（从GA优化结果加载）
        self.factor_indices = selected_factor_indices
        self.factor_names = selected_factor_names

        self.write_log("=" * 80)
        self.write_log("策略初始化完成")
        self.write_log(f"  策略名称: {strategy_name}")
        self.write_log(f"  合约代码: {vt_symbol}")
        self.write_log(f"  因子数量: {len(self.factor_indices)}")
        self.write_log(f"  多头阈值: {self.long_threshold}")
        self.write_log(f"  空头阈值: {self.short_threshold}")
        self.write_log("=" * 80)

    def on_init(self):
        """策略初始化回调"""
        self.write_log("策略初始化中...")
        self.load_bar(10)  # 加载10天历史数据
        self.write_log("历史数据加载完成")

    def on_start(self):
        """策略启动回调"""
        self.write_log("=" * 80)
        self.write_log("策略启动")
        self.write_log("=" * 80)

    def on_stop(self):
        """策略停止回调"""
        self.write_log("=" * 80)
        self.write_log("策略停止")
        self.write_log("=" * 80)

    def on_tick(self, tick: TickData):
        """Tick数据更新回调"""
        self.bg.update_tick(tick)

    def on_bar(self, bar: BarData):
        """1分钟K线更新回调"""
        self.bg.update_bar(bar)

    def on_1min_bar(self, bar: BarData):
        """1分钟窗口K线回调"""
        # 更新数组管理器
        self.am.update_bar(bar)
        self.bar_count += 1

        # 检查数据是否充足
        if not self.am.inited or len(self.am.close_array) < self.min_data_length:
            return

        # 计算因子得分（每N根K线重新计算一次）
        if self.bar_count % self.recalc_interval == 0:
            try:
                self.factor_score = self.calculate_factor_score()
                self.factor_update_time = bar.datetime

                # 记录因子得分（每50根K线记录一次）
                if self.bar_count % 50 == 0:
                    self.write_log(
                        f"[{bar.datetime}] 因子得分: {self.factor_score:.4f}, "
                        f"持仓: {self.pos}"
                    )
            except Exception as e:
                self.write_log(f"因子计算错误: {e}")
                return

        # 生成交易信号
        self.generate_signals(bar)

        # 同步数据到图表
        self.put_event()

    def calculate_factor_score(self) -> float:
        """
        计算20个因子的加权得分

        流程:
        1. 从ArrayManager提取OHLCV数据
        2. 构建DataFrame
        3. 计算多周期因子（684列）
        4. 提取选中的20个因子
        5. 归一化并计算加权平均

        返回:
            float: 因子得分（-1到1之间）
        """
        try:
            # 步骤1: 提取数据（使用最近的数据）
            data_length = min(len(self.am.close_array), 500)

            df = pd.DataFrame({
                'datetime': [datetime.now()] * data_length,  # 占位时间戳
                'open': self.am.open_array[-data_length:],
                'high': self.am.high_array[-data_length:],
                'low': self.am.low_array[-data_length:],
                'close': self.am.close_array[-data_length:],
                'volume': self.am.volume_array[-data_length:]
            })

            # 补充实际时间戳（如果可用）
            # VnPy的ArrayManager没有存储datetime，这里用当前时间倒推
            # 实际使用时可能需要从bar历史中获取
            from datetime import timedelta
            base_time = datetime.now()
            df['datetime'] = [base_time - timedelta(minutes=data_length-i-1)
                             for i in range(data_length)]

            # 步骤2: 计算多周期因子（684列）
            # 注意：这里使用n_jobs=1避免VnPy环境中的并发问题
            result = calculate_all_factors_3layer(
                df,
                n_jobs=1,  # VnPy环境中使用单进程
                multiperiod=True  # 计算多周期因子
            )

            # 解包结果
            if isinstance(result, tuple):
                factors_df = result[0]
            else:
                factors_df = result

            # 步骤3: 提取最新一行的选中因子
            if len(factors_df) == 0:
                return 0.0

            latest_factors = factors_df.iloc[-1, self.factor_indices]

            # 步骤4: 处理NaN值
            latest_factors = latest_factors.fillna(0)

            # 步骤5: 归一化（简单方法：标准化）
            # 注意：这里使用简单平均，实际可以根据IC加权
            factor_mean = latest_factors.mean()
            factor_std = latest_factors.std()

            if factor_std > 0:
                normalized_score = (factor_mean - latest_factors.mean()) / factor_std
            else:
                normalized_score = 0.0

            # 限制在[-1, 1]范围内
            score = np.clip(normalized_score, -1.0, 1.0)

            # 缓存因子值
            self.last_factors = latest_factors

            return float(score)

        except Exception as e:
            self.write_log(f"因子计算异常: {str(e)}")
            # 返回上次的得分或0
            return self.factor_score if hasattr(self, 'factor_score') else 0.0

    def generate_signals(self, bar: BarData):
        """
        生成交易信号

        逻辑:
        - factor_score > long_threshold: 开多
        - factor_score < short_threshold: 开空
        - 多头持仓 + factor_score < exit_long_threshold: 平多
        - 空头持仓 + factor_score > exit_short_threshold: 平空
        """
        # 获取当前持仓
        pos = self.pos

        # 多头信号
        if self.factor_score > self.long_threshold:
            if pos == 0:
                # 开多
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 开多信号: 因子得分={self.factor_score:.4f}"
                )
            elif pos < 0:
                # 先平空
                self.cover(bar.close_price, abs(pos))
                # 再开多
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 反手开多: 因子得分={self.factor_score:.4f}"
                )

        # 空头信号
        elif self.factor_score < self.short_threshold:
            if pos == 0:
                # 开空
                self.short(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 开空信号: 因子得分={self.factor_score:.4f}"
                )
            elif pos > 0:
                # 先平多
                self.sell(bar.close_price, pos)
                # 再开空
                self.short(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 反手开空: 因子得分={self.factor_score:.4f}"
                )

        # 平多信号
        elif pos > 0 and self.factor_score < self.exit_long_threshold:
            self.sell(bar.close_price, pos)
            self.write_log(
                f"[{bar.datetime}] 平多信号: 因子得分={self.factor_score:.4f}"
            )

        # 平空信号
        elif pos < 0 and self.factor_score > self.exit_short_threshold:
            self.cover(bar.close_price, abs(pos))
            self.write_log(
                f"[{bar.datetime}] 平空信号: 因子得分={self.factor_score:.4f}"
            )

    def on_order(self, order: OrderData):
        """订单更新回调"""
        pass

    def on_trade(self, trade: TradeData):
        """成交更新回调"""
        self.write_log(
            f"[{trade.datetime}] 成交: {trade.direction.value} "
            f"{trade.volume}手 @ {trade.price}"
        )
        self.put_event()

    def on_stop_order(self, stop_order: StopOrder):
        """停止单更新回调"""
        pass


# ===================== 回测脚本 =====================

def run_backtest(
    start_date: str = "2023-01-01",
    end_date: str = "2025-12-31",
    capital: float = 50000,
    rate: float = 0.0002,
    slippage: float = 2
):
    """
    运行VnPy回测

    参数:
        start_date: 开始日期
        end_date: 结束日期
        capital: 初始资金
        rate: 手续费率
        slippage: 滑点

    返回:
        engine: 回测引擎
        df: 成交记录
        stats: 统计指标
    """
    from vnpy_ctastrategy.backtesting import BacktestingEngine
    from datetime import datetime as dt

    print("=" * 80)
    print("VnPy回测开始")
    print("=" * 80)

    # 创建回测引擎
    engine = BacktestingEngine()

    # 设置回测参数
    engine.set_parameters(
        vt_symbol="FG00.CZCE",
        interval="1m",
        start=dt.strptime(start_date, "%Y-%m-%d"),
        end=dt.strptime(end_date, "%Y-%m-%d"),
        rate=rate,          # 手续费
        slippage=slippage,  # 滑点
        size=20,            # 合约乘数（玻璃20吨/手）
        pricetick=1,        # 最小价格变动（玻璃1元/吨）
        capital=capital,    # 初始资金
    )

    print(f"\n回测参数:")
    print(f"  合约: FG00.CZCE（玻璃期货）")
    print(f"  周期: 1分钟")
    print(f"  开始: {start_date}")
    print(f"  结束: {end_date}")
    print(f"  资金: {capital:,.0f}")
    print(f"  手续费: {rate*100:.4f}%")
    print(f"  滑点: {slippage}跳")

    # 添加策略
    engine.add_strategy(GAFactorStrategy, {})

    # 加载数据
    print("\n正在加载数据...")
    engine.load_data()
    print("数据加载完成")

    # 运行回测
    print("\n正在运行回测...")
    engine.run_backtesting()
    print("回测完成")

    # 计算绩效
    print("\n正在计算绩效...")
    df = engine.calculate_result()
    stats = engine.calculate_statistics()

    # 打印结果
    print("\n" + "=" * 80)
    print("VnPy回测结果")
    print("=" * 80)

    for key, value in stats.items():
        if isinstance(value, float):
            print(f"{key:.<40} {value:.4f}")
        else:
            print(f"{key:.<40} {value}")

    # 对比向量化回测
    print("\n" + "=" * 80)
    print("对比向量化回测")
    print("=" * 80)

    vectorized_return = 3.31
    vectorized_sharpe = 24.47
    vectorized_drawdown = 0.00

    vnpy_return = stats.get('total_return', 0)
    vnpy_sharpe = stats.get('sharpe_ratio', 0)
    vnpy_drawdown = stats.get('max_drawdown', 0)

    print(f"{'指标':<20} {'向量化回测':<15} {'VnPy回测':<15} {'差异':<15}")
    print("-" * 80)
    print(f"{'总收益率(%)':<20} {vectorized_return:<15.2f} {vnpy_return:<15.2f} "
          f"{vnpy_return-vectorized_return:<15.2f}")
    print(f"{'夏普比率':<20} {vectorized_sharpe:<15.2f} {vnpy_sharpe:<15.2f} "
          f"{vnpy_sharpe-vectorized_sharpe:<15.2f}")
    print(f"{'最大回撤(%)':<20} {vectorized_drawdown:<15.2f} {vnpy_drawdown:<15.2f} "
          f"{vnpy_drawdown-vectorized_drawdown:<15.2f}")

    # 生成报告
    generate_report(stats, df)

    # 显示图表（可选）
    try:
        engine.show_chart()
    except:
        print("\n[提示] 无法显示图表（可能是无GUI环境）")

    return engine, df, stats


def generate_report(stats: dict, trades_df: pd.DataFrame):
    """
    生成回测报告

    参数:
        stats: 统计指标字典
        trades_df: 成交记录DataFrame
    """
    report_path = Path(__file__).parent / "VNPY_BACKTEST_RESULT.md"

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# VnPy回测结果报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        f.write("## 统计指标\n\n")
        f.write("| 指标 | 值 |\n")
        f.write("|------|-----|\n")
        for key, value in stats.items():
            if isinstance(value, float):
                f.write(f"| {key} | {value:.4f} |\n")
            else:
                f.write(f"| {key} | {value} |\n")

        f.write("\n---\n\n")
        f.write("## 成交记录\n\n")
        f.write(f"总成交笔数: {len(trades_df)}\n\n")

        if len(trades_df) > 0:
            f.write("前10笔成交:\n\n")
            f.write(trades_df.head(10).to_markdown(index=False))

        f.write("\n\n---\n\n")
        f.write("**报告结束**\n")

    print(f"\n[报告] 已保存到: {report_path}")


if __name__ == "__main__":
    # Windows multiprocessing支持
    from multiprocessing import freeze_support
    freeze_support()

    # 运行回测
    try:
        engine, df, stats = run_backtest(
            start_date="2023-01-01",
            end_date="2025-12-31",  # FG00完整数据期
            capital=50000,
            rate=0.0002,
            slippage=2
        )

        print("\n" + "=" * 80)
        print("回测完成！")
        print("=" * 80)

    except Exception as e:
        print(f"\n[错误] 回测失败: {e}")
        import traceback
        traceback.print_exc()
