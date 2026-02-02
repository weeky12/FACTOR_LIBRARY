# 核心规则文档一致性检查报告

**执行时间**: 2026-02-02
**检查者**: Agent 1
**检查目的**: 确保核心规则文档与最新验证通过的回测方法一致

---

## 📊 检查摘要

| 文档 | 主要问题数 | 严重程度 | 需要更新 |
|------|----------|---------|---------|
| backtest_exit_strategy.md | 2 | 中等 | ✅ 是 |
| vectorized_backtest_standard.md | 3 | 高 | ✅ 是 |
| vnpy_strategy_rules.md | 1 | 低 | ⚠️ 可选 |
| execution_checklist.md | 0 | 无 | ❌ 否 |

**总体评估**: 需要更新2个核心文档，以反映最新验证通过的Pending Signal机制和价格计算规则。

---

## 🔍 详细问题清单

### 1. backtest_exit_strategy.md

**文件位置**: `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\backtest_exit_strategy.md`

**创建日期**: 2026-01-25
**版本**: v1.0

#### ✅ 正确的内容

1. **出场策略原则** (第9-33行)
   - ✅ 正确强调"禁止止损止盈"
   - ✅ 正确推荐"反向信号出场"
   - ✅ 正确提到"信号消失出场"

2. **Pending Signal机制** (第143-241行)
   - ✅ 正确描述时序规则：`bar[i]: 信号产生 → 设置 pending_signal`
   - ✅ 正确描述执行规则：`bar[i+1]: 执行 pending_signal，在 open 价入场`

#### ⚠️ 需要更新的内容

**问题1: 价格计算规则不够明确** (严重度: 中等)

**当前描述** (第250行):
```
| **入场** | open 价 | bar[i+1].open（信号在bar[i]产生） |
| **出场** | close 价 | bar[i].close（信号在bar[i]产生） |
```

**问题**:
- 没有明确说明滑点方向
- 没有说明开多/开空/平多/平空的具体价格计算公式

**最新验证方法**（来自BACKTEST_VERIFICATION_PROGRESS.md）:
```python
# 开多仓
entry_price = open_price + slippage  # 下一bar开盘价 + 滑点

# 开空仓
entry_price = open_price - slippage  # 下一bar开盘价 - 滑点

# 平多仓
exit_price = open_price - slippage  # 下一bar开盘价 - 滑点

# 平空仓
exit_price = open_price + slippage  # 下一bar开盘价 + 滑点
```

**建议修改** (第250行后增加):
```markdown
### 价格计算详细规则（最新验证标准）

| 操作 | 价格公式 | 说明 |
|------|---------|------|
| **开多仓** | `next_bar.open + slippage` | 信号在bar[i]，执行在bar[i+1]开盘 |
| **开空仓** | `next_bar.open - slippage` | 信号在bar[i]，执行在bar[i+1]开盘 |
| **平多仓** | `next_bar.open - slippage` | 反向信号在bar[i]，执行在bar[i+1]开盘 |
| **平空仓** | `next_bar.open + slippage` | 反向信号在bar[i]，执行在bar[i+1]开盘 |

**重要**:
- ✅ 入场和出场都使用下一bar的开盘价（next_bar.open）
- ✅ 这与VnPy事件驱动回测100%一致（已验证，差异0.00）
- ⚠️ 旧文档中提到"出场使用close价"已废弃，最新验证使用open价
```

**问题2: 缺少最新验证报告的链接** (严重度: 低)

**当前文档** (第331行):
```markdown
## 📚 相关规则

- `vectorized_backtest_standard.md` - 向量化回测标准（规则7完整模板）
- `vnpy_strategy_rules.md` - VnPy策略开发规则
- `server_config.md` - 服务器配置规则
- `database_config.md` - 数据库配置规则
```

**建议增加**:
```markdown
## 📚 相关规则

- `vectorized_backtest_standard.md` - 向量化回测标准（规则7完整模板）
- `vnpy_strategy_rules.md` - VnPy策略开发规则
- `server_config.md` - 服务器配置规则
- `database_config.md` - 数据库配置规则

## 🎯 验证参考

- `5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md` - 100%一致性验证报告
- `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py` - 推荐的向量化回测脚本
- `5-templates/numba-256cores/run_backtest_vnpy_eventdriven_detailed.py` - VnPy事件驱动回测脚本
```

---

### 2. vectorized_backtest_standard.md

**文件位置**: `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\vectorized_backtest_standard.md`

**版本**: v3.1
**更新日期**: 2026-01-24

#### ⚠️ 需要更新的内容

**问题1: 规则1入场时序描述过时** (严重度: 高)

