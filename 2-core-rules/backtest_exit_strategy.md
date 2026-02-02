# 回测出场策略规则

## 版本: v1.0
## 创建日期: 2026-01-25
## 适用范围: 向量化回测、VnPy策略、参数优化

---

## ⚠️ 核心原则

**出场策略统一管理**: 所有出场策略规则（信号驱动、禁止止损止盈）统一在此文档记录，其他文档只引用此文档。

---

## 🚫 强制约束

### 约束1: 禁止止损止盈

```
❌ 禁止: 固定止损止盈出场
❌ 禁止: 基于价格的出场条件（如跌破支撑位）
❌ 禁止: 基于时间的出场条件（如持仓N根bar后平仓）

✅ 必须: 信号驱动出场（反向信号/信号消失）
```

**禁止原因**:
1. 止损止盈引入人为假设，破坏信号逻辑完整性
2. 难以与VnPy实盘保持一致性
3. 无法通过因子优化自动改进
4. 可能掩盖策略本身的问题

---

## ✅ 允许的出场方式

### 方式1: 反向信号出场（推荐）⭐

**规则**:
- 多头持仓 + 做空信号 → 平多
- 空头持仓 + 做多信号 → 平空

**优点**:
- ✅ 逻辑清晰，信号驱动
- ✅ 易于理解和调试
- ✅ 与VnPy实盘完全一致

**代码示例**（向量化回测）:
```python
from numba import njit

@njit(nogil=True, cache=True)
def backtest_reverse_signal_exit(signals, opens, closes, multiplier, commission, slippage):
    """
    反向信号出场回测

    参数:
        signals: 交易信号数组 (1=做多, -1=做空, 0=空仓)
        opens: 开盘价数组
        closes: 收盘价数组
    """
    n = len(signals)
    pos = 0  # 持仓方向
    entry_price = 0.0
    equity = 0.0

    for i in range(1, n):
        current_signal = signals[i]

        # 反向信号出场
        if pos > 0 and current_signal < 0:  # 多头持仓 + 做空信号
            exit_price = closes[i] - slippage
            pnl = (exit_price - entry_price) * multiplier - commission
            equity += pnl
            pos = 0
        elif pos < 0 and current_signal > 0:  # 空头持仓 + 做多信号
            exit_price = closes[i] + slippage
            pnl = (entry_price - exit_price) * multiplier - commission
            equity += pnl
            pos = 0

        # 新信号入场（在下一根bar的open价）
        if pos == 0 and current_signal != 0:
            # 使用 pending_signal 机制（详见下文）
            pending_signal = current_signal

    return equity
```

**VnPy策略示例**:
```python
from vnpy_ctastrategy import CtaTemplate

class ReverseSignalExitStrategy(CtaTemplate):
    """反向信号出场策略"""

    def on_bar(self, bar):
        # 计算当前信号
        current_signal = self.calculate_signal(bar)

        # 反向信号出场（在close价）
        if self.pos > 0 and current_signal < 0:
            self.sell(bar.close_price, abs(self.pos))  # 平多
        elif self.pos < 0 and current_signal > 0:
            self.cover(bar.close_price, abs(self.pos))  # 平空

        # 新信号入场（保存到下一根bar执行）
        self.prev_signal = current_signal
```

---

### 方式2: 信号消失出场（可选）

**规则**:
- 多头持仓 + 信号消失（信号变为0） → 平多
- 空头持仓 + 信号消失（信号变为0） → 平空

**适用场景**:
- 信号强度明确的策略
- 需要快速止盈的场景

**代码示例**:
```python
# 信号消失出场
if pos > 0 and current_signal == 0:  # 多头持仓 + 信号消失
    exit_price = closes[i] - slippage
    pnl = (exit_price - entry_price) * multiplier - commission
    equity += pnl
    pos = 0
elif pos < 0 and current_signal == 0:  # 空头持仓 + 信号消失
    exit_price = closes[i] + slippage
    pnl = (entry_price - exit_price) * multiplier - commission
    equity += pnl
    pos = 0
```

**注意事项**:
- ⚠️ 可能导致频繁交易
- ⚠️ 需要信号稳定性较高

---

## 📐 pending_signal机制（重要）

### 时序规则

为避免前视偏差，必须使用pending_signal机制：

```
bar[i]: 信号产生 → 设置 pending_signal
bar[i+1]: 执行 pending_signal，在 open 价入场
```

### 实现示例

**向量化回测**:
```python
@njit(nogil=True, cache=True)
def backtest_with_pending_signal(signal_scores, opens, closes, threshold):
    """
    使用pending_signal机制的回测

    时序:
    1. bar[i]: 计算信号分数，判断是否超过阈值 → 设置pending_signal
    2. bar[i+1]: 执行pending_signal，在open价入场
    3. bar[i+1...]: 检查反向信号或信号消失 → 在close价出场
    """
    n = len(signal_scores)
    pos = 0
    entry_price = 0.0
    pending_signal = 0  # 待执行的信号

    for i in range(1, n):
        # === 1. 执行待成交订单（上一根bar产生的信号）===
        if pending_signal != 0 and pos == 0:
            if pending_signal == 1:
                entry_price = opens[i] + slippage  # 多头入场
                pos = 1
            elif pending_signal == -1:
                entry_price = opens[i] - slippage  # 空头入场
                pos = -1
            pending_signal = 0

        # === 2. 检查当前bar的信号（用于出场判断）===
        current_signal = 0
        if signal_scores[i] > threshold:
            current_signal = 1
        elif signal_scores[i] < -threshold:
            current_signal = -1

        # === 3. 反向信号出场（在close价）===
        if pos > 0 and current_signal < 0:
            exit_price = closes[i] - slippage
            pnl = (exit_price - entry_price) * multiplier - commission
            pos = 0
        elif pos < 0 and current_signal > 0:
            exit_price = closes[i] + slippage
            pnl = (entry_price - exit_price) * multiplier - commission
            pos = 0

        # === 4. 设置下一根bar的入场信号 ===
        if pos == 0 and pending_signal == 0:
            if signal_scores[i] > threshold:
                pending_signal = 1  # 下一根bar做多
            elif signal_scores[i] < -threshold:
                pending_signal = -1  # 下一根bar做空

    return results
```

