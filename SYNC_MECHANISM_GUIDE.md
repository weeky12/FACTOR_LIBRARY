# 文档与代码同步机制使用指南

**版本**: v2.0.1 (2026-02-02)


**版本**: v1.0
**创建日期**: 2026-02-02
**目标**: 确保代码变更时文档保持同步，避免信息不一致

---

## 📖 概述

本同步机制包含3个核心工具：

1. **DOCUMENTATION_SYNC_CHECKLIST.md** - 人工检查清单
2. **verify_documentation_sync.py** - 自动验证脚本
3. **git-hooks/pre-commit.sample** - Git提交前检查

这些工具协同工作，在代码变更时提醒和验证文档同步。

---

## 🎯 使用场景

### 场景1: 提交代码前（推荐）

**流程**:
```
代码修改 → 暂存文件 → Git Hook提示 → 检查清单 → 运行验证脚本 → 提交
```

**示例**:
```bash
# 1. 修改代码
vim factors_3layer_main.py

# 2. 暂存文件
git add factors_3layer_main.py

# 3. 提交（会触发pre-commit hook）
git commit -m "新增Layer1因子: ema_cross"

# Git Hook会提示你检查以下文档：
#   - DOCUMENTATION_SYNC_CHECKLIST.md
#   - README_P0.md
#   - core_rules_summary.md
#   ...

# 4. 根据提示更新文档
vim README_P0.md

# 5. 再次暂存和提交
git add README_P0.md
git commit -m "更新P0因子说明文档"
```

---

### 场景2: 定期审查（每月）

**流程**:
```
运行验证脚本 → 查看报告 → 修复问题 → 再次验证 → 记录结果
```

**示例**:
```bash
# 1. 运行验证脚本
python verify_documentation_sync.py --verbose --report monthly_check.md

# 2. 查看报告
cat monthly_check.md

# 3. 根据报告修复问题
#   - 修复因子数量不一致
#   - 修复失效的文档链接
#   - 补充缺失的代码注释

# 4. 再次验证
python verify_documentation_sync.py

# 5. 保存报告到verification目录
mv monthly_check.md verification/2026-02-monthly-sync-check.md
```

---

### 场景3: 紧急修复后

**流程**:
```
修复Bug → 更新相关文档 → 运行验证 → 更新FAQ → 提交
```

**示例**:
```bash
# 1. 修复Bug
vim backtest_reverse_signal_v2.py

# 2. 查看检查清单
cat DOCUMENTATION_SYNC_CHECKLIST.md

# 根据"紧急情况检查"部分操作

# 3. 更新FAQ文档
vim docs/FAQ.md

# 4. 运行验证
python verify_documentation_sync.py

# 5. 提交
git add backtest_reverse_signal_v2.py docs/FAQ.md
git commit -m "修复pending_signal逻辑bug，更新FAQ"
```

---

## 🔧 工具详细说明

### 1. DOCUMENTATION_SYNC_CHECKLIST.md（检查清单）

**用途**: 人工检查指南，列出所有需要同步的文档

**使用方法**:
```bash
# 查看完整清单
cat DOCUMENTATION_SYNC_CHECKLIST.md

# 查看特定类别（例如：因子相关）
grep -A 20 "### 因子相关变更" DOCUMENTATION_SYNC_CHECKLIST.md

# 打印清单到终端
less DOCUMENTATION_SYNC_CHECKLIST.md
```

**检查流程**:
1. 根据你的代码变更类型找到对应章节
2. 逐项检查需要更新的文档
3. 在检查清单中标记完成（打印版）
4. 完成后填写检查报告

**示例**:

假设你修改了`backtest_reverse_signal_v2.py`中的价格计算逻辑：

```markdown
### 一、回测相关变更

#### 1. 修改价格计算逻辑
- [x] 更新 vectorized_backtest_standard.md（核心规则）
- [x] 更新 backtest_exit_strategy.md（出场策略）
- [x] 更新 4-guides/vectorized-backtest/03-backtest-engine.md（引擎文档）
- [x] 检查所有回测脚本中的注释是否匹配
```

---

### 2. verify_documentation_sync.py（验证脚本）

**用途**: 自动检查代码和文档的一致性

**基本用法**:
```bash
# 默认运行（简洁输出）
python verify_documentation_sync.py

# 详细输出（显示所有检查细节）
python verify_documentation_sync.py --verbose

# 指定输出报告文件
python verify_documentation_sync.py --report custom_report.md

# 指定项目根目录（默认当前目录）
python verify_documentation_sync.py --project-root /path/to/project
```

