# 旧Close规则修复清单

**创建日期**: 2026-02-02
**优先级**: P0 - 紧急
**预计时间**: 2-4小时

---

## 📋 P0 - 紧急修复（今天完成）

### ✅ Task 1: 修复 vnpy_strategy_template.py

**文件路径**: `5-templates\vnpy_strategy_template.py`

**需要修复的行**:
- 行352: `self.sell(bar.close_price, abs(pos))`
- 行353: 日志消息中的`bar.close_price`
- 行358: `self.cover(bar.close_price, abs(pos))`
- 行359: 日志消息中的`bar.close_price`

**修复方案**:
```python
# 修复前（行352-353）
if pos > 0 and signal == -1:
    self.sell(bar.close_price, abs(pos))  # ❌
    self.write_log(f"反向信号平多: {self.signal_name}, 价格: {bar.close_price}")

# 修复后
if pos > 0 and signal == -1:
    self.sell(bar.open_price, abs(pos))  # ✅
    self.write_log(f"反向信号平多: {self.signal_name}, 价格: {bar.open_price}")
```

```python
# 修复前（行358-359）
if pos < 0 and signal == 1:
    self.cover(bar.close_price, abs(pos))  # ❌
    self.write_log(f"反向信号平空: {self.signal_name}, 价格: {bar.close_price}")

# 修复后
if pos < 0 and signal == 1:
    self.cover(bar.open_price, abs(pos))  # ✅
    self.write_log(f"反向信号平空: {self.signal_name}, 价格: {bar.open_price}")
```

**验证命令**:
```bash
grep "self.sell(bar.open_price" 5-templates/vnpy_strategy_template.py
grep "self.cover(bar.open_price" 5-templates/vnpy_strategy_template.py
```

**影响**: 所有从此模板生成的VnPy策略

**状态**: ⏳ 待修复

---

### ✅ Task 2: 更新 backtest_exit_strategy.md

**文件路径**: `2-core-rules\backtest_exit_strategy.md`

**需要添加的内容**（在文件开头）:

```markdown
---

## ⚠️ 重要更新（2026-02-02）

### 旧规则废弃警告

**旧规则（已废弃，不再使用）**:
- ❌ 反向信号出场使用当前bar的close价格
- ❌ 信号消失出场使用当前bar的close价格
- ❌ 代码示例: `exit_price = closes[i] - slippage`

**新规则（当前必须遵守）**:
- ✅ 所有出场必须使用下一根bar的open价格
- ✅ 出场信号出现后，在下一根bar开盘时执行
- ✅ 代码示例: `exit_price = opens[i+1] - slippage`

**规则变更原因**:
1. 统一向量化回测和VnPy事件驱动回测的出场逻辑
2. 避免未来函数（当前bar的close无法在当前bar内获取）
3. 符合实际交易执行逻辑（订单在下一根bar执行）

**影响范围**:
- 所有回测代码
- 所有VnPy策略
- 所有向量化计算

**文档更新**:
本文档中所有使用`closes[i]`出场的示例代码仅作为**历史对比**，
实际开发必须使用`opens[i+1]`出场。

---
```

**需要标注的错误示例**（添加❌标记）:
- 行72: `exit_price = closes[i] - slippage` → 标注为❌旧规则
- 行77: `exit_price = closes[i] + slippage` → 标注为❌旧规则
- 行127-132: 信号消失出场示例 → 标注为❌旧规则
- 行194-198: 反向信号出场示例 → 标注为❌旧规则
- 行321: 强制平仓示例 → 标注为❌旧规则

**添加正确示例**（每个错误示例后）:
```python
# ✅ 正确: 使用下一根bar的open价格
if pos > 0 and current_signal < 0:
    exit_price = opens[i+1] - slippage  # 下一根bar开盘价
    pnl = (exit_price - entry_price) * multiplier - commission
    pos = 0
```

**状态**: ⏳ 待修复

---

### ✅ Task 3: 更新 vectorized_backtest_standard.md

**文件路径**: `2-core-rules\vectorized_backtest_standard.md`

**需要修复的内容**:

1. **在文件开头添加废弃警告**（同Task 2）

2. **修复行74**:
```python
# 修复前
exit_price = close[i] - slippage  # ❌ 旧规则

# 修复后
exit_price = open[i+1] - slippage  # ✅ 新规则
```

3. **修复行98-99**:
```python
# 修复前
exit_price = close_price[exit_bar] - slippage   # 多头出场  # ❌
exit_price = close_price[exit_bar] + slippage   # 空头出场  # ❌

# 修复后
exit_price = open_price[exit_bar+1] - slippage   # 多头出场  # ✅
exit_price = open_price[exit_bar+1] + slippage   # 空头出场  # ✅
```

**特别说明**: 这是核心标准文档，必须确保所有示例代码正确

**验证命令**:
```bash
grep "exit_price = open" 2-core-rules/vectorized_backtest_standard.md
```

**状态**: ⏳ 待修复

