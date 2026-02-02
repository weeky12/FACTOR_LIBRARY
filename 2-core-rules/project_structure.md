# CTA量化项目文件组织规则

## 版本: v1.0
## 创建日期: 2026-01-19
## 适用范围: cta-research项目及所有量化研究项目

---

## ⚠️ 强制约束 (最高优先级)

### 核心原则: temp/ 文件夹优先原则

```
✅ 默认规则: 所有量化代码和脚本文件必须放入 temp/ 文件夹
❌ 禁止行为: 未经明确指定，不得随意在项目根目录或其他位置创建文件
⚠️ 目的: 避免项目文件混乱，保持项目结构清晰
```

**重要说明:**
- 这是项目级别的强制规则，所有开发工作必须遵守
- temp/ 文件夹是临时性、实验性、研究性代码的默认存放位置
- 只有经过验证、正式化的代码才能移出temp/文件夹

**🔧 自动创建机制:**
```bash
# ✅ 推荐：使用 mkdir -p 确保目录存在
mkdir -p temp/research && python temp/research/your_script.py

# ✅ AI执行时自动处理
# 当检测到 temp/ 不存在时，自动创建
mkdir -p temp && echo "✅ temp目录已创建/已存在"

# ❌ 避免：直接访问不存在的目录
ls temp/  # 如果不存在会报错
```

**目录结构初始化:**
```bash
# 完整的项目目录初始化（包含所有子目录）
mkdir -p temp/{research,experiments,data_processing,optimization,analysis}
mkdir -p strategies configs scripts docs reports templates reference

# 验证目录结构
tree -L 2 -d
```

---

## 📋 文件组织标准

### 1. temp/ 文件夹 (默认位置)

**必须放入 temp/ 的文件:**

```
✅ 所有研究性代码
✅ 所有实验性脚本
✅ 临时数据分析脚本
✅ 因子挖掘脚本
✅ 参数优化脚本
✅ 数据处理脚本
✅ 向量化回测实验代码
✅ 机器学习模型训练代码
✅ 任何"一次性"或"测试性"的代码
✅ 调试脚本
✅ 性能测试代码
```

**目录结构示例:**
```
temp/
├── research/                    # 研究性代码
│   ├── factor_mining_v1.py      # 因子挖掘实验
│   ├── ic_analysis.py           # IC分析脚本
│   ├── vif_test.py              # VIF测试脚本
│   └── ga_optimizer_draft.py    # GA优化草稿
├── experiments/                 # 实验性代码
│   ├── new_indicator_test.py    # 新指标测试
│   ├── signal_validation.py     # 信号验证
│   └── backtest_compare.py      # 回测对比
├── data_processing/             # 数据处理脚本
│   ├── prepare_vectorized_data.py
│   ├── clean_data.py
│   └── feature_engineering.py
├── optimization/                # 参数优化脚本
│   ├── grid_search.py
│   ├── genetic_algorithm.py
│   └── bayesian_optimization.py
└── analysis/                    # 分析脚本
    ├── performance_analysis.py
    ├── drawdown_analysis.py
    └── trade_analysis.py
```

**文件命名规范:**
```python
# ✅ 推荐: 包含版本号、日期或描述性前缀
temp/research/factor_mining_v3_20260119.py
temp/experiments/macd_rsi_combination_test.py
temp/optimization/ga_optimizer_draft_v2.py

# ❌ 避免: 无意义的名称
temp/test.py
temp/script1.py
temp/untitled.py
```

---

### 2. strategies/ 文件夹 (正式策略)

**仅限以下情况放入 strategies/:**

```
✅ 完成开发和测试的正式策略
✅ 通过回测验证的策略
✅ 符合SKILL.md规范的策略文件
✅ 准备部署实盘或已部署的策略
```

**强制要求:**
- 必须遵循SKILL.md的策略文件规范
- 文件名格式: `<StrategyName>_strategy.py`
- 类名必须以 `Strategy` 结尾
- 必须继承自 `CtaTemplate`
- 必须有对应的配置文件在 `configs/`

**示例:**
```
strategies/
├── ma_crossover_strategy.py        # 均线交叉策略
├── rsi_divergence_strategy.py      # RSI背离策略
└── multi_factor_strategy.py        # 多因子策略
```

**不允许的内容:**
```
❌ 实验性策略代码
❌ 未完成的策略草稿
❌ 测试用策略
❌ 参数优化中的策略
```

---

