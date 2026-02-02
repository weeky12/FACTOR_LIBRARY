# CTA量化交易 - 快速开始

欢迎使用CTA量化交易工具包！本指南帮助您快速上手CTA策略开发和回测。

---

## 📚 文档列表

| 文档 | 描述 | 适用人群 |
|------|------|----------|
| [README.md](README.md) | 本文件 - 快速开始导航 | 所有用户 |
| [quick_start.md](quick_start.md) | 5分钟快速上手指南 | 新手用户 |
| [environment_setup.md](environment_setup.md) | 环境配置详细指南 | 所有用户 |

---

## 🎯 您的目标是什么？

### 场景 1: 我是新手，想快速了解整个系统
**推荐路径**:
1. ✅ 阅读本文档（README.md）
2. ⏭️ [quick_start.md](quick_start.md) - 5分钟快速上手
3. ⏭️ [environment_setup.md](environment_setup.md) - 配置环境
4. ⏭️ `../3-workflows/cta_research_9steps.md` - 完整工作流程

### 场景 2: 我要开发VnPy策略
**推荐路径**:
1. ✅ [environment_setup.md](environment_setup.md) - 配置本地环境
2. ⏭️ `../2-core-rules/vnpy_strategy_rules.md` - VnPy策略规则
3. ⏭️ `../3-workflows/cta_research_9steps.md` - CTA策略投研流程

### 场景 3: 我要做向量化回测和参数优化
**推荐路径**:
1. ✅ [environment_setup.md](environment_setup.md) - 配置服务器环境
2. ⏭️ `../2-core-rules/vectorized_backtest_standard.md` - 回测标准
3. ⏭️ `../4-guides/vectorized-backtest/` - 向量化回测完整指南

### 场景 4: 我要做数据挖掘和因子开发
**推荐路径**:
1. ✅ [environment_setup.md](environment_setup.md) - 配置服务器环境
2. ⏭️ `../4-guides/multi-timeframe/` - 多周期数据和因子计算
3. ⏭️ `../4-guides/data-mining/` - 数据挖掘完整工作流

---

## ⚡ 5分钟快速开始

### Step 1: 了解核心概念（1分钟）

**CTA量化交易的3个核心组件**:
1. **向量化回测** - 使用NumPy/Numba快速验证策略（CPU模式）
2. **VnPy策略** - 事件驱动的实时策略（用于实盘）
3. **数据挖掘** - 因子挖掘和机器学习优化（服务器）

### Step 2: 配置环境（2分钟）

**本地开发环境**（Windows）:
```bash
# 安装Python依赖
pip install vnpy vnpy_ctastrategy pandas numpy talib pymysql

# 数据库密码：123456（本地自动检测）
```

**服务器环境**（Ubuntu）:
```bash
# SSH连接服务器
ssh mingrui@ip1.e0123.cn -p 1122

# 数据库密码：open_pwd（服务器自动检测）
```

### Step 3: 选择您的开发路径（2分钟）

**路径A: VnPy策略开发**（本地）
```python
# 适合：CTA策略开发和实盘交易
# 位置：本地Windows
# 工具：VnPy框架 + 1分钟K线数据
# 文档：../2-core-rules/vnpy_strategy_rules.md
```

**路径B: 向量化回测优化**（服务器）
```python
# 适合：大规模参数优化和策略验证
# 位置：服务器Ubuntu（256核CPU）
# 工具：NumPy/Numba + 遗传算法
# 文档：../4-guides/vectorized-backtest/
```

**路径C: 数据挖掘**（服务器）
```python
# 适合：因子挖掘和机器学习
# 位置：服务器Ubuntu（256核CPU + 384GB内存）
# 工具：XGBoost/LightGBM + 732列因子（详见 4-guides/multi-timeframe/03-factor-computation.md）
# 文档：../4-guides/data-mining/
```

---

## 📋 核心规则速查

### 规则 1: 项目文件组织
```
✅ 默认：所有代码放入 temp/ 文件夹
❌ 禁止：随意在项目根目录创建文件

详见：../2-core-rules/project_structure.md
```

### 规则 2: 数据库配置
```
Windows本地: 密码 123456（自动检测）
Ubuntu服务器: 密码 open_pwd（自动检测）

详见：../2-core-rules/database_config.md
```

### 规则 3: 向量化回测
```
✅ 必须：信号优先计算 + 仅循环信号点 + CPU模式
❌ 禁止：逐bar循环 + GPU用于策略回测

详见：../2-core-rules/vectorized_backtest_standard.md
```

### 规则 4: VnPy策略
```
✅ 必须：事件驱动实时计算 + 反向信号出场
❌ 禁止：JSON信号文件 + 固定持仓周期

详见：
- ../2-core-rules/vnpy_strategy_rules.md
- ../2-core-rules/backtest_exit_strategy.md（出场策略规则）
```

---

## 🔗 重要文档快捷方式

### 核心规则（强制遵守）
- [项目文件组织](../2-core-rules/project_structure.md)
- [数据库配置](../2-core-rules/database_config.md)
- [服务器配置](../2-core-rules/server_config.md)
- [向量化回测标准](../2-core-rules/vectorized_backtest_standard.md)
- [VnPy策略规则](../2-core-rules/vnpy_strategy_rules.md)
- [通用规则](../2-core-rules/general_rules.md)

### 完整工作流程
- [CTA策略投研9步流程](../3-workflows/cta_research_9steps.md)
- [向量化转VnPy流程](../3-workflows/vectorized_to_vnpy.md)
- [因子挖掘流程](../3-workflows/factor_discovery.md)

### 操作指南
- [向量化回测指南](../4-guides/vectorized-backtest/)
- [数据挖掘指南](../4-guides/data-mining/)
- [多周期数据指南](../4-guides/multi-timeframe/)

### 参考资料
- [常见问题FAQ](../5-references/faq.md)
- [性能基准](../5-references/performance_benchmarks.md)

---

## ⚠️ 新手常见错误

### 错误 1: 在本地执行向量化数据初始化
```
❌ 错误：本地运行 prepare_vectorized_data.py
✅ 正确：SSH到服务器后执行

原因：本地内存不足（16-32GB），向量化数据需要100GB+内存
```

### 错误 2: VnPy策略使用JSON信号文件
```
❌ 错误：策略加载预生成的信号JSON文件
✅ 正确：在on_bar中实时计算因子和信号

原因：实盘交易需要实时响应市场变化
```

### 错误 3: 向量化回测使用GPU
```
❌ 错误：策略回测使用GPU加速
✅ 正确：策略回测使用CPU（Numba JIT）

原因：数据预处理和因子计算可用GPU，但策略回测必须用CPU
```

### 错误 4: 随意创建辅助模块文件
```
❌ 错误：创建 utils.py, helpers.py 等辅助模块
✅ 正确：所有实验性代码放入 temp/ 文件夹

原因：保持项目结构清晰，便于管理
```

---

## 🚀 下一步行动

1. **阅读** [quick_start.md](quick_start.md) - 5分钟快速上手
2. **配置** [environment_setup.md](environment_setup.md) - 配置开发环境
3. **选择** 您的开发路径（VnPy策略 / 向量化回测 / 数据挖掘）
4. **执行** 相应的工作流程文档

---

**祝您开发顺利！** 🎉

如有问题，请查阅 [常见问题FAQ](../5-references/faq.md)
