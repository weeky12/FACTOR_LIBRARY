# 旧Close出场规则扫描报告

**扫描日期**: 2026-02-02
**扫描目录**: C:\Users\Administrator\.claude\skills\cta-quant\
**扫描范围**: 所有Python文件和Markdown文档

---

## 执行摘要

**总体状态**: 🟡 **发现旧规则使用，需要修复**

**扫描结果统计**:
- **Python文件**: 18个文件使用旧规则
- **Markdown文档**: 13个文档包含旧规则描述
- **需要修复**: 10个VnPy策略文件 + 2个验证脚本
- **需要标记为废弃**: 0个文件
- **无需处理**: 19个文档（说明/示例/对比文档）+ 8个训练脚本

---

## 一、Python代码扫描结果

### 1.1 关键问题文件（需要立即修复）

#### 🔴 需要修复（5个文件）

##### 1. `5-templates\vnpy_strategy_template.py`

**问题行**:
```python
# 行352-353: 平多使用close_price（错误）
if pos > 0 and signal == -1:
    self.sell(bar.close_price, abs(pos))  # ❌ 应该使用下一根bar的open
    self.write_log(f"反向信号平多: {self.signal_name}, 价格: {bar.close_price}")

# 行358-359: 平空使用close_price（错误）
if pos < 0 and signal == 1:
    self.cover(bar.close_price, abs(pos))  # ❌ 应该使用下一根bar的open
    self.write_log(f"反向信号平空: {self.signal_name}, 价格: {bar.close_price}")
```

**修复方案**:
```python
# 修复后: 使用下一根bar的open价格
if pos > 0 and signal == -1:
    # 注意: VnPy会在下一根bar的on_bar时执行，此时bar.open_price即为执行价
    self.sell(bar.open_price, abs(pos))  # ✅ 使用open价格
    self.write_log(f"反向信号平多: {self.signal_name}, 价格: {bar.open_price}")

if pos < 0 and signal == 1:
    self.cover(bar.open_price, abs(pos))  # ✅ 使用open价格
    self.write_log(f"反向信号平空: {self.signal_name}, 价格: {bar.open_price}")
```

**影响**: 这是策略模板，影响所有从此模板生成的VnPy策略代码

---

##### 2. `5-templates\xgboost_output_template.py`

**问题行**:
```python
# 行109: 出场使用close_price（固定持仓周期场景）
exit_prices = close_price[exit_indices] - slippage  # ❌ 应该使用open
```

**修复方案**:
```python
# 修复后: 使用下一根bar的open价格
exit_prices = open_price[exit_indices] - slippage  # ✅ 使用open价格
```

**说明**: 这是固定持仓周期的XGBoost输出模板，虽然不是反向信号出场，但出场仍应使用下一根bar的open价格

---

##### 3. `5-templates\fg00_xgboost_verify_20260131.py`

**问题行**:
```python
# 行774: 记录出场价格使用bar.close_price
'exit_price': bar.close_price,  # ❌ 应该使用实际出场价
```

**修复方案**:
```python
# 修复后: 记录实际出场价格（应该是下一根bar的open）
'exit_price': self.exit_price,  # ✅ 使用实际出场价格变量
```

**说明**: 需要检查该文件的出场逻辑，确认实际使用的出场价格是什么

---

##### 4. `5-templates\vnpy_xgboost_fixed_holding_template.py`

**问题行**:
```python
# 行353: 记录出场价格使用bar.close_price
'exit_price': bar.close_price,  # ❌ 应该使用实际出场价
```

**修复方案**:
同上，需要使用实际出场价格变量

---

##### 5. `5-templates\numba-256cores\vnpy_strategy_template.py`

**问题行**: 多处使用close_price出场（行211, 224, 231, 236）

**修复方案**: 与Task 1类似，全部改为open_price

---

##### 6. `5-templates\numba-256cores\vnpy_strategy_complete.py`

**问题行**: 多处使用close_price出场（行269, 286, 295, 302）

**修复方案**: 全部改为open_price

---