**当前描述** (第38-63行):
```python
# 正确写法:
if signal[i] == 1:
    entry_bar = i + 1
    entry_price = open_price[entry_bar] + slippage  # 正确!

# 错误写法:
# ❌ 使用 close[i-1] - 旧规则，已废弃
entry_price = close[i-1] + slippage
```

**问题**:
- ✅ 使用`open_price[entry_bar]`是正确的
- ⚠️ 但没有明确说明出场价格也使用open（而不是close）
- ⚠️ 代码注释说"close[i-1]是旧规则"，但没有说明新规则是什么

**最新验证方法**:
- 入场: `open_price[signal_bar + 1] + slippage`
- 出场: `open_price[signal_bar + 1] - slippage` (平多) 或 `+ slippage` (平空)

**建议修改** (第38-63行):
```python
## 规则1: 入场和出场时序 (强制)

**Pending Signal机制** (最新验证标准):

```
信号产生: bar[i] 的收盘时刻
信号执行: bar[i+1] 的开盘价 (open_price[i+1])
适用于: 入场和出场（所有交易操作）
```

**正确写法**:
```python
# 入场: 信号在 bar[i] 产生 → 执行在 bar[i+1] 的 open
if signal[i] == 1:
    entry_bar = i + 1
    entry_price = open_price[entry_bar] + slippage  # 开多: open + 滑点

# 出场: 反向信号在 bar[i] 产生 → 执行在 bar[i+1] 的 open
if position > 0 and signal[i] == -1:  # 多头持仓 + 做空信号
    exit_bar = i + 1
    exit_price = open_price[exit_bar] - slippage  # 平多: open - 滑点
```

**错误写法**:
```python
# ❌ 使用 close 价格 - 旧规则，已废弃
entry_price = close[i] + slippage
exit_price = close[i] - slippage

# ❌ 使用 close[i-1] - 旧规则，已废弃
entry_price = close[i-1] + slippage

# ❌ 使用当前bar的 open - 时序错误（前视偏差）
entry_price = open_price[i] + slippage
```

**验证标准**:
- ✅ 与VnPy事件驱动回测100%一致（已验证，差异0.00）
- ✅ 性能提升14.5倍（向量化 vs VnPy）
- ✅ 参考脚本: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`
```

**问题2: 规则7 CPU模板中出场价格使用close** (严重度: 高)

**当前代码** (第319-330行):
```python
# === 3. 信号驱动出场 (已有持仓, 用close价格) ===
if pos != 0:
    # 方式1: 反向信号出场（推荐）
    if pos > 0 and current_signal < 0:  # 多头持仓 + 做空信号
        exit_price = current_close - slippage  # ❌ 使用close价格
