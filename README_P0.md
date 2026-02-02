# CTA量化交易因子系统 v2.0

**版本**: v2.0.1 (2026-02-02)


**P0优先因子 + 三层架构**

[![Status](https://img.shields.io/badge/status-production-brightgreen)]()
[![Version](https://img.shields.io/badge/version-v2.0-blue)]()
[![Factors](https://img.shields.io/badge/factors-684-orange)]()
[![Updated](https://img.shields.io/badge/updated-2026--01--31-yellow)]()

---

## 📊 系统概览

**684列多周期因子系统** (230列 × 3周期)

```
三层架构 + P0优先因子
├─ Layer1: 基础因子（77列）- SMA, EMA, MACD, RSI, KDJ等
├─ Layer2: 复合因子（37列）- DMA组合, 趋势强度等
├─ Layer3: 组合因子（116列）
│   ├─ CCI快速穿越（2列）
│   ├─ J类因子交叉（50列）
│   ├─ K类市场状态（30列）
│   └─ P0优先因子（32列）⭐ 新增
└─ 多周期输出: 1m/5m/15m
```

---

## 🌟 P0优先因子

**32个高优先级技术指标**，经过IC/IR验证

### Top 10 最有效因子

| 排名 | 因子 | IC | 评级 |
|------|------|-----|------|
| 1 | p5_kdj_death_cross_high_1m | 0.0924 | ⭐⭐⭐⭐⭐ |
| 2 | p5_kdj_death_cross_1m | 0.0735 | ⭐⭐⭐⭐⭐ |
| 3 | p5_kdj_golden_cross_15m | 0.0436 | ⭐⭐⭐⭐ |
| 4 | p8_bullish_consensus_5m | 0.0402 | ⭐⭐⭐⭐ |
| 5 | p8_signal_strength_5m | 0.0392 | ⭐⭐⭐⭐ |

**完整列表**: 见 [P0_FACTOR_SUMMARY.md](P0_FACTOR_SUMMARY.md)

### IC/IR验证结果

- **10分钟周期**: IR=0.122（最佳）
- **1分钟周期**: IR=0.105
- **正IC占比**: 52.5-54.5%

---

## 🚀 快速开始

### 安装依赖

```bash
pip install numpy pandas numba sqlalchemy pymysql
```

### 基础使用

```python
import sys
sys.path.insert(0, '/path/to/numba-256cores')

from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd

# 准备数据
df = pd.read_csv('data.csv')  # datetime, open, high, low, close, volume

# 计算因子（单周期228列）
factors = calculate_all_factors_3layer(
    df,
    n_jobs=1,
    multiperiod=False,
    warmup_periods=100
)

# 计算因子（多周期684列）
factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,           # 服务器256核
    multiperiod=True,
    warmup_periods=100
)

# 提取P0因子
p0_factors = factors[[c for c in factors.columns if c.startswith('p')]]
```

**详细示例**: 见 [QUICK_REFERENCE.md](QUICK_REFERENCE.md)

---

## 📈 性能指标

### 计算性能

| 环境 | 核心数 | 数据量 | 多周期耗时 | 吞吐量 |
|------|--------|--------|-----------|--------|
| 本地 | 1 | 1,000 | ~3秒 | ~300行/秒 |
| 服务器 | 256 | 15,000 | 15.7秒 | 931行/秒 |
| 服务器 | 256 | 50,000 | 35.6秒 | 1,402行/秒 |

### 因子有效性

- **最佳周期**: 10分钟（IR=0.122）
- **最优类别**: P5-KDJ金叉死叉、P8-信号组合
- **数据质量**: NaN<0.1%, Inf=0

---

## 📁 项目结构

```
cta-quant/
├─ 5-templates/numba-256cores/        # 核心代码
│   ├─ factors_3layer_main.py         # 主控制器
│   ├─ layer1_base_calculator.py      # Layer1（77列）
│   ├─ layer2_composite_calculator.py # Layer2（37列）
│   ├─ layer3_combination_calculator.py # Layer3（116列）
│   ├─ layer3_p0_calculator.py        # P0因子（34列）⭐
│   ├─ indicators_new.py              # 技术指标库
│   ├─ indicators_derived.py          # 衍生指标
│   ├─ multiperiod_calculator.py      # 多周期计算
│   └─ factor_config.json             # 因子配置
│
├─ swarm_output/                      # 验证输出
│   ├─ P0_INTEGRATION_COMPLETE.md     # 集成报告
│   ├─ SERVER_DEPLOY_P0_COMPLETE.md   # 部署报告
│   ├─ P0_VALIDATION_COMPLETE.md      # 验证报告
│   ├─ p0_ic_analysis.csv             # IC数据
│   └─ validate_p0_factors.py         # 验证脚本
│
├─ P0_FACTOR_SUMMARY.md               # 完整文档⭐
├─ FILE_DIRECTORY_STRUCTURE.md        # 目录结构
├─ QUICK_REFERENCE.md                 # 快速参考
└─ README_P0.md                       # 本文件
```

**完整目录**: 见 [FILE_DIRECTORY_STRUCTURE.md](FILE_DIRECTORY_STRUCTURE.md)

---

## 🎯 推荐使用

### 1. 使用Top 10因子

```python
top10 = [
    'p5_kdj_death_cross_high_1m',
    'p5_kdj_death_cross_1m',
    'p5_kdj_golden_cross_15m',
    'p8_bullish_consensus_5m',
    'p8_signal_strength_5m',
    'p2_macd_divergence_high_1m',
    'p4_skdj_k_oversold_1m',
    'p8_bearish_consensus_1m',
    'p5_kdj_golden_cross_5m',
    'p6_cci_extreme_high_5m'
]

# 提取Top 10
top10_factors = factors[top10]

# 构建信号
signal = top10_factors.sum(axis=1) / len(top10)
```

### 2. 多周期组合

```python
# 1m: P5死叉（做空）
signal_1m = factors['p5_kdj_death_cross_high_1m']

# 5m: P8共振（做多/做空）
signal_5m = factors['p8_bullish_consensus_5m']

# 15m: P5金叉（做多）
signal_15m = factors['p5_kdj_golden_cross_15m']

# 组合策略
combined = (signal_1m * 0.5 + signal_5m * 0.3 + signal_15m * 0.2)
```

### 3. IC加权

```python
# 按IC值加权
weights = {
    'p5_kdj_death_cross_high_1m': 0.0924,
    'p5_kdj_death_cross_1m': 0.0735,
    # ...
}

weighted_signal = sum(
    factors[col] * weights[col]
    for col in weights
)
```

---

## 📚 文档

| 文档 | 说明 |
|------|------|
| [P0_FACTOR_SUMMARY.md](P0_FACTOR_SUMMARY.md) | P0因子完整总结（1500行）⭐ |
| [FILE_DIRECTORY_STRUCTURE.md](FILE_DIRECTORY_STRUCTURE.md) | 完整目录结构 |
| [QUICK_REFERENCE.md](QUICK_REFERENCE.md) | 快速参考指南 |
| [P0_VALIDATION_COMPLETE.md](swarm_output/P0_VALIDATION_COMPLETE.md) | IC/IR验证报告 |
| [BACKTEST_CONSISTENCY_REPORT.md](5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md) | 回测一致性验证 ⭐新增 |

---

## 🔧 回测框架

### 验证状态

✅ **向量化回测与VnPy事件驱动100%一致**

- 验证数据量: 6,560个bar
- 验证方式: 逐bar完整对比
- 一致性: 所有指标差异为0.00
- 验证时间: 2026-02-02

### 推荐回测脚本

**run_backtest_vectorized_detailed_v2.py** ✅推荐
- 功能: 向量化回测（完全符合VnPy逻辑）
- 性能: 0.02秒完成6,560个bar
- 速度: 比VnPy事件驱动快**14.5倍**
- 验证: ✅ 100%一致性通过

**run_backtest_vnpy_eventdriven_detailed.py**
- 功能: VnPy风格事件驱动回测
- 性能: 0.29秒完成6,560个bar
- 用途: VnPy实盘策略开发参考

### Pending Signal机制

所有回测脚本均实现pending_signal机制：

```
Bar N: 出现信号 → 设置pending_signal
Bar N+1: 执行pending_signal → 使用Bar N+1的开盘价
```

**为什么需要**:
- 避免未来函数（look-ahead bias）
- 符合实际交易执行逻辑
- 信号在当前bar生成，执行在下一bar开盘

**详细验证**: 见 [回测一致性验证报告](5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md)

---

## 🔧 技术栈

- **语言**: Python 3.x
- **加速**: Numba JIT编译
- **并行**: multiprocessing (256核)
- **数据库**: MySQL (vnpy)
- **配置**: JSON驱动

---

## 📊 验证数据

### 本地测试

- ✅ 单周期: 230列
- ✅ 多周期: 690列
- ✅ P0因子: 99列（33×3）
- ✅ NaN比例: 1.02%

### 服务器测试（256核）

- ✅ 性能测试: 35.59秒（50,000条）
- ✅ IC/IR验证: 15.72秒（14,734条）
- ✅ 数据质量: NaN 0.02%, Inf 0
- ✅ Top 10因子: IC=0.0924

---

## 🚀 部署

### 本地部署

```bash
cd C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores
python test_script.py
```

### 服务器部署

```bash
ssh fg00-server
cd /home/mingrui/research/cta-quant/5-templates/numba-256cores
python3 validate_p0_factors.py
```

**服务器信息**:
- 地址: fg00-server (ip1.e0123.cn:1122)
- 用户: mingrui
- CPU: 256核

---

## 📝 更新日志

### v2.0 (2026-01-31) ⭐ 当前版本

**新增**:
- ✅ P0优先因子系统（32个因子）
- ✅ layer3_p0_calculator.py（620行）
- ✅ 684列多周期因子
- ✅ IC/IR验证分析
- ✅ Top 10因子识别

**优化**:
- ✅ 256核性能测试通过
- ✅ NaN比例降至0.02%
- ✅ 完整文档系统

### v1.0 (2026-01-26)

**初始版本**:
- ✅ 三层因子架构
- ✅ 196列单周期，588列多周期
- ✅ 256核服务器验证

---

## 🎯 下一步

### 建议执行（高优先级）⭐⭐⭐⭐⭐

1. **VnPy策略开发**
   - 使用Top 10因子
   - 多周期组合策略
   - 模拟盘测试

2. **完整回测**
   - 对比588列vs684列
   - 验证P0因子效果
   - 优化参数

3. **实盘准备**
   - 风险控制设置
   - 小仓位测试
   - 逐步加仓

---

## 🤝 贡献

**开发者**: Claude Code + User
**维护**: 持续更新
**反馈**: 欢迎提交Issue

---

## 📞 联系方式

**项目路径**:
- 本地: `C:\Users\Administrator\.claude\skills\cta-quant`
- 服务器: `/home/mingrui/research/cta-quant`

**文档更新**: 2026-02-02
**版本**: v2.1
**状态**: ✅ 生产就绪（回测框架已验证）

---

## ⚖️ 免责声明

本项目仅供学习和研究使用。量化交易存在风险，实盘前请充分测试。作者不对任何交易损失负责。

---

**© 2026 CTA-Quant Project | v2.0 | P0 Priority Factors**
