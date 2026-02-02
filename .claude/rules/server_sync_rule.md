# 服务器端代码同步规则

**版本**: v1.0
**创建日期**: 2026-02-01
**适用范围**: cta-quant项目

---

## 🎯 核心原则

**每次服务器运行完成后，必须执行同步检查流程**

---

## 📋 同步检查流程

### 1. 服务器端检查

```bash
# 检查最近修改的文件
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && find . -name '*.py' -mmin -120 -type f"

# 检查备份文件（可能是手动修改）
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && find . -name '*.backup*' -type f"

# 检查核心文件修改时间
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && ls -lht ga_optimizer/*.py | head -10"
```

### 2. 下载修改文件

```bash
cd "C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores"
mkdir -p server_sync

# 下载所有修改过的核心文件
scp fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/ga_optimizer/fitness.py server_sync/
scp fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/ga_optimizer/ga_main.py server_sync/
scp fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/ga_optimizer/operators.py server_sync/
scp fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/ga_optimizer/__init__.py server_sync/
```

### 3. 使用Claude-Codex Swarm分析

**必须使用Swarm进行深度分析，不能手动对比！**

```
启动Claude-Codex Swarm，任务分工：

Agent 1: 对比fitness.py本地vs服务器差异
- 识别所有修改点
- 分析修改原因（bug修复/功能增强）
- 评估是否需要同步到本地

Agent 2: 对比ga_main.py本地vs服务器差异
- 识别所有修改点
- 分析修改原因
- 评估是否需要同步到本地

Agent 3: 对比operators.py本地vs服务器差异
- 识别所有修改点
- 分析修改原因
- 评估是否需要同步到本地

Agent 4: 生成同步报告
- 汇总所有差异
- 推荐同步策略（完全覆盖/选择性合并/保持本地）
- 生成SERVER_SYNC_REPORT.md

Agent 5: 执行同步操作
- 根据推荐策略执行同步
- 更新本地文件
- 验证同步结果
```

### 4. 同步策略判断

**自动判断规则**:

1. **完全覆盖** (服务器 → 本地)
   - 服务器端有bug修复
   - 服务器端有功能增强
   - 本地无独立修改

2. **选择性合并** (合并两端修改)
   - 服务器端和本地都有修改
   - 需要保留两端的改进

3. **保持本地** (不同步)
   - 服务器端修改是临时调试
   - 本地版本更优

### 5. 文档同步

同步代码后，必须更新以下文档：

- `CHANGELOG.md` - 记录同步的修改
- `README.md` - 更新功能说明（如有变化）
- `*.md` 技术文档 - 同步技术细节

---

## 🔧 实施步骤

### 步骤1: 检查触发

每次服务器运行完成后（包括测试、训练、优化等），自动触发检查。

### 步骤2: Claude-Codex Swarm分析

```bash
# 使用Skill工具调用claude-codex-swarm
# 传递参数：--agents 5 --task "服务器代码同步分析"
```

### 步骤3: 人工审核

Swarm生成报告后，人工审核推荐策略。

### 步骤4: 执行同步

批准后执行同步操作。

### 步骤5: 验证测试

同步后进行本地测试，确保功能正常。

---

## 📊 同步报告模板

每次同步必须生成报告：`SERVER_SYNC_REPORT_YYYYMMDD.md`

```markdown
# 服务器代码同步报告

**同步时间**: YYYY-MM-DD HH:MM:SS
**触发事件**: [服务器测试完成/训练完成/等]
**分析方式**: Claude-Codex Swarm (5 Agents)

## 差异分析

### fitness.py
- 修改点1: [描述]
- 修改点2: [描述]
- 推荐策略: [完全覆盖/选择性合并/保持本地]

### ga_main.py
- 修改点1: [描述]
- 修改点2: [描述]
- 推荐策略: [...]

## 同步决策

- [ ] 完全覆盖
- [ ] 选择性合并
- [ ] 保持本地

## 执行结果

- ✅ fitness.py 已同步
- ✅ ga_main.py 已同步
- ✅ 文档已更新

## 验证测试

- ✅ 本地导入测试通过
- ✅ 单元测试通过
```

---

## ⚠️ 注意事项

1. **永远不要跳过同步检查**
   - 即使觉得"没有修改"
   - 即使"只是测试"

2. **必须使用Swarm分析**
   - 不要手动对比代码
   - Swarm能发现更深层次的差异

3. **记录所有同步**
   - 每次同步必须有报告
   - 便于未来回溯

4. **测试后再提交**
   - 同步后必须本地测试
   - 确保没有破坏本地功能

---

## 🔗 相关工具

- **claude-codex-swarm**: 本地并行分析工具
- **scp**: 文件传输工具
- **git diff**: 代码对比工具（可选）

---

**维护者**: Claude Code + User
**状态**: ✅ 已启用
**优先级**: 最高优先级（每次服务器运行后必执行）
