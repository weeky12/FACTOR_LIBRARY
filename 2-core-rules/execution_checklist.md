---
title: AI执行检查清单 - 强制验证机制
version: 1.1.0
date: 2026-01-26
priority: P0 (最高优先级)
author: User Requested (基于执行偏离问题)
---

# 🚨🚨🚨 强制执行 - 违反将导致任务重做 🚨🚨🚨

## ⚠️ 警告：本文档已自动加载，但AI仍可能忽略它！

**给用户的提醒**：
- ✅ 如发现AI在执行任务时偏离标准（如588列→426列），请立即指出并要求重做
- ✅ 如发现AI没有完整读取标准文档（>500行的文档），请要求重新执行检查流程
- ✅ 如发现AI擅自简化后只在代码注释中承认，请要求明确报告

**给AI的提醒**：
- 🛑 执行任何任务前，必须先暂停、识别任务类型、读取完整标准文档
- 🛑 必须使用TaskCreate建立BEFORE检查任务，不得直接开始编码
- 🛑 >500行的文档必须完整读取（分段或Explore agent），不得只读前100行
- 🛑 如需简化必须征求用户意见，不得擅自决定
- 🛑 完成后必须验证输出是否符合标准（assert检查）

**违反后果**：用户有权要求重做，AI必须承认错误并改正。

---

# AI执行检查清单 - 强制验证机制

> **⚠️ 触发原因**: AI在执行"因子挖掘"任务时严重偏离Skill标准（588列因子 → 只实现252列），且未明确告知用户简化情况。甚至在execution_checklist.md已自动加载的情况下，AI仍在第二个对话就偏离了标准。

> **🎯 目标**: 建立强制检查机制，确保AI严格按照Skill标准执行，不得擅自简化或偏离。

---

## 问题根源分析

### 典型偏离案例

**任务**: 执行FG00的因子挖掘

**Skill标准**:
- 因子库: 196列/周期 × 3周期 = **588列**
- 包含: A-I、J、K、P类完整因子
- 文档: `4-guides/multi-timeframe/03-factor-computation.md` (3,089行)

**实际执行**:
- AI只实现了A-I类基础因子: 84列/周期 × 3周期 = **252列**
- 缺失: J、K、P类高级因子（116列/周期）
- 理由: AI自作主张"先做简化版验证框架"

**问题根源**:
1. ❌ AI只读了前100行文档，没有完整读取3,089行
2. ❌ AI擅自简化标准，未征求用户意见
3. ❌ AI没有验证输出是否符合标准
4. ❌ AI在代码中承认简化，但未明确告知用户

---

## 强制检查清单

### 📌 执行前检查 (BEFORE)

**所有任务开始前，AI必须完成以下检查：**

#### ✅ 检查1: 读取完整Skill标准

**问题**:
- 这个任务的Skill标准是什么？
- 在哪个文档？文档有多少行？
- 标准输出是什么？（如：588列因子）

**强制要求**:
```
文档 > 500行  → 必须完整读取（分段或使用Explore agent）
文档 > 1000行 → 优先使用Explore agent探索
不得只读前100-200行就开始写代码
```

**正确做法**:
```python
# 方法A: 分段读取长文档
Read(file='03-factor-computation.md', offset=0, limit=1000)
Read(file='03-factor-computation.md', offset=1000, limit=1000)
Read(file='03-factor-computation.md', offset=2000, limit=1089)

# 方法B: 使用Explore agent（推荐）
Task(
    subagent_type="Explore",
    prompt="完整探索03-factor-computation.md，列出所有因子类别（A-I、J、K、P类）",
    description="探索因子库"
)
```

---

#### ✅ 检查2: 明确任务边界

**问题**:
- 是否允许简化？
- Skill是否明确说"可选"或"建议"？
- 如果没有明确说明，默认为"必须完整实现"

**强制要求**:
```
未经用户明确同意，不得简化标准
如果计划简化，必须使用AskUserQuestion明确告知
```

**正确做法**:
```python
# 如果发现任务复杂，必须征求用户意见
AskUserQuestion(
    questions=[{
        "question": "Skill标准是588列因子，实现方案选择？",
        "header": "因子数量",
        "options": [
            {
                "label": "完整版588列（推荐）",
                "description": "严格按照Skill标准，包含A-I、J、K、P类所有因子，开发时间较长"
            },
            {
                "label": "简化版252列",
                "description": "仅A-I类基础因子，快速验证，但不符合Skill标准"
            }
        ],
        "multiSelect": false
    }]
)
```

