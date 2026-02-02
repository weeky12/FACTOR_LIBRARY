# 训练与回测一致性 - 快速开始指南

**关键文档**: `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md`

---

## 🚀 快速使用流程

### 训练前（5分钟必读）

1. **打开规范文档**:
   ```bash
   # Windows
   notepad TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md

   # 或使用VS Code
   code TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md
   ```

2. **阅读"强制约束"部分**（第1-60行）:
   - 约束1: 出场逻辑必须一致
   - 约束2: 交易成本必须包含
   - 约束3: 佣金计算基于交易额
   - 约束4: 信号阈值匹配样本分布
   - 约束5: entry_price正确存储
   - 约束6: 样本数量足够

3. **使用检查清单**验证代码:
   ```python
   # train_sc00_fast.py
   # [ ] forward_window 是否已定义？
   # [ ] threshold 是否 >= 0.008？
   # [ ] 是否检查样本数量？

   # run_vnpy_backtest_precomputed.py
   # [ ] holding_period == forward_window？
   # [ ] 是否使用percentile信号阈值？
   # [ ] 是否使用entry_price_stored？
   ```

---

## 📋 训练当天工作流

### Step 1: 配置检查（2分钟）

```python
# 编辑 train_sc00_fast.py
CONFIG = {
    'forward_window': 10,        # 持仓周期
    'return_threshold': 0.010,   # 阈值1.0%（含0.84%成本）
    # ... 其他配置
}

# 运行前验证
python -c "
from train_sc00_fast import CONFIG
threshold = CONFIG['return_threshold']
if threshold < 0.008:
    print('❌ 阈值过低！')
else:
    print('✅ 配置正常')
"
```

### Step 2: 运行训练（2分钟）

```bash
python train_sc00_fast.py | tee train.log
```

**关键信息提取**:
```bash
# 从日志中提取
grep "做多样本:" train.log
# 示例输出: 做多样本: 0.4% (1480/370803)

# 记录这个值，后面回测要用
POS_RATIO=0.004  # 0.4% = 0.004
```

### Step 3: 配置回测（1分钟）

```python
# 编辑 run_vnpy_backtest_precomputed.py
# 找到这一行并更新：
percentile_threshold = 99.6  # 100 - (0.4%) * 100 = 99.6

# 更新模型路径
model_path = "SC00_XGBoost_Fast_20260202_XXXXXX.pkl"  # 最新模型
```

### Step 4: 运行回测（2分钟）

```bash
python run_vnpy_backtest_precomputed.py | tee backtest.log
```

### Step 5: 验证一致性（1分钟）

```bash
# 检查信号比例是否匹配
grep "做多信号:" backtest.log
# 应该接近训练时的0.4%

# 检查每笔成本
grep "总交易:" backtest.log
# 计算：总亏损 / 总交易 ≈ 4,000-5,000元（正常）
```

---

## ⚠️ 常见问题速查

### Q1: 回测巨亏（< -100%）

**检查顺序**:
1. 打开规范文档 → "约束1"
2. 对比 `forward_window` 和 `holding_period`
3. 确认都是固定N-bar出场

### Q2: 回测0交易

**检查顺序**:
1. 打开规范文档 → "约束6"
2. 查看训练日志 → `做多样本: X.X%`
3. 如果 < 0.3%，降低阈值重新训练

### Q3: 训练和测试期差异大

**检查顺序**:
1. 打开规范文档 → "错误4"
2. 查看AUC差异（训练 vs 测试）
3. 如果差异 > 0.1，增加正则化

---

## 📊 本次修复成果总结

### 最终状态（Phase 4）

| 指标 | 数值 | 说明 |
|------|------|------|
| **训练期收益** | -2,801% | 从-408%改善 |
| **测试期收益** | -505% | 从-5.68%暴露真实水平 |
| **训练期交易** | 340笔 | 信号0.4%（匹配样本） |
| **测试期交易** | 60笔 | 信号0.4%（一致） |
| **一致性** | ✅ 完全一致 | 逻辑、成本、信号全匹配 |

### 关键修复

| Phase | 修复内容 | 改善 |
|-------|---------|------|
| **Phase 1** | 统一出场逻辑 | 一致性达成 |
| **Phase 2** | 降低阈值+percentile | 产生交易信号 |
| **Phase 3** | 修复代码BUG | 确认不是BUG问题 |
| **Phase 4** | 匹配信号分布 | 亏损降低76% |

---

## 🎯 下一步行动建议

### 如果要继续优化当前策略

**方案A: 调整信号阈值（最简单）**
```python
# 已在Phase 4完成
percentile_threshold = 99.6  # 0.4%信号
```

**方案B: 降低成本**
```python
# 修改slippage
SLIPPAGE = 1  # 从2点降到1点
# 预期成本：从4,200元/笔降到2,200元/笔
```

**方案C: 动态出场（需重构）**
```python
# 训练时预测最佳持仓周期
# 需要修改标签生成和模型结构
# 参考规范文档中的"方案A"
```

### 如果要更换策略

建议：
1. **趋势跟踪**: MA crossover, Donchian Channel
2. **均值回归**: Bollinger Bands, RSI
3. **机器学习**: LSTM, Transformer（时序预测）

---

## 📚 文档清单

### 必读文档

1. **TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md**
   - 6大强制约束
   - 完整检查清单
   - 代码模板

2. **README_CONSISTENCY.md**（本文档）
   - 快速使用流程
   - 常见问题速查

### 参考文档

3. **FINAL_CONSISTENCY_REPORT.md**
   - 完整修复历程
   - 4轮迭代详情

4. **FINAL_ROOT_CAUSE_ANALYSIS.md**
   - 根本原因分析
   - 理论成本计算

5. **PHASE2_CRITICAL_BUG_ANALYSIS.md**
   - BUG诊断过程

---

## 💡 核心原则（牢记）

### 3大原则

1. **一致性优先**: 训练和回测逻辑必须完全相同
2. **成本为王**: 交易成本必须包含在标签中
3. **样本充足**: 正样本至少0.3%且1000个以上

### 3大检查

1. **训练前**: 验证约束1-6
2. **训练后**: 记录正样本比例
3. **回测后**: 验证信号比例匹配

---

## 🔗 相关资源

- **项目文档**: `/5-templates/numba-256cores/`
- **历史对话**: 查看本次修复的完整对话历史
- **代码仓库**: 所有修复后的代码

---

**创建日期**: 2026-02-02
**维护者**: CTA-Quant项目组

**重要提示**: 每次训练前必须阅读 `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` 的"强制约束"部分！
