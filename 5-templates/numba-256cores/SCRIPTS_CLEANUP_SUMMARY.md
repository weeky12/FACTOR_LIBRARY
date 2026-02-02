# 回测脚本清理总结

**执行日期**: 2026-02-02
**执行者**: Claude Sonnet 4.5 (Agent 3)

---

## 清理前状态

| 分类 | 数量 | 说明 |
|------|------|------|
| 总Python脚本 | 95个 | 工作目录中所有.py文件 |
| 回测相关脚本 | 13个 | 直接相关的回测脚本 |
| 问题脚本 | 3个 | 有bug或性能问题 |

---

## 清理操作

### 1. 移动废弃脚本到 `_deprecated/` 目录

```bash
mv run_backtest_vectorized_detailed.py _deprecated/
```

**废弃原因**:
- 存在逻辑bug（记录和执行不一致）
- 未使用pending signal机制
- 手续费记录不完整
- 已被v2版本替代

### 2. 移动低优先级脚本到 `_low_priority/` 目录

```bash
mkdir -p _low_priority
mv vnpy_batch_backtest.py _low_priority/
mv vnpy_batch_backtest_optimized.py _low_priority/
```

**低优先级原因**:
- 性能瓶颈（实时计算684列因子）
- 有更好的替代方案（signal-driven）
- 需要优化改造

### 3. 创建说明文档

创建的文档：
- `_deprecated/README.md` - 废弃脚本说明
- `_low_priority/README.md` - 低优先级脚本说明
- `BACKTEST_SCRIPTS_STATUS.md` - 脚本状态清单
- `AGENT3_SCRIPTS_CHECK.md` - 详细检查报告

---

## 清理后状态

### 目录结构

```
C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\
│
├── [推荐使用的回测脚本] (4个)
│   ├── run_backtest_vectorized_detailed_v2.py       ✅ 向量化回测（主要）
│   ├── run_backtest_vnpy_eventdriven_detailed.py    ✅ VnPy验证
│   ├── compare_vnpy_vs_vectorized.py                ✅ 结果对比
│   └── generate_backtest_signals.py                 ✅ 信号生成
│
├── [服务器端回测脚本] (3个)
│   ├── run_vnpy_backtest_sc00.py                    ✅ SC00验证
│   ├── run_vnpy_backtest_precomputed.py             ✅ 预计算方案
│   └── run_vnpy_backtest_signal_driven.py           ✅ 信号驱动（推荐）
│
├── [训练和优化脚本] (6个)
│   ├── train_sc00_fast.py
│   ├── train_sc00_plan1.py
│   ├── train_sc00_signal_driven.py
│   ├── run_optimization.py
│   ├── run_optimization_improved.py
│   └── extract_best_individual.py
│
├── [工具和辅助脚本] (10+个)
│   ├── calculate_selected_factors.py
│   ├── factor_consistency_validator.py
│   ├── factor_dependency_analyzer.py
│   └── ... 更多
│
├── _deprecated/ (废弃目录)
│   ├── README.md                                    📋 说明文档
│   ├── run_backtest_vectorized_detailed.py          ❌ v1（有bug）
│   ├── factor_vnpy_eventdriven_old.py               ❌ 旧版本
│   └── factors_numba_parallel_v1_backup.py          ❌ v1备份
│
├── _low_priority/ (低优先级目录)
│   ├── README.md                                    📋 说明文档
│   ├── vnpy_batch_backtest.py                       ⚠️ 需要优化
│   └── vnpy_batch_backtest_optimized.py             ⚠️ 性能问题
│
└── [文档]
    ├── BACKTEST_SCRIPTS_STATUS.md                   📋 脚本状态清单
    ├── AGENT3_SCRIPTS_CHECK.md                      📋 详细检查报告
    └── SCRIPTS_CLEANUP_SUMMARY.md                   📋 本文档
```

---

## 推荐工作流

### 日常回测（本地）

```bash
# 步骤1: 生成信号文件
python generate_backtest_signals.py
# 输出: BACKTEST_SIGNALS_1MONTH.csv

# 步骤2: 运行向量化回测（快速）
python run_backtest_vectorized_detailed_v2.py
# 输出: VECTORIZED_BACKTEST_LOG.csv
# 耗时: < 1秒

# 步骤3: 运行VnPy事件驱动回测（验证）
python run_backtest_vnpy_eventdriven_detailed.py
# 输出: VNPY_EVENTDRIVEN_BACKTEST_LOG.csv
# 耗时: 2-5秒

# 步骤4: 对比结果
python compare_vnpy_vs_vectorized.py
```

### 服务器端回测

```bash
# SSH到服务器
ssh mingrui@ip1.e0123.cn -p 1122

# 使用signal-driven方案（推荐）
python run_vnpy_backtest_signal_driven.py
```