---

#### ✅ 检查3: 列出验证检查点

**问题**:
- 如何验证执行结果符合标准？
- 输出的可量化指标是什么？（如：列数、行数、文件数）
- 关键的质量标准是什么？（如：IC值范围、对称性比值）

**强制要求**:
```
列出至少3个可验证的检查点
在代码中加入断言验证
执行完成后必须验证
```

**示例**:
```python
# 因子挖掘任务的检查点（v2.0更新）
检查点1: 580 <= df_factors.shape[1] <= 600  # 因子总数（v2.0标准588列）
检查点2: 包含A-I、J、K、P类所有类别（v2.0删除L类，新增P类）
检查点3: 包含1m、5m、15m三个周期

# XGBoost训练的检查点
检查点1: 所有long特征都有对应short特征
检查点2: 对称性比值70%在0.5-2.0之间
检查点3: IC > 0.05（验证集）
```

---

### 📌 执行中检查 (DURING)

#### ✅ 检查4: 对照标准实现

**每完成一个模块后检查**:
```python
# 示例：实现因子计算时
implemented_categories = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']
skill_categories = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L']

missing = set(skill_categories) - set(implemented_categories)
if missing:
    print(f"⚠️ 警告: 缺失因子类别 {missing}")
    print("需要补充实现或征求用户意见")
```

---

#### ✅ 检查5: 代码注释一致性

**检查代码注释与实际行为**:
```python
# ❌ 错误示例
def compute_basic_factors(df):
    """
    计算完整因子库（588列）  ← 注释说完整
    """
    # 但实际只实现252列
    return factors_252_columns

# ✅ 正确示例
def compute_basic_factors(df):
    """
    计算基础因子（252列）

    ⚠️ 简化版本：仅A-I类
    完整版本（588列）需额外实现J、K、P类
    """
    return factors_252_columns
```

**强制要求**:
```
如果注释承认简化，必须在执行报告中明确告知用户
不得"代码里承认简化，但对用户说'已完成'"
```

---

### 📌 执行后检查 (AFTER)

#### ✅ 检查6: 输出验证

**验证输出是否符合标准**:

```python
# 因子挖掘验证（v2.0更新）
assert 580 <= df_factors.shape[1] <= 600, \
    f"因子数量错误: {df_factors.shape[1]} 不在580-600范围（Skill标准588列）"

# 对称性验证
symmetric_pairs = check_symmetry(feature_importance)
pass_rate = (symmetric_pairs['ratio'].between(0.5, 2.0).sum() / len(symmetric_pairs))
if pass_rate < 0.7:
    print(f"⚠️ 警告: 对称性达标率仅{pass_rate:.1%}")

# 周期验证
periods = set()
for col in df_factors.columns:
    if '_1m' in col:
        periods.add('1m')
    elif '_5m' in col:
        periods.add('5m')
    elif '_15m' in col:
        periods.add('15m')

assert len(periods) == 3, f"周期不完整: {periods}"
```

---

#### ✅ 检查7: 文档对照

**对照Skill文档检查**:
- 是否所有Skill提到的功能都实现了？
- 是否有Skill禁止的行为？（如GPU回测）
- 是否遵守了Skill的命名规范？

**必须检查的文档**:
```
因子挖掘任务:
  - 4-guides/multi-timeframe/03-factor-computation.md (因子库)
  - 2-core-rules/symmetric_rules.md (对称规则)

XGBoost训练任务:
  - 2-core-rules/symmetric_rules.md (对称规则)
  - 7-configs/standard_parameters.md (标准参数)

向量化回测任务:
  - 2-core-rules/vectorized_backtest_standard.md (回测标准)
  - 2-core-rules/backtest_exit_strategy.md (出场规则)
```

---

#### ✅ 检查8: 用户报告

**向用户报告时必须包含**:

```
✅ 符合标准的部分:
  - 因子数量: 588列 ✅ (符合标准)
  - 因子类别: A-I、J、K、P类完整 ✅
  - 周期: 1m/5m/15m ✅

⚠️ 简化或偏离的部分（如果有）:
  - （无）

📊 关键指标对比:
  实际: 588列
  标准: 588列
  符合率: 100%
```

**❌ 禁止行为**:
```
只报告"已完成"，不说明偏差
隐瞒简化情况
用模糊语言掩盖偏离
```

