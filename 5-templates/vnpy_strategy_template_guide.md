# VnPy 策略模板使用指南

**版本：v1.0**
**日期：2026-01-31**
**作者：CTA-Quant**

## 📋 目录

- [模板文件说明](#模板文件说明)
- [模板特点](#模板特点)
- [快速开始](#快速开始)
- [模块说明](#模块说明)
- [自定义开发](#自定义开发)
- [调试技巧](#调试技巧)
- [常见问题](#常见问题)

---

## 📄 模板文件说明

本目录包含以下模板文件：

1. **vnpy_strategy_template.py**
   - 通用CTA策略模板
   - 适用于技术指标组合策略
   - 使用反向信号出场逻辑

2. **vnpy_xgboost_fixed_holding_template.py** ⭐
   - XGBoost专用模板
   - **匹配训练脚本 train_fg00_NUMBA_256.py 的假设**
   - 固定持仓期出场（与训练一致）
   - 推荐用于XGBoost模型部署

3. **vnpy_strategy_template_guide.md**（本文档）
   - 使用指南
   - 开发示例
   - 常见问题解答

参考策略：
- `C:\Users\Administrator\strategies\fg00_14a.py` - 多周期架构参考
- `C:\Users\Administrator\strategies\fg00_skill_strategy_final.py` - XGBoost集成参考

训练脚本：
- 本地：`C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\train_fg00_NUMBA_256.py`
- 服务器：`/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores/train_fg00_NUMBA_256.py`

---

## 🎯 模板特点

基于 `fg00_14a.py` 的核心架构，简化为易于理解和扩展的版本：

### ✅ 核心功能

1. **多周期数据管理**
   - 1分钟基础周期
   - 可配置的多周期（5m/15m/30m等）
   - 自动同步和管理

2. **模块化设计**
   - 指标计算独立模块
   - 信号生成独立模块
   - 交易执行独立模块
   - 易于测试和调试

3. **完整的交易逻辑**
   - 反向信号出场
   - 可选加仓逻辑
   - 持仓管理
   - 风险控制

4. **调试友好**
   - 清晰的日志输出
   - 状态变量监控
   - 信号追踪

---

## 🚀 快速开始

### 1. 基础使用

```python
# 1. 导入模板
from vnpy_strategy_template import SimpleCtaTemplate

# 2. 在 VnPy 中添加策略
# CTA策略引擎 -> 添加策略 -> 选择 SimpleCtaTemplate

# 3. 配置参数
setting = {
    "fixed_size": 1,        # 固定手数
    "max_pos": 5,           # 最大持仓
    "fast_period": 10,      # 快速均线
    "slow_period": 30,      # 慢速均线
    "xbar_period": 5,       # 多周期（5分钟）
}

# 4. 启动策略
```

### 2. 使用 XGBoost 固定持仓期模板（推荐）

**如果您使用 XGBoost 训练，强烈推荐直接使用专用模板：**

```python
# 直接使用 vnpy_xgboost_fixed_holding_template.py
from vnpy_xgboost_fixed_holding_template import XGBoostFixedHoldingStrategy

# 配置参数
setting = {
    "fixed_size": 1,
    "signal_threshold_long": 0.60,
    "signal_threshold_short": 0.40,
    "holding_period": 10,  # ⚠️ 必须与训练时的forward_window一致
    "model_path": "D:/models/FG00_XGBoost_20260131.pkl"
}
```

**专用模板优势**：
- ✅ 已实现固定持仓期逻辑
- ✅ 内置XGBoost模型加载
- ✅ 完整的性能统计
- ✅ 详细的调试日志
- ✅ 匹配 train_fg00_NUMBA_256.py 的训练假设

**⚠️ 重要提醒**：
- `holding_period` 必须与训练脚本中的 `forward_window` 参数一致
- 因子计算逻辑必须与训练时完全一致（参考模板中的 `calculate_factors()` 方法）

---

### 2.1 手动修改为固定持仓期（不推荐）

如果需要在通用模板基础上手动实现固定持仓期：

```python
class FixedHoldingStrategy(SimpleCtaTemplate):
    """固定持仓期策略（匹配XGBoost训练）"""

    # 添加参数
    holding_period = 10     # 持仓周期（bar数）
    bars_since_entry = 0    # 入场后经过的bar数

    def execute_trade(self, signal: int, bar: BarData, indicators: dict):
        """修改后的交易执行"""
        pos = self.pos

        # ========== 固定持仓期出场 ==========
        if pos != 0:
            self.bars_since_entry += 1

            # 到达持仓期限，平仓
            if self.bars_since_entry >= self.holding_period:
                if pos > 0:
                    self.sell(bar.close_price, abs(pos))
                    self.write_log(f"持仓期满平多: {self.bars_since_entry}根bar")
                else:
                    self.cover(bar.close_price, abs(pos))
                    self.write_log(f"持仓期满平空: {self.bars_since_entry}根bar")

                self.bars_since_entry = 0
                return

        # ========== 开仓逻辑 ==========
        if pos == 0:
            if signal == 1:
                self.buy(bar.close_price, self.fixed_size)
                self.entry_price = bar.close_price
                self.bars_since_entry = 0  # 重置计数器
                self.write_log(f"做多开仓: {bar.close_price}")

            elif signal == -1:
                self.short(bar.close_price, self.fixed_size)
                self.entry_price = bar.close_price
                self.bars_since_entry = 0
                self.write_log(f"做空开仓: {bar.close_price}")
```

**注意**：手动实现需要额外处理XGBoost模型加载、因子计算等，推荐直接使用专用模板。

---

## 📚 模块说明

### 1. 数据管理模块

```python
def __init__(self, ...):
    # 1分钟数据
    self.bg1min = BarGenerator(self.on_bar, window=1, on_window_bar=self.on_bar_1min)
    self.am1min = ArrayManager(size=500)

    # 多周期数据（如5分钟）
    self.bgxmin = BarGenerator(self.on_bar, window=self.xbar_period, on_window_bar=self.on_bar_xmin)
    self.amxmin = ArrayManager(size=200)
```

**关键点**：
- `BarGenerator`：K线合成器，将1分钟K线合成为多周期K线
- `ArrayManager`：数组管理器，存储历史数据并提供便捷的指标计算接口
- `size` 参数：决定保存多少根历史K线

### 2. 指标计算模块

```python
def calculate_indicators(self, am: ArrayManager, period: str) -> dict:
    """
    所有技术指标在这里计算

    返回格式：
    {
        'ma_fast': array([...]),
        'ma_slow': array([...]),
        'rsi': array([...]),
        ...
    }
    """
```

**扩展方法**：
```python
# 添加新指标非常简单
indicators['my_indicator'] = talib.INDICATOR_NAME(close, period)

# 自定义指标
def calculate_custom_indicator(close, period):
    # 自定义计算逻辑
    return result

indicators['custom'] = calculate_custom_indicator(close, 20)
```

### 3. 信号生成模块

```python
def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
    """
    根据指标生成信号

    返回值：
        1  = 做多信号
        -1 = 做空信号
        0  = 无信号
    """
```

**信号组合示例**：
```python
# 简单信号
buy_signal = ma_fast > ma_slow

# 组合信号（AND）
buy_signal = (ma_fast > ma_slow) and (rsi < 30)

# 组合信号（OR）
buy_signal = golden_cross or (rsi < 30 and macd_dif > 0)

# 信号确认（连续N根bar满足条件）
buy_signal = all(indicators['ma_fast'][-3:] > indicators['ma_slow'][-3:])
```

### 4. 交易执行模块

```python
def execute_trade(self, signal: int, bar: BarData, indicators: dict):
    """
    执行交易逻辑

    支持：
    - 反向信号出场
    - 固定持仓期出场
    - 止损止盈出场
    - 加仓减仓
    """
```

---

## 🛠️ 自定义开发

### 场景 1：添加新的技术指标

```python
def calculate_indicators(self, am: ArrayManager, period: str) -> dict:
    indicators = {}

    # 原有指标...

    # ========== 添加新指标 ==========
    # 1. CCI指标
    indicators['cci'] = talib.CCI(am.high_array, am.low_array, am.close_array, 14)

    # 2. 威廉指标
    indicators['willr'] = talib.WILLR(am.high_array, am.low_array, am.close_array, 14)

    # 3. 自定义动量指标
    close = am.close_array
    indicators['custom_mom'] = (close[-1] - close[-10]) / close[-10]

    return indicators
```

### 场景 2：修改信号逻辑

```python
def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
    """自定义信号逻辑"""

    # ========== 趋势跟踪策略 ==========
    ma_fast = indicators['ma_fast'][-1]
    ma_slow = indicators['ma_slow'][-1]
    atr = indicators['atr'][-1]
    close = am.close[-1]

    # 做多：快线在慢线上方 + 价格回调到快线附近
    buy_condition = (
        ma_fast > ma_slow and                    # 上升趋势
        close > ma_fast and                       # 价格在快线上方
        (close - ma_fast) < atr * 0.5            # 回调幅度小于0.5倍ATR
    )

    # 做空：快线在慢线下方 + 价格反弹到快线附近
    sell_condition = (
        ma_fast < ma_slow and
        close < ma_fast and
        (ma_fast - close) < atr * 0.5
    )

    if buy_condition:
        return 1
    elif sell_condition:
        return -1
    else:
        return 0
```

### 场景 3：添加止损止盈

```python
class StopLossStrategy(SimpleCtaTemplate):
    """带止损止盈的策略"""

    stop_loss_pct = 0.02    # 止损比例 2%
    take_profit_pct = 0.04  # 止盈比例 4%

    def execute_strategy(self, bar: BarData, am: ArrayManager, period: str):
        """覆盖主逻辑，添加止损止盈检查"""

        # 先检查止损止盈
        if self.pos != 0 and self.entry_price > 0:
            current_price = bar.close_price
            pnl_pct = (current_price - self.entry_price) / self.entry_price

            # 多头止损止盈
            if self.pos > 0:
                if pnl_pct <= -self.stop_loss_pct:
                    self.sell(current_price, abs(self.pos))
                    self.write_log(f"止损平多: {pnl_pct:.2%}")
                    return
                elif pnl_pct >= self.take_profit_pct:
                    self.sell(current_price, abs(self.pos))
                    self.write_log(f"止盈平多: {pnl_pct:.2%}")
                    return

            # 空头止损止盈
            elif self.pos < 0:
                if pnl_pct >= self.stop_loss_pct:
                    self.cover(current_price, abs(self.pos))
                    self.write_log(f"止损平空: {pnl_pct:.2%}")
                    return
                elif pnl_pct <= -self.take_profit_pct:
                    self.cover(current_price, abs(self.pos))
                    self.write_log(f"止盈平空: {pnl_pct:.2%}")
                    return

        # 调用原逻辑
        super().execute_strategy(bar, am, period)
```

---

## 🐛 调试技巧

### 1. 输出调试信息

```python
def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
    # 输出关键指标值
    self.write_log(
        f"[{period}] MA快: {indicators['ma_fast'][-1]:.2f}, "
        f"MA慢: {indicators['ma_slow'][-1]:.2f}, "
        f"RSI: {indicators['rsi'][-1]:.2f}"
    )

    # 信号生成...
```

### 2. 保存信号历史

```python
def __init__(self, ...):
    super().__init__(...)

    # 添加信号历史记录
    self.signal_history = []

def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
    signal = 0
    # ... 信号逻辑 ...

    # 记录信号
    if signal != 0:
        self.signal_history.append({
            'time': datetime.now(),
            'period': period,
            'signal': signal,
            'indicators': {k: v[-1] for k, v in indicators.items()}
        })

    return signal
```

### 3. 回测数据导出

```python
def on_trade(self, trade):
    """成交回调 - 导出交易记录"""
    import csv

    with open('trade_log.csv', 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            trade.datetime,
            trade.direction.value,
            trade.volume,
            trade.price,
            self.signal_name
        ])
```

---

## ❓ 常见问题

### Q1：如何使用 XGBoost 模型？

**答**：强烈推荐直接使用 `vnpy_xgboost_fixed_holding_template.py`，已包含完整实现。

**方法1：使用专用模板（推荐）**

```python
# 1. 导入模板
from vnpy_xgboost_fixed_holding_template import XGBoostFixedHoldingStrategy

# 2. 修改 calculate_factors() 方法，确保与训练时一致
# 参考模板第168-236行的示例因子

# 3. 在VnPy中配置
setting = {
    "holding_period": 10,  # 与训练脚本的 forward_window 一致
    "model_path": "D:/models/FG00_XGBoost_20260131.pkl",
    "signal_threshold_long": 0.60,
    "signal_threshold_short": 0.40
}
```

**方法2：手动集成（不推荐）**

如果需要在通用模板中集成XGBoost：

```python
def generate_signals(self, indicators: dict, am: ArrayManager, period: str) -> int:
    # 1. 计算模型需要的因子
    # ⚠️ 必须与训练时的因子完全一致（顺序、计算方式、参数）
    factors = [
        indicators['rsi'][-1],
        indicators['ma_fast'][-1],
        indicators['ma_slow'][-1],
        # ... 更多因子（顺序必须一致！）
    ]

    # 2. 归一化（如果训练时使用了归一化）
    # factors_normalized = (factors - mean) / std

    # 3. 模型预测
    X = np.array([factors]).reshape(1, -1)
    proba = self.model.predict_proba(X)[0][1]

    # 4. 根据概率生成信号
    if proba >= 0.6:
        return 1  # 做多
    elif proba <= 0.4:
        return -1  # 做空
    else:
        return 0  # 无信号
```

**关键注意事项**：
1. 因子必须与训练脚本 `train_fg00_NUMBA_256.py` 完全一致
2. 出场逻辑必须使用固定持仓期（与训练一致）
3. 模型文件格式：pickle保存的字典，包含 'model' 和 'feature_cols' 键

### Q2：如何匹配训练逻辑？

**答**：确保训练和实盘的3个核心要素完全一致：

**1. 出场逻辑一致**
```
训练脚本（train_fg00_NUMBA_256.py）：
- forward_window = 10 → 固定持仓10根bar

VnPy策略（必须匹配）：
- holding_period = 10 → 固定持仓10根bar
- 使用 vnpy_xgboost_fixed_holding_template.py ✅
```

**2. 入场价格一致**
```
训练假设：
- 信号在 bar[i]
- 入场价 = open[i+1]

VnPy实现：
- 信号在 bar[i]，使用 bar.close_price 下限价单
- 限价单在下一根bar开盘时成交
- 实际入场价 ≈ open[i+1] ✅
```

**3. 因子计算一致**
```
⚠️ 极其重要！

因子规模（以FG00训练为例）：
- 基础因子数：245个（每个周期）
- 应用周期：3个（1m/5m/15m）
- 模型总特征：735个（245 × 3）

训练时：
- 因子计算位置：factors_numba_parallel.py
- 函数：calculate_all_factors_256cores()
- 因子库：factor-library-732/ (588个因子定义基础)

VnPy策略：
- 必须完全相同的735个因子
- 实现多周期数据管理（1m/5m/15m）
- 参考 vnpy_xgboost_fixed_holding_template.py 的 calculate_factors() 方法
- 确保因子计算公式、顺序、数据类型完全一致
```

**常见不匹配导致的问题**：
- ❌ 训练用固定持仓期，VnPy用反向信号 → 盈利变亏损
- ❌ 因子计算公式不同 → 模型预测错误
- ❌ 因子顺序不同 → 模型预测错误
- ❌ 训练用3个周期(1m/5m/15m)，VnPy只用1m → 特征数量不匹配(735 vs 245)
- ❌ 缺少多周期数据管理 → 5m/15m因子计算失败

**验证方法**：
1. 对比回测：VnPy回测收益应接近训练时的预期收益（误差<10%）
2. 检查日志：观察持仓期是否严格为10根bar
3. 检查因子：打印因子值，对比训练时的因子分布

参考：
- "快速开始"中的"使用 XGBoost 固定持仓期模板"示例
- `vnpy_xgboost_fixed_holding_template.py` 完整实现

### Q3：如何优化参数？

**答**：使用 VnPy 的参数优化功能：

1. 在策略中定义参数范围：
```python
parameters = ["fast_period", "slow_period", "rsi_period"]
```

2. 在 VnPy 界面中启动参数优化
3. 设置参数范围和步长
4. 运行优化，选择最优参数组合

### Q4：多周期如何协同？

**答**：可以使用多周期信号确认：

```python
def execute_strategy(self, bar: BarData, am: ArrayManager, period: str):
    # 只在主周期（如5分钟）生成信号
    if period != '5m':
        return

    # 计算1分钟和5分钟指标
    indicators_1m = self.calculate_indicators(self.am1min, '1m')
    indicators_5m = self.calculate_indicators(self.amxmin, '5m')

    # 两个周期都确认才开仓
    signal_1m = self.generate_signals(indicators_1m, self.am1min, '1m')
    signal_5m = self.generate_signals(indicators_5m, self.amxmin, '5m')

    if signal_1m == signal_5m and signal_1m != 0:
        self.execute_trade(signal_1m, bar, indicators_5m)
```

---

## 📝 总结

**模板优势**：
- ✅ 结构清晰，易于理解
- ✅ 模块化设计，便于扩展
- ✅ 完整注释，方便学习
- ✅ 调试友好，便于排错

**适用场景**：
- CTA 趋势跟踪策略
- 技术指标组合策略
- XGBoost 机器学习策略
- 多周期协同策略

**下一步**：
1. 根据您的交易逻辑修改 `generate_signals()`
2. 如果使用 XGBoost，修改为固定持仓期
3. 回测验证策略有效性
4. 小仓位实盘测试

---

**祝您交易顺利！** 🚀