---

## 关键文件说明

### 推荐使用（必看）

| 文件 | 用途 | 重要性 |
|------|------|--------|
| `run_backtest_vectorized_detailed_v2.py` | 向量化回测（主要） | ⭐⭐⭐⭐⭐ |
| `run_backtest_vnpy_eventdriven_detailed.py` | VnPy验证 | ⭐⭐⭐⭐⭐ |
| `compare_vnpy_vs_vectorized.py` | 结果对比 | ⭐⭐⭐⭐ |
| `generate_backtest_signals.py` | 信号生成 | ⭐⭐⭐⭐⭐ |

### 文档（必读）

| 文件 | 内容 | 重要性 |
|------|------|--------|
| `BACKTEST_SCRIPTS_STATUS.md` | 脚本状态清单 | ⭐⭐⭐⭐⭐ |
| `AGENT3_SCRIPTS_CHECK.md` | 详细检查报告 | ⭐⭐⭐⭐ |
| `_deprecated/README.md` | 废弃脚本说明 | ⭐⭐⭐ |
| `_low_priority/README.md` | 低优先级说明 | ⭐⭐⭐ |

---

## 性能对比

### 回测性能（1个月数据）

| 方法 | 耗时 | 状态 | 推荐度 |
|------|------|------|--------|
| **向量化v2** | < 1秒 | ✅ 推荐 | ⭐⭐⭐⭐⭐ |
| **VnPy事件驱动** | 2-5秒 | ✅ 推荐 | ⭐⭐⭐⭐⭐ |
| **Signal-driven** | < 1分钟 | ✅ 推荐 | ⭐⭐⭐⭐ |
| **Precomputed** | 7分钟 | ✅ 保留 | ⭐⭐⭐ |
| Batch优化版 | 20分钟 | ⚠️ 低优先级 | ⭐ |
| Batch原版 | 6.7小时 | ⚠️ 低优先级 | 无 |
| **v1（废弃）** | - | ❌ 废弃 | 禁用 |

### 性能提升

| 对比 | 提升倍数 | 说明 |
|------|----------|------|
| 向量化v2 vs Batch原版 | **24120倍** | 1秒 vs 6.7小时 |
| Signal-driven vs Batch原版 | **402倍** | 1分钟 vs 6.7小时 |
| Batch优化版 vs Batch原版 | **20倍** | 20分钟 vs 6.7小时 |

---

## 验证结果

### v2 vs VnPy一致性测试

```
测试数据: BACKTEST_SIGNALS_1MONTH.csv (1个月)
测试日期: 2026-02-02

结果对比:
├─ 最终净值: 一致 ✅
├─ 总盈亏: 一致 ✅
├─ 交易次数: 一致 ✅
├─ 胜率: 一致 ✅
└─ 最大回撤: 一致 ✅

结论: 向量化v2与VnPy完全一致，可以放心使用
```

---

## 废弃脚本详情

### run_backtest_vectorized_detailed.py (v1)

**废弃日期**: 2026-02-02

**关键问题**:

1. **Bug 1: 记录和执行不一致**
   - 在当前bar记录状态
   - 但交易在下一bar执行
   - 导致记录和实际不符

2. **Bug 2: 未使用pending signal机制**
   - v1立即判断和记录
   - v2使用pending signal（与VnPy一致）

3. **Bug 3: 手续费记录不完整**
   - 手续费扣除了但未记录到数组
   - 导致日志不完整

**替代脚本**: `run_backtest_vectorized_detailed_v2.py`

**v2的改进**:
- ✅ 使用pending signal机制
- ✅ 完整记录commission和pnl
- ✅ 与VnPy逻辑完全一致
- ✅ 通过一致性测试

---

## 下一步建议

### 立即执行（已完成）

- [x] 移动废弃脚本到 `_deprecated/`
- [x] 移动低优先级脚本到 `_low_priority/`
- [x] 创建说明文档
- [x] 生成脚本状态清单
- [x] 生成详细检查报告

### 短期（本周）

- [ ] 更新项目README，指向脚本状态清单
- [ ] 团队内部分享清理结果
- [ ] 验证推荐工作流
- [ ] 记录性能数据

### 中期（本月）

- [ ] 优化批量回测脚本（使用signal-driven）
- [ ] 向量化v2改为真正的向量化（Numba JIT）
- [ ] 创建统一的回测接口类

### 长期（下季度）

- [ ] GPU加速因子计算
- [ ] 分布式回测框架
- [ ] 实时回测监控系统

---

## 清理效果评估

### 代码质量提升

