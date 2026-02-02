# 向量化回测开发指南

## 目录导航

本目录包含向量化回测开发的完整指南，已从原始的大型文档（34KB, 1206行）拆分为5个独立模块，便于查阅和使用。

---

## 📚 文档列表

### [01-data-loading.md](./01-data-loading.md) - 数据加载和环境准备
**内容概要**:
- 环境准备和依赖安装
- 数据库连接配置
- 1分钟K线数据加载
- 数据清洗和质量检查
- 多周期数据准备（列扩展方式）

**适用场景**: 向量化回测数据准备阶段

**关键函数**:
- `load_1m_kline_data()` - 加载1分钟K线数据
- `clean_kline_data()` - 数据清洗
- `prepare_multi_period_data()` - 多周期数据准备

---

### [02-signal-generation.md](./02-signal-generation.md) - 信号生成方法
**内容概要**:
- **因子计算** → 详见 `4-guides/multi-timeframe/03-factor-computation.md`（732列因子库）
- 因子数据清洗
- 单因子信号生成
- 多因子组合信号
- 因子标准化方法

**适用场景**: 向量化回测信号生成阶段

**关键函数**:
- `calculate_all_factors()` - 计算所有因子
- `clean_factors()` - 因子清洗
- `generate_signals()` - 生成交易信号

---

### [03-backtest-engine.md](./03-backtest-engine.md) - 回测引擎核心逻辑
**内容概要**:
- Numba JIT加速回测
- 入场时序规则（信号在bar[i]产生 → bar[i+1]开盘入场）
- 出场逻辑（反向信号/信号消失出场）
- 交易成本计算
- 性能统计指标

**适用场景**: 向量化回测引擎实现

**关键函数**:
- `vectorized_backtest()` - 基础回测引擎
- `backtest_with_trades()` - 增强回测引擎
- `calculate_metrics()` - 性能指标计算

---

### [04-optimization.md](./04-optimization.md) - 参数优化方法 ⭐
**内容概要**:
- 优化目标选择
- 参数空间定义
- 遗传算法优化
- **🔥 CPU并行优化** → 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）

**性能提升**: CPU 30%→100% | 8,000-12,000个体/秒 | 10-30倍加速

---

### [05-best-practices.md](./05-best-practices.md) - 最佳实践和调试技巧
**内容概要**:
- 代码组织和命名规范
- 性能优化方法
- 常见错误排查（数据不一致、时序错误、因子误差、内存不足）
- 调试技巧（小样本调试、单元测试、对比验证）
- 常见问题FAQ（10个常见问题及解决方案）

**适用场景**: 开发过程中的问题排查和性能优化

---

## 🚀 快速开始

### 第一次使用

如果你是第一次使用向量化回测，建议按以下顺序阅读：

1. **[01-data-loading.md](./01-data-loading.md)** - 了解数据准备流程
2. **[02-signal-generation.md](./02-signal-generation.md)** - 学习信号生成方法
3. **[03-backtest-engine.md](./03-backtest-engine.md)** - 理解回测引擎核心逻辑
4. **[05-best-practices.md](./05-best-practices.md)** - 掌握最佳实践和调试技巧

### 已有经验

如果你已经熟悉向量化回测，可以直接查阅：

- **参数优化**: 查看 [04-optimization.md](./04-optimization.md)
- **问题排查**: 查看 [05-best-practices.md](./05-best-practices.md) 的常见错误排查章节
- **性能优化**: 查看 [05-best-practices.md](./05-best-practices.md) 的性能优化章节

---

## 📖 完整开发流程

完整的向量化回测开发流程包含以下阶段：

```
阶段1: 数据准备 (01-data-loading.md)
  ↓
阶段2: 信号生成 (02-signal-generation.md)
  ↓
阶段3: 向量化回测 (03-backtest-engine.md)
  ↓
阶段4: 参数优化 (04-optimization.md)
  ↓
阶段5: VnPy策略生成（见 vnpy_strategy_rules.md）
```

---

## 🔗 相关文档

### 必读文档

- **`vectorized_backtest_standard.md`** - 向量化回测标准规则（强制约束）
- **`backtest_exit_strategy.md`** - 信号驱动出场规则（强制约束）
- **`database_config.md`** - 数据库配置规则
- **`server_config.md`** - 服务器配置信息

### 进阶文档

- **`c初步向量化数据功能.md`** - 完整因子计算列表（732列）
- **`向量化回测与VnPy一致性矫正文档.md`** - 一致性矫正案例
- **`数据挖掘工作流.md`** - 数据挖掘工作流
- **`vnpy_strategy_rules.md`** - VnPy策略开发规则

---

## ⚠️ 重要约束

### 执行环境

**必须在服务器上执行，禁止在本地执行**

- 服务器配置: 详见 `server_config.md`（256核 + 384GB内存）
- 数据库: 详见 `database_config.md`

### 出场规则

**禁止止损止盈，只能使用信号驱动出场**

- 反向信号出场
- 信号消失出场
- 详见 `backtest_exit_strategy.md`

### 时序规则

**严格遵守Pending Signal机制** ⭐

**执行逻辑**:
```
Bar N: 出现信号 → 设置pending_signal
Bar N+1: 执行pending_signal → 使用Bar N+1的开盘价
```

**为什么需要Pending Signal**:
- 避免未来函数（look-ahead bias）
- 符合实际交易执行逻辑：信号在当前bar产生，执行在下一bar开盘
- 与VnPy事件驱动回测100%一致

**验证报告**:
- [回测一致性验证](../../5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md)
- 验证结果: ✅ 100%一致（差异=0.00）

**时序规则详细说明**:
- 入场: 信号在bar[i]产生 → 设置pending_signal → bar[i+1]开盘价入场
- 出场: 信号在bar[i]产生 → bar[i]收盘价出场
- 详见 `vectorized_backtest_standard.md`

---

## 📊 性能基准

**基于256核+384GB服务器**:

- 因子计算（732列，70万行）: ~25秒
- 向量化回测（6,560 bar）: 0.02秒（Numba加速） ⭐验证通过
- VnPy事件驱动回测（6,560 bar）: 0.29秒
- 性能优势: 向量化方法快约14.5倍
- 并行计算（256品种）: 总耗时 ≈ 单个品种耗时

**性能验证报告**: 详见 [BACKTEST_CONSISTENCY_REPORT.md](../../5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md)

---

## 🆘 获取帮助

### 遇到问题？

1. 首先查看 **[05-best-practices.md](./05-best-practices.md)** 的常见问题FAQ
2. 检查 **[05-best-practices.md](./05-best-practices.md)** 的常见错误排查章节
3. 参考 **`向量化回测与VnPy一致性矫正文档.md`** 的实际案例
4. 联系技术团队

### 常见问题快速索引

- **数据不一致**: [05-best-practices.md - 错误1](./05-best-practices.md#错误1-数据不一致)
- **信号时序错误**: [05-best-practices.md - 错误2](./05-best-practices.md#错误2-信号时序错误)
- **因子计算误差**: [05-best-practices.md - 错误3](./05-best-practices.md#错误3-因子计算误差)
- **内存不足**: [05-best-practices.md - 错误4](./05-best-practices.md#错误4-内存不足)
- **性能优化**: [05-best-practices.md - 性能优化](./05-best-practices.md#性能优化)

---

## 📝 文档维护

**拆分信息**:
- 原始文件: `向量化开发完整指南.md`
- 原始大小: 34KB, 1206行
- 拆分日期: 2026-01-23
- 拆分方案: 按开发流程拆分为5个模块

**版本历史**:
- v1.0 (2026-01-23): 初始拆分版本

---

**文档结束**
