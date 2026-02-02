---
name: cta-quant
description: CTA量化交易因子库 - 690列因子(230×3周期)，含P0优先因子（34个），ConfigManager配置管理
---

# CTA量化交易因子库 Skill

**版本**: v2.0.1 (2026-02-02)


**版本**: v2.0.1
**因子库规模**: 690列（230列×3周期）
**架构**: 三层因子架构
**状态**: 生产就绪

---

## 因子库架构

### 三层因子结构

**Layer1: 基础因子（77列）**
- 仅依赖OHLCV的纯技术指标
- 包括：RSI、EMA、SMA、MACD、BBANDS等
- Numba JIT加速，256核并行计算

**Layer2: 复合因子（37列）**
- 依赖Layer1的组合计算
- 包括：DMA、金叉死叉、CCI高位穿越、KDJK连续周期检测
- 向量化计算，高效执行

**Layer3: 组合因子（116列）**
- 依赖Layer1+Layer2的高级组合
- CCI快速穿越组合：2列
- J类因子交叉组合：50列
- K类市场状态识别：30列
- **P0优先因子：34列**（含P10-P11强制信号组合）

### 因子数量统计

- 单周期因子：**230列**（77+37+116）
- 多周期因子：**690列**（230×3，覆盖1m/5m/15m）

---

## P0优先因子（34个）

### P1-P9: 基础P0因子（34个）
- **P1: DMA趋势因子**（4个）- DMA差值和斜率
- **P2: MACD背离因子**（4个）- MACD柱状图背离检测
- **P3: DKX趋势因子**（3个）- DIF-K交叉信号
- **P4: sKDJ极值因子**（4个）- 慢速KDJ超买超卖
- **P5: KDJ金叉死叉因子**（4个）- KDJ金叉死叉检测
- **P6: CCI极值因子**（4个）- CCI超买超卖
- **P7: SAR转向因子**（4个）- SAR趋势转向
- **P8: 信号组合因子**（5个）- 多因子共振

### P10-P11: 强制信号组合（2个）⭐ v2.0.1新增
- **P10: 做多信号组合** = DKX金叉 AND sKDJ的K>80
- **P11: 做空信号组合** = DKX死叉 AND sKDJ的K<20

---

## 快速使用

### 计算单周期因子（230列）
```python
from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd

# 准备1分钟K线数据
df_1m = pd.read_csv('data.csv')  # 需包含：datetime, open, high, low, close, volume

# 计算单周期因子
factors = calculate_all_factors_3layer(
    df_1m,
    n_jobs=256,           # 256核并行
    multiperiod=False,    # 单周期
    warmup_periods=100    # 去掉前100行预热数据
)

print(f"因子数量: {factors.shape[1]}")  # 输出: 230
```

### 计算多周期因子（690列）
```python
# 计算1m/5m/15m三周期因子
factors_multi = calculate_all_factors_3layer(
    df_1m,
    n_jobs=256,
    multiperiod=True,     # 多周期
    warmup_periods=100
)

print(f"因子数量: {factors_multi.shape[1]}")  # 输出: 690
```

### 选择性计算（优化性能）
```python
# 只计算SC00最优20因子
selected_indices = [2,13,16,45,48,49,58,62,69,73,76,81,119,238,280,398,543,546,553,645]

factors_selected = calculate_all_factors_3layer(
    df_1m,
    n_jobs=256,
    multiperiod=True,
    selected_factor_indices=selected_indices  # 只计算选中的因子
)

print(f"因子数量: {factors_selected.shape[1]}")  # 输出: 20 (单周期) 或 60 (多周期)
```

### 提取P0因子（102列，多周期）
```python
# 提取所有P0因子
p0_factors = factors_multi[[c for c in factors_multi.columns if c.startswith('p')]]

print(f"P0因子数量: {p0_factors.shape[1]}")  # 输出: 102 (34×3周期)
```

---

## ConfigManager 配置管理

```python
from config_manager import ConfigManager

# 加载配置（单例模式）
config = ConfigManager.get_instance()
config.load('factor_config.json')

# 获取各层配置
layer1_config = config.get_layer1_config()  # 77列配置
layer2_config = config.get_layer2_config()  # 37列配置
layer3_config = config.get_layer3_config()  # 116列配置
```

---

## 数据加载

### 从MySQL加载
```python
from sqlalchemy import create_engine
import pandas as pd

engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')
df = pd.read_sql("""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='FG00' AND `interval`='1m'
    ORDER BY datetime
""", engine)
```

### 从CSV加载
```python
import pandas as pd

df = pd.read_csv('data.csv')
# 需包含列：datetime, open, high, low, close, volume
```