```

**问题**:
- ❌ 代码使用`current_close`（收盘价）出场
- ✅ 最新验证方法使用`open_price[i+1]`（下一bar开盘价）

**建议修改** (第256-394行，完整替换规则7的backtest_numba_core函数):
```python
@jit(nopython=True, nogil=True, cache=True)  # ⚠️ nogil=True是CPU并行的关键！
def backtest_numba_core(signal_scores, open_prices, close_prices,
                        entry_threshold,
                        multiplier, commission, slippage, capital):
    """
    Numba JIT回测核心 (pending_signal机制, 与VnPy完全一致)

    ⚠️ 出场方式: 信号驱动出场（反向信号/信号消失），禁止止损止盈

    时序逻辑（最新验证标准）:
    1. bar[i]: 信号产生 (signal_scores[i] > threshold) → 设置pending_signal
    2. bar[i+1]: 执行pending_signal，在open_prices[i+1]入场或出场
    3. 入场和出场都使用下一bar的开盘价（与VnPy 100%一致）

    价格计算（已验证，差异0.00）:
    - 开多: open_prices[i+1] + slippage
    - 开空: open_prices[i+1] - slippage
    - 平多: open_prices[i+1] - slippage
    - 平空: open_prices[i+1] + slippage

    验证参考:
    - 脚本: 5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py
    - 报告: 5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md
    """
    n = len(signal_scores)

    pos = 0
    entry_price = 0.0
    equity = capital
    peak_equity = capital
    max_drawdown = 0.0
    trade_count = 0
    win_count = 0
    pending_signal = 0  # 待执行的信号 (下一根bar执行)

    # Sharpe计算
    daily_returns_sum = 0.0
    daily_returns_sq_sum = 0.0
    daily_count = 0
    bar_per_day = 240
    day_start_equity = capital

    for i in range(1, n):
        current_open = open_prices[i]
        current_close = close_prices[i]

        # === 1. 执行待成交订单 (上一根bar产生的信号) ===
        if pending_signal != 0:
            if pos == 0:
                # 开仓
                if pending_signal == 1:
                    pos = 1
                    entry_price = current_open + slippage  # 开多: open + 滑点
                    equity -= commission
                elif pending_signal == -1:
                    pos = -1
                    entry_price = current_open - slippage  # 开空: open - 滑点
                    equity -= commission
                pending_signal = 0  # 清除待执行信号

            elif pos != 0:
                # 平仓（反向信号）
                pnl = 0.0
                if pos > 0:
                    # 平多
                    exit_price = current_open - slippage  # 平多: open - 滑点
                    pnl = (exit_price - entry_price) * multiplier - commission
                elif pos < 0:
                    # 平空
                    exit_price = current_open + slippage  # 平空: open + 滑点
                    pnl = (entry_price - exit_price) * multiplier - commission

                equity += pnl
                trade_count += 1
                if pnl > 0:
                    win_count += 1

                # 检查是否需要立即开反向仓
                if pending_signal == 1:
                    # 平空后开多
                    pos = 1
                    entry_price = current_open + slippage
                    equity -= commission
                elif pending_signal == -1:
                    # 平多后开空
                    pos = -1
                    entry_price = current_open - slippage
                    equity -= commission
                else:
                    # 仅平仓
                    pos = 0
                    entry_price = 0.0

                pending_signal = 0

        # === 2. 检查当前bar的信号 (用于设置pending_signal) ===
        current_signal = 0
        if signal_scores[i] > entry_threshold:
            current_signal = 1  # 做多信号
        elif signal_scores[i] < -entry_threshold:
            current_signal = -1  # 做空信号

        # === 3. 设置下一根bar的待执行信号 ===
        if current_signal != 0:
            if pos == 0:
                # 空仓 -> 设置开仓信号
                pending_signal = current_signal
            elif (pos > 0 and current_signal < 0) or (pos < 0 and current_signal > 0):
                # 持仓 + 反向信号 -> 设置平仓+开反向仓信号
                pending_signal = current_signal

        # 更新回撤
        if equity > peak_equity:
            peak_equity = equity
        drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0.0
        if drawdown > max_drawdown:
            max_drawdown = drawdown

        # 每日收益 (每240根bar)
        if i % bar_per_day == 0:
            daily_ret = (equity - day_start_equity) / day_start_equity if day_start_equity > 0 else 0.0
            daily_returns_sum += daily_ret
            daily_returns_sq_sum += daily_ret * daily_ret
            daily_count += 1
            day_start_equity = equity

    total_return = (equity - capital) / capital
    winrate = win_count / trade_count if trade_count > 0 else 0.0

    # 计算年化Sharpe
    sharpe = 0.0
    if daily_count > 1:
        mean_daily = daily_returns_sum / daily_count
        var_daily = (daily_returns_sq_sum / daily_count) - (mean_daily * mean_daily)
        if var_daily > 0:
            std_daily = var_daily ** 0.5
            sharpe = (mean_daily / std_daily) * (252 ** 0.5)

    return total_return, max_drawdown, trade_count, winrate, sharpe
```

**问题3: 缺少最新验证报告的引用** (严重度: 中等)

**建议在规则7之后增加**:
```markdown
### 规则7验证报告

**最新验证结果** (2026-02-02):
- ✅ 向量化回测 vs VnPy事件驱动: 100%一致（差异0.00）
- ✅ 性能提升: 14.5倍（0.02秒 vs 0.29秒）
- ✅ 推荐脚本: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`
- ✅ 完整报告: `5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md`

**验证数据**:
- 数据量: 6,560个bar
- 交易次数: 31笔
- 最终净值: 47,679.25元（完全一致）
- 所有6,560个bar的状态: 100%相同
```

---

### 3. vnpy_strategy_rules.md

**文件位置**: `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\vnpy_strategy_rules.md`

**版本**: v2.0
**更新日期**: 2026-01-16

#### ✅ 正确的内容

1. **核心原则** (第9-22行)
   - ✅ 正确强调"事件驱动的实时因子信号计算"
   - ✅ 正确禁止"JSON信号文件方式"

2. **Pending Signal机制** (第215-259行)
   - ✅ 正确描述时序规则
   - ✅ 正确实现代码示例

#### ⚠️ 可选更新

**问题1: VnPy代码示例中出场价格使用close** (严重度: 低)

**当前代码** (第243-249行):
```python
# === 3. 检查出场条件（信号驱动，在close价）===
if self.pos != 0:
    # 方式1: 反向信号出场（推荐）
    if self.pos > 0 and current_signal < 0:
        # 多头持仓 + 做空信号 → 平仓
        self.sell(bar.close_price, abs(self.pos))  # 使用close价格
```

**说明**:
- VnPy的实际行为可能确实是在当前bar的close价格平仓
- 但为了与向量化回测100%一致，建议也使用pending机制，在下一bar的open价格平仓
- 这是一个可选的更新，取决于用户是否要求VnPy策略与向量化回测完全一致

