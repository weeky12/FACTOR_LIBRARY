# SC00训练与回测一致性 - 文档索引

**项目**: CTA-Quant SC00策略优化
**时间**: 2026-02-02 00:00 - 08:35
**耗时**: 约9小时（含4轮迭代）
**状态**: ✅ 一致性已达成，文档已交付

---

## 📁 文档分类

### 🎯 核心文档（必读）

#### 1. `README_CONSISTENCY.md`
- **用途**: 快速开始指南
- **内容**: 训练当天工作流、常见问题速查
- **阅读时间**: 3分钟
- **使用场景**: 每次训练前快速检查

#### 2. `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md`
- **用途**: 完整技术规范
- **内容**: 6大强制约束、检查清单、代码模板
- **阅读时间**: 15-30分钟（初次），5分钟（复习）
- **使用场景**:
  - 训练前：阅读"强制约束"部分
  - 遇到问题：查阅"常见错误和解决方案"
  - 编写代码：参考"代码模板"

---

### 📊 修复历程文档（参考）

#### 3. `FINAL_CONSISTENCY_REPORT.md`
- **用途**: 完整修复总结
- **内容**: 4轮迭代详情、数据对比、最终结论
- **阅读时间**: 10-15分钟
- **使用场景**: 了解完整修复过程

#### 4. `FINAL_ROOT_CAUSE_ANALYSIS.md`
- **用途**: 根本原因深度分析
- **内容**: 理论成本计算、策略本质问题
- **阅读时间**: 10分钟
- **使用场景**: 理解为什么策略无盈利能力

#### 5. `CONSISTENCY_FIX_REPORT.md`
- **用途**: Phase 1修复报告
- **内容**: 初始问题、修复方案、新问题发现
- **阅读时间**: 5分钟
- **使用场景**: 了解一致性修复的具体内容

#### 6. `PHASE2_CRITICAL_BUG_ANALYSIS.md`
- **用途**: Phase 2-3 BUG诊断
- **内容**: 样本不平衡问题、代码BUG分析
- **阅读时间**: 8分钟
- **使用场景**: 学习如何诊断回测BUG

---

### 🔧 代码文件（已修复）

#### 7. `train_sc00_fast.py`
- **版本**: Phase 2最终版
- **关键修改**:
  - 阈值1.0%（包含交易成本）
  - 样本数量强制检查
  - 详细的成本输出

#### 8. `run_vnpy_backtest_precomputed.py`
- **版本**: Phase 4最终版
- **关键修改**:
  - 固定10-bar出场
  - percentile 99.6%信号阈值
  - entry_price_stored独立存储
  - 正确的佣金计算

#### 9. `SC00_XGBoost_Fast_20260202_082247.pkl`
- **版本**: Phase 2训练
- **性能**:
  - 测试AUC: 0.8378
  - 训练样本: 0.4%正类
  - Top特征: factor_398 (28%)

---

### 📈 回测结果文件

#### 10. `VNPY_PRECOMPUTED_BACKTEST_REPORT.md`
- **版本**: Phase 4最终结果
- **内容**:
  - 训练期：-2,801%（340交易）
  - 测试期：-505%（60交易）
- **说明**: 一致性已达成，策略本身无盈利能力

---

## 🚀 快速导航

### 我是新手，第一次使用

1. **阅读**: `README_CONSISTENCY.md`
2. **阅读**: `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` 的"强制约束"
3. **参考**: 代码模板编写训练脚本

### 我遇到了问题

**回测巨亏（< -100%）**:
1. 查阅: `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` → "错误1"
2. 检查: 约束1（出场逻辑一致）
3. 对比: 训练和回测代码

**回测0交易**:
1. 查阅: `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` → "错误2"
2. 检查: 约束6（样本数量）
3. 降低: 训练阈值

**不理解为什么亏损**:
1. 阅读: `FINAL_ROOT_CAUSE_ANALYSIS.md`
2. 理解: 理论成本 vs 实际收益
3. 决策: 是否继续优化或更换策略

### 我想了解完整历程

**按顺序阅读**:
1. `CONSISTENCY_FIX_REPORT.md` (Phase 1)
2. `PHASE2_CRITICAL_BUG_ANALYSIS.md` (Phase 2-3)
3. `FINAL_ROOT_CAUSE_ANALYSIS.md` (深度分析)
4. `FINAL_CONSISTENCY_REPORT.md` (总结)

---

## 📊 关键数据速查

### 一致性修复前后对比

| 指标 | 修复前 | 修复后(Phase 4) | 改善 |
|------|--------|---------------|------|
| **训练期收益** | -408% | -2,801% | ✅ 逻辑一致 |
| **测试期收益** | -5.7% | -505% | ✅ 暴露真实水平 |
| **出场逻辑** | 反向信号 | 固定10-bar | ✅ 统一 |
| **成本包含** | ❌ | ✅ | ✅ 已包含 |
| **佣金计算** | 基于价差 | 基于交易额 | ✅ 正确 |
| **信号分布** | 不匹配 | 0.4%匹配 | ✅ 一致 |

### SC00合约参数