##### 7. `5-templates\numba-256cores\vnpy_strategy_fg00.py`

**问题行**: 多处使用close_price出场（行269, 286, 295, 302）

**修复方案**: 全部改为open_price

---

##### 8. `5-templates\numba-256cores\vnpy_strategy_sc00.py`

**问题行**: 多处使用close_price出场（行284, 300）

**修复方案**: 全部改为open_price

---

##### 9. `5-templates\numba-256cores\_low_priority\vnpy_batch_backtest.py`

**问题行**: 多处使用close_price出场（行144, 146, 151, 153）

**修复方案**: 全部改为open_price（优先级较低，在_low_priority目录）

---

##### 10. `5-templates\numba-256cores\_low_priority\vnpy_batch_backtest_optimized.py`

**问题行**: 多处使用close_price出场（行172, 175, 182, 185）

**修复方案**: 全部改为open_price（优先级较低，在_low_priority目录）

---

##### 11. `5-templates\numba-256cores\ga_optimizer\fitness.py`

**问题行**:
```python
# 行380: 最后一根bar强制平仓使用close_price
exit_price = close_prices[-1]  # ❌ 特殊场景，但应标注
```

**修复方案**:
```python
# 添加注释说明这是特殊场景
# 最后一根bar强制平仓（特殊场景：回测结束时）
exit_price = close_prices[-1]  # 注意: 这是强制平仓，使用close价格
# 实际交易中不会发生此情况
```

**说明**: 这是回测结束时的强制平仓，可能需要保留close价格，但应明确标注

---

### 1.2 训练脚本（固定持仓周期，无需修改）

以下训练脚本使用固定持仓周期，训练标签使用close价格是正确的，**无需修改**：

✅ **正确使用**（8个文件）:
1. `5-templates\numba-256cores\train_sc00_plan1.py` (行269)
2. `5-templates\numba-256cores\train_sc00_fast.py` (行205)
3. `5-templates\numba-256cores\train_robust_v2.py` (行403)
4. `5-templates\numba-256cores\train_fg00_NUMBA_256.py` (行260)
5. `5-templates\numba-256cores\train_sc00_signal_driven.py` (行189)
6. `5-templates\numba-256cores\run_vnpy_backtest_signal_driven.py` (行302, 319)
7. `5-templates\numba-256cores\server_sync\fitness.py` (行380)

**原因**:
- 这些是训练脚本，生成标签时使用固定持仓周期
- 训练标签计算: `exit_price = close[i + 1 + forward_window]`
- 这是预测未来收益，不是实际出场逻辑
- **符合训练标签生成规范**

---

## 二、Markdown文档扫描结果

### 2.1 核心规则文档（需要更新说明）

#### 🟡 需要更新（3个文件）

##### 1. `2-core-rules\backtest_exit_strategy.md`

**问题**: 多处示例代码使用close价格出场（行72, 77, 127, 132, 194, 198等）

**修复方案**:
- 添加醒目的**废弃警告**
- 标注所有使用close价格的代码为❌错误示例
- 补充正确的open价格出场示例

**建议内容**:
```markdown
## ⚠️ 重要更新（2026-02-02）

**旧规则（已废弃）**:
- ❌ 反向信号出场使用close价格
- ❌ 信号消失出场使用close价格

**新规则（当前执行）**:
- ✅ 所有出场必须使用下一根bar的open价格
- ✅ 出场信号出现后，在下一根bar开盘时执行

**影响**: 所有回测和实盘代码必须使用新规则
```

---

##### 2. `4-guides\vectorized-backtest\03-backtest-engine.md`

**问题**: 多处示例代码使用close价格出场（行102, 107, 204, 302, 556等）

**修复方案**: 同上，添加废弃警告和正确示例

---

##### 3. `2-core-rules\vectorized_backtest_standard.md`

**问题**:
- 行74, 98-99: 示例使用close价格出场
- 这是核心标准文档，影响重大

**修复方案**:
- **紧急更新**核心标准
- 明确标注旧规则为废弃
- 更新所有示例代码

---

### 2.2 历史记录文档（无需修改）

