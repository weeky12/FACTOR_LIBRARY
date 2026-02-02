# 服务器性能测试 - 后续步骤

**版本**: v2.0.1 (2026-02-02)


**创建日期**: 2026-02-01
**状态**: 待执行

---

## 当前状态总结

### ✅ 已完成
1. 256核服务器环境配置成功
2. 所有代码文件已部署
3. 数据库连接验证通过
4. Layer1基础因子性能验证（5.4秒/77列）
5. 解决了5个关键技术问题

### ⏸️ 待完成
1. 完整因子计算流程（690列）
2. GA优化器完整运行
3. 性能监控数据收集
4. 最终性能报告生成

---

## 立即执行步骤

### 步骤1: 使用screen运行完整测试

**目的**: 避免SSH超时导致任务中断

**执行命令**:
```bash
# 1. SSH连接服务器
ssh fg00-server

# 2. 创建screen会话
screen -S ga_perf_test

# 3. 进入工作目录
cd /home/mingrui/cta-quant/5-templates/numba-256cores

# 4. 运行性能测试（2万种群×10代）
python3 -u run_optimization.py --config perf_config.json 2>&1 | tee perf_test_full.log

# 5. 离开screen会话（不中断任务）
# 按 Ctrl+A，然后按 D

# 6. 稍后恢复会话查看进度
screen -r ga_perf_test
```

**预估耗时**: 40-60分钟

---

### 步骤2: 实时监控性能

在另一个SSH会话中监控资源使用：

```bash
# SSH连接服务器（新会话）
ssh fg00-server

# 监控CPU使用（每5秒更新）
watch -n 5 'htop -u mingrui | head -30'

# 或使用top
watch -n 5 'top -b -n 1 -u mingrui | head -30'

# 监控内存
watch -n 5 'free -h'

# 监控进程
watch -n 5 'ps aux | grep run_optimization | grep -v grep'

# 实时查看日志
tail -f /home/mingrui/cta-quant/5-templates/numba-256cores/perf_test_full.log
```

---

### 步骤3: 收集性能数据

测试完成后，收集以下数据：

```bash
# 1. 查看完整日志
cat perf_test_full.log

# 2. 提取关键性能指标
grep "完成:" perf_test_full.log
grep "第.*代" perf_test_full.log
grep "最优:" perf_test_full.log
grep "适应度:" perf_test_full.log

# 3. 检查检查点文件
ls -lh checkpoints/

# 4. 查看日志目录
ls -lh logs/

# 5. 统计完成代数
grep "第.*代" perf_test_full.log | wc -l

# 6. 提取每代时间
grep "耗时:" perf_test_full.log

# 7. 查看最优适应度变化
grep "最优适应度" perf_test_full.log
```

---

### 步骤4: 下载日志和结果

将测试结果下载到本地：

```bash
# 在本地Windows执行（PowerShell或Git Bash）

# 1. 下载主日志
scp fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/perf_test_full.log \
    C:\Users\Administrator\.claude\skills\cta-quant\logs\

# 2. 下载检查点（如果存在）
scp -r fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/checkpoints/ \
    C:\Users\Administrator\.claude\skills\cta-quant\checkpoints\

# 3. 下载GA日志（如果存在）
scp -r fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/logs/ \
    C:\Users\Administrator\.claude\skills\cta-quant\server_logs\
```

---

## 数据分析步骤

### 分析1: 因子计算性能

需要提取的数据：
```
- Layer1计算时间（1m/5m/15m）
- Layer2计算时间（1m/5m/15m）
- Layer3计算时间（1m/5m/15m）
- 总计算时间
- 生成因子列数
- CPU利用率
- 内存使用峰值
```

### 分析2: GA优化性能

需要提取的数据：
```
- 每代计算时间
- 每代最优适应度
- 每代平均适应度
- 收益率变化
- Sharpe比率变化
- 胜率变化
- 最大回撤变化
```

### 分析3: 系统资源使用

需要记录的数据：
```
- 256核CPU平均利用率
- 内存使用量（GB）
- 磁盘I/O
- 网络I/O（如有）
```

---

## 生成最终报告

### 报告内容

基于收集的数据，更新以下报告：
1. `SERVER_PERFORMANCE_REPORT.md`
   - 补充完整性能数据
   - 更新状态为"已完成"
   - 添加性能图表（如适用）

