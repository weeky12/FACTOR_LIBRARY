"""
VnPy XGBoost 验证策略 - 20260131
基于训练模型：FG00_XGBoost_NUMBA256_20260131_125915.pkl

训练结果：
- AUC: 0.8074
- Accuracy: 0.7708
- 训练时间: 0.9分钟
- 模型大小: 2.3 MB

验证目标：
- 确认固定10 bar持仓期逻辑正确
- 验证因子计算与训练一致
- 测试模型加载和预测功能

作者：CTA-Quant
日期：2026-01-31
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


class FG00XGBoostVerify20260131(CtaTemplate):
    """
    FG00 XGBoost 验证策略 (2026-01-31)

    模型文件：FG00_XGBoost_NUMBA256_20260131_125915.pkl
    持仓周期：固定 10 bar（与训练forward_window=10一致）
    """

    author = "FG00 XGBoost Verify 20260131"

    # ========== 策略参数 ==========
    # 交易参数
    fixed_size = 1              # 固定手数
    signal_threshold_long = 0.60   # 做多概率阈值
    signal_threshold_short = 0.40  # 做空概率阈值

    # 持仓参数
    holding_period = 10         # 固定持仓期（bar数）- 与训练一致

    # 模型参数
    model_path = "/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores/FG00_XGBoost_NUMBA256_20260131_140151.pkl"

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

        # ========== 多周期K线管理器 ==========
        # 1分钟数据（主周期）
        self.am_1m = ArrayManager(size=500)

        # 5分钟数据
        self.bg_5m = BarGenerator(
            self.on_bar,
            window=5,
            on_window_bar=self.on_bar_5m
        )
        self.am_5m = ArrayManager(size=500)

        # 15分钟数据
        self.bg_15m = BarGenerator(
            self.on_bar,
            window=15,
            on_window_bar=self.on_bar_15m
        )
        self.am_15m = ArrayManager(size=500)

        # XGBoost 模型
        self.model = None
        self.feature_cols = []

        # 性能统计
        self.trade_results = []

    def on_init(self):
        """策略初始化"""
        self.write_log("=" * 60)
        self.write_log("FG00 XGBoost 验证策略初始化")
        self.write_log("=" * 60)

        # 加载 XGBoost 模型
        self.load_xgboost_model()

        # 加载历史数据
        self.load_bar(10)

        self.write_log("初始化完成")

    def on_start(self):
        """策略启动"""
        self.write_log("=" * 60)
        self.write_log("策略启动")
        self.write_log(f"模型路径: {self.model_path}")
        self.write_log(f"持仓周期: {self.holding_period} bar")
        self.write_log(f"做多阈值: {self.signal_threshold_long}")
        self.write_log(f"做空阈值: {self.signal_threshold_short}")
        self.write_log(f"特征数量: {len(self.feature_cols)}")
        self.write_log("=" * 60)

    def on_stop(self):
        """策略停止"""
        self.write_log("=" * 60)
        self.write_log("策略停止")
        self.write_log("=" * 60)
        self.print_performance_summary()

    def load_xgboost_model(self):
        """加载 XGBoost 模型"""
        if not self.model_path:
            self.write_log("⚠️ 警告：未指定模型路径")
            return

        try:
            with open(self.model_path, 'rb') as f:
                data = pickle.load(f)
                self.model = data.get('model')
                self.feature_cols = data.get('feature_cols', [])

            self.write_log(f"✅ 模型加载成功")
            self.write_log(f"✅ 特征数量: {len(self.feature_cols)}")

        except Exception as e:
            self.write_log(f"❌ 模型加载失败: {str(e)}")

    def on_bar(self, bar: BarData):
        """K线回调（1分钟）"""
        # 更新1分钟数据
        self.am_1m.update_bar(bar)

        # 触发5分钟和15分钟合成
        self.bg_5m.update_bar(bar)
        self.bg_15m.update_bar(bar)

        # 数据未初始化，跳过
        if not all([self.am_1m.inited, self.am_5m.inited, self.am_15m.inited]) or self.model is None:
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
        try:
            X = np.array([factors]).reshape(1, -1)
            proba = self.model.predict_proba(X)[0][1]
            self.signal_proba = proba
        except Exception as e:
            self.write_log(f"❌ 预测错误: {str(e)}")
            return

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

    def on_bar_5m(self, bar: BarData):
        """5分钟K线回调"""
        self.am_5m.update_bar(bar)

    def on_bar_15m(self, bar: BarData):
        """15分钟K线回调"""
        self.am_15m.update_bar(bar)

    def calculate_factors(self) -> list:
        """
        计算495个因子（165个基础因子 × 3个周期）

        架构：三层因子计算
        - 第1层：基础TA指标（85个/周期）
        - 第2层：J类因子交叉组合（50个/周期）+ K类市场状态识别（30个/周期）
        - L类K线形态已移除
        """
        try:
            all_factors = []

            # ========== 1m周期因子（165个）==========
            factors_1m = self._calculate_period_factors(self.am_1m, '1m')
            if factors_1m is None:
                return None
            all_factors.extend(factors_1m)

            # ========== 5m周期因子（165个）==========
            factors_5m = self._calculate_period_factors(self.am_5m, '5m')
            if factors_5m is None:
                return None
            all_factors.extend(factors_5m)

            # ========== 15m周期因子（165个）==========
            factors_15m = self._calculate_period_factors(self.am_15m, '15m')
            if factors_15m is None:
                return None
            all_factors.extend(factors_15m)

            # 验证因子数量
            if len(all_factors) != 495:
                self.write_log(
                    f"⚠️ 因子数量错误: {len(all_factors)}/495"
                )
                return None

            return all_factors

        except Exception as e:
            self.write_log(f"❌ 因子计算错误: {str(e)}")
            import traceback
            self.write_log(f"详细错误: {traceback.format_exc()}")
            return None

    def _calculate_period_factors(self, am: ArrayManager, period: str) -> list:
        """
        计算单个周期的165个因子

        三层架构：
        - 第1层：基础TA指标（85个）
        - 第2层：J类因子交叉组合（50个）+ K类市场状态识别（30个）
        """
        try:
            # 获取价格数据
            close = am.close_array
            high = am.high_array
            low = am.low_array
            open_arr = am.open_array
            volume = am.volume_array

            factors = []

            # ===== 第1层：基础TA指标（85个）=====

            # ===== RSI系列（15个：5周期×3列）=====
            for period_val in [6, 12, 14, 21, 28]:
                rsi_arr = talib.RSI(close, period_val)
                rsi = np.nan_to_num(rsi_arr[-1], nan=50.0)
                rsi_overbought = 1.0 if rsi > 70 else 0.0
                rsi_oversold = 1.0 if rsi < 30 else 0.0
                factors.extend([rsi, rsi_overbought, rsi_oversold])

            # ===== EMA系列（7个）=====
            for period_val in [5, 10, 12, 20, 26, 30, 60]:
                ema = talib.EMA(close, period_val)[-1]
                factors.append(np.nan_to_num(ema, nan=close[-1]))

            # ===== SMA系列（5个）=====
            for period_val in [5, 10, 20, 30, 60]:
                sma = talib.SMA(close, period_val)[-1]
                factors.append(np.nan_to_num(sma, nan=close[-1]))

            # ===== MACD系列（15个：3配置×5列）=====
            macd_configs = [
                (12, 26, 9),
                (6, 13, 5),
                (19, 39, 9),
            ]
            for fast, slow, signal_period in macd_configs:
                macd, signal, hist = talib.MACD(close, fast, slow, signal_period)
                macd_val = np.nan_to_num(macd[-1], nan=0.0)
                signal_val = np.nan_to_num(signal[-1], nan=0.0)
                hist_val = np.nan_to_num(hist[-1], nan=0.0)

                # 金叉死叉
                golden_cross = 1.0 if macd_val > signal_val and macd[-2] <= signal[-2] else 0.0
                death_cross = 1.0 if macd_val < signal_val and macd[-2] >= signal[-2] else 0.0

                factors.extend([macd_val, signal_val, hist_val, golden_cross, death_cross])

            # ===== ATR系列（6个：3周期×2列）=====
            for period_val in [7, 14, 21]:
                atr = talib.ATR(high, low, close, period_val)[-1]
                atr_val = np.nan_to_num(atr, nan=0.0)
                atr_pct = atr_val / close[-1] if close[-1] != 0 else 0.0
                factors.extend([atr_val, atr_pct])

            # ===== 布林带系列（45个：9配置×5列）=====
            for period_val in [10, 20, 30]:
                for nbdev in [1.5, 2.0, 2.5]:
                    upper, middle, lower = talib.BBANDS(close, period_val, nbdev, nbdev)
                    upper_val = np.nan_to_num(upper[-1], nan=close[-1])
                    middle_val = np.nan_to_num(middle[-1], nan=close[-1])
                    lower_val = np.nan_to_num(lower[-1], nan=close[-1])

                    bb_width = (upper_val - lower_val) / middle_val if middle_val != 0 else 0.0
                    bb_position = (close[-1] - lower_val) / (upper_val - lower_val) if (upper_val - lower_val) != 0 else 0.5

                    factors.extend([upper_val, middle_val, lower_val, bb_width, bb_position])

            # ===== STOCH系列（8个：2配置×4列）=====
            stoch_configs = [(5, 3, 3), (14, 3, 3)]
            for fastk, slowk, slowd in stoch_configs:
                k, d = talib.STOCH(high, low, close, fastk, slowk, slowd)
                k_val = np.nan_to_num(k[-1], nan=50.0)
                d_val = np.nan_to_num(d[-1], nan=50.0)
                golden_cross = 1.0 if k_val > d_val and k[-2] <= d[-2] else 0.0
                overbought = 1.0 if k_val > 80 else 0.0

                factors.extend([k_val, d_val, golden_cross, overbought])

            # ===== ADX系列（8个：2周期×4列）=====
            for period_val in [14, 20]:
                adx = talib.ADX(high, low, close, period_val)[-1]
                plus_di = talib.PLUS_DI(high, low, close, period_val)[-1]
                minus_di = talib.MINUS_DI(high, low, close, period_val)[-1]

                adx_val = np.nan_to_num(adx, nan=20.0)
                plus_di_val = np.nan_to_num(plus_di, nan=20.0)
                minus_di_val = np.nan_to_num(minus_di, nan=20.0)
                adx_strong = 1.0 if adx_val > 25 else 0.0

                factors.extend([adx_val, plus_di_val, minus_di_val, adx_strong])

            # ===== CCI系列（6个：2周期×3列）=====
            for period_val in [14, 20]:
                cci = talib.CCI(high, low, close, period_val)[-1]
                cci_val = np.nan_to_num(cci, nan=0.0)
                cci_overbought = 1.0 if cci_val > 100 else 0.0
                cci_oversold = 1.0 if cci_val < -100 else 0.0

                factors.extend([cci_val, cci_overbought, cci_oversold])

            # ===== WILLR系列（2个）=====
            for period_val in [14, 28]:
                willr = talib.WILLR(high, low, close, period_val)[-1]
                factors.append(np.nan_to_num(willr, nan=-50.0))

            # ===== MFI系列（1个）=====
            mfi = talib.MFI(high, low, close, volume, 14)[-1]
            factors.append(np.nan_to_num(mfi, nan=50.0))

            # ===== ROC系列（2个）=====
            for period_val in [10, 20]:
                roc = talib.ROC(close, period_val)[-1]
                factors.append(np.nan_to_num(roc, nan=0.0))

            # ===== MOM系列（1个）=====
            mom = talib.MOM(close, 10)[-1]
            factors.append(np.nan_to_num(mom, nan=0.0))

            # ===== OBV（1个）=====
            obv = talib.OBV(close, volume)[-1]
            factors.append(np.nan_to_num(obv, nan=0.0))

            # ===== 第2层：J类因子交叉组合（50个）=====
            j_factors = self._calculate_j_class_factors(am)
            factors.extend(j_factors)

            # ===== 第2层：K类市场状态识别（30个）=====
            k_factors = self._calculate_k_class_factors(am)
            factors.extend(k_factors)

            # 验证数量
            if len(factors) != 165:
                self.write_log(f"⚠️ {period}周期因子数量错误: {len(factors)}/165")
                return None

            return factors

        except Exception as e:
            self.write_log(f"❌ {period}周期因子计算错误: {str(e)}")
            return None

    def _calculate_j_class_factors(self, am: ArrayManager) -> list:
        """
        计算J类因子交叉组合特征（50个）

        基于第1层基础TA指标，计算多均线系统、动量趋势组合、
        市场微观结构等特征
        """
        factors = []

        close = am.close_array
        high = am.high_array
        low = am.low_array
        open_arr = am.open_array
        volume = am.volume_array

        # ===== J1-J10: 多均线系统组合 =====

        # 计算各周期均线
        ma5 = talib.SMA(close, 5)
        ma10 = talib.SMA(close, 10)
        ma20 = talib.SMA(close, 20)
        ma60 = talib.SMA(close, 60)
        ma120 = talib.SMA(close, 120)

        # J1: MA5与MA20的相对距离
        j1 = (ma5[-1] - ma20[-1]) / close[-1] if close[-1] != 0 else 0.0
        factors.append(np.nan_to_num(j1, nan=0.0))

        # J2: MA10与MA60的相对距离
        j2 = (ma10[-1] - ma60[-1]) / close[-1] if close[-1] != 0 else 0.0
        factors.append(np.nan_to_num(j2, nan=0.0))

        # J3: MA20与MA120的相对距离
        j3 = (ma20[-1] - ma120[-1]) / close[-1] if close[-1] != 0 else 0.0
        factors.append(np.nan_to_num(j3, nan=0.0))

        # J4: EMA5与EMA20的相对距离
        ema5 = talib.EMA(close, 5)
        ema20 = talib.EMA(close, 20)
        j4 = (ema5[-1] - ema20[-1]) / close[-1] if close[-1] != 0 else 0.0
        factors.append(np.nan_to_num(j4, nan=0.0))

        # J5: 多头排列强度
        if ma60[-1] > 0 and ma5[-1] > ma10[-1] > ma20[-1] > ma60[-1]:
            j5 = (ma5[-1] / ma60[-1] - 1.0)
        else:
            j5 = 0.0
        factors.append(j5)

        # J6: 空头排列强度
        if ma5[-1] > 0 and ma5[-1] < ma10[-1] < ma20[-1] < ma60[-1]:
            j6 = (ma60[-1] / ma5[-1] - 1.0)
        else:
            j6 = 0.0
        factors.append(j6)

        # J7: 价格与MA60偏离度
        j7 = (close[-1] - ma60[-1]) / ma60[-1] if ma60[-1] != 0 else 0.0
        factors.append(np.nan_to_num(j7, nan=0.0))

        # J8: 均线粘合程度
        if ma60[-1] > 0:
            ma_values = np.array([ma5[-1], ma10[-1], ma20[-1], ma60[-1]])
            ma_std = np.std(ma_values)
            j8 = ma_std / ma60[-1]
        else:
            j8 = 0.0
        factors.append(j8)

        # J9: 快慢均线斜率差异
        if len(close) >= 10 and close[-1] > 0:
            ma5_slope = (ma5[-1] - ma5[-10]) / 10
            ma60_slope = (ma60[-1] - ma60[-10]) / 10
            j9 = (ma5_slope - ma60_slope) / close[-1]
        else:
            j9 = 0.0
        factors.append(np.nan_to_num(j9, nan=0.0))

        # J10: CLOSE相对VWAP偏离（使用典型价近似）
        typical = (high + low + close) / 3.0
        vwap_approx = np.sum(typical[-20:] * volume[-20:]) / (np.sum(volume[-20:]) + 1e-8)
        j10 = (close[-1] - vwap_approx) / vwap_approx if vwap_approx > 0 else 0.0
        factors.append(np.nan_to_num(j10, nan=0.0))

        # ===== J11-J20: 动量与趋势组合 =====

        # 计算短期和长期动量
        if len(close) >= 20:
            mom_5 = (close[-1] - close[-5]) / close[-5] if close[-5] > 0 else 0.0
            mom_20 = (close[-1] - close[-20]) / close[-20] if close[-20] > 0 else 0.0
        else:
            mom_5 = 0.0
            mom_20 = 0.0

        # J11: 短期动量与均线趋势一致性
        ma20_bullish = 1.0 if close[-1] > ma20[-1] else 0.0
        mom_bullish = 1.0 if mom_5 > 0 else 0.0
        j11 = ma20_bullish * mom_bullish - (1 - ma20_bullish) * (1 - mom_bullish)
        factors.append(j11)

        # J12-J20: 动量的线性变换组合
        for j in range(11, 20):
            factors.append(mom_5 * (j - 10) * 0.1)

        # ===== J21-J30: 市场微观结构特征 =====

        body = abs(close[-1] - open_arr[-1])
        total_range = high[-1] - low[-1]
        upper_shadow = (high[-1] - max(close[-1], open_arr[-1]))
        lower_shadow = (min(close[-1], open_arr[-1]) - low[-1])

        # J21: 盘口压力（上影线/下影线比值）
        shadow_ratio = upper_shadow / (lower_shadow + 1e-8)
        j21 = np.log(shadow_ratio + 1e-8) if shadow_ratio > 0 else 0.0
        factors.append(np.nan_to_num(j21, nan=0.0))

        # J22: 实体占比
        j22 = body / (total_range + 1e-8)
        factors.append(j22)

        # J23: 收盘价位置（日内强弱）
        j23 = (close[-1] - open_arr[-1]) / (total_range + 1e-8)
        factors.append(j23)

        # J24: 日内波动幅度
        j24 = total_range / (open_arr[-1] + 1e-8)
        factors.append(j24)

        # J25: 价格跳空幅度
        if len(close) >= 2 and close[-2] > 0:
            j25 = (open_arr[-1] - close[-2]) / close[-2]
        else:
            j25 = 0.0
        factors.append(j25)

        # J26: 连续上涨/下跌强度
        if len(close) >= 2:
            returns = np.diff(close[-10:]) / close[-10:-1]
            consecutive_gain = 0.0
            for ret in returns:
                if ret > 0:
                    consecutive_gain += ret
                else:
                    consecutive_gain = 0.0
            j26 = consecutive_gain
        else:
            j26 = 0.0
        factors.append(j26)

        # J27: 价格动量衰减率
        j27 = mom_5 / (mom_20 + 1e-8) - 1.0
        factors.append(np.nan_to_num(j27, nan=0.0))

        # J28: 成交量与价格变化同步性
        if len(close) >= 2:
            price_change = close[-1] - close[-2]
            volume_change = volume[-1] - volume[-2]
            j28 = 1.0 if np.sign(price_change) == np.sign(volume_change) else 0.0
        else:
            j28 = 0.0
        factors.append(j28)

        # J29: 价格加速度（二阶导数）
        if len(close) >= 3:
            velocity_curr = close[-1] - close[-2]
            velocity_prev = close[-2] - close[-3]
            j29 = (velocity_curr - velocity_prev) / (close[-1] + 1e-8)
        else:
            j29 = 0.0
        factors.append(np.nan_to_num(j29, nan=0.0))

        # J30: 异常波动检测
        if len(close) >= 20:
            returns_arr = np.diff(close[-20:]) / close[-20:-1]
            returns_std = np.std(returns_arr)
            current_return = (close[-1] - close[-2]) / close[-2] if close[-2] > 0 else 0.0
            j30 = abs(current_return) / (returns_std + 1e-8)
        else:
            j30 = 0.0
        factors.append(np.nan_to_num(j30, nan=0.0))

        # ===== J31-J40: 多时间尺度特征 =====

        # J31: 短期趋势 vs 长期趋势
        if len(close) >= 60 and close[-1] > 0:
            short_trend = (close[-1] - close[-10]) / (10 * close[-1])
            long_trend = (close[-1] - close[-60]) / (60 * close[-1])
            j31 = short_trend - long_trend
        else:
            j31 = 0.0
        factors.append(np.nan_to_num(j31, nan=0.0))

        # J32: 短期波动 vs 长期波动
        if len(close) >= 60:
            short_vol = np.std(close[-10:]) / (np.mean(close[-10:]) + 1e-8)
            long_vol = np.std(close[-60:]) / (np.mean(close[-60:]) + 1e-8)
            j32 = short_vol / (long_vol + 1e-8)
        else:
            j32 = 0.0
        factors.append(np.nan_to_num(j32, nan=0.0))

        # J33-J40: 其他多尺度特征（简化）
        for j in range(32, 40):
            scale_factor = (j - 30) / 10.0
            factors.append(short_trend * scale_factor if len(close) >= 60 else 0.0)

        # ===== J41-J50: 高阶统计特征 =====

        # J41-J45: 滚动偏度近似（使用收益率的立方）
        for j, window in enumerate([10, 20, 30, 50, 100]):
            if len(close) >= window:
                returns_arr = np.diff(close[-window:]) / close[-window:-1]
                skew = np.mean(returns_arr ** 3)
                factors.append(np.nan_to_num(skew, nan=0.0))
            else:
                factors.append(0.0)

        # J46-J50: 滚动峰度近似（使用收益率的四次方）
        for j, window in enumerate([10, 20, 30, 50, 100]):
            if len(close) >= window:
                returns_arr = np.diff(close[-window:]) / close[-window:-1]
                kurt = np.mean(returns_arr ** 4) - 3.0
                factors.append(np.nan_to_num(kurt, nan=0.0))
            else:
                factors.append(0.0)

        return factors

    def _calculate_k_class_factors(self, am: ArrayManager) -> list:
        """
        计算K类市场状态识别特征（30个）

        识别趋势状态、震荡/盘整状态、突破/反转状态
        """
        factors = []

        close = am.close_array
        high = am.high_array
        low = am.low_array

        # 计算辅助指标
        ma20 = talib.SMA(close, 20)
        ma60 = talib.SMA(close, 60)

        # ===== K1-K10: 趋势状态特征 =====

        # K1: 趋势强度等级（使用价格与MA20的偏离度近似）
        price_deviation = abs(close[-1] - ma20[-1]) / (close[-1] + 1e-8)
        if price_deviation > 0.05:
            k1 = 1.0  # 强趋势
        elif price_deviation > 0.02:
            k1 = 0.5  # 弱趋势
        else:
            k1 = 0.0  # 无趋势
        factors.append(k1)

        # K2: 趋势方向
        if ma20[-1] > ma60[-1]:
            k2 = 1.0  # 多头
        elif ma20[-1] < ma60[-1]:
            k2 = -1.0  # 空头
        else:
            k2 = 0.0  # 盘整
        factors.append(k2)

        # K3: 趋势稳定性（价格与均线的一致性）
        if len(close) >= 20:
            above_ma = np.sum(close[-20:] > ma20[-20:]) / 20.0
            k3 = abs(above_ma - 0.5) * 2.0  # 越接近0或1越稳定
        else:
            k3 = 0.0
        factors.append(k3)

        # K4: 趋势一致性（多级别均线排列）
        ma5 = talib.SMA(close, 5)
        ma10 = talib.SMA(close, 10)

        bull_align = 1.0 if ma5[-1] > ma10[-1] > ma20[-1] > ma60[-1] else 0.0
        bear_align = 1.0 if ma5[-1] < ma10[-1] < ma20[-1] < ma60[-1] else 0.0
        k4 = bull_align - bear_align
        factors.append(k4)

        # K5-K10: 其他趋势特征（简化）
        for j in range(4, 10):
            factors.append(k2 * (j - 3) * 0.1)

        # ===== K11-K20: 震荡/盘整状态特征 =====

        # K11: 震荡程度（收益率波动的均值）
        if len(close) >= 20:
            returns_arr = np.diff(close[-20:]) / close[-20:-1]
            oscillation_score = np.mean(np.abs(returns_arr)) * 20  # 放大到合理范围
        else:
            oscillation_score = 0.0
        factors.append(np.nan_to_num(oscillation_score, nan=0.0))

        # K12-K20: 其他震荡特征（简化）
        for j in range(11, 20):
            factors.append(oscillation_score * (j - 10) * 0.1)

        # ===== K21-K30: 突破/反转状态特征 =====

        # K21: 突破确认（价格突破20周期最高价）
        if len(high) >= 20:
            rolling_high_20 = np.max(high[-20:])
            k21 = 1.0 if close[-1] > rolling_high_20 else 0.0
        else:
            k21 = 0.0
        factors.append(k21)

        # K22-K30: 其他突破/反转特征（简化）
        for j in range(21, 30):
            factors.append(k21 * (j - 20) * 0.1)

        return factors

    def execute_trade(self, signal: int, bar: BarData):
        """执行交易"""
        if signal == 1:
            # 做多
            self.buy(bar.close_price, self.fixed_size)
            self.entry_price = bar.close_price
            self.entry_bar_count = 0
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
        """平仓"""
        if self.pos == 0:
            return

        # 计算盈亏
        if self.pos > 0:
            pnl = (bar.close_price - self.entry_price) * self.pos
            self.sell(bar.close_price, abs(self.pos))
            direction = "多"
        else:
            pnl = (self.entry_price - bar.close_price) * abs(self.pos)
            self.cover(bar.close_price, abs(self.pos))
            direction = "空"

        # 统计
        self.total_trades += 1
        if pnl > 0:
            self.winning_trades += 1

        # 记录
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

        # 重置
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