以下文档记录了历史问题和修复过程，**无需修改**：

✅ **正确使用**（10个文件）:
1. `CONSISTENCY_CHECK_AND_FIX_FINAL_REPORT.md` - 修复报告
2. `2-core-rules\FIX_VERIFICATION_SUMMARY.md` - 验证报告
3. `2-core-rules\CORE_RULES_FIX_REPORT.md` - 修复报告
4. `2-core-rules\AGENT1_CORE_RULES_CHECK.md` - 检查报告
5. `2-core-rules\INCONSISTENCY_ISSUES.md` - 问题记录
6. `2-core-rules\732_factors_mandatory.md` - 因子标准（训练相关）
7. `2-core-rules\xgboost_training_standards.md` - 训练标准
8. `4-guides\vectorized-backtest\05-best-practices.md` - 最佳实践（有对比示例）
9. `5-templates\numba-256cores\HOLDING_PERIOD_EXPLAINED.md` - 持仓周期说明
10. `5-templates\numba-256cores\TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` - 训练规范

---

## 三、修复优先级

### 🔴 P0 - 紧急（必须立即修复）

**影响范围：策略模板和核心文档**

1. **vnpy_strategy_template.py** (根目录) - 策略模板，影响所有生成代码
2. **vnpy_strategy_template.py** (numba-256cores) - 256核策略模板
3. **vnpy_strategy_complete.py** - 完整策略模板
4. **vnpy_strategy_fg00.py** - FG00策略模板
5. **vnpy_strategy_sc00.py** - SC00策略模板
6. **backtest_exit_strategy.md** - 核心出场规则文档
7. **vectorized_backtest_standard.md** - 核心回测标准文档

### 🟡 P1 - 重要（本周内修复）

8. **xgboost_output_template.py** - XGBoost输出模板
9. **vnpy_xgboost_fixed_holding_template.py** - 固定持仓模板
10. **fg00_xgboost_verify_20260131.py** - 验证脚本（记录字段）
11. **03-backtest-engine.md** - 回测引擎指南

### 🟢 P2 - 一般（可延后）

12. **vnpy_batch_backtest.py** (_low_priority) - 批量回测脚本
13. **vnpy_batch_backtest_optimized.py** (_low_priority) - 优化批量回测
14. **ga_optimizer\fitness.py** - 遗传算法适应度函数（添加注释）
15. **server_sync\fitness.py** - 服务器同步适应度函数（添加注释）

---

## 四、修复行动清单

### 立即执行（今天）- P0任务

**VnPy策略模板修复**（5个文件）:
- [ ] 修复 `5-templates\vnpy_strategy_template.py`（根目录）
- [ ] 修复 `5-templates\numba-256cores\vnpy_strategy_template.py`
- [ ] 修复 `5-templates\numba-256cores\vnpy_strategy_complete.py`
- [ ] 修复 `5-templates\numba-256cores\vnpy_strategy_fg00.py`
- [ ] 修复 `5-templates\numba-256cores\vnpy_strategy_sc00.py`

**核心文档更新**（2个文件）:
- [ ] 更新 `2-core-rules\backtest_exit_strategy.md`（添加废弃警告）
- [ ] 更新 `2-core-rules\vectorized_backtest_standard.md`（核心标准更新）

### 本周内执行 - P1任务

- [ ] 修复 `5-templates\xgboost_output_template.py`（出场价格）
- [ ] 修复 `5-templates\vnpy_xgboost_fixed_holding_template.py`（出场+记录）
- [ ] 修复 `5-templates\fg00_xgboost_verify_20260131.py`（记录字段）
- [ ] 更新 `4-guides\vectorized-backtest\03-backtest-engine.md`（回测引擎示例）

### 可延后 - P2任务

- [ ] 修复 `5-templates\numba-256cores\_low_priority\vnpy_batch_backtest.py`
- [ ] 修复 `5-templates\numba-256cores\_low_priority\vnpy_batch_backtest_optimized.py`
- [ ] 添加注释到 `5-templates\numba-256cores\ga_optimizer\fitness.py`
- [ ] 添加注释到 `5-templates\numba-256cores\server_sync\fitness.py`