### 3. configs/ 文件夹 (配置文件)

**必须放入 configs/ 的文件:**

```
✅ 策略配置文件 (strategy_*.json)
✅ 任务配置文件 (task_*.json)
✅ 回测配置文件
✅ 优化配置文件
```

**示例:**
```
configs/
├── strategy_ma_crossover.json
├── task_backtest_ma_crossover.json
└── task_optimize_ma_crossover.json
```

---

### 4. scripts/ 文件夹 (标准脚本)

**仅限以下内容放入 scripts/:**

```
✅ 项目标准化脚本 (SKILL.md定义的)
✅ backtest.py (标准回测脚本)
✅ optimize.py (标准优化脚本)
✅ 通用工具脚本 (已验证稳定)
```

**强制约束:**
```
❌ 禁止在 scripts/ 创建临时脚本
❌ 禁止在 scripts/ 进行实验性开发
❌ 临时工具脚本必须放在 temp/
```

---

### 5. docs/ 文件夹 (文档)

**必须放入 docs/ 的文件:**

```
✅ 项目文档 (.md文件)
✅ 规则文档
✅ 技术说明文档
✅ API文档
```

**示例:**
```
docs/
├── SKILL.md
├── 向量化回测标准.md
├── 因子降维策略对比.md
└── 项目文件组织规则.md
```

---

### 6. reports/ 文件夹 (报告输出)

**自动生成的报告文件:**

```
✅ 回测报告 HTML (由scripts生成)
✅ 统计结果 JSON (由scripts生成)
✅ 分析报告 Markdown (由scripts生成)
```

**示例:**
```
reports/
├── MaCrossover_FG00_20260119.html
├── MaCrossover_FG00_20260119.json
└── MaCrossover_FG00_20260119_analysis.md
```

---

### 7. templates/ 文件夹 (模板)

**项目模板文件:**

```
✅ 策略模板
✅ 配置模板
✅ 示例策略
```

**示例:**
```
templates/
├── strategy_template.py
├── config_template.json
└── demo_strategies/
```

---

### 8. reference/ 文件夹 (参考资料)

**参考文档和资料:**

```
✅ 外部文档
✅ 研究论文
✅ API参考
✅ 第三方资料
```

---

## 🔧 文件迁移流程

### 从 temp/ 到 strategies/ 的标准流程

```
Step 1: 在 temp/ 完成策略开发和测试
├── temp/research/my_strategy_v3.py
└── 多次迭代、实验、优化

Step 2: 通过回测验证
├── 确认策略逻辑正确
├── 确认参数已优化
└── 确认性能指标达标

Step 3: 规范化改造
├── 按SKILL.md规范重命名
├── 添加完整的docstring
├── 确保代码质量
└── 创建配置文件

Step 4: 迁移到 strategies/
├── cp temp/research/my_strategy_v3.py strategies/my_strategy.py
├── 创建 configs/strategy_my.json
├── 创建 configs/task_my.json
└── 删除 temp/ 中的草稿版本

Step 5: 验证部署
├── 运行 python scripts/backtest.py
├── 确认结果一致
└── 标记为可部署状态
```

**关键原则:**
```
✅ temp/ 是"工作区" - 随意修改、实验、删除
✅ strategies/ 是"生产区" - 经过验证、稳定、可部署
```

---

## ⚠️ 禁止行为清单

### 绝对禁止的文件放置方式

```
❌ 在项目根目录创建 .py 文件
   - 错误: cta-research/test_script.py
   - 正确: cta-research/temp/research/test_script.py

❌ 在非temp目录创建实验性代码
   - 错误: strategies/my_experiment.py
   - 正确: temp/experiments/my_experiment.py

❌ 在 scripts/ 创建临时工具脚本
   - 错误: scripts/quick_analysis.py
   - 正确: temp/analysis/quick_analysis.py

❌ 在 strategies/ 放置未完成的策略
   - 错误: strategies/draft_strategy.py
   - 正确: temp/research/draft_strategy_v1.py

❌ 随意在子目录创建文件
   - 错误: strategies/utils/helper.py
   - 正确: temp/utils/helper.py (或集成到策略文件中)
```

---

## 📊 文件组织决策树

