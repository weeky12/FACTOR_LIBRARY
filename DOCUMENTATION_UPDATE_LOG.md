# 文档因子数量更新日志

**更新时间**: 2026-02-02 15:07:52
**更新版本**: v2.0.1
**更新范围**: cta-quant项目所有.md文档

---

## 更新规则

### 因子数量更新

| 项目 | 旧值 | 新值 | 说明 |
|------|------|------|------|
| 单周期因子 | 228列 | 230列 | Layer3增加2列（P10-P11） |
| 多周期因子 | 684列 | 690列 | 230列×3周期 |
| Layer3因子 | 114列 | 116列 | 新增P10-P11信号组合 |
| P0因子数量 | 32个 | 34个 | 新增P10-P11 |
| P0因子范围 | P1-P8 | P1-P11 | 完整P0因子范围 |

### P10-P11新增因子说明

- **P10**: 做多信号组合（DKX金叉 AND sKDJ的K>80）
- **P11**: 做空信号组合（DKX死叉 AND sKDJ的K<20）

---

## 更新文件列表

### 统计摘要

- **总更新文件数**: 42个
- **DEPRECATED标记**: 1个
- **总替换次数**: 260次
- **错误文件数**: 0个

---

### 1. 普通更新文件 (41个)


#### CONSISTENCY_CHECK_SUMMARY.md

**更新内容**:
- `\b228列\b`: 6处替换
- `\b684列\b`: 5处替换
- `\b114列\b`: 3处替换
- `Layer3: 114`: 1处替换
- `P0: 32列`: 1处替换
- `P0因子（32`: 1处替换

#### DOCUMENTATION_INDEX.md

**更新内容**:
- `\b228列\b`: 1处替换
- `\b684列\b`: 3处替换
- `32个P0因子`: 1处替换

#### FACTOR_LIBRARY_690_COMPLETION_REPORT.md

**更新内容**:
- `\b228列\b`: 2处替换
- `\b684列\b`: 2处替换
- `\b114列\b`: 2处替换
- `P1-P8`: 1处替换
- `77\+37\+114`: 1处替换
- `CCI:2 \+ J类:50 \+ K类:30 \+ P0:32`: 1处替换

#### FILE_DIRECTORY_STRUCTURE.md

**更新内容**:
- `\b228列\b`: 3处替换
- `\b684列\b`: 5处替换
- `\b114列\b`: 1处替换
- `32个P0因子`: 1处替换

#### FILE_UPDATE_INVENTORY.md

**更新内容**:
- `\b228列\b`: 11处替换
- `228 × `: 1处替换
- `\b684列\b`: 11处替换
- `\b114列\b`: 3处替换
- `77\+37\+114`: 2处替换

#### FINAL_CONSISTENCY_AND_SYNC_REPORT.md

**更新内容**:
- `\b228列\b`: 3处替换
- `228 × `: 2处替换
- `\b684列\b`: 6处替换
- `\b114列\b`: 1处替换

#### MIGRATION_TO_690_FACTORS.md

**更新内容**:
- `\b228列\b`: 3处替换
- `\b684列\b`: 13处替换
- `\b114列\b`: 3处替换
- `P1-P8`: 1处替换

#### P0_FACTOR_SUMMARY.md

**更新内容**:
- `\b228列\b`: 3处替换
- `\b684列\b`: 7处替换
- `\b114列\b`: 2处替换
- `32个P0因子`: 1处替换

#### QUICK_REFERENCE.md

**更新内容**:
- `\b228列\b`: 2处替换
- `\b684列\b`: 3处替换

#### README_P0.md

**更新内容**:
- `\b228列\b`: 2处替换
- `\b684列\b`: 1处替换
- `\b114列\b`: 2处替换
- `P0因子（32`: 1处替换

#### SERVER_PERFORMANCE_INITIAL_TEST.md

**更新内容**:
- `\b228列\b`: 1处替换

#### SERVER_PERFORMANCE_REPORT.md

**更新内容**:
- `\b228列\b`: 1处替换
- `\b684列\b`: 1处替换

#### SERVER_TEST_NEXT_STEPS.md

**更新内容**:
- `\b684列\b`: 1处替换

#### SKILL.md

**更新内容**:
- `P0因子（32`: 1处替换

#### SYNC_MECHANISM_GUIDE.md

**更新内容**:
- `\b684列\b`: 1处替换

#### 2-core-rules\factor-combination-rules.md

**更新内容**:
- `32个P0因子`: 1处替换

#### 4-guides\genetic-algorithm-optimization.md

**更新内容**:
- `P0因子（32`: 1处替换

#### docs\GA_Optimizer_Overview.md

**更新内容**:
- `\b114列\b`: 1处替换

#### swarm_output\P0_IMPLEMENTATION_REPORT.md

**更新内容**:
- `\b684列\b`: 2处替换

#### swarm_output\P0_INTEGRATION_COMPLETE.md

**更新内容**:
- `\b228列\b`: 7处替换
- `\b684列\b`: 1处替换
- `\b114列\b`: 3处替换

