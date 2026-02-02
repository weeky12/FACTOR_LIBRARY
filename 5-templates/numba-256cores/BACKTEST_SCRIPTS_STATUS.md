# 回测脚本状态清单

**生成时间**: 2026-02-02
**工作目录**: C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\

---

## 推荐使用的脚本（标准版本）

### 1. 回测核心脚本

| 脚本名称 | 状态 | 用途 | 说明 |
|---------|------|------|------|
| `run_backtest_vectorized_detailed_v2.py` | ✅ 推荐 | 向量化回测（推荐） | 使用pending signal机制，与VnPy逻辑完全一致，性能高 |
| `run_backtest_vnpy_eventdriven_detailed.py` | ✅ 推荐 | VnPy事件驱动回测（验证用） | 用于验证向量化回测的正确性，完整的VnPy引擎 |
| `compare_vnpy_vs_vectorized.py` | ✅ 推荐 | 回测结果对比工具 | 对比VnPy和向量化回测的结果差异 |
| `generate_backtest_signals.py` | ✅ 推荐 | 信号生成脚本 | 加载模型生成信号CSV文件 |

### 2. 使用场景说明

**日常回测（推荐流程）**:
```bash
# 步骤1: 生成信号文件
python generate_backtest_signals.py
# 输出: BACKTEST_SIGNALS_1MONTH.csv

# 步骤2: 运行向量化回测（快速）
python run_backtest_vectorized_detailed_v2.py
# 输出: VECTORIZED_BACKTEST_LOG.csv

# 步骤3: 运行VnPy事件驱动回测（验证）
python run_backtest_vnpy_eventdriven_detailed.py
# 输出: VNPY_EVENTDRIVEN_BACKTEST_LOG.csv

# 步骤4: 对比结果
python compare_vnpy_vs_vectorized.py
```

**为什么推荐v2而非v1**:
- `v2` 使用pending signal机制，与VnPy逻辑完全一致
- `v2` 在信号bar执行，下一bar开盘价成交
- `v1` 有bug，记录和执行逻辑不一致

---

## 废弃的脚本（不推荐使用）

### 1. run_backtest_vectorized_detailed.py (v1)

**状态**: ❌ 废弃
**原因**:
- 存在逻辑bug：记录和执行不一致
- 未使用pending signal机制
- 交易执行时机错误
- 已被v2版本替代

**建议操作**: 移动到 `_deprecated/` 目录

### 2. vnpy_batch_backtest.py

**状态**: ⚠️ 部分废弃
**原因**:
- 设计用于批量回测多个候选策略（10个）
- 但实际使用中，我们使用遗传算法优化
- 性能问题：实时计算684列因子（约8小时/次）
- 未使用预计算因子

**适用场景**:
- 如果需要批量对比多个不同因子组合
- 但需要优化为使用预计算因子

**建议操作**:
- 标记为"需要优化"
- 或移动到 `_low_priority/` 目录

### 3. vnpy_batch_backtest_optimized.py

**状态**: ⚠️ 性能优化版，但仍有问题
**原因**:
- 尝试优化性能（recalc_interval从5增加到100）
- 但仍然实时计算因子，未使用预计算
- 比原版好，但不如signal-driven方案

**适用场景**:
- 作为批量回测的性能优化参考
- 但实际使用建议使用signal-driven方案

**建议操作**: 保留作为参考，但不作为主要方案

---

## 服务器端回测脚本（保留）

### 1. run_vnpy_backtest_sc00.py

**状态**: ✅ 保留（服务器训练用）
**用途**:
- SC00合约VnPy回测测试
- 验证方案1在VnPy环境中的实际性能
- 对比训练期和测试期表现

**适用场景**: 服务器端完整验证

### 2. run_vnpy_backtest_precomputed.py

**状态**: ✅ 保留（性能优化参考）
**用途**:
- 预计算因子版本（2分钟计算 + 5分钟回测）
- 总耗时约7分钟（vs 实时计算8小时）

**适用场景**:
- 大规模回测时使用
- 需要快速验证多个时期

### 3. run_vnpy_backtest_signal_driven.py

**状态**: ✅ 保留（推荐服务器方案）
**用途**:
- 信号触发回测
- 预计算因子 + 信号驱动
- 完整成本计算

**适用场景**:
- 服务器端完整回测
- 与向量化回测对比验证

---