```python
CONFIG_SC00 = {
    'multiplier': 1000,        # 合约乘数
    'commission_rate': 0.0002, # 佣金率
    'slippage': 2,             # 滑点（点）
    'avg_price': 500,          # 平均价格
    'holding_period': 10,      # 持仓周期(bar)
    'cost_per_trade': 4200,    # 单笔成本（元）
}
```

### 训练配置（最优）

```python
CONFIG_TRAIN = {
    'forward_window': 10,      # 持仓周期
    'return_threshold': 0.010, # 阈值1.0%
    'pos_ratio_min': 0.003,    # 最少0.3%正样本
    'pos_count_min': 1000,     # 最少1000个样本
}
```

### 回测配置（匹配训练）

```python
CONFIG_BACKTEST = {
    'holding_period': 10,           # == forward_window
    'percentile': 99.6,             # 100 - 0.4% = 99.6
    'use_entry_price_stored': True, # 使用独立变量
}
```

---

## 🎓 核心经验总结

### 3个最重要的教训

1. **一致性是王道**
   - 训练用固定10-bar → 回测也必须固定10-bar
   - 训练阈值1.0% → 回测信号也必须0.4%（样本比例）
   - 任何不一致都会导致灾难性后果

2. **成本不可忽视**
   - 滑点4,000元 + 佣金200元 = 4,200元/笔
   - 4,200元占持仓价值50万的0.84%
   - 必须在标签中包含成本，否则学到错误模式

3. **样本质量>数量**
   - 0.2%样本太少 → 模型学会"永不开仓"
   - 0.4%样本可接受 → 但仍需percentile阈值
   - 盲目增加阈值会导致样本不足

### 3个可复用的技巧

1. **成本计算公式**
   ```python
   total_cost = commission_rate * 2 + (slippage * 2) / avg_price
   threshold = total_cost + profit_margin
   ```

2. **percentile信号阈值**
   ```python
   pos_ratio = 从训练日志获取
   percentile = (1 - pos_ratio) * 100
   prob_threshold = np.percentile(signals_proba, percentile)
   ```

3. **样本数量验证**
   ```python
   if pos_ratio < 0.003 or pos_count < 1000:
       raise ValueError("样本不足，请降低阈值")
   ```

---

## 🔄 后续维护

### 定期检查（每月）

1. **检查文档有效性**
   - 确认约束仍然适用
   - 更新SC00合约参数（价格变化）

2. **收集新案例**
   - 记录新的错误类型
   - 更新"常见错误"部分

3. **代码模板优化**
   - 根据反馈改进模板
   - 添加新的验证逻辑

### 版本更新（按需）

**何时更新**:
- 发现新的一致性问题
- SC00合约规则变化
- VnPy版本升级

**如何更新**:
1. 修改 `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md`
2. 更新版本号和变更日志
3. 通知所有使用者

---

## 📞 联系与支持

### 问题反馈

**遇到新问题**:
1. 检查本文档索引中的相关部分
2. 查阅规范文档的"常见错误"
3. 如果仍未解决，记录详细日志并反馈

**建议改进**:
- 欢迎提出文档改进建议
- 欢迎分享新的最佳实践
- 欢迎贡献代码模板

---

## 🎯 成功标准

**如何判断一致性已达成**:

✅ **训练日志中**:
- 做多样本比例在0.3%-2%之间
- 阈值 >= 成本(0.84%) + 利润(0.16%)
- 样本数量 >= 1000个

✅ **回测日志中**:
- 信号比例 ≈ 训练样本比例（误差±0.1%）
- 每笔成本 ≈ 4,200元（误差±500元）
- 训练期和测试期表现趋势一致

✅ **代码中**:
- `forward_window == holding_period`
- 使用percentile信号阈值
- 使用entry_price_stored独立变量
- 佣金基于交易额计算

---

## 📚 附录：文件大小

| 文件名 | 大小 | 类型 |
|--------|------|------|
| TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md | ~50KB | 技术规范 |
| README_CONSISTENCY.md | ~15KB | 快速指南 |
| FINAL_CONSISTENCY_REPORT.md | ~30KB | 总结报告 |
| FINAL_ROOT_CAUSE_ANALYSIS.md | ~25KB | 分析报告 |
| CONSISTENCY_FIX_REPORT.md | ~20KB | Phase 1报告 |
| PHASE2_CRITICAL_BUG_ANALYSIS.md | ~18KB | Phase 2-3报告 |
| train_sc00_fast.py | ~12KB | Python代码 |
| run_vnpy_backtest_precomputed.py | ~15KB | Python代码 |
| SC00_XGBoost_Fast_20260202_082247.pkl | ~500KB | 模型文件 |
| VNPY_PRECOMPUTED_BACKTEST_REPORT.md | ~2KB | 回测结果 |

**总计**: ~687KB文档 + 512KB代码/模型

---

**索引创建日期**: 2026-02-02 08:40
**文档维护**: CTA-Quant项目组
**版本**: v1.0

**⚡ 快速访问最常用文档**:
- 训练前必读: `README_CONSISTENCY.md`
- 遇到问题: `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` → "常见错误"
- 了解历程: `FINAL_CONSISTENCY_REPORT.md`