**验证内容**:

1. **因子数量一致性**
   - 检查`factors_3layer_main.py`注释中的因子数量
   - 检查`factor_config.json`中的配置
   - 对比文档中提到的因子数量

2. **脚本引用完整性**
   - 检查`BACKTEST_SCRIPTS_STATUS.md`中列出的脚本是否存在
   - 检查实际存在的脚本是否都已记录

3. **文档链接有效性**
   - 检查所有Markdown文件中的内部链接
   - 验证相对路径链接是否指向存在的文件

4. **代码注释完整性**
   - 检查Python文件是否有模块文档字符串
   - 检查关键函数是否有文档

5. **配置文件一致性**
   - 检查`factor_config.json`格式正确性
   - 验证配置项是否被代码引用

**输出示例**:
```
================================================================================
文档与代码同步验证
================================================================================

[1/5] 验证因子数量一致性...
  ✓ factors_3layer_main.py 因子数量一致: 690列

[2/5] 验证脚本引用...
  ✓ backtest_reverse_signal_v2.py 存在
  ✓ backtest_reverse_signal_v2_multi_period_zzpending.py 存在
  ...

[3/5] 验证文档链接...
  ✗ README.md 中的链接失效: [验证报告](verification/missing_report.md)

[4/5] 验证代码注释...
  ⚠️ layer1_base_calculator.py 缺少模块文档字符串

[5/5] 验证配置一致性...
  ✓ factor_config.json 格式正确

================================================================================
验证总结
================================================================================
错误: 1
警告: 1
信息: 5

验证状态: ❌ 失败

✓ 报告已保存到: verification_report.md
```

**解读报告**:
- **错误（Error）**: 必须修复的问题
- **警告（Warning）**: 建议修复的问题
- **信息（Info）**: 仅供参考的信息

---

### 3. git-hooks/pre-commit.sample（Git钩子）

**用途**: 在Git提交前自动提醒检查文档同步

**安装方法**:
```bash
# 方法1: 复制并赋予权限（Linux/Mac）
cp git-hooks/pre-commit.sample .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# 方法2: 创建符号链接（推荐）
ln -s ../../git-hooks/pre-commit.sample .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# Windows（需要Git Bash）
cp git-hooks/pre-commit.sample .git/hooks/pre-commit
```

**工作原理**:
1. 检测暂存的文件类型
2. 根据文件类型判断是否需要更新文档
3. 提示需要检查的文档清单
4. 可选运行验证脚本
5. 询问是否继续提交

**交互示例**:
```
========================================================================
文档同步检查 Pre-commit Hook
========================================================================

[检查] 分析暂存的文件...

[发现] 因子计算文件被修改

========================================================================
⚠️  文档同步提醒
========================================================================

检测到以下类型的代码变更：
- 因子相关

请确认是否已更新相关文档：

📋 因子相关文档：
  - factors_3layer_main.py（代码注释中的因子数量）
  - README_P0.md（如果涉及P0因子）
  - core_rules_summary.md
  - QUICK_REFERENCE.md

========================================================================

🔧 推荐操作：
  1. 查看检查清单: cat DOCUMENTATION_SYNC_CHECKLIST.md
  2. 运行验证脚本: python verify_documentation_sync.py
  3. 更新相关文档后重新提交

========================================================================

是否已完成文档更新？(y/n) 跳过检查输入 'skip':
```

**跳过检查**:
```bash
# 紧急情况下跳过pre-commit检查
git commit --no-verify -m "urgent fix"

# 或在交互时输入 'skip'
```

**注意**: 跳过检查会在`.git/hooks/pre-commit.log`中记录警告。

---

## 📋 完整工作流程

### 推荐流程（标准情况）

```
┌────────────────────┐
│  1. 修改代码        │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  2. 暂存文件        │
│  git add xxx.py    │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  3. 尝试提交        │
│  git commit        │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  4. Git Hook提示    │
│  显示需要更新的文档  │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  5. 查看检查清单    │
│  cat CHECKLIST.md  │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  6. 更新相关文档    │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  7. 运行验证脚本    │
│  python verify.py  │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  8. 修复验证问题    │
│  （如有）          │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│  9. 暂存文档        │
│  git add docs/     │
└────────┬───────────┘
         │
         ▼
┌────────────────────┐
│ 10. 提交所有变更    │
│  git commit        │
└────────────────────┘
```

---

### 快速流程（小改动）

```
修改代码 → 查看检查清单 → 快速更新文档 → 提交
```