```
新建文件时的决策流程:

创建新文件
    ↓
是否为正式部署的策略?
├── YES → strategies/
│   ├── 是否符合SKILL.md规范?
│   │   ├── YES → 允许创建
│   │   └── NO → 禁止! 先规范化
│   └── 是否已通过回测验证?
│       ├── YES → 允许创建
│       └── NO → 禁止! 先验证
│
├── NO → 是否为配置文件?
│   ├── YES → configs/
│   └── NO → 继续判断
│
└── NO → 是否为标准脚本?
    ├── YES → scripts/ (需管理员审核)
    └── NO → temp/ (默认位置) ✅
```

**简化原则:**
```
如果不确定放哪里 → 就放 temp/
如果是实验性质 → 就放 temp/
如果是临时需求 → 就放 temp/
```

---

## 🎯 强制检查机制

### 0. 目录自动创建函数

```python
import os
from pathlib import Path

def ensure_temp_directory():
    """
    确保 temp/ 目录及其子目录存在

    如果目录不存在，自动创建
    这个函数应该在所有需要使用 temp/ 的操作前调用
    """
    temp_root = Path('temp')

    # 标准子目录列表
    subdirs = [
        'research',      # 研究性代码
        'experiments',   # 实验性代码
        'data_processing',  # 数据处理
        'optimization',  # 参数优化
        'analysis'       # 分析脚本
    ]

    # 创建主目录
    temp_root.mkdir(exist_ok=True)
    print(f"✅ temp/ 目录已确保存在")

    # 创建子目录
    for subdir in subdirs:
        subdir_path = temp_root / subdir
        subdir_path.mkdir(exist_ok=True)

    print(f"✅ temp/ 子目录结构已初始化")
    return temp_root

# 使用示例
if __name__ == '__main__':
    ensure_temp_directory()
```

### 1. 文件路径验证脚本

```python
import os
import sys
from pathlib import Path

def check_file_location(file_path: str):
    """
    检查文件是否放置在正确位置

    强制规则:
    - 实验性代码必须在 temp/
    - 正式策略必须在 strategies/ 且符合命名规范
    - 禁止在项目根目录创建 .py 文件
    """
    path = Path(file_path)

    # 规则1: 禁止在项目根目录创建.py文件
    if path.parent.name == 'cta-research' and path.suffix == '.py':
        raise ValueError(
            f"❌ 错误: 禁止在项目根目录创建Python文件！\n"
            f"文件: {file_path}\n"
            f"正确做法: 将文件移到 temp/ 文件夹\n"
            f"示例: temp/research/{path.name}"
        )

    # 规则2: strategies/ 只允许正式策略
    if 'strategies' in path.parts:
        if not path.name.endswith('_strategy.py'):
            raise ValueError(
                f"❌ 错误: strategies/ 文件夹只允许正式策略文件！\n"
                f"文件: {file_path}\n"
                f"命名必须以 _strategy.py 结尾\n"
                f"如果是实验性代码，请移到 temp/ 文件夹"
            )

        # 检查是否有对应配置文件
        config_file = path.parent.parent / 'configs' / f"strategy_{path.stem.replace('_strategy', '')}.json"
        if not config_file.exists():
            print(f"⚠️ 警告: 策略文件缺少配置文件")
            print(f"请创建: {config_file}")

    # 规则3: scripts/ 禁止随意添加
    if 'scripts' in path.parts and path.suffix == '.py':
        standard_scripts = ['backtest.py', 'optimize.py', '__init__.py']
        if path.name not in standard_scripts:
            raise ValueError(
                f"❌ 错误: scripts/ 文件夹只允许标准脚本！\n"
                f"文件: {file_path}\n"
                f"允许的文件: {standard_scripts}\n"
                f"临时脚本请放在 temp/ 文件夹"
            )

    # 规则4: 推荐使用temp/
    if 'temp' not in path.parts and 'strategies' not in path.parts and 'scripts' not in path.parts:
        if path.suffix in ['.py', '.ipynb']:
            print(f"⚠️ 提示: 建议将此文件移到 temp/ 文件夹")
            print(f"文件: {file_path}")
            print(f"推荐路径: temp/research/{path.name}")

    print(f"✅ 文件位置检查通过: {file_path}")

# 示例用法
if __name__ == '__main__':
    if len(sys.argv) > 1:
        check_file_location(sys.argv[1])
```

### 2. 项目清理脚本