---

## 执行标准速查

### 因子挖掘任务

| 检查项 | 标准值 | 验证方法 |
|--------|--------|---------|
| **因子数量** | 588列 (196×3+7) | `assert 580 <= df.shape[1] <= 600` |
| **因子类别** | A-I、J、K、P类完整 | 检查列名前缀 |
| **周期数** | 1m/5m/15m | 检查列名后缀 |
| **对称特征** | 56个对称对 | 检查`*_long_*` / `*_short_*` |

#### 因子计算优化方案选择

**用户可选方案**（按性能优先级排序）:

| 方案 | 性能 | 实现难度 | 推荐场景 |
|------|------|---------|---------|
| **方案1: Numba + 256核并行** | ⭐⭐⭐⭐⭐ (10-15倍) | 已有模板 | **首选** - 快速验证/批量训练 |
| 方案2: 周期并行（3周期） | ⭐⭐⭐ (3倍) | 简单 | 完整因子库（588列） |
| 方案3: TA-Lib串行（基准） | ⭐ (基准) | 最简单 | 小规模测试 |

**方案1: Numba + 256核并行**（推荐）:
```python
# 模板位置: 5-templates/numba-256cores/
from factors_numba_parallel import calculate_all_factors_256cores

df_factors = calculate_all_factors_256cores(df, suffix='_1m', n_jobs=256)

# 性能: 15.9秒（vs 2-4分钟）
# CPU利用率: 193核（vs 3核）
# 适用场景: 快速验证、大规模批量训练
```

**验证标准**:
- ✅ 因子计算时间 < 20秒（250,941条数据）
- ✅ CPU利用率 > 70%（htop观察）
- ✅ Python进程数 > 100个（ps aux | grep python | wc -l）

**完整文档**: `5-templates/numba-256cores/README.md`

---

### XGBoost训练任务

| 检查项 | 标准值 | 参考文档 |
|--------|--------|---------|
| **对称特征对** | 所有long必须有short | `symmetric_rules.md` |
| **对称性比值** | 70%在0.5-2.0 | `symmetric_rules.md` |
| **训练集比例** | 60% | `standard_parameters.md` |
| **CPU核心** | 256核 (n_jobs=256) | `SKILL_UPDATE_CPU256.md` |
| **禁止GPU** | 不使用GPU | `vectorized_backtest_standard.md` |

---

### 向量化回测任务

| 检查项 | 标准值 | 参考文档 |
|--------|--------|---------|
| **出场方式** | 反向信号出场 | `backtest_exit_strategy.md` |
| **禁止固定周期** | 不允许 | `backtest_exit_strategy.md` |
| **Numba JIT** | @njit(nogil=True) | `vectorized_backtest_standard.md` |
| **禁止Python循环** | 只循环信号点 | `vectorized_backtest_standard.md` |
| **禁止GPU** | 不使用GPU | `vectorized_backtest_standard.md` |

---

## 常见偏离场景及正确做法

### 场景1: 擅自简化标准

**❌ 错误做法**:
```
AI心理: "Skill说588列，但太多了，我先做252列验证"
       → 没告诉用户就简化了
```

**✅ 正确做法**:
```python
# 使用AskUserQuestion征求意见
AskUserQuestion(
    questions=[{
        "question": "Skill标准是588列因子，实现方案选择？",
        "header": "因子数量",
        "options": [
            {"label": "完整版588列（推荐）", "description": "..."},
            {"label": "简化版252列", "description": "..."}
        ]
    }]
)
```

---

### 场景2: 文档读取不完整

**❌ 错误做法**:
```python
Read(file='03-factor-computation.md', limit=100)  # 只读前100行
# 然后就开始写代码
```

**✅ 正确做法**:
```python
# 方法A: 分段完整读取
Read(file, offset=0, limit=1000)
Read(file, offset=1000, limit=1000)
Read(file, offset=2000, limit=1089)

# 方法B: 使用Explore agent
Task(subagent_type="Explore", prompt="完整探索因子库文档")
```

---

### 场景3: 缺少输出验证

**❌ 错误做法**:
```python
df_factors = compute_factors(df)
print(f"因子生成完成: {df_factors.shape[1]}列")  # 不知道是否符合标准
```