**如果要求100%一致，建议修改为**:
```python
# === 3. 检查出场条件（信号驱动，设置pending_exit）===
if self.pos != 0:
    # 方式1: 反向信号出场（推荐）
    if self.pos > 0 and current_signal < 0:
        # 多头持仓 + 做空信号 → 设置待平仓信号
        self.pending_exit = -1  # 下一bar开盘平多
    elif self.pos < 0 and current_signal > 0:
        # 空头持仓 + 做多信号 → 设置待平仓信号
        self.pending_exit = 1  # 下一bar开盘平空

# === 4. 执行上一bar的出场信号（在open价）===
if self.pending_exit != 0:
    if self.pending_exit == -1 and self.pos > 0:
        self.sell(bar.open_price, abs(self.pos))
    elif self.pending_exit == 1 and self.pos < 0:
        self.cover(bar.open_price, abs(self.pos))
    self.pending_exit = 0
```

**但这可能与VnPy的实际使用习惯不符**，建议在文档中增加说明：
```markdown
## 🔔 VnPy策略与向量化回测的差异

**价格差异**:
- 向量化回测: 入场和出场都使用下一bar的open价（Pending Signal机制）
- VnPy策略: 入场使用下一bar的open价，出场通常使用当前bar的close价

**一致性验证**:
- 如果要求100%一致性，VnPy策略也应使用Pending机制
- 如果允许微小差异（通常<1%），可以保持VnPy的习惯用法

**推荐做法**:
- 研究阶段: 使用向量化回测（速度快14.5倍）
- 验证阶段: 使用VnPy回测验证一致性
- 实盘阶段: 使用VnPy实盘策略（可接受微小差异）
```

---

### 4. execution_checklist.md

**文件位置**: `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\execution_checklist.md`

**版本**: v1.1.0
**日期**: 2026-01-27

#### ✅ 正确的内容

1. **强制执行机制** (第1-26行)
   - ✅ 正确建立检查清单机制
   - ✅ 正确强调"不得擅自简化"

2. **因子库模板优先** (第449-520行)
   - ✅ 正确强制使用已验证的因子库模板
   - ✅ 正确禁止重复开发

#### ✅ 无需更新

- 此文档是执行检查清单，不涉及具体的回测逻辑
- 所有检查项仍然适用
- 建议保持现状

---

## 📋 修改建议总结

### 优先级1: 必须修改（高严重度）

1. **vectorized_backtest_standard.md**
   - 修改规则1: 明确入场和出场都使用open价
   - 修改规则7: 更新backtest_numba_core函数，出场使用open价
   - 增加验证报告引用

### 优先级2: 建议修改（中等严重度）

2. **backtest_exit_strategy.md**
   - 增加价格计算详细规则表格
   - 增加验证报告链接

### 优先级3: 可选修改（低严重度）

3. **vnpy_strategy_rules.md**
   - 增加VnPy与向量化回测的差异说明
   - 可选: 修改VnPy代码示例使用pending机制

---

## 🎯 修改方案

### 方案A: 完整更新（推荐）

**执行步骤**:
1. 更新 `vectorized_backtest_standard.md` 规则1和规则7
2. 更新 `backtest_exit_strategy.md` 增加价格计算表格
3. 更新 `vnpy_strategy_rules.md` 增加差异说明
4. 生成完整的修改日志

**预计工作量**: 30-45分钟

### 方案B: 最小更新（快速）

**执行步骤**:
1. 仅更新 `vectorized_backtest_standard.md` 规则7（最严重的问题）
2. 增加验证报告引用

**预计工作量**: 10-15分钟

---

## 📊 验证标准

**修改后的文档应满足**:
- ✅ 所有价格计算规则与 `run_backtest_vectorized_detailed_v2.py` 一致
- ✅ 所有时序规则与 Pending Signal机制一致
- ✅ 引用最新的验证报告（BACKTEST_VERIFICATION_PROGRESS.md）
- ✅ 明确标注旧规则已废弃

---

## 📁 相关文件

**需要修改的文件**:
- `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\vectorized_backtest_standard.md`
- `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\backtest_exit_strategy.md`
- `C:\Users\Administrator\.claude\skills\cta-quant\2-core-rules\vnpy_strategy_rules.md` (可选)

**参考文件**:
- `C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\BACKTEST_VERIFICATION_PROGRESS.md`
- `C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\run_backtest_vectorized_detailed_v2.py`
- `C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\run_backtest_vnpy_eventdriven_detailed.py`

---

**检查完成时间**: 2026-02-02
**下一步**: 等待用户确认修改方案（方案A或方案B）