```python
import os
from pathlib import Path

def clean_project_structure(project_root: str):
    """
    清理项目结构，移动错误放置的文件到temp/

    仅提示，不自动移动（避免误操作）
    """
    root = Path(project_root)
    issues = []

    # 检查根目录的.py文件
    for file in root.glob('*.py'):
        issues.append({
            'file': file,
            'issue': '根目录不应有Python文件',
            'suggestion': f'temp/research/{file.name}'
        })

    # 检查strategies/中的非标准文件
    strategies_dir = root / 'strategies'
    if strategies_dir.exists():
        for file in strategies_dir.glob('*.py'):
            if not file.name.endswith('_strategy.py'):
                issues.append({
                    'file': file,
                    'issue': 'strategies/中的文件名不符合规范',
                    'suggestion': f'temp/research/{file.name} 或重命名为 xxx_strategy.py'
                })

    if issues:
        print("=" * 60)
        print("⚠️ 项目文件组织问题检测")
        print("=" * 60)
        for i, issue in enumerate(issues, 1):
            print(f"\n问题 {i}:")
            print(f"  文件: {issue['file']}")
            print(f"  问题: {issue['issue']}")
            print(f"  建议: {issue['suggestion']}")
        print("\n" + "=" * 60)
        print(f"共发现 {len(issues)} 个文件组织问题")
    else:
        print("✅ 项目文件组织结构正常")

    return issues

# 示例用法
if __name__ == '__main__':
    project_root = r"D:\ai_project\vnpy_code_skill\cta-research"
    clean_project_structure(project_root)
```

---

## 📝 代码审查检查清单

### AI开发时的强制检查

**每次创建新文件前必须确认:**

- [ ] **文件性质判断**
  - [ ] 是否为实验性/研究性代码？→ temp/
  - [ ] 是否为临时脚本？→ temp/
  - [ ] 是否为数据分析？→ temp/
  - [ ] 是否为参数优化？→ temp/

- [ ] **strategies/ 文件夹检查** (如创建策略)
  - [ ] 策略已完成开发和测试
  - [ ] 文件名格式: `xxx_strategy.py`
  - [ ] 类名以 `Strategy` 结尾
  - [ ] 已创建配置文件
  - [ ] 通过回测验证
  - [ ] 符合SKILL.md规范

- [ ] **禁止行为检查**
  - [ ] 未在项目根目录创建文件
  - [ ] 未在scripts/随意添加文件
  - [ ] 未在strategies/放置实验代码
  - [ ] 文件命名清晰有意义

- [ ] **temp/ 文件组织**
  - [ ] 选择合适的子目录 (research/experiments/analysis等)
  - [ ] 文件名包含版本号或日期
  - [ ] 添加必要的注释说明

---

## 🔗 与SKILL.md的关系

### 互补关系说明

**SKILL.md**: 定义正式策略开发的工作流程和规范
- 适用于: 正式策略开发阶段 (strategies/, configs/, reports/)
- 约束: 禁止创建辅助模块、工具函数文件、数据处理脚本

**项目文件组织规则 (本文档)**: 定义所有文件的组织规范
- 适用于: 整个项目的文件组织
- 解决: SKILL.md禁止的临时性文件放在哪里的问题
- 答案: 所有临时性、实验性、研究性文件 → temp/

### 使用场景对比

| 场景 | SKILL.md规范 | 本规则 |
|------|-------------|--------|
| **正式策略开发** | 必须遵守 | strategies/ |
| **策略配置** | 必须遵守 | configs/ |
| **回测和优化** | 使用标准scripts | 使用scripts/ |
| **因子挖掘** | 不涉及 | 使用temp/research/ |
| **数据处理** | 禁止创建独立脚本 | 使用temp/data_processing/ |
| **参数优化** | 使用scripts/optimize.py | 实验性优化放temp/optimization/ |
| **性能分析** | 不涉及 | 使用temp/analysis/ |
| **实验性代码** | 禁止在正式目录 | 使用temp/experiments/ |

**关键理解:**
- SKILL.md: 规范**正式产出物**的开发流程
- 本规则: 规范**所有文件**的存放位置
- 两者共同作用: 保持项目清晰、有序、可维护

---

## 📚 使用示例

### 示例1: 因子挖掘项目

```bash
# Step 1: 在temp/创建研究脚本
temp/research/
├── factor_mining_v1.py          # 第一版因子挖掘
├── factor_mining_v2.py          # 改进版
├── ic_analysis.py               # IC分析
└── factor_test_results.csv      # 测试结果

# Step 2: 完成研究后，将有效因子集成到策略
# (不直接迁移脚本，而是提取逻辑写入策略)
strategies/
└── multi_factor_strategy.py     # 使用挖掘出的因子

# Step 3: temp/中的研究脚本可保留备查或删除
```