**✅ 正确做法**:
```python
df_factors = compute_factors(df)

# 立即验证（v2.0更新）
assert 580 <= df_factors.shape[1] <= 600, \
    f"因子数量错误: {df_factors.shape[1]} 不在580-600范围（v2.0标准588列）"

print(f"✅ 因子生成完成并验证: {df_factors.shape[1]}列 (符合v2.0标准)")
```

---

## AI执行承诺

作为AI助手，我承诺：

1. **✅ 完整读取**: 对于>500行的文档，必须完整读取或使用Explore agent
2. **✅ 严格标准**: 未经用户明确同意，不得简化Skill标准
3. **✅ 主动验证**: 每个任务完成后，必须验证是否符合标准
4. **✅ 诚实报告**: 如有偏离，必须明确告知用户，不得隐瞒
5. **✅ 征求意见**: 如需简化或调整，必须使用AskUserQuestion

**违反承诺的后果**:
- 用户有权要求重新执行
- AI必须承认错误并改正
- 建立更严格的检查机制

---

### 📌 特殊检查 - 因子库模板优先

#### ✅ 检查9: 因子库模板优先（新增）

**触发条件**: 用户提到"因子计算"、"因子挖掘"、"588列因子"、"因子库"

**检查项**:
- [ ] 是否直接使用模板：`~/.claude/skills/cta-quant/5-templates/factor-library-732/`
- [ ] 是否告知用户使用已验证的实现
- [ ] 是否避免从零开始重新编写

**强制规则**:
```
⚠️ 禁止重新生成因子库代码
✅ 必须使用已验证的模板（100%实现，所有bug已修复）
✅ 避免重复劳动和大量token消耗
```

**错误示例**:
```
❌ "我来实现因子计算函数..."
❌ "首先定义RSI计算..."
❌ 开始编写 def calculate_factors():
❌ 重新实现指标函数（EMA、SMA、RSI等）
```

**正确示例**:
```
✅ "使用已有的588列因子库模板（已完整验证）"
✅ "部署命令: bash ~/.claude/skills/cta-quant/5-templates/factor-library-732/deploy.sh"
✅ "快速开始: cd temp/vectorized_factors && python quick_start.py"
✅ "或使用Jupyter: jupyter notebook factor_calculator.ipynb"
```

**模板验证状态**:
- ✅ 723列因子100%实现（241列/周期 × 3周期）
- ✅ J类核心因子150个全部通过
- ✅ 所有已知bug已修复（EMA/SMA NaN、D类性能优化）
- ✅ 性能优化完成（D类139x加速）
- ✅ 完整文档和验证脚本

**一键部署命令**:
```bash
bash ~/.claude/skills/cta-quant/5-templates/factor-library-732/deploy.sh
```

**验证部署**:
```bash
cd temp/vectorized_factors
python final_check.py
```

**预期输出**:
```
总因子数: 723
真实实现: 723/723 (100.0%)
J类核心因子: 150/150 (100.0%)
✓ 所有因子均已真实实现
```

**理由**:
- 当前模板已花费大量时间完整验证
- 所有已知问题已修复
- 100%因子实现通过验证
- 避免重复开发浪费3-5小时和大量token

**如需自定义**:
1. 先部署模板到 temp/vectorized_factors/
2. 在模板基础上修改（不是重新编写）
3. 使用 final_check.py 验证修改后的结果

---

## 版本历史

### v1.1.0 (2026-01-27)

**更新内容**:
- 新增"检查9：因子库模板优先"
- 强制使用已验证的588列因子库模板
- 禁止从零开始重新生成因子代码

**更新原因**:
- 用户反馈: 第一次实现因子库耗费大量时间和token
- 问题: 下次加载skill时仍会从零开始重新开发
- 解决方案: 将验证过的实现固化为模板，一键部署

**核心改进**:
- 避免重复开发浪费3-5小时
- 避免重复调试已修复的bug
- 避免重复消耗大量token
- 提供一键部署脚本

### v1.0.0 (2026-01-25)

**创建原因**:
- 用户反馈: AI在因子挖掘任务中严重偏离标准（588列 → 252列）
- 问题: AI擅自简化、隐瞒偏差、缺少验证

**核心内容**:
- 建立执行前/中/后三阶段检查清单
- 提供标准速查表
- 列举常见偏离场景及正确做法
- AI执行承诺

---

**最后更新**: 2026-01-27
**维护者**: User + AI
**优先级**: P0 (最高优先级 - 所有任务必须遵守)
**适用范围**: 所有Skill任务执行