---

## 📋 P1 - 重要修复（本周内完成）

### ✅ Task 4: 修复 xgboost_output_template.py

**文件路径**: `5-templates\xgboost_output_template.py`

**需要修复的行**: 行109

**修复方案**:
```python
# 修复前
exit_prices = close_price[exit_indices] - slippage  # ❌

# 修复后
exit_prices = open_price[exit_indices] - slippage  # ✅
```

**注意**: 需要确认`open_price`变量存在，如果不存在需要添加

**状态**: ⏳ 待修复

---

### ✅ Task 5: 更新 03-backtest-engine.md

**文件路径**: `4-guides\vectorized-backtest\03-backtest-engine.md`

**需要修复的行**:
- 行102, 107, 204, 302, 556

**修复方案**: 添加废弃警告（同Task 2），标注所有close价格出场为❌

**状态**: ⏳ 待修复

---

### ✅ Task 6: 修复记录字段 - fg00_xgboost_verify_20260131.py

**文件路径**: `5-templates\fg00_xgboost_verify_20260131.py`

**需要修复的行**: 行774

**修复方案**:
```python
# 修复前
'exit_price': bar.close_price,  # ❌

# 修复后
'exit_price': self.exit_price,  # ✅ 使用实际出场价格变量
```

**注意**: 需要先检查`self.exit_price`是否已正确记录实际出场价格

**状态**: ⏳ 待修复

---

### ✅ Task 7: 修复记录字段 - vnpy_xgboost_fixed_holding_template.py

**文件路径**: `5-templates\vnpy_xgboost_fixed_holding_template.py`

**需要修复的行**: 行353

**修复方案**: 同Task 6

**状态**: ⏳ 待修复

---

## 📋 P2 - 一般修复（可延后）

### ✅ Task 8: 添加注释 - ga_optimizer\fitness.py

**文件路径**: `5-templates\numba-256cores\ga_optimizer\fitness.py`

**需要修复的行**: 行380

**修复方案**:
```python
# 修复前
if position != 0:
    exit_price = close_prices[-1]

# 修复后
if position != 0:
    # 特殊场景：回测结束时强制平仓
    # 使用最后一根bar的close价格（因为无下一根bar）
    # 注意：实际交易中不会发生此情况
    exit_price = close_prices[-1]
```

**状态**: ⏳ 待修复

---

### ✅ Task 9: 添加注释 - server_sync\fitness.py

**文件路径**: `5-templates\numba-256cores\server_sync\fitness.py`

**需要修复的行**: 行380

**修复方案**: 同Task 8

**状态**: ⏳ 待修复

---

## 🔍 验证步骤

### 全局验证命令

```bash
# 1. 检查Python文件是否还有close价格出场（应该只有训练脚本和强制平仓）
grep -r "exit_price.*close\[i\]" --include="*.py" 5-templates/ | grep -v train_ | grep -v "最后一根"

# 2. 检查VnPy模板是否使用open价格
grep "self.sell(bar.open_price" 5-templates/vnpy_*.py
grep "self.cover(bar.open_price" 5-templates/vnpy_*.py

# 3. 检查核心文档是否添加废弃警告
grep "⚠️ 重要更新" 2-core-rules/backtest_exit_strategy.md
grep "⚠️ 重要更新" 2-core-rules/vectorized_backtest_standard.md

# 4. 检查文档是否标注旧规则
grep "❌ 旧规则" 2-core-rules/*.md
```

### 修复完成标准

- [ ] 所有P0任务完成
- [ ] VnPy模板使用open价格出场
- [ ] 核心文档添加废弃警告
- [ ] 所有错误示例标注❌
- [ ] 添加正确示例✅
- [ ] 验证命令全部通过

---

## 📊 进度跟踪

| 任务 | 优先级 | 文件 | 状态 | 完成时间 |
|-----|-------|------|------|---------|
| Task 1 | P0 | vnpy_strategy_template.py | ⏳ 待修复 | - |
| Task 2 | P0 | backtest_exit_strategy.md | ⏳ 待修复 | - |
| Task 3 | P0 | vectorized_backtest_standard.md | ⏳ 待修复 | - |
| Task 4 | P1 | xgboost_output_template.py | ⏳ 待修复 | - |
| Task 5 | P1 | 03-backtest-engine.md | ⏳ 待修复 | - |
| Task 6 | P1 | fg00_xgboost_verify_20260131.py | ⏳ 待修复 | - |
| Task 7 | P1 | vnpy_xgboost_fixed_holding_template.py | ⏳ 待修复 | - |
| Task 8 | P2 | ga_optimizer\fitness.py | ⏳ 待修复 | - |
| Task 9 | P2 | server_sync\fitness.py | ⏳ 待修复 | - |

**总进度**: 0/9 (0%)

---

## 📝 修复记录

### 修复历史

（修复完成后在此记录）

---

**维护者**: Claude Code
**最后更新**: 2026-02-02
**下一步**: 开始执行P0任务