---

## 性能指标

| 指标 | 性能 |
|------|------|
| **单周期计算** | ~13秒（230列，500条数据，8核） |
| **多周期计算** | ~34秒（690列，500条数据，8核） |
| **计算速度** | ~20列/秒 |
| **256核性能** | ~0.5秒（230列，50000条数据） |
| **内存占用** | ~500MB（50000条×690列） |

### 256核性能基准

| 数据量 | 单周期(230列) | 多周期(690列) |
|--------|--------------|--------------|
| 15,000 | ~8.5秒 | ~12.1秒 |
| 50,000 | ~23秒 | ~35秒 |

---

## 文件结构

```
5-templates/numba-256cores/
├── factors_3layer_main.py           # 主入口（690列）
├── layer1_base_calculator.py        # Layer1（77列）
├── layer2_composite_calculator.py   # Layer2（37列）
├── layer3_combination_calculator.py # Layer3（116列）
├── layer3_p0_calculator.py          # P0因子（34列）⭐
├── factor_config.json               # 因子配置
├── config_manager.py                # 配置管理器
├── indicators_numba.py              # Numba指标库
├── indicators_new.py                # 新增指标
├── indicators_derived.py            # 派生指标
└── indicators_numba_extended.py     # J/K类因子
```

---

## Top 10 P0因子（按IC排序）

| 因子 | IC | 用法 |
|------|-----|------|
| p5_kdj_death_cross_high_1m | 0.0924 | 高位死叉做空 |
| p5_kdj_death_cross_1m | 0.0735 | 死叉做空 |
| p5_kdj_golden_cross_15m | 0.0436 | 金叉做多 |
| p8_bullish_consensus_5m | 0.0402 | 多头共振 |
| p8_signal_strength_5m | 0.0392 | 信号强度 |
| **p10_强制做多信号_1m** | **新增** | **DKX金叉+sKDJ高位** |
| **p11_强制做空信号_1m** | **新增** | **DKX死叉+sKDJ低位** |

---

## 路径配置

### 本地环境
```python
import sys
sys.path.insert(0, 'C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
from factors_3layer_main import calculate_all_factors_3layer
```

### 服务器环境
```python
import sys
sys.path.insert(0, '/home/mingrui/research/cta-quant/5-templates/numba-256cores')
from factors_3layer_main import calculate_all_factors_3layer
```

### SSH连接
```bash
ssh fg00-server  # 别名配置在 ~/.ssh/config
# 实际连接: ssh -p 1122 mingrui@ip1.e0123.cn
```

---

## 验证状态

- ✅ 因子计算100%一致性（向量化 vs VnPy事件驱动）
- ✅ 回测100%一致性（向量化 vs VnPy事件驱动）
- ✅ P10-P11强制信号组合已实现
- ✅ 690列因子库验证通过
- ✅ 生产就绪

---

## 核心模块功能

| 模块 | 功能 | 输出列数 |
|------|------|---------|
| `factors_3layer_main.py` | 主入口，整合三层计算 | 230/690列 |
| `config_manager.py` | 配置管理器（单例模式） | - |
| `layer1_base_calculator.py` | 基础技术指标 | 77列 |
| `layer2_composite_calculator.py` | 复合因子 | 37列 |
| `layer3_combination_calculator.py` | 组合因子+P0因子 | 116列 |
| `layer3_p0_calculator.py` | P0优先因子（含P10-P11） | 34列 |
| `indicators_numba.py` | Numba加速指标库 | - |
| `indicators_numba_extended.py` | J/K类扩展因子 | - |

---

## 关键数据总结

- **因子总数**: 690列（230×3周期）
- **P0因子**: 102列（34×3周期）
- **单周期**: 230列（1m基准）
- **多周期**: 1m/5m/15m
- **最佳IC**: 0.0924（p5_kdj_death_cross_high_1m）
- **最佳周期**: 10分钟（IR=0.122）

---

## 版本历史

- **v2.0.1** (2026-02-02): 新增P10-P11强制信号组合，690列因子库
- **v2.0.0** (2026-01-31): 三层架构重构，684列因子库
- **v1.0.0**: 初始版本，732列因子库（已废弃）

---

## 下一步建议

1. **回测验证**: 使用690列因子库进行完整回测
2. **P10-P11测试**: 验证强制信号组合的有效性
3. **选择性计算**: 根据IC排序选择Top 20-50因子优化计算
4. **实盘部署**: 使用VnPy集成因子库进行实盘交易

---

**维护者**: Claude Code + User
**更新日期**: 2026-02-02