**VnPy策略**:
```python
class PendingSignalStrategy(CtaTemplate):
    """使用pending_signal机制的VnPy策略"""

    def __init__(self, ...):
        super().__init__(...)
        self.prev_signal = 0  # 上一根bar的信号

    def on_bar(self, bar):
        # === 1. 执行上一根bar的信号（在open价入场）===
        if self.prev_signal != 0 and self.pos == 0:
            if self.prev_signal > 0:
                self.buy(bar.open_price, self.fixed_size)
            elif self.prev_signal < 0:
                self.short(bar.open_price, self.fixed_size)

        # === 2. 计算当前bar的信号 ===
        current_signal = self.calculate_signal(bar)

        # === 3. 反向信号出场（在close价）===
        if self.pos > 0 and current_signal < 0:
            self.sell(bar.close_price, abs(self.pos))
        elif self.pos < 0 and current_signal > 0:
            self.cover(bar.close_price, abs(self.pos))

        # === 4. 保存信号供下一根bar使用 ===
        self.prev_signal = current_signal
```

---

## 🔍 出场时机对比

### 入场价格 vs 出场价格

| 操作 | 价格 | 时机 |
|------|------|------|
| **入场** | open 价 | bar[i+1].open（信号在bar[i]产生） |
| **出场** | open 价 | bar[i+1].open（信号在bar[i]产生） |

**重要说明**（最新验证标准）:
- 入场和出场都使用下一bar的开盘价（pending_signal机制）
- 这与VnPy事件驱动回测100%一致（已验证，差异0.00）
- 旧版本中"出场使用close价"已废弃

### 价格计算详细规则（最新验证标准）

| 操作 | 价格公式 | 说明 |
|------|---------|------|
| **开多仓** | `next_bar.open + slippage` | 信号在bar[i]，执行在bar[i+1]开盘 |
| **开空仓** | `next_bar.open - slippage` | 信号在bar[i]，执行在bar[i+1]开盘 |
| **平多仓** | `next_bar.open - slippage` | 反向信号在bar[i]，执行在bar[i+1]开盘 |
| **平空仓** | `next_bar.open + slippage` | 反向信号在bar[i]，执行在bar[i+1]开盘 |

**验证结果**:
- ✅ 入场和出场都使用下一bar的开盘价（next_bar.open）
- ✅ 这与VnPy事件驱动回测100%一致（已验证，差异0.00）
- ⚠️ 旧文档中提到"出场使用close价"已废弃，最新验证使用open价

### 时序示例

```
bar[100]: 信号=1（做多信号产生）
  ↓
bar[101]: open价入场（pending_signal执行）
  ↓
bar[102-150]: 持仓中...
  ↓
bar[151]: 信号=-1（做空信号产生，反向信号）
  ↓
bar[151]: close价出场（同一根bar）
```

---

## ❌ 常见错误

### 错误1: 使用止损止盈

```python
# ❌ 错误示例
if pnl / entry_price < -0.02:  # 止损2%
    exit_price = current_price
    pos = 0
```

**正确做法**: 使用反向信号出场

---

### 错误2: 前视偏差

```python
# ❌ 错误：在信号产生的同一根bar入场
if signals[i] == 1:
    entry_price = opens[i]  # 错误！使用了当前bar的open
```

**正确做法**: 使用pending_signal机制，在下一根bar入场

---

### 错误3: 固定持仓周期

```python
# ❌ 错误：持仓N根bar后强制平仓
holding_bars = current_bar - entry_bar
if holding_bars >= 20:
    exit_price = closes[i]
    pos = 0
```

**正确做法**: 只根据信号出场

---

## 🎯 检查清单

**向量化回测检查**:
- [ ] 禁止止损止盈逻辑
- [ ] 使用反向信号或信号消失出场
- [ ] 使用pending_signal机制避免前视偏差
- [ ] 入场在open价，出场在close价
- [ ] 信号在bar[i]产生，入场在bar[i+1]

**VnPy策略检查**:
- [ ] 禁止止损止盈逻辑
- [ ] 实现pending_signal机制（prev_signal变量）
- [ ] 出场逻辑与向量化回测一致
- [ ] 入场在open价，出场在close价

---

## 📚 相关规则

- `vectorized_backtest_standard.md` - 向量化回测标准（规则7完整模板）
- `vnpy_strategy_rules.md` - VnPy策略开发规则
- `server_config.md` - 服务器配置规则
- `database_config.md` - 数据库配置规则

## 🎯 验证参考

- `5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md` - 100%一致性验证报告
- `5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md` - 回测一致性验证报告
- `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py` - 推荐的向量化回测脚本
- `5-templates/numba-256cores/run_backtest_vnpy_eventdriven_detailed.py` - VnPy事件驱动回测脚本

**验证结果**: ✅ 100%一致性通过（6,560个bar验证，差异0.00）

---

## 📖 完整代码模板

完整的CPU优化回测代码模板（包含pending_signal机制）请参考:
- `vectorized_backtest_standard.md` 规则7: CPU模式模板
- `vnpy_strategy_rules.md`: VnPy策略完整示例

---

*创建日期: 2026-01-25*
*优先级: 高（所有回测和策略代码必须遵守）*