#### swarm_output\P0_VALIDATION_COMPLETE.md

**更新内容**:
- `\b684列\b`: 2处替换

#### swarm_output\P0_VERIFICATION_REPORT.md

**更新内容**:
- `P1-P8`: 2处替换

#### swarm_output\SERVER_DEPLOY_P0_COMPLETE.md

**更新内容**:
- `\b228列\b`: 1处替换
- `\b684列\b`: 2处替换
- `\b114列\b`: 1处替换
- `32个P0因子`: 1处替换
- `P0因子: 32`: 1处替换

#### 5-templates\numba-256cores\AGENT3_SCRIPTS_CHECK.md

**更新内容**:
- `\b684列\b`: 1处替换

#### 5-templates\numba-256cores\CONFIG_MANAGER_MIGRATION_GUIDE.md

**更新内容**:
- `P1-P8`: 1处替换

#### 5-templates\numba-256cores\EXECUTION_SUMMARY.md

**更新内容**:
- `\b684列\b`: 1处替换

#### 5-templates\numba-256cores\FACTOR_COUNT_UNIFICATION_PLAN.md

**更新内容**:
- `\b228列\b`: 7处替换
- `228 × `: 5处替换
- `\b684列\b`: 7处替换
- `\b114列\b`: 4处替换

#### 5-templates\numba-256cores\FACTOR_COUNT_VERIFICATION_REPORT.md

**更新内容**:
- `\b228列\b`: 4处替换
- `\(228×`: 1处替换
- `228 × `: 1处替换
- `\b684列\b`: 1处替换
- `× 3 = 684`: 1处替换

#### 5-templates\numba-256cores\FACTOR_VERIFICATION_EXECUTION_SUMMARY.md

**更新内容**:
- `\b228列\b`: 15处替换
- `228 × `: 3处替换
- `\b684列\b`: 8处替换
- `× 3 = 684`: 1处替换
- `\b114列\b`: 4处替换

#### 5-templates\numba-256cores\SC00_MODEL_ANALYSIS.md

**更新内容**:
- `\b684列\b`: 1处替换
- `Layer3: 114`: 1处替换

#### 5-templates\numba-256cores\SELECTIVE_CALCULATION_GUIDE.md

**更新内容**:
- `\b228列\b`: 1处替换
- `\b684列\b`: 3处替换

#### 5-templates\numba-256cores\SERVER_256CORE_FINAL_REPORT.md

**更新内容**:
- `\b684列\b`: 7处替换
- `\b114列\b`: 1处替换

#### 5-templates\numba-256cores\SERVER_256CORE_PROGRESS_REPORT.md

**更新内容**:
- `\b684列\b`: 4处替换
- `\b114列\b`: 1处替换

#### 5-templates\numba-256cores\VNPY_BACKTEST_COMPLETION_REPORT.md

**更新内容**:
- `\b684列\b`: 3处替换

#### 5-templates\numba-256cores\VNPY_BACKTEST_FINAL_REPORT.md

**更新内容**:
- `\b684列\b`: 2处替换
- `\b114列\b`: 1处替换

#### 5-templates\numba-256cores\VNPY_BACKTEST_PROGRESS.md

**更新内容**:
- `\b684列\b`: 1处替换

#### 5-templates\numba-256cores\VNPY_FINAL_SUMMARY.md

**更新内容**:
- `Layer3: 114`: 1处替换

#### 5-templates\numba-256cores\ga_optimizer\README_CHROMOSOME.md

**更新内容**:
- `\b684个\b`: 1处替换
- `32个P0因子`: 1处替换
- `P0因子: 32`: 1处替换

#### 5-templates\numba-256cores\tests\GA_MAIN_TESTING_SUMMARY.md

**更新内容**:
- `\b684个\b`: 1处替换

#### 5-templates\numba-256cores\_low_priority\README.md

**更新内容**:
- `\b684列\b`: 1处替换

#### .claude\memory\export_1769874341066.md

**更新内容**:
- `\b228列\b`: 3处替换
- `\b684列\b`: 2处替换

---

### 2. DEPRECATED标记文件 (1个)

**说明**: 这些文件因包含过时的因子数量标准，已添加DEPRECATED警告。


#### 2-core-rules\594_factors_verification.md

**更新内容**:
- `32列P0`: 1处替换
- 已添加DEPRECATED警告至文件顶部


---

## 验证建议

更新完成后，建议执行以下验证：

1. **检查关键文档**:
   - README_P0.md
   - QUICK_REFERENCE.md
   - P0_FACTOR_SUMMARY.md
   - 5-templates/numba-256cores/README.md

2. **验证因子数量**:
   ```python
   from factors_3layer_main import calculate_all_factors_3layer
   factors = calculate_all_factors_3layer(df, multiperiod=True)
   assert factors.shape[1] == 690, "多周期因子数量不符"
   ```

3. **检查P0因子**:
   ```python
   p0 = [c for c in factors.columns if c.startswith('p')]
   assert len(p0) == 102, "P0因子数量不符（34×3）"
   ```

---

**生成时间**: {timestamp}
**脚本版本**: v2.0.1
