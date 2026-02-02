"""
VnPy事件驱动回测策略 - 信号触发版本（数据验证）

**策略逻辑**:
- 做多信号(1): 开多或平空开多
- 做空信号(-1): 开空或平多开空
- 无信号(0): 保持当前仓位

**数据验证功能**:
- 记录每根bar的因子值到CSV
- 记录XGBoost模型预测信号
- 供向量化计算对比验证

创建时间: 2026-02-02
"""

import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

# VnPy导入（兼容3.x和4.x版本）
try:
    # VnPy 4.x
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
except ImportError:
    # VnPy 3.x
    from vnpy.app.cta_strategy import (
        CtaTemplate,
        StopOrder,
        TickData,
        BarData,
        TradeData,
        OrderData,
        BarGenerator,
        ArrayManager,
    )

from vnpy.trader.object import Direction
import numpy as np
import pandas as pd
from typing import Dict, List
from datetime import datetime
from collections import deque
import pickle

# 导入因子计算模块（方案1：高效选择性计算）
from calculate_selected_factors import SelectedFactorCalculator


class SC00SignalDrivenStrategy(CtaTemplate):
    """
    信号触发策略（数据验证版本）

    **核心功能**:
    1. 使用XGBoost三分类模型预测信号
    2. 记录每根bar的因子值和信号
    3. 供向量化计算对比验证
    """

    author = "CTA-Quant Team"

    # 策略参数
    model_path = ""             # XGBoost模型路径（必须设置）
    fixed_size = 1              # 固定手数
    enable_logging = True       # 启用因子值记录

    # 因子计算参数
    min_data_length = 500       # 最小数据长度
    factor_window_size = 500    # 因子计算窗口
    factor_n_jobs = 1           # 并行核心数

    # 策略变量
    current_pos = 0             # 当前持仓
    current_signal = 0          # 当前信号: -1=做空, 0=持仓, 1=做多
    bar_count = 0               # K线计数器
    last_factors = None         # 缓存的因子值
    xgb_model = None            # XGBoost模型

    # 数据记录
    factor_logs = []            # 因子值记录列表

    parameters = [
        "model_path",
        "fixed_size",
        "enable_logging"
    ]

    variables = [
        "current_pos",
        "current_signal",
        "bar_count"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """构造函数"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # 初始化Bar生成器和数组管理器
        self.bg = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_1min_bar)
        self.am = ArrayManager(size=500)

        # 性能优化：使用deque维护最近500根bar
        self.bar_deque = deque(maxlen=self.factor_window_size)

        # SC00最优20因子索引
        self.factor_indices = [
            2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
            119, 238, 280, 398, 543, 546, 553, 645
        ]

        # 初始化因子计算器
        self.factor_calculator = SelectedFactorCalculator(self.factor_indices)

        # 加载XGBoost模型
        if self.model_path and Path(self.model_path).exists():
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
                self.xgb_model = model_data['model']
            self.write_log(f"  模型已加载: {Path(self.model_path).name}")
        else:
            self.write_log(f"  [警告] 模型文件未找到: {self.model_path}")

        # 初始化数据记录
        self.factor_logs = []

        self.write_log("=" * 80)
        self.write_log("策略初始化完成")
        self.write_log(f"  策略名称: {strategy_name}")
        self.write_log(f"  合约代码: {vt_symbol}")
        self.write_log(f"  因子数量: {len(self.factor_indices)}")
        self.write_log(f"  模型路径: {self.model_path}")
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

        # 保存因子记录
        if self.enable_logging and len(self.factor_logs) > 0:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            csv_path = Path(__file__).parent / f"VNPY_FACTOR_LOG_{timestamp}.csv"

            df_log = pd.DataFrame(self.factor_logs)
            df_log.to_csv(csv_path, index=False, encoding='utf-8-sig')

            self.write_log(f"因子记录已保存: {csv_path}")
            self.write_log(f"记录数量: {len(self.factor_logs)}")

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

        # 将bar数据加入deque
        bar_dict = {
            'datetime': bar.datetime,
            'open': bar.open_price,
            'high': bar.high_price,
            'low': bar.low_price,
            'close': bar.close_price,
            'volume': bar.volume
        }
        self.bar_deque.append(bar_dict)

        # 检查数据是否充足
        if not self.am.inited or len(self.bar_deque) < self.min_data_length:
            return

        # 检查模型是否已加载
        if self.xgb_model is None:
            return

        # 计算因子并生成信号
        try:
            # 计算因子
            df = pd.DataFrame(list(self.bar_deque))
            factors_df = self.factor_calculator.calculate(
                df,
                method='smart',
                n_jobs=self.factor_n_jobs
            )

            if len(factors_df) == 0:
                return

            # 提取最新因子
            latest_factors = factors_df.iloc[-1].fillna(0)
            self.last_factors = latest_factors

            # 使用XGBoost预测信号
            X = latest_factors.values.reshape(1, -1)
            signal_raw = self.xgb_model.predict(X)[0]  # 输出: 0, 1, 2

            # 映射回原始信号: 0→-1, 1→0, 2→1
            self.current_signal = int(signal_raw) - 1

            # 记录因子值和信号（供验证使用）
            if self.enable_logging:
                log_entry = {
                    'datetime': bar.datetime,
                    'signal': self.current_signal
                }
                # 添加所有因子值
                for i, factor_name in enumerate(factors_df.columns):
                    log_entry[factor_name] = latest_factors.iloc[i]

                self.factor_logs.append(log_entry)

                # 每100根bar输出一次
                if self.bar_count % 100 == 0:
                    self.write_log(
                        f"[{bar.datetime}] 信号={self.current_signal}, "
                        f"持仓={self.pos}, 记录数={len(self.factor_logs)}"
                    )

        except Exception as e:
            self.write_log(f"因子计算错误: {e}")
            return

        # 生成交易信号
        self.generate_signals(bar)

        # 同步数据到图表
        self.put_event()


    def generate_signals(self, bar: BarData):
        """
        信号触发交易逻辑

        信号定义:
        - 1: 做多信号 → 开多或平空开多
        - -1: 做空信号 → 开空或平多开空
        - 0: 无信号 → 保持当前仓位
        """
        # 获取当前持仓
        pos = self.pos

        # 做多信号
        if self.current_signal == 1:
            if pos == 0:
                # 空仓 → 开多
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 开多: 信号={self.current_signal}"
                )
            elif pos < 0:
                # 空头 → 平空开多
                self.cover(bar.close_price, abs(pos))
                self.buy(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 平空开多: 信号={self.current_signal}"
                )

        # 做空信号
        elif self.current_signal == -1:
            if pos == 0:
                # 空仓 → 开空
                self.short(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 开空: 信号={self.current_signal}"
                )
            elif pos > 0:
                # 多头 → 平多开空
                self.sell(bar.close_price, pos)
                self.short(bar.close_price, self.fixed_size)
                self.write_log(
                    f"[{bar.datetime}] 平多开空: 信号={self.current_signal}"
                )

        # 无信号(0) → 保持当前仓位，不操作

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
    model_path: str,
    start_date: str = "2023-01-01",
    end_date: str = "2025-12-31",
    capital: float = 50000,
    rate: float = 0.0002,
    slippage: float = 2
):
    """
    运行VnPy回测

    参数:
        model_path: XGBoost模型路径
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
    from vnpy.app.cta_strategy.backtesting import BacktestingEngine
    from datetime import datetime as dt

    print("=" * 80)
    print("VnPy信号触发回测开始")
    print("=" * 80)

    # 创建回测引擎
    engine = BacktestingEngine()

    # 设置回测参数
    engine.set_parameters(
        vt_symbol="sc00.INE",
        interval="1m",
        start=dt.strptime(start_date, "%Y-%m-%d"),
        end=dt.strptime(end_date, "%Y-%m-%d"),
        rate=rate,
        slippage=slippage,
        size=1000,  # 合约乘数
        pricetick=0.1,
        capital=capital,
    )

    print(f"\n回测参数:")
    print(f"  合约: sc00.INE")
    print(f"  周期: 1分钟")
    print(f"  开始: {start_date}")
    print(f"  结束: {end_date}")
    print(f"  资金: {capital:,.0f}")
    print(f"  模型: {Path(model_path).name}")

    # 添加策略（传入模型路径）
    engine.add_strategy(SC00SignalDrivenStrategy, {
        "model_path": model_path,
        "enable_logging": True
    })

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

    # 查找最新的模型文件
    model_files = list(Path('.').glob('SC00_SignalDriven_*.pkl'))
    if not model_files:
        print("[ERROR] 未找到模型文件，请先运行 train_sc00_signal_driven.py")
        sys.exit(1)

    model_path = max(model_files, key=lambda p: p.stat().st_mtime)
    print(f"使用模型: {model_path}\n")

    # 运行回测
    try:
        engine, df, stats = run_backtest(
            model_path=str(model_path),
            start_date="2023-01-01",
            end_date="2025-10-27",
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
