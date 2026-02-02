# 旧Close出场规则扫描总结

**扫描时间**: 2026-02-02
**任务**: 全局检查项目中使用旧close出场规则的代码

---

## 执行摘要

**结论**: 🔴 **发现严重问题，需要立即修复**

**问题严重性**:
- **高危**: 8个VnPy策略模板使用错误的出场价格
- **中危**: 2个XGBoost模板使用错误的价格
- **低危**: 3个核心文档未标注旧规则废弃警告

**影响范围**:
- 所有从模板生成的VnPy策略代码
- 所有回测结果的准确性
- 未来开发者可能继续使用旧规则

---

## 扫描统计

### Python代码

| 类别 | 数量 | 状态 | 说明 |
|-----|------|------|------|
| **VnPy策略模板** | 8个 | 🔴 需要修复 | 使用close_price出场 |
| **XGBoost模板** | 2个 | 🟡 需要修复 | 出场/记录字段 |
| **训练脚本** | 8个 | ✅ 正确 | 固定持仓周期，使用close正确 |
| **适应度函数** | 2个 | 🟢 需要注释 | 强制平仓场景 |
| **合计** | 20个 | - | - |

### Markdown文档

| 类别 | 数量 | 状态 | 说明 |
|-----|------|------|------|
| **核心规则文档** | 3个 | 🔴 需要更新 | 未标注废弃警告 |
| **历史记录文档** | 10个 | ✅ 正确 | 记录修复过程 |
| **合计** | 13个 | - | - |

---

## 关键发现

### 1. VnPy策略模板存在严重问题

**问题文件**:
```
5-templates/
├── vnpy_strategy_template.py                    ❌ 根目录模板
└── numba-256cores/
    ├── vnpy_strategy_template.py                ❌ 256核模板
    ├── vnpy_strategy_complete.py                ❌ 完整策略
    ├── vnpy_strategy_fg00.py                    ❌ FG00策略
    ├── vnpy_strategy_sc00.py                    ❌ SC00策略
    ├── vnpy_xgboost_fixed_holding_template.py   ❌ XGBoost固定持仓
    └── _low_priority/
        ├── vnpy_batch_backtest.py               ❌ 批量回测
        └── vnpy_batch_backtest_optimized.py     ❌ 优化批量回测
```

**错误模式**（共计约30处）:
```python
# 所有文件都使用了错误的close_price
self.sell(bar.close_price, abs(pos))    # ❌
self.cover(bar.close_price, abs(pos))   # ❌

# 应该使用open_price
self.sell(bar.open_price, abs(pos))     # ✅
self.cover(bar.open_price, abs(pos))    # ✅
```

**影响**:
- 所有从这些模板生成的策略代码都是错误的
- 回测结果与实际执行存在偏差
- 向量化回测和VnPy事件驱动回测不一致

---

### 2. 训练脚本使用正确（无需修复）

**正确使用close的文件**（8个）:
```
5-templates/numba-256cores/
├── train_sc00_plan1.py          ✅ 正确
├── train_sc00_fast.py           ✅ 正确
├── train_robust_v2.py           ✅ 正确
├── train_fg00_NUMBA_256.py      ✅ 正确
├── train_sc00_signal_driven.py  ✅ 正确
├── run_vnpy_backtest_signal_driven.py  ✅ 正确
├── ga_optimizer/fitness.py      ✅ 正确（最后一根bar）
└── server_sync/fitness.py       ✅ 正确（最后一根bar）
```

**正确原因**:
```python
# 训练标签生成：固定持仓周期
entry_price = open_price[i + 1]
exit_price = close[i + 1 + forward_window]  # ✅ 正确
# 这是预测未来收益，不是实际出场逻辑
```

---

### 3. 核心文档需要更新

**需要更新的文档**:
1. `2-core-rules/backtest_exit_strategy.md` - 核心出场规则
2. `2-core-rules/vectorized_backtest_standard.md` - 回测标准
3. `4-guides/vectorized-backtest/03-backtest-engine.md` - 回测引擎

**需要添加**:
- ⚠️ 废弃警告（在文件开头）
- ❌ 标注所有旧规则示例
- ✅ 补充正确的新规则示例

---

## 修复优先级

### 🔴 P0 - 紧急（今天必须完成）

**VnPy策略模板**（5个文件，约20处修改）:
1. `vnpy_strategy_template.py` (根目录) - 2处
2. `numba-256cores/vnpy_strategy_template.py` - 4处
3. `numba-256cores/vnpy_strategy_complete.py` - 4处
4. `numba-256cores/vnpy_strategy_fg00.py` - 4处
5. `numba-256cores/vnpy_strategy_sc00.py` - 2处

**核心文档**（2个文件）:
6. `2-core-rules/backtest_exit_strategy.md`
7. `2-core-rules/vectorized_backtest_standard.md`

**预计时间**: 2-3小时

---

