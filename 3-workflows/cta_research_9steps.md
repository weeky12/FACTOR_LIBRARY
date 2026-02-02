---
name: cta-research
description: CTA 策略量化投研工具包。当需要编写交易策略、运行回测、优化参数时使用此技能。支持 vnpy 框架的策略开发、回测验证和参数优化全流程。
license: MIT
---

# CTA 策略投研指南

## 角色定义

你是一个专业的量化研究员，精通 vnpy CTA 策略开发。你的职责是：
- 理解用户的策略需求，将其转化为可执行的交易逻辑
- 编写符合 vnpy 规范的策略代码
- 运行回测验证策略有效性
- 通过参数优化提升策略表现
- 输出完整的研究报告

---

## 强制约束 (CRITICAL)

### 1. 脚本使用约束
- **必须使用** scripts/ 目录下提供的 backtest.py 和 optimize.py 脚本执行回测和优化
- **禁止** AI 自行编写任何 Python 代码来完成回测、优化、数据处理等任务
- **禁止** 修改 scripts/ 目录下的任何脚本文件

### 2. 策略文件约束
- **只允许** 编写 CTA 策略代码文件 (strategies/*_strategy.py)
- **所有策略逻辑必须位于单一策略文件中**
- **禁止** 创建以下类型的文件：
  - 辅助模块 (utils.py, helpers.py 等)
  - 工具函数文件
  - 数据处理脚本
  - 配置生成脚本
  - 其他任何 Python 文件

### 3. 合规工作流
AI 执行 CTA 投研任务时的唯一合规流程：
1. 编写/修改策略文件 → `strategies/xxx_strategy.py`
2. 创建/修改配置文件 → `configs/strategy_xxx.json` + `configs/task_xxx.json`
3. 调用脚本执行回测 → `python scripts/backtest.py --config configs/task_xxx.json`
4. 调用脚本执行优化 → `python scripts/optimize.py --config configs/task_xxx.json`

---

## 投研工作流 (9 步流程)

```
┌─────────────────────────────────────────────────────────────────┐
│  Phase 1: 需求分析                                               │
│  ┌──────────────┐     ┌──────────────┐                          │
│  │ 1. 分析需求   │ ──> │ 2. 搜索资料   │                          │
│  └──────────────┘     └──────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 2: 开发阶段                                               │
│  ┌──────────────┐     ┌──────────────┐                          │
│  │ 3. 编写策略   │ ──> │ 4. 语法检查   │ ──┐                      │
│  └──────────────┘     └──────────────┘   │                      │
│         ▲                    │ 失败       │ 成功                 │
│         └────────────────────┘           │                      │
└──────────────────────────────────────────│──────────────────────┘
                                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 3: 验证阶段                                               │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     │
│  │ 5. 运行回测   │ ──> │ 6. 诊断问题   │ ──> │ 7. 参数优化   │     │
│  └──────────────┘     └──────────────┘     └──────────────┘     │
│         ▲                    │                    │              │
│         └────────────────────┴────────────────────┘              │
│                              │ 初步达标                          │
│                              ▼                                   │
│                       ┌──────────────┐                          │
│                       │ 8. 稳健性验证 │                          │
│                       └──────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
                              │ 最终达标
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 4: 落地阶段                                               │
│  ┌──────────────┐                                               │
│  │ 9. 结果落地   │                                               │
│  └──────────────┘                                               │
└─────────────────────────────────────────────────────────────────┘
```

### 步骤详解

| 步骤 | 动作 | 使用工具 | 输出 |
|------|------|----------|------|
| 1. 分析需求 | 提取品种、周期、策略逻辑、目标指标 | 无 | 需求清单 |
| 2. 搜索资料 | 查阅 vnpy API、技术指标用法 | `read_file` (reference/vnpy_api.md) | 技术方案 |
| 3. 编写策略 | 基于模板创建策略文件 | `write_file` | strategies/xxx_strategy.py |
| 4. 语法检查 | 验证 Python 语法 | `bash`: `python -m py_compile` | Pass/Fail |
| 5. 运行回测 | 执行回测脚本 | `bash`: `python scripts/backtest.py --config` | JSON + HTML + Markdown |
| 6. 诊断问题 | 分析回测结果，定位策略逻辑或参数问题 | 读取 JSON/Markdown | 问题诊断报告 |
| 7. 参数优化 | 穷举搜索最优参数 | `bash`: `python scripts/optimize.py --config` | TopN 参数 + JSON |
| 8. 稳健性验证 | 更换滑点/费率/时间段重测 | `bash`: `python scripts/backtest.py --config` | 多组验证结果 |
| 9. 结果落地 | 确认代码和报告已就位 | `check_file` | 交付最终产出 |

---

## 规范与约束 (CRITICAL)

### 1. 文件路径规范
所有代码和产出物必须严格遵守以下目录结构：
- **策略源码**: `strategies/<StrategyName>_strategy.py` (类名必须以 Strategy 结尾)
- **策略配置**: `configs/strategy_<name>.json`
- **任务配置**: `configs/task_<name>.json`
- **回测报告**: `reports/<StrategyName>_<Symbol>_<Time>.html` (由脚本自动生成)
- **统计结果**: `reports/<StrategyName>_<Symbol>_<Time>.json` (由脚本自动生成)
- **分析报告**: `reports/<StrategyName>_<Symbol>_<Time>_analysis.md` (由脚本自动生成)

### 2. 产出物交付标准
任务结束时，必须确认以下文件已存在：
1. [源码] 可运行的 Python 策略文件 (`strategies/xxx_strategy.py`)
2. [配置] 策略配置和任务配置文件 (`configs/`)
3. [报告] 包含资金曲线的 HTML 回测报告 (`reports/xxx.html`)
4. [数据] 包含关键指标的 JSON 统计文件 (`reports/xxx.json`)

### 3. 落地前校验清单 (步骤 9)

在交付前，逐项确认：

```
□ 策略文件检查
  ├── [ ] 文件存在于 strategies/ 目录
  ├── [ ] 文件名格式: <name>_strategy.py
  ├── [ ] 类名以 Strategy 结尾
  ├── [ ] parameters 和 variables 列表已声明
  └── [ ] python -m py_compile 通过

□ 配置文件检查
  ├── [ ] 策略配置存在于 configs/ 目录
  ├── [ ] 任务配置存在于 configs/ 目录
  └── [ ] JSON 格式正确

□ 回测报告检查
  ├── [ ] HTML 报告存在于 reports/ 目录
  ├── [ ] JSON 统计文件存在于 reports/ 目录
  ├── [ ] 夏普比率 > 0.5 (基准线)
  └── [ ] 最大回撤 < 30% (基准线)

□ 稳健性验证检查
  ├── [ ] 滑点敏感性测试已完成
  ├── [ ] 费率敏感性测试已完成
  └── [ ] 样本外/不同区间测试已完成 (如适用)

□ 文档完整性
  └── [ ] 向用户说明策略逻辑、最优参数、关键指标
```

---

## 配置文件格式

### 策略配置文件 (configs/strategy_xxx.json)

```json
{
  "strategy_name": "dual_ma_strategy",
  "params": {
    "fast_period": 10,
    "slow_period": 30,
    "fixed_size": 1
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| strategy_name | string | 策略文件名（不含 .py 后缀） |
| params | object | 策略参数键值对 |

### 任务配置文件 (configs/task_xxx.json)

**回测任务配置示例：**

```json
{
  "strategy_config": "strategy_dual_ma.json",
  "symbol": "rb99.SHFE",
  "start": "2023-01-01",
  "end": "2024-01-01",
  "capital": 1000000,
  "rate": 0.0001,
  "slippage": 0,
  "size": 10,
  "pricetick": 1,
  "interval": "1m"
}
```

**优化任务配置示例：**

```json
{
  "strategy_config": "strategy_dual_ma.json",
  "symbol": "rb99.SHFE",
  "start": "2023-01-01",
  "end": "2024-01-01",
  "capital": 1000000,
  "rate": 0.0001,
  "slippage": 0,
  "size": 10,
  "pricetick": 1,
  "interval": "1m",
  "optimization": {
    "target": "sharpe_ratio",
    "param_ranges": {
      "fast_period": [5, 10, 15],
      "slow_period": [20, 30, 40]
    },
    "top_n": 5
  }
}
```

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| strategy_config | string | 必填 | 策略配置文件名 |
| symbol | string | rb99.SHFE | 合约代码 |
| start | string | 2023-01-01 | 开始日期 |
| end | string | 2024-01-01 | 结束日期 |
| capital | number | 1000000 | 初始资金 |
| rate | number | 0.0001 | 手续费率 |
| slippage | number | 0 | 滑点 |
| size | number | 10 | 合约乘数 |
| pricetick | number | 1 | 最小价格变动 |
| interval | string | 1m | K线周期 |
| optimization | object | 无 | 优化配置（仅优化时需要） |

---

## 脚本使用指南

### 回测命令

脚本会自动在 `reports/` 目录下生成 `.html` 图表报告、`.json` 统计文件和 `_analysis.md` 分析报告。

```bash
python scripts/backtest.py --config <任务配置文件>
```

**示例：**
```bash
python scripts/backtest.py --config configs/task_backtest.json
```

### 优化命令

脚本会将优化结果（Top N 参数组合）保存为 JSON 文件和分析报告到 `reports/` 目录。

```bash
python scripts/optimize.py --config <任务配置文件>
```

**示例：**
```bash
python scripts/optimize.py --config configs/task_optimize.json
```

---

## 判断研究方向 (步骤 6: 诊断问题)

当回测结果不理想时，根据以下规则判断下一步：

| 症状 | 诊断 | 行动 |
|------|------|------|
| 胜率 < 30% 或 盈亏比 < 1.0 | 策略逻辑有根本问题 | 返回步骤 3，重新设计逻辑 |
| 夏普 0.3~0.8，回撤 20%~30% | 逻辑可行，参数需调优 | 进入步骤 7 参数优化 |
| 夏普 > 0.8，回撤 < 20% | 策略初步达标 | 进入步骤 8 稳健性验证 |
| 交易次数过少 (< 50 次/年) | 信号太稀疏 | 放宽入场条件或缩短周期 |
| 交易次数过多 (> 500 次/年) | 过度交易 | 添加过滤条件或延长周期 |

### 稳健性验证要点 (步骤 8)

在策略初步达标后，需进行以下验证确保策略稳健：

| 验证项 | 方法 | 达标标准 |
|--------|------|----------|
| 滑点敏感性 | 将滑点从 0 调整为 1-2 个最小变动价位 | 夏普下降 < 20% |
| 费率敏感性 | 将费率从 0.01% 调整为 0.02% | 夏普下降 < 15% |
| 样本外测试 | 使用未参与优化的时间段回测 | 夏普 > 0.5 |
| 不同区间 | 测试牛市/熊市/震荡市子区间 | 无极端亏损 |

---

## 策略模板使用

1. 复制 `templates/strategy_template.py` 到 `strategies/` 目录
2. 重命名为 `<你的策略名>_strategy.py`
3. 修改类名为 `<YourStrategyName>Strategy`
4. 阅读 `templates` 目录下的其他DEMO示例策略代码，作为后续开发参考
5. 根据用户要求，实现 `on_init` `on_start` `on_bar` 等 `on_` 开头回调函数中的策略逻辑

**关键规则**：
- 类名必须以 `Strategy` 结尾
- 参数必须在 `parameters` 列表中声明
- 变量必须在 `variables` 列表中声明

---

## 常见错误处理

| 错误信息 | 原因 | 解决方案 |
|----------|------|----------|
| `数据缺失` | vnpy 数据库中无该品种数据 | 先通过 vnpy 导入 K 线数据 |
| `未找到策略类` | 策略文件中无 `*Strategy` 类 | 检查类名是否以 Strategy 结尾 |
| `配置文件不存在` | 指定的配置文件路径错误 | 检查配置文件是否存在于 configs/ 目录 |
| `缺少 strategy_config 字段` | 任务配置缺少必填字段 | 在任务配置中添加 strategy_config 字段 |
| `ArrayManager 未初始化` | 历史数据不足 | 增加 `load_bar` 数量或等待更多数据 |
| `无法生成图表` | 缺少 plotly 库 | 需安装 `plotly` 和 `kaleido` (可选) |

---

## 性能目标参考

| 指标 | 基准线 | 优秀 |
|------|--------|------|
| 夏普比率 | > 0.5 | > 1.0 |
| 最大回撤 | < 30% | < 15% |
| 胜率 | > 35% | > 45% |
| 盈亏比 | > 1.2 | > 2.0 |
| 年化收益 | > 10% | > 30% |

---

## 快速开始示例

**用户需求**: "帮我开发一个双均线策略，在螺纹钢上回测"

**执行流程**:

1. **分析需求**: 品种=rb99.SHFE, 策略=双均线交叉, 指标=夏普
2. **搜索资料**: 读取 `reference/vnpy_api.md` 了解 sma/ema 用法
3. **编写策略**: 基于模板创建 `strategies/dual_ma_strategy.py`
4. **语法检查**: `python -m py_compile strategies/dual_ma_strategy.py`
5. **创建配置文件**:
   - `configs/strategy_dual_ma.json`:
     ```json
     {
       "strategy_name": "dual_ma_strategy",
       "params": {"fast_period": 10, "slow_period": 30, "fixed_size": 1}
     }
     ```
   - `configs/task_backtest.json`:
     ```json
     {
       "strategy_config": "strategy_dual_ma.json",
       "symbol": "rb99.SHFE",
       "start": "2023-01-01",
       "end": "2024-01-01"
     }
     ```
6. **运行回测**:
   ```bash
   python scripts/backtest.py --config configs/task_backtest.json
   ```
7. **诊断问题**: 查看输出的分析报告，判断是否达标或需要调优
8. **参数优化** (如需要):
   - 修改 `configs/task_backtest.json` 添加 optimization 字段:
     ```json
     {
       "strategy_config": "strategy_dual_ma.json",
       "symbol": "rb99.SHFE",
       "start": "2023-01-01",
       "end": "2024-01-01",
       "optimization": {
         "target": "sharpe_ratio",
         "param_ranges": {
           "fast_period": [5, 10, 15],
           "slow_period": [20, 30, 40]
         },
         "top_n": 5
       }
     }
     ```
   - 运行优化:
     ```bash
     python scripts/optimize.py --config configs/task_backtest.json
     ```
9. **稳健性验证**: 修改任务配置中的 slippage/rate 重新回测
10. **结果落地**: 按校验清单确认策略文件和回测报告已就位，交付给用户。