### 示例2: 策略优化项目

```bash
# Step 1: 实验性优化
temp/optimization/
├── ga_optimizer_draft_v1.py     # GA优化草稿
├── grid_search_test.py          # 网格搜索测试
└── param_sensitivity.py         # 参数敏感性分析

# Step 2: 确定最优参数后
configs/
├── strategy_my_strategy.json    # 使用最优参数
└── task_backtest_my_strategy.json

# Step 3: 使用标准脚本回测
$ python scripts/backtest.py --config configs/task_backtest_my_strategy.json
```

### 示例3: 数据分析项目

```bash
# 所有分析脚本都在temp/
temp/analysis/
├── performance_breakdown.py     # 性能分解分析
├── trade_statistics.py          # 交易统计
├── drawdown_analysis.py         # 回撤分析
└── correlation_matrix.py        # 相关性矩阵

# 分析报告可以放在reports/
reports/
└── performance_analysis_20260119.md
```

---

## ⚠️ 违规处理

### 发现违规文件时的处理流程

```
Step 1: 识别违规文件
├── 根目录的.py文件
├── strategies/中的非标准文件
├── scripts/中的临时脚本
└── 任何不在temp/的实验性代码

Step 2: 评估影响
├── 是否影响项目运行?
├── 是否为关键文件?
└── 是否需要保留?

Step 3: 执行迁移
├── 创建temp/中的对应目录
├── 移动文件
├── 更新相关引用
└── 验证功能正常

Step 4: 清理
├── 删除原位置的文件
├── 更新文档说明
└── 提交变更记录
```

---

## 🎓 最佳实践

### 开发建议

1. **默认在temp/开始所有工作**
   ```bash
   # 新想法? 先在temp/实验
   $ touch temp/experiments/new_idea_test.py
   ```

2. **使用有意义的子目录**
   ```bash
   temp/
   ├── research/         # 研究性质的代码
   ├── experiments/      # 实验性质的代码
   ├── optimization/     # 优化相关的代码
   ├── analysis/         # 分析相关的代码
   └── data_processing/  # 数据处理相关的代码
   ```

3. **版本管理**
   ```bash
   # 文件名包含版本号
   temp/research/factor_mining_v1.py
   temp/research/factor_mining_v2.py
   temp/research/factor_mining_v3_20260119.py
   ```

4. **定期清理**
   ```bash
   # 每周/每月清理不再需要的temp/文件
   # 保留有参考价值的版本
   ```

5. **迁移时机**
   ```bash
   # 只有当代码完全稳定、经过验证后
   # 才从temp/迁移到strategies/
   ```

---

## 📖 参考资料

- **SKILL.md**: CTA策略开发工作流规范
- **vectorized_backtest_standard.md**: 向量化回测标准
- **general_rules.md**: 通用规则（中文对话要求）

---

## 版本历史

### v1.1 (2026-01-25)

**更新内容:**
- ✅ 添加 temp/ 目录自动创建机制
- ✅ 提供 `ensure_temp_directory()` 函数
- ✅ 添加 `mkdir -p` 使用说明
- ✅ 更新目录结构初始化命令

**触发原因:**
- 用户反馈: `temp目录不存在` 错误
- 需求: 自动创建目录，无需手动操作

**核心改进:**
```bash
# 旧方式（可能报错）
ls temp/  # 如果不存在会报错

# 新方式（自动创建）
mkdir -p temp && ls temp/  # 确保目录存在
```

---

### v1.0 (2026-01-19)

**创建原因:**
- 用户要求: "增加项目级别rule，所有量化的代码和脚本等文件，全部放入temp文件夹中，非指定不要放入其他以免混乱项目"
- 目的: 避免项目文件混乱，保持项目结构清晰

**核心内容:**
- 定义temp/为默认位置 (所有量化代码和脚本)
- 明确strategies/为正式策略位置 (经过验证的代码)
- 提供文件迁移标准流程
- 建立强制检查机制
- 与SKILL.md保持互补关系

**强制执行:**
- 所有量化开发工作必须遵守
- AI创建文件前必须检查
- 违规文件必须迁移到temp/

---

*最后更新: 2026-01-25 (v1.1)*
*创建日期: 2026-01-19 (v1.0)*
*优先级: 最高（项目级别强制规则）*
*执行范围: cta-research项目及所有量化研究项目*