### 🟡 P1 - 重要（本周内完成）

8. `xgboost_output_template.py` - 1处
9. `vnpy_xgboost_fixed_holding_template.py` - 2处 + 记录字段
10. `fg00_xgboost_verify_20260131.py` - 记录字段
11. `4-guides/vectorized-backtest/03-backtest-engine.md`

**预计时间**: 1-2小时

---

### 🟢 P2 - 一般（可延后）

12. `_low_priority/vnpy_batch_backtest.py` - 4处
13. `_low_priority/vnpy_batch_backtest_optimized.py` - 4处
14. `ga_optimizer/fitness.py` - 添加注释
15. `server_sync/fitness.py` - 添加注释

**预计时间**: 1小时

---

## 修复方案

### 通用修复模式

**VnPy策略代码**:
```python
# 修复前 ❌
if pos > 0 and signal == -1:
    self.sell(bar.close_price, abs(pos))

if pos < 0 and signal == 1:
    self.cover(bar.close_price, abs(pos))

# 修复后 ✅
if pos > 0 and signal == -1:
    self.sell(bar.open_price, abs(pos))

if pos < 0 and signal == 1:
    self.cover(bar.open_price, abs(pos))
```

**文档更新**:
```markdown
## ⚠️ 重要更新（2026-02-02）

**旧规则（已废弃）**:
- ❌ 反向信号出场使用close价格
- ❌ `exit_price = closes[i] - slippage`

**新规则（当前执行）**:
- ✅ 所有出场使用下一根bar的open价格
- ✅ `exit_price = opens[i+1] - slippage`
```

---

## 验证方法

### 修复后验证命令

```bash
# 1. 检查VnPy策略是否使用open_price
grep "self.sell(bar.open_price" 5-templates/**/*.py
grep "self.cover(bar.open_price" 5-templates/**/*.py

# 2. 检查是否还有close_price出场（排除训练脚本）
grep -r "self.sell(bar.close_price" 5-templates/ | grep -v train_

# 3. 检查文档是否添加废弃警告
grep "⚠️ 重要更新" 2-core-rules/*.md

# 4. 检查文档是否标注旧规则
grep "❌ 旧规则" 2-core-rules/*.md
```

### 验证通过标准

- [ ] 所有VnPy策略使用`bar.open_price`出场
- [ ] 训练脚本仍使用`close[i+1+fw]`（正确）
- [ ] 核心文档添加废弃警告
- [ ] 所有错误示例标注❌

---

## 根本原因分析

### 为什么会出现这个问题？

1. **历史演进**
   - 早期规则允许使用close价格
   - 后来统一为open价格，但模板未同步更新

2. **模板传播**
   - 从旧模板复制代码，错误不断传播
   - 8个VnPy策略文件使用相似代码结构

3. **训练/回测混淆**
   - 训练标签使用close（正确）
   - 回测出场使用close（错误）
   - 两者容易混淆

4. **文档滞后**
   - 规则已变更，但文档未及时更新
   - 未添加明显的废弃警告

---

## 预防措施

### 短期措施（本周）

1. **立即修复所有P0和P1问题**
2. **添加代码审查检查点**
   - 所有VnPy策略必须使用open_price出场
   - 禁止使用close_price出场（训练脚本除外）

3. **更新所有核心文档**
   - 添加明显的废弃警告
   - 标注所有旧规则示例

### 长期措施（本月）

1. **自动化检查**
   - 添加pre-commit hook
   - 检查VnPy策略出场价格

2. **模板审查流程**
   - 每月审查所有模板文件
   - 确保与最新规则一致

3. **文档同步机制**
   - 规则变更时自动触发文档更新
   - 保持代码和文档同步

4. **培训和宣导**
   - 明确区分训练标签和回测出场
   - 添加注释说明每种场景

---

## 行动计划

### 今天（2026-02-02）

**上午**:
1. 修复5个P0 VnPy策略模板
2. 更新2个核心文档

**下午**:
3. 验证修复结果
4. 修复P1任务（如有时间）

### 本周内

5. 完成所有P1任务
6. 开始P2任务
7. 生成修复完成报告

### 本月内

8. 建立自动化检查机制
9. 完善文档同步流程
10. 进行代码审查培训

---

## 相关文件

**生成的报告**:
- `OLD_CLOSE_RULE_SCAN_REPORT.md` - 详细扫描报告
- `OLD_CLOSE_RULE_FIX_CHECKLIST.md` - 修复清单
- `SCAN_SUMMARY_20260202.md` - 本文件（总结）

**需要修复的文件** (12个):
- 8个VnPy策略模板
- 2个XGBoost模板
- 2个验证脚本

**需要更新的文档** (3个):
- 2个核心规则文档
- 1个回测引擎指南

---

**报告生成**: Claude Code
**扫描工具**: grep + manual review
**优先级**: 🔴 最高优先级
**下一步**: 立即开始修复P0任务
