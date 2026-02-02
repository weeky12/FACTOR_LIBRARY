"""
VnPy XGBoost 固定持仓期策略模板
专门用于匹配 XGBoost 训练逻辑

基于架构：
- 参考 fg00_14a.py 的多周期数据管理
- 参考 fg00_skill_strategy_final.py 的XGBoost集成
- 匹配 train_fg00_NUMBA_256.py 的训练假设

核心特点：
- 固定持仓期出场（与训练一致）
- 支持 XGBoost 模型预测
- 完整的调试日志
- 性能统计

训练脚本位置：
- 本地：C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\train_fg00_NUMBA_256.py
- 服务器：/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores/train_fg00_NUMBA_256.py

作者：CTA-Quant v1.0
日期：2026-01-31
版本：v1.0
"""

import numpy as np
import talib
import pickle
from datetime import datetime
from vnpy_ctastrategy import (
    CtaTemplate,
    BarData,
    BarGenerator,
    ArrayManager,
)


class XGBoostFixedHoldingStrategy(CtaTemplate):
    """
    XGBoost 固定持仓期策略

    与训练逻辑保持一致：
    - bar[i]: 计算因子，生成信号
    - bar[i+1]: 限价单成交（约等于 open[i+1]）
    - bar[i+1+holding_period]: 固定持仓期后平仓
    """

    author = "XGBoost Fixed Holding v1.0"

    # ========== 策略参数 ==========
    # 交易参数
    fixed_size = 1              # 固定手数
    signal_threshold_long = 0.60   # 做多概率阈值
    signal_threshold_short = 0.40  # 做空概率阈值

    # 持仓参数
    holding_period = 10         # 固定持仓期（bar数）- 必须与训练一致！

    # 模型参数
    model_path = ""             # XGBoost 模型路径

    # ========== 策略变量 ==========
    current_pos = 0             # 当前持仓
    entry_price = 0.0           # 入场价格
    entry_bar_count = 0         # 入场bar计数
    signal_proba = 0.0          # 信号概率
    total_trades = 0            # 总交易次数
    winning_trades = 0          # 盈利次数

    # 参数列表
    parameters = [
        "fixed_size", "signal_threshold_long", "signal_threshold_short",
        "holding_period", "model_path"
    ]

    # 变量列表
    variables = [
        "current_pos", "entry_price", "entry_bar_count", "signal_proba",
        "total_trades", "winning_trades"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """初始化策略"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # K线管理器（只使用1分钟周期）
        self.bg = BarGenerator(self.on_bar)
        self.am = ArrayManager(size=500)

        # XGBoost 模型
        self.model = None

        # 性能统计
        self.trade_results = []  # 每笔交易结果

    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")

        # 加载 XGBoost 模型
        self.load_xgboost_model()

        # 加载历史数据
        self.load_bar(10)

    def on_start(self):
        """策略启动"""
        self.write_log("策略启动")
        self.write_log(f"持仓周期: {self.holding_period} bar")
        self.write_log(f"做多阈值: {self.signal_threshold_long}")
        self.write_log(f"做空阈值: {self.signal_threshold_short}")

    def on_stop(self):
        """策略停止"""
        self.write_log("策略停止")
        self.print_performance_summary()

    def load_xgboost_model(self):
        """
        加载 XGBoost 模型

        模型文件格式要求（与训练脚本保持一致）：
        - 使用 pickle 保存的字典
        - 必须包含键：'model' (XGBoost模型对象)
        - 可选包含键：'feature_cols' (特征列名列表)

        参考训练脚本：train_fg00_NUMBA_256.py
        """
        if not self.model_path:
            self.write_log("⚠️ 警告：未指定模型路径，策略将无法运行")
            return

        try:
            with open(self.model_path, 'rb') as f:
                data = pickle.load(f)
                self.model = data.get('model')
                self.feature_cols = data.get('feature_cols', [])

            self.write_log(f"✅ 模型加载成功: {self.model_path}")
            self.write_log(f"✅ 特征数量: {len(self.feature_cols)}")

        except Exception as e:
            self.write_log(f"❌ 模型加载失败: {str(e)}")

    def on_bar(self, bar: BarData):
        """K线回调"""
        # 更新数据管理器
        self.am.update_bar(bar)

        # 数据未初始化，跳过
        if not self.am.inited or self.model is None:
            return

        # ========== 固定持仓期检查 ==========
        if self.pos != 0:
            self.entry_bar_count += 1

            # 到达持仓期限，强制平仓
            if self.entry_bar_count >= self.holding_period:
                self.close_position(bar, "持仓期满")
                return

        # ========== 计算因子和预测 ==========
        factors = self.calculate_factors()

        if factors is None:
            return

        # XGBoost 预测
        X = np.array([factors]).reshape(1, -1)
        proba = self.model.predict_proba(X)[0][1]
        self.signal_proba = proba

        # ========== 生成信号 ==========
        signal = 0
        if proba >= self.signal_threshold_long:
            signal = 1  # 做多
        elif proba <= self.signal_threshold_short:
            signal = -1  # 做空

        # ========== 执行交易 ==========
        if signal != 0 and self.pos == 0:
            self.execute_trade(signal, bar)

        # 更新UI
        self.put_event()

    def calculate_factors(self) -> list:
        """
        计算因子

        ⚠️ 极其重要：因子计算逻辑必须与训练时完全一致！

        因子规模：
        - 基础因子数：245个（每个周期）
        - 应用周期：3个（1m/5m/15m）
        - 模型总特征：735个（245 × 3）

        必须保持一致的内容：
        1. 因子计算公式（每个指标的参数）
        2. 因子顺序（列表顺序必须与训练时相同）
        3. 数据类型（float/int）
        4. 缺失值处理方式
        5. 多周期数据使用（必须同时处理1m/5m/15m三个周期）

        不一致会导致：
        - 模型预测错误
        - 训练盈利但实盘亏损
        - 策略完全失效

        参考：
        - 训练脚本：train_fg00_NUMBA_256.py
        - 因子计算：factors_numba_parallel.py (calculate_all_factors_256cores)
        - 因子库：factor-library-732/ (588个因子定义，扩展到735个)

        返回:
            list: 735个因子值列表，顺序必须与模型训练时一致
        """
        try:
            # 获取价格数据
            close = self.am.close_array
            high = self.am.high_array
            low = self.am.low_array
            opens = self.am.open_array

            # ========== 示例：计算 10 个因子 ==========
            # 请根据实际训练的因子修改此部分

            # 1. DKX 相关
            dkx = (3 * close + low + opens + high) / 6.0
            madkx = talib.SMA(dkx, 10)

            p0_dkx = dkx[-1]
            p0_dkx_bull = 1.0 if dkx[-1] > madkx[-1] else 0.0

            # 2. KDJ
            slowk, slowd = talib.STOCH(high, low, close, 9, 3, 3)
            p0_kdj_under20 = 1.0 if slowk[-1] < 20 else 0.0

            # 3. 组合因子
            p0_long_combo = 1.0 if (dkx[-1] > madkx[-1] and
                                   dkx[-2] <= madkx[-2] and
                                   slowk[-1] > 80) else 0.0

            # 4. MACD
            macd_dif, macd_dea, macd_hist = talib.MACD(close, 12, 26, 9)
            p0_macd_dif = macd_dif[-1]

            # 5. ATR
            p0_atr = talib.ATR(high, low, close, 14)[-1]

            # 6. 简单均线
            sma5 = talib.SMA(close, 5)[-1]
            sma10 = talib.SMA(close, 10)[-1]
            ema5 = talib.EMA(close, 5)[-1]

            # 7. ROC
            roc5 = talib.ROC(close, 5)[-1]

            # 按照训练时的顺序返回
            factors = [
                p0_long_combo,
                p0_macd_dif,
                p0_dkx,
                p0_atr,
                p0_kdj_under20,
                p0_dkx_bull,
                sma5,
                roc5,
                ema5,
                sma10
            ]

            return factors

        except Exception as e:
            self.write_log(f"❌ 因子计算错误: {str(e)}")
            return None

    def execute_trade(self, signal: int, bar: BarData):
        """
        执行交易

        重要说明：
        - 使用 bar.close_price 下限价单
        - VnPy回测：限价单在下一根bar开盘时尝试成交
        - 实际成交价：约等于 open[i+1]（与训练假设一致）
        - 训练脚本假设：信号在bar[i]，入场在open[i+1]

        匹配性验证：
        - 训练入场价：open[i+1]
        - VnPy实际入场价：open[i+1]（通过限价单机制实现）
        - ✅ 逻辑一致

        参数:
            signal: 1=做多, -1=做空
            bar: 当前K线
        """
        if signal == 1:
            # 做多
            self.buy(bar.close_price, self.fixed_size)
            self.entry_price = bar.close_price
            self.entry_bar_count = 0  # 重置计数器
            self.write_log(
                f"🔵 做多开仓 | 价格: {bar.close_price:.2f} | "
                f"概率: {self.signal_proba:.3f} | "
                f"时间: {bar.datetime}"
            )

        elif signal == -1:
            # 做空
            self.short(bar.close_price, self.fixed_size)
            self.entry_price = bar.close_price
            self.entry_bar_count = 0
            self.write_log(
                f"🔴 做空开仓 | 价格: {bar.close_price:.2f} | "
                f"概率: {self.signal_proba:.3f} | "
                f"时间: {bar.datetime}"
            )

    def close_position(self, bar: BarData, reason: str):
        """
        平仓

        参数:
            bar: 当前K线
            reason: 平仓原因
        """
        if self.pos == 0:
            return

        # 计算盈亏
        if self.pos > 0:
            # 平多
            pnl = (bar.close_price - self.entry_price) * self.pos
            self.sell(bar.close_price, abs(self.pos))
            direction = "多"
        else:
            # 平空
            pnl = (self.entry_price - bar.close_price) * abs(self.pos)
            self.cover(bar.close_price, abs(self.pos))
            direction = "空"

        # 统计
        self.total_trades += 1
        if pnl > 0:
            self.winning_trades += 1

        # 记录交易结果
        self.trade_results.append({
            'datetime': bar.datetime,
            'direction': direction,
            'entry_price': self.entry_price,
            'exit_price': bar.close_price,
            'pnl': pnl,
            'holding_bars': self.entry_bar_count,
            'reason': reason
        })

        # 日志
        symbol = "📈" if pnl > 0 else "📉"
        self.write_log(
            f"{symbol} 平{direction}仓 | 原因: {reason} | "
            f"持仓: {self.entry_bar_count}根bar | "
            f"入场: {self.entry_price:.2f} | "
            f"出场: {bar.close_price:.2f} | "
            f"盈亏: {pnl:.2f}"
        )

        # 重置状态
        self.entry_price = 0.0
        self.entry_bar_count = 0

    def print_performance_summary(self):
        """打印性能总结"""
        if self.total_trades == 0:
            self.write_log("无交易记录")
            return

        win_rate = self.winning_trades / self.total_trades * 100
        total_pnl = sum([t['pnl'] for t in self.trade_results])
        avg_pnl = total_pnl / self.total_trades

        self.write_log("=" * 60)
        self.write_log("📊 策略性能总结")
        self.write_log("=" * 60)
        self.write_log(f"总交易次数: {self.total_trades}")
        self.write_log(f"盈利次数: {self.winning_trades}")
        self.write_log(f"胜率: {win_rate:.2f}%")
        self.write_log(f"总盈亏: {total_pnl:.2f}")
        self.write_log(f"平均盈亏: {avg_pnl:.2f}")
        self.write_log("=" * 60)

    def on_order(self, order):
        """订单回调"""
        pass

    def on_trade(self, trade):
        """成交回调"""
        self.write_log(
            f"✅ 成交 | {trade.direction.value} | "
            f"{trade.volume}手 @ {trade.price:.2f}"
        )

    def on_stop_order(self, stop_order):
        """停止单回调"""
        pass


# ========== 使用示例 ==========

if __name__ == "__main__":
    """
    使用步骤：

    1. 准备 XGBoost 模型文件
       - 模型文件包含: model, feature_cols
       - 路径示例: D:/models/FG00_XGBoost_20260131.pkl

    2. 在 VnPy 中配置策略参数：
       {
           "fixed_size": 1,
           "signal_threshold_long": 0.60,
           "signal_threshold_short": 0.40,
           "holding_period": 10,  # ⚠️ 必须与训练时一致
           "model_path": "D:/models/FG00_XGBoost_20260131.pkl"
       }

    3. 启动策略并监控

    4. 观察：
       - 持仓期是否固定为 10 bar
       - 实盘收益是否接近回测收益
       - 如果差异大，继续排查其他因素
    """
    print("XGBoost 固定持仓期策略模板")
    print("请在 VnPy 中加载并配置参数")