2. `GA_OPTIMIZATION_RESULTS.md`（新建）
   - 适应度进化曲线
   - 最优因子组合
   - 回测性能指标
   - 因子重要性分析

3. `PERFORMANCE_ANALYSIS.md`（新建）
   - 256核并行效率分析
   - 性能瓶颈识别
   - 优化建议

---

## 可选：完整GA优化

如果性能测试成功，可以继续运行完整优化：

```bash
# 1. 创建新的screen会话
screen -S ga_full_opt

# 2. 运行完整优化（10万种群×100代）
cd /home/mingrui/cta-quant/5-templates/numba-256cores
python3 -u run_optimization.py --config ga_config.json 2>&1 | tee ga_full_output.log

# 3. 离开会话
# Ctrl+A, D
```

**预估耗时**: 30-40小时（约1.5天）

**建议**:
- 周末或夜间运行
- 设置检查点间隔为5-10代
- 定期检查进度
- 保持服务器稳定运行

---

## 故障排查

### 问题1: Layer2计算卡住

**可能原因**:
- 内存不足（256进程消耗大量内存）
- 进程死锁
- Numba编译错误

**解决方案**:
```bash
# 1. 减少worker数量
# 修改配置文件，将 n_workers 从256改为128或64

# 2. 监控内存使用
watch -n 2 'free -h'

# 3. 检查进程状态
ps aux | grep python3

# 4. 如果卡死，kill进程重试
pkill -9 -f run_optimization.py
```

### 问题2: 检查点保存失败

**可能原因**:
- 磁盘空间不足
- 权限问题

**解决方案**:
```bash
# 检查磁盘空间
df -h

# 检查目录权限
ls -la checkpoints/

# 手动创建目录
mkdir -p checkpoints logs
chmod 755 checkpoints logs
```

### 问题3: 适应度值异常

**可能原因**:
- 回测逻辑错误
- 数据问题
- 参数配置不当

**解决方案**:
```bash
# 1. 检查单个染色体回测
python3 -c "from ga_optimizer.fitness import FitnessEvaluator; print('OK')"

# 2. 运行单元测试（如果有）
python3 -m pytest tests/

# 3. 查看详细日志
tail -100 logs/ga_optimization.log
```

---

## 预期输出示例

### 性能测试成功的标志

```
================================================================================
性能测试完成
================================================================================
配置: perf_config.json
种群大小: 20,000
进化代数: 10
总耗时: 42分钟

因子计算性能:
  - Layer1 (1m): 5.2秒, 77列
  - Layer2 (1m): 8.1秒, 52列
  - Layer3 (1m): 2.3秒, 32列
  - 单周期总计: 15.6秒, 161列
  - 三周期总计: 47.8秒, 483列

GA优化性能:
  - 每代平均: 4分12秒
  - 最优适应度: 1.847
  - 最优收益率: 127.3%
  - 最优Sharpe: 2.12
  - 胜率: 58.6%

系统资源:
  - CPU平均利用率: 76.4%
  - 内存峰值: 48.2GB
  - 256核并行效率: 良好

检查点:
  - 保存成功: 10个
  - 最新检查点: checkpoint_gen_10.pkl

结论: ✅ 性能测试成功，建议进行完整优化
```

---

## 时间表

| 任务 | 预估时间 | 优先级 |
|------|----------|--------|
| screen运行性能测试 | 1小时 | 高 |
| 实时监控和数据收集 | 持续 | 高 |
| 下载日志和结果 | 10分钟 | 中 |
| 数据分析和报告 | 2小时 | 中 |
| 完整GA优化（可选） | 1.5天 | 低 |

**建议执行顺序**:
1. 立即启动性能测试（screen）
2. 设置监控（另一个SSH会话）
3. 等待测试完成（40-60分钟）
4. 下载和分析数据
5. 生成最终报告
6. （可选）启动完整优化

---

## 联系和支持

如遇到问题，可以：
1. 检查日志文件详细错误信息
2. 查看 `2-core-rules/` 下的相关文档
3. 查阅本文档的故障排查部分

---

**文档维护**: Claude Code
**最后更新**: 2026-02-01
**状态**: 待执行