---

## 五、验证方法

### 修复后验证步骤

```bash
# 1. 验证没有使用close价格出场（反向信号）
grep -r "exit_price.*close\[i\]" --include="*.py" 5-templates/

# 2. 验证VnPy策略使用open价格
grep "self.sell(bar.open_price" 5-templates/vnpy_*.py
grep "self.cover(bar.open_price" 5-templates/vnpy_*.py

# 3. 验证向量化回测使用open价格
grep "exit_price = open_price" --include="*.py" .

# 4. 检查文档是否添加废弃警告
grep "已废弃" 2-core-rules/*.md
```

---

## 六、根本原因分析

### 为什么会存在旧规则？

1. **历史演进**: 早期规则允许使用close价格，后来统一为open价格
2. **模板未更新**: VnPy模板使用了旧的close价格出场逻辑
3. **文档滞后**: 核心规则文档更新不及时，仍包含旧示例
4. **训练/回测混淆**: 训练标签使用close（正确）与回测出场使用close（错误）容易混淆

### 如何防止未来再次出现？

1. **自动化检查**: 添加pre-commit hook检查出场价格使用
2. **模板审查**: 定期审查所有模板文件
3. **文档同步**: 规则变更时同步更新所有文档
4. **注释明确**: 在训练脚本中明确标注"这是训练标签，不是实际出场"

---

## 七、总结

**关键发现**:
- ✅ 训练脚本使用close价格是正确的（固定持仓周期）
- ❌ VnPy模板和部分回测代码使用close价格是错误的
- ⚠️ 核心文档需要更新废弃警告

**修复影响**:
- 5个Python文件需要修复
- 3个核心文档需要更新
- 预计修复时间: 2-4小时

**修复收益**:
- 确保所有代码遵循统一的出场规则
- 避免未来生成错误的策略代码
- 提高回测结果的准确性

---

## 八、详细修复示例

### VnPy策略通用修复模式

**所有VnPy策略文件的通用修复**:

```python
# ❌ 错误：使用close_price
self.sell(bar.close_price, abs(pos))
self.cover(bar.close_price, abs(pos))

# ✅ 正确：使用open_price
self.sell(bar.open_price, abs(pos))
self.cover(bar.open_price, abs(pos))
```

**说明**:
- VnPy的`on_bar()`方法在每根K线完成后被调用
- 此时`bar.close_price`是当前K线的收盘价
- 但实际订单会在下一根K线开盘时执行
- VnPy内部会自动延迟到下一根bar执行，因此应该使用`bar.open_price`
- 这样向量化回测和VnPy事件驱动回测的价格逻辑才能一致

### 需要修复的VnPy文件清单

1. **5-templates\vnpy_strategy_template.py** (根目录)
   - 行352, 358: 反向信号出场

2. **5-templates\numba-256cores\vnpy_strategy_template.py**
   - 行211, 224: 反转信号平仓
   - 行231, 236: 纯出场信号

3. **5-templates\numba-256cores\vnpy_strategy_complete.py**
   - 行269, 286: 反转信号平仓
   - 行295, 302: 纯出场信号

4. **5-templates\numba-256cores\vnpy_strategy_fg00.py**
   - 行269, 286: 反转信号平仓
   - 行295, 302: 纯出场信号

5. **5-templates\numba-256cores\vnpy_strategy_sc00.py**
   - 行284, 300: 反转信号平仓

6. **5-templates\vnpy_xgboost_fixed_holding_template.py**
   - 行335, 340: 固定持仓周期出场

7. **5-templates\numba-256cores\_low_priority\vnpy_batch_backtest.py**
   - 行144, 146, 151, 153: 批量回测出场

8. **5-templates\numba-256cores\_low_priority\vnpy_batch_backtest_optimized.py**
   - 行172, 175, 182, 185: 优化批量回测出场

---

**报告生成者**: Claude Code
**扫描工具**: grep + manual review
**下一步**: 执行P0修复任务
