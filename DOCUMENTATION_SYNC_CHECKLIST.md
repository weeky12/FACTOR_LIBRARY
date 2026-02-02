# 文档与代码同步检查清单

**版本**: v1.0
**创建日期**: 2026-02-02
**用途**: 确保代码变更时文档保持同步

---

## ⚠️ 使用说明

在以下情况必须使用本检查清单：
1. 提交代码前（Git commit前）
2. 合并分支前（Git merge前）
3. 发布新版本前
4. 每月定期审查

---

## 📋 代码变更检查项

### 一、回测相关变更

#### 1. 修改价格计算逻辑
- [ ] 更新 `vectorized_backtest_standard.md`（核心规则）
- [ ] 更新 `backtest_exit_strategy.md`（出场策略）
- [ ] 更新 `4-guides/vectorized-backtest/03-backtest-engine.md`（引擎文档）
- [ ] 检查所有回测脚本中的注释是否匹配

**相关文件**:
```
docs/vectorized_backtest_standard.md
docs/backtest_exit_strategy.md
docs/4-guides/vectorized-backtest/03-backtest-engine.md
backtest_*.py（所有回测脚本）
```

#### 2. 修改pending_signal逻辑
- [ ] 更新 `4-guides/vectorized-backtest/README.md`（核心概念）
- [ ] 更新 `QUICK_REFERENCE.md`（快速参考）
- [ ] 更新 `vectorized_backtest_standard.md`（强制约束）
- [ ] 检查所有使用pending_signal的脚本

**相关文件**:
```
docs/4-guides/vectorized-backtest/README.md
docs/QUICK_REFERENCE.md
docs/vectorized_backtest_standard.md
backtest_reverse_signal_v2_multi_period_zzpending.py
backtest_reverse_signal_v2_single_bar_pending.py
```

#### 3. 新增回测脚本
- [ ] 更新 `BACKTEST_SCRIPTS_STATUS.md`（脚本状态跟踪）
- [ ] 更新 `QUICK_REFERENCE.md`（快速参考）
- [ ] 更新 `DOCUMENTATION_INDEX.md`（文档索引）
- [ ] 更新 `README.md`（主文档）
- [ ] 在脚本头部添加完整注释（版本、用途、规则引用）

**脚本头部注释模板**:
```python
"""
脚本名称: backtest_xxx.py
版本: v1.0
创建日期: YYYY-MM-DD
用途: [简要说明]

回测规则引用:
- docs/vectorized_backtest_standard.md（核心规则）
- docs/backtest_exit_strategy.md（出场策略）

关键特性:
- [特性1]
- [特性2]
"""
```

#### 4. 修改回测参数或配置
- [ ] 更新所有相关文档中的示例参数
- [ ] 更新性能基准数据（如有变化）
- [ ] 检查是否需要更新FAQ文档

---

### 二、因子相关变更

#### 1. 修改因子数量
- [ ] 更新 `factors_3layer_main.py`（所有注释中的因子数量）
- [ ] 更新 `README_P0.md`（P0因子说明）
- [ ] 更新 `core_rules_summary.md`（核心规则）
- [ ] 更新 `QUICK_REFERENCE.md`（快速参考）
- [ ] 更新 `DOCUMENTATION_INDEX.md`（文档索引）

**需要更新的因子数量位置**:
```python
# factors_3layer_main.py 中的所有注释
"""
当前因子结构:
- Layer1: XX列基础因子
- Layer2: XX列复合因子
- Layer3: XX列组合因子
- P0优先因子: XX列
总计: XXX列因子 × 3周期 = XXX列
"""
```

#### 2. 新增Layer1基础因子
- [ ] 更新 `layer1_base_calculator.py`（实现代码）
- [ ] 更新 `factor_config.json`（配置文件）
- [ ] 更新 `README_P0.md`（如果是P0因子）
- [ ] 更新 `factors_3layer_main.py`（调用代码和注释）
- [ ] 运行验证脚本确认因子数量

#### 3. 新增Layer2复合因子
- [ ] 更新 `layer2_composite_calculator.py`（实现代码）
- [ ] 更新 `factor_config.json`（配置文件）
- [ ] 更新 `factors_3layer_main.py`（调用代码和注释）
- [ ] 运行验证脚本确认因子数量

#### 4. 新增Layer3组合因子
- [ ] 更新 `layer3_combination_calculator.py`（实现代码）
- [ ] 更新 `factor_config.json`（配置文件）
- [ ] 更新 `factors_3layer_main.py`（调用代码和注释）
- [ ] 运行验证脚本确认因子数量

