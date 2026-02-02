# 多周期向量化数据使用指南

本目录包含多周期向量化数据功能的完整文档，已从原始大文档（5280行）拆分为4个部分，便于阅读和维护。

## 文档结构

### [01-concept.md](./01-concept.md) - 核心概念
- 概述与核心特点
- 强制约束（服务器执行要求）
- 多周期数据架构（列扩展方式）
- 数据对齐原则
- 标准列命名规范
- 数据准备核心函数

**推荐阅读顺序**: 第1部分（必读）

---

### [02-data-alignment.md](./02-data-alignment.md) - 数据对齐与策略模板
- 完整多周期趋势策略示例
- ZigZag信号计算（未来函数）
- BS组合信号
- 多周期指标计算实现

**推荐阅读顺序**: 第2部分（理解实现细节）

---

### [03-factor-computation.md](./03-factor-computation.md) - 因子计算库 ⭐
- DKX/DMA/AROON/SKDJ/MACD 指标定义
- **完整244列因子计算模块**（244个/周期，732列总计）
- 高级因子扩展库
- 市场形态识别与自适应因子系统
- 完整TA-Lib指标速查表

**⚠️ 此文件已自动加载** - skill启动时即可用（3084行完整实现）

**推荐阅读顺序**: 第3部分（因子开发必读）

---

### [04-examples.md](./04-examples.md) - 完整示例与最佳实践
- 配置文件示例
- 执行工作流
- 因子组合策略示例
- 因子参数优化建议
- 多周期策略设计模式
- 性能优化建议
- 常见陷阱与最佳实践
- 常见问题（FAQ）
- 调试技巧
- 因子使用总结

**推荐阅读顺序**: 第4部分（实战应用）

---

## 快速导航

**新手入门路径**:
1. [01-concept.md](./01-concept.md) - 理解核心概念和架构
2. [02-data-alignment.md](./02-data-alignment.md) - 查看完整策略示例
3. [04-examples.md](./04-examples.md) - 学习最佳实践和常见问题

**因子开发路径**:
1. [03-factor-computation.md](./03-factor-computation.md) - 学习完整因子库（244个/周期，732列总计）
2. [04-examples.md](./04-examples.md) → 因子组合策略示例
3. [04-examples.md](./04-examples.md) → 因子参数优化建议

**问题排查路径**:
1. [04-examples.md](./04-examples.md) → 常见问题（FAQ）
2. [04-examples.md](./04-examples.md) → 调试技巧
3. [04-examples.md](./04-examples.md) → 常见陷阱与最佳实践

---

## 版本信息

- **原始文档**: `oldskill/workflows/初步向量化数据功能.md`
- **原始大小**: 5280行, 191KB
- **拆分时间**: 2026-01-23
- **拆分工具**: 自动化Python脚本
- **版本**: v2.1.0

---

## 相关文档

- `../data-mining/` - 数据挖掘与因子挖掘
- `../vectorized-backtest/` - 向量化回测框架
- `../../2-configs/server_config.md` - 服务器配置
- `../../2-configs/database_config.md` - 数据库配置

---

## 注意事项

1. **执行环境**: 向量化数据初始化必须在服务器上执行（详见 01-concept.md）
2. **内存要求**: 3年数据约需60GB内存（详见 01-concept.md）
3. **ZigZag默认不初始化**: 若未明确声明使用ZigZag进行标定/训练，则不计算、不初始化ZigZag相关列，避免无效占用内存
4. **未来函数**: ZigZag信号仅用于训练，不得用于实盘（详见 02-data-alignment.md）
5. **列命名规范**: 严格遵守标准列命名（详见 01-concept.md）