**适用情况**:
- 修改代码注释
- 修复小Bug
- 调整参数

---

### 完整流程（大改动）

```
修改代码 → 查看检查清单 → 更新多个文档 → 验证脚本 → 修复问题 →
再次验证 → 提交 → 记录到项目记忆
```

**适用情况**:
- 新增功能
- 重构代码
- 修改架构

---

## 🎓 最佳实践

### 1. 养成习惯

**在修改代码前**:
- ✅ 先看检查清单了解影响范围
- ✅ 预先列出需要更新的文档

**在修改代码后**:
- ✅ 立即更新相关文档（趁记忆新鲜）
- ✅ 运行验证脚本
- ✅ 在提交消息中注明更新了哪些文档

**示例提交消息**:
```
新增Layer1因子: ema_cross

- 实现代码: layer1_base_calculator.py
- 配置文件: factor_config.json
- 更新文档: README_P0.md, core_rules_summary.md
- 验证通过: verify_documentation_sync.py
```

---

### 2. 定期维护

**每月第一周**:
- ✅ 运行完整验证
- ✅ 生成验证报告并归档
- ✅ 修复所有错误和警告
- ✅ 更新检查清单（如有新内容）

---

### 3. 团队协作

**代码审查时**:
- ✅ 检查是否更新了相关文档
- ✅ 运行验证脚本确认
- ✅ 在PR描述中列出更新的文档

**新成员入职**:
- ✅ 介绍同步机制
- ✅ 安装Git Hook
- ✅ 演示完整流程

---

### 4. 记录和归档

**验证报告归档**:
```
verification/
├── 2026-01-monthly-sync-check.md
├── 2026-02-monthly-sync-check.md
├── 2026-02-emergency-fix-check.md
└── ...
```

**Git Hook日志**:
```
.git/hooks/pre-commit.log
```

定期检查日志，分析是否频繁跳过检查。

---

## 🔍 常见问题

### Q1: 验证脚本报告因子数量不一致怎么办？

**解决步骤**:
1. 查看报告中的详细信息
2. 确认实际因子数量（运行代码或查看配置）
3. 更新所有相关文档中的因子数量
4. 再次运行验证脚本确认

**相关文档**:
- `factors_3layer_main.py`（代码注释）
- `README_P0.md`
- `core_rules_summary.md`
- `QUICK_REFERENCE.md`

---

### Q2: Git Hook太烦人了，可以禁用吗？

**不推荐禁用，但可以调整**:

1. **临时跳过**（单次提交）:
   ```bash
   git commit --no-verify -m "message"
   ```

2. **调整Hook灵敏度**:
   编辑`.git/hooks/pre-commit`，注释掉某些检查

3. **仅在特定分支启用**:
   在Hook中添加分支判断逻辑

**建议**:
保持Hook启用，养成良好习惯。

---

### Q3: 验证脚本运行很慢怎么办？

**优化方法**:

1. **跳过某些检查**:
   编辑`verify_documentation_sync.py`，注释掉耗时的检查

2. **使用缓存**:
   脚本可改进为缓存已验证的文件

3. **仅检查变更文件**:
   结合Git获取变更文件列表，仅验证这些文件

---

### Q4: 文档太多记不住怎么办？

**解决方法**:

1. **使用检查清单**:
   打印或在编辑器中打开`DOCUMENTATION_SYNC_CHECKLIST.md`

2. **依赖Git Hook**:
   让Hook自动提醒你

3. **使用验证脚本**:
   脚本会自动检查并告诉你哪里不一致

4. **查看快速参考**:
   `QUICK_REFERENCE.md`列出了最常用的文档

---

## 📚 相关文档

- **检查清单**: `DOCUMENTATION_SYNC_CHECKLIST.md`
- **验证脚本**: `verify_documentation_sync.py`
- **Git Hook示例**: `git-hooks/pre-commit.sample`
- **文档索引**: `DOCUMENTATION_INDEX.md`
- **快速参考**: `QUICK_REFERENCE.md`

---

## 🔄 更新历史

| 版本 | 日期 | 变更内容 |
|-----|------|---------|
| v1.0 | 2026-02-02 | 初始版本 |

---

## 📞 支持

如果在使用同步机制时遇到问题：

1. 查看本指南的常见问题部分
2. 查看验证脚本的帮助: `python verify_documentation_sync.py --help`
3. 查看检查清单末尾的支持信息
4. 联系项目维护者

---

**维护者**: Claude Code + User
**创建日期**: 2026-02-02
**最后更新**: 2026-02-02
