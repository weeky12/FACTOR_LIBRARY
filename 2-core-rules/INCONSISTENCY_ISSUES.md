# 核心规则文档不一致问题清单

**生成时间**: 2026-02-02
**状态**: ⚠️ 待修复

---

## 🚨 严重问题（必须修复）

### 1. vectorized_backtest_standard.md - 规则7使用close价格出场

**位置**: 第319-330行

**问题**:
```python
# 当前代码（错误）
if pos > 0 and current_signal < 0:
    exit_price = current_close - slippage  # ❌ 使用close
```

**正确做法** (已验证):
```python
# 应该使用下一bar的open价
if pending_signal != 0 and pos > 0 and pending_signal < 0:
    exit_price = next_open - slippage  # ✅ 使用next_open
```

**影响**:
- 用户按照规则7编写的回测代码与VnPy不一致
- 导致回测结果差异
- 验证失败

**验证参考**: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`

---

### 2. vectorized_backtest_standard.md - 规则1缺少出场价格说明

**位置**: 第38-63行

**问题**:
- 只说明了入场价格使用`open_price[entry_bar]`
- 没有说明出场价格也使用`open_price[exit_bar]`
- 容易误导用户认为出场使用close价格

**建议补充**:
```markdown
## 规则1: 入场和出场时序 (强制)

**Pending Signal机制**:
- 信号产生: bar[i]
- 信号执行: bar[i+1]的open价
- 适用于: 入场和出场（所有交易操作）

**价格计算**:
| 操作 | 价格公式 |
|------|---------|
| 开多 | next_open + slippage |
| 开空 | next_open - slippage |
| 平多 | next_open - slippage |
| 平空 | next_open + slippage |
```

---

## ⚠️ 中等问题（建议修复）

### 3. backtest_exit_strategy.md - 价格计算规则不够明确

**位置**: 第250行

**问题**:
- 只有简单的表格，没有具体的计算公式
- 没有说明滑点方向

**建议补充** (参考上面的表格)

---

### 4. 缺少最新验证报告的引用

**问题**:
- 三个文档都没有引用2026-02-02的验证报告
- 用户不知道去哪里找验证通过的实现

**建议增加**:
```markdown
## 🎯 验证参考

**最新验证** (2026-02-02):
- ✅ 100%一致性: 向量化 vs VnPy事件驱动（差异0.00）
- ✅ 性能提升: 14.5倍
- ✅ 推荐脚本: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`
- ✅ 完整报告: `5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md`
```

---

## 💡 轻微问题（可选修复）

### 5. vnpy_strategy_rules.md - VnPy代码示例使用close价格

**位置**: 第243-249行

**问题**:
- VnPy代码示例使用`bar.close_price`平仓
- 与向量化回测不一致（向量化使用next_open）

**说明**:
- VnPy的实际使用习惯可能确实是close价格
- 这会导致微小差异（通常<1%）
- 可以保留，但需要在文档中说明差异

**建议增加说明**:
```markdown
## 差异说明

**价格差异**:
- 向量化回测: 入场和出场都使用next_open
- VnPy策略: 入场next_open，出场current_close

**影响**:
- 通常差异<1%
- 如需100%一致，VnPy也应使用pending机制
```

---

## 📊 修复优先级

| 问题 | 文件 | 严重度 | 优先级 |
|------|------|--------|--------|
| 规则7使用close出场 | vectorized_backtest_standard.md | 高 | P0 |
| 规则1缺少出场说明 | vectorized_backtest_standard.md | 高 | P0 |
| 价格计算不明确 | backtest_exit_strategy.md | 中 | P1 |
| 缺少验证报告引用 | 3个文档 | 中 | P1 |
| VnPy示例用close | vnpy_strategy_rules.md | 低 | P2 |

---

## 🔧 快速修复方案

### 方案A: 完整修复（推荐）

**修复所有P0和P1问题**:
1. 更新 vectorized_backtest_standard.md 规则1和规则7
2. 更新 backtest_exit_strategy.md 价格计算表格
3. 在3个文档中增加验证报告引用

**工作量**: 30-45分钟

### 方案B: 最小修复

**仅修复P0问题**:
1. 更新 vectorized_backtest_standard.md 规则7的backtest_numba_core函数

**工作量**: 10-15分钟

---

## 📁 修复后验证

**验证方法**:
1. 对比修改后的文档与 `run_backtest_vectorized_detailed_v2.py`
2. 确保所有价格计算公式一致
3. 确保所有时序规则一致
4. 确保引用了验证报告

**验证标准**:
- ✅ 所有代码示例与v2脚本一致
- ✅ 所有价格公式与v2脚本一致
- ✅ 明确标注旧规则已废弃
- ✅ 引用了验证报告

---

**生成者**: Agent 1
**完整报告**: `AGENT1_CORE_RULES_CHECK.md`