## 训练和优化脚本（保留）

| 脚本名称 | 状态 | 说明 |
|---------|------|------|
| `train_sc00_fast.py` | ✅ 保留 | SC00快速训练脚本 |
| `train_sc00_plan1.py` | ✅ 保留 | SC00方案1训练脚本 |
| `train_sc00_signal_driven.py` | ✅ 保留 | SC00信号驱动训练脚本 |
| `run_optimization.py` | ✅ 保留 | 遗传算法优化脚本 |
| `run_optimization_improved.py` | ✅ 保留 | 优化改进版本 |
| `extract_best_individual.py` | ✅ 保留 | 提取最优个体脚本 |

---

## 工具和辅助脚本（保留）

| 脚本名称 | 状态 | 说明 |
|---------|------|------|
| `calculate_selected_factors.py` | ✅ 保留 | 选定因子计算器（核心工具） |
| `factor_consistency_validator.py` | ✅ 保留 | 因子一致性验证工具 |
| `factor_dependency_analyzer.py` | ✅ 保留 | 因子依赖分析工具 |
| `factor_vectorized_batch.py` | ✅ 保留 | 批量向量化因子计算 |
| `factor_vnpy_eventdriven_v2.py` | ✅ 保留 | VnPy事件驱动因子计算 |
| `extract_vectorized_factors.py` | ✅ 保留 | 提取向量化因子工具 |
| `validate_consistency.py` | ✅ 保留 | 验证一致性工具 |
| `check_vnpy_trades.py` | ✅ 保留 | 检查VnPy交易记录 |

---

## 建议操作

### 立即执行

1. **移动到废弃目录**:
```bash
mv run_backtest_vectorized_detailed.py _deprecated/
```

2. **创建低优先级目录**（可选）:
```bash
mkdir -p _low_priority
mv vnpy_batch_backtest.py _low_priority/
mv vnpy_batch_backtest_optimized.py _low_priority/
```

3. **添加废弃警告**（如果不移动）:
在 `run_backtest_vectorized_detailed.py` 头部添加：
```python
"""
⚠️ 废弃警告：此脚本已废弃，请使用 run_backtest_vectorized_detailed_v2.py

原因：
- 存在逻辑bug
- 未使用pending signal机制
- 已被v2版本替代

推荐使用：run_backtest_vectorized_detailed_v2.py
"""
```

### 未来优化

1. **批量回测优化**:
   - 改造 `vnpy_batch_backtest.py` 使用预计算因子
   - 参考 `run_vnpy_backtest_precomputed.py` 的实现

2. **向量化加速**:
   - 将 `run_backtest_vectorized_detailed_v2.py` 改为真正的向量化实现
   - 使用Numba JIT加速

3. **统一接口**:
   - 创建统一的回测接口类
   - 支持向量化和VnPy两种引擎

---

## 脚本依赖关系

```
信号生成
  ↓
generate_backtest_signals.py
  ↓
BACKTEST_SIGNALS_1MONTH.csv
  ↓
├─→ run_backtest_vectorized_detailed_v2.py → VECTORIZED_BACKTEST_LOG.csv
│                                                      ↓
└─→ run_backtest_vnpy_eventdriven_detailed.py → VNPY_EVENTDRIVEN_BACKTEST_LOG.csv
                                                      ↓
                                          compare_vnpy_vs_vectorized.py
                                                      ↓
                                          结果对比分析
```

---

## 总结

### 推荐使用（4个）
1. `run_backtest_vectorized_detailed_v2.py` - 向量化回测（主要）
2. `run_backtest_vnpy_eventdriven_detailed.py` - VnPy验证
3. `compare_vnpy_vs_vectorized.py` - 结果对比
4. `generate_backtest_signals.py` - 信号生成

### 需要废弃（1个）
1. `run_backtest_vectorized_detailed.py` (v1) - 有bug，已被v2替代

### 需要优化（2个）
1. `vnpy_batch_backtest.py` - 改用预计算因子
2. `vnpy_batch_backtest_optimized.py` - 改用signal-driven方案

### 保留备用（3个）
1. `run_vnpy_backtest_sc00.py` - 服务器验证
2. `run_vnpy_backtest_precomputed.py` - 预计算参考
3. `run_vnpy_backtest_signal_driven.py` - 信号驱动方案

---

**维护者**: Claude Code
**最后更新**: 2026-02-02