#### 5. 修改P0优先因子
- [ ] 更新 `README_P0.md`（P0说明文档）
- [ ] 更新 `factors_3layer_main.py`（P0相关注释）
- [ ] 更新 `core_rules_summary.md`（核心规则）
- [ ] 运行验证脚本确认P0因子数量

---

### 三、验证相关变更

#### 1. 完成新的验证任务
- [ ] 创建验证报告（Markdown格式）
- [ ] 更新 `VERIFICATION_DOCUMENTATION_INDEX.md`（验证索引）
- [ ] 更新 `DOCUMENTATION_INDEX.md`（主索引）
- [ ] 更新 `README.md`（主文档）
- [ ] 将验证数据保存到 `verification/` 目录

**验证报告模板**:
```markdown
# [验证任务名称] 验证报告

**验证日期**: YYYY-MM-DD
**验证环境**: 本地/服务器
**验证目标**: [简要说明]

## 验证结果
[详细结果]

## 发现的问题
[问题列表]

## 建议
[改进建议]
```

#### 2. 修复验证中发现的问题
- [ ] 在验证报告中标记问题状态（已修复/进行中/待修复）
- [ ] 更新相关代码和文档
- [ ] 重新运行验证确认修复
- [ ] 更新验证报告

---

### 四、性能相关变更

#### 1. 修改并行计算逻辑
- [ ] 更新性能基准数据
- [ ] 更新文档中的性能示例
- [ ] 更新FAQ中的性能优化建议

#### 2. 修改服务器配置
- [ ] 更新 `SERVER_VALIDATION_REPORT.md`（如存在）
- [ ] 更新核心规则中的服务器配置说明
- [ ] 检查是否需要更新部署文档

---

### 五、配置相关变更

#### 1. 修改 `factor_config.json`
- [ ] 验证JSON格式正确性
- [ ] 更新相关因子计算器代码
- [ ] 更新文档中的配置示例
- [ ] 运行验证脚本确认配置生效

#### 2. 新增配置项
- [ ] 在配置文件中添加注释说明
- [ ] 更新配置文档
- [ ] 更新使用该配置的代码
- [ ] 更新示例和教程

---

## 🔄 定期检查（每月执行）

### 1. 数据一致性检查
- [ ] 运行 `verify_documentation_sync.py`（自动验证脚本）
- [ ] 检查因子数量是否一致（代码注释 vs 实际计算）
- [ ] 检查文档中引用的脚本是否存在
- [ ] 检查文档内部链接是否有效

### 2. 文档更新检查
- [ ] 检查文档索引是否完整
- [ ] 检查是否有未记录的新文件
- [ ] 检查是否有过时的文档需要归档
- [ ] 检查FAQ是否需要更新

### 3. 性能基准检查
- [ ] 重新运行性能测试
- [ ] 更新文档中的性能数据
- [ ] 检查是否有性能退化
- [ ] 更新优化建议

### 4. 代码质量检查
- [ ] 检查代码注释完整性
- [ ] 检查文档字符串（docstring）是否完整
- [ ] 检查是否有TODO/FIXME需要处理
- [ ] 检查是否有废弃代码需要清理

---

## 🚨 紧急情况检查

### 生产环境Bug修复后
- [ ] 更新FAQ文档记录该问题
- [ ] 更新核心规则（如需要）
- [ ] 更新验证清单防止再次发生
- [ ] 通知团队相关变更

### 架构重大变更后
- [ ] 全面审查所有文档
- [ ] 更新架构图和设计文档
- [ ] 更新所有受影响的代码注释
- [ ] 运行完整的验证套件

---

## 📊 检查报告模板

完成检查后填写以下报告：

```markdown
## 文档同步检查报告

**检查日期**: YYYY-MM-DD
**检查人**: [姓名]
**检查类型**: 代码提交前 / 定期检查 / 紧急修复

### 检查项完成情况
- 回测相关: [X/Y] 项完成
- 因子相关: [X/Y] 项完成
- 验证相关: [X/Y] 项完成
- 性能相关: [X/Y] 项完成
- 配置相关: [X/Y] 项完成

### 更新的文档列表
- [文档1]
- [文档2]
- ...

### 发现的问题
- [问题1]
- [问题2]
- ...

### 待办事项
- [ ] [待办1]
- [ ] [待办2]
- ...
```

---

## 🔗 相关工具

- **自动验证脚本**: `verify_documentation_sync.py`
- **Git钩子**: `git-hooks/pre-commit.sample`
- **使用指南**: `SYNC_MECHANISM_GUIDE.md`

---

## 📞 支持

如果检查清单需要更新或有新的检查项，请联系维护者。

**维护者**: Claude Code + User
**更新频率**: 随项目演进持续更新