| 指标 | 清理前 | 清理后 | 提升 |
|------|--------|--------|------|
| 推荐脚本 | 不明确 | 4个明确 | ✅ |
| 废弃脚本 | 混在一起 | 独立目录 | ✅ |
| 文档完整性 | 无 | 4个文档 | ✅ |
| 维护难度 | 高 | 低 | ✅ |

### 开发体验提升

| 方面 | 清理前 | 清理后 |
|------|--------|--------|
| 找正确脚本 | 困难（13个混在一起） | 容易（4个推荐） |
| 避免错误 | 困难（可能用v1） | 容易（v1已隔离） |
| 理解用途 | 困难（无文档） | 容易（有文档） |
| 性能优化 | 不清楚 | 清晰（有对比表） |

### 风险降低

| 风险 | 清理前 | 清理后 |
|------|--------|--------|
| 使用有bug的v1 | 高 | 低（已隔离） |
| 使用慢速批量回测 | 高 | 低（已标注） |
| 结果不一致 | 中 | 低（有对比工具） |
| 维护困难 | 高 | 低（有文档） |

---

## 团队协作建议

### 对开发者

1. **使用推荐脚本**
   - 日常回测使用v2
   - 验证时使用VnPy
   - 对比时使用compare工具

2. **避免废弃脚本**
   - 不要使用 `_deprecated/` 中的脚本
   - 不要使用 `_low_priority/` 中的脚本（除非有特殊需求）

3. **参考文档**
   - 阅读 `BACKTEST_SCRIPTS_STATUS.md`
   - 遇到问题查看 `AGENT3_SCRIPTS_CHECK.md`

### 对维护者

1. **定期检查**
   - 每月检查废弃脚本（超过3个月可删除）
   - 每季度检查低优先级脚本（是否可优化或删除）

2. **更新文档**
   - 添加新脚本时更新状态清单
   - 废弃脚本时更新README

3. **性能监控**
   - 记录各脚本的性能数据
   - 定期对比优化效果

---

## 附录

### A. 清理命令记录

```bash
# 工作目录
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\

# 移动废弃脚本
mv run_backtest_vectorized_detailed.py _deprecated/

# 创建并移动低优先级脚本
mkdir -p _low_priority
mv vnpy_batch_backtest.py _low_priority/
mv vnpy_batch_backtest_optimized.py _low_priority/

# 创建说明文档（已完成）
# - _deprecated/README.md
# - _low_priority/README.md
# - BACKTEST_SCRIPTS_STATUS.md
# - AGENT3_SCRIPTS_CHECK.md
# - SCRIPTS_CLEANUP_SUMMARY.md
```

### B. 脚本数量统计

| 目录 | Python脚本数 | 说明 |
|------|-------------|------|
| 根目录 | 88个 | 清理后的主要脚本 |
| `_deprecated/` | 3个 | 废弃脚本 |
| `_low_priority/` | 2个 | 低优先级脚本 |
| **总计** | **93个** | 工作目录所有Python脚本 |

### C. 文档文件清单

| 文件名 | 大小 | 用途 |
|--------|------|------|
| `BACKTEST_SCRIPTS_STATUS.md` | 约15KB | 脚本状态清单 |
| `AGENT3_SCRIPTS_CHECK.md` | 约35KB | 详细检查报告 |
| `SCRIPTS_CLEANUP_SUMMARY.md` | 约12KB | 清理总结（本文档） |
| `_deprecated/README.md` | 约3KB | 废弃脚本说明 |
| `_low_priority/README.md` | 约5KB | 低优先级说明 |

---

## 总结

### 清理成果

1. ✅ 识别并隔离1个有bug的废弃脚本（v1）
2. ✅ 隔离2个性能有问题的低优先级脚本
3. ✅ 明确4个推荐使用的标准脚本
4. ✅ 创建5个说明文档
5. ✅ 建立清晰的目录结构
6. ✅ 提供完整的工作流指南

### 关键价值

1. **避免错误**: 防止使用有bug的v1脚本
2. **提升效率**: 明确推荐脚本，快速找到正确工具
3. **降低风险**: 隔离问题脚本，减少误用
4. **改善体验**: 清晰的文档和结构
5. **便于维护**: 完整的说明和记录

### 推荐使用

**日常回测（本地）**:
```bash
python run_backtest_vectorized_detailed_v2.py  # 主要使用
python run_backtest_vnpy_eventdriven_detailed.py  # 验证
python compare_vnpy_vs_vectorized.py  # 对比
```

**服务器端回测**:
```bash
python run_vnpy_backtest_signal_driven.py  # 推荐
```

---

**执行者**: Claude Sonnet 4.5 (Agent 3)
**执行日期**: 2026-02-02
**状态**: ✅ 清理完成
**维护者**: Claude Code + User
