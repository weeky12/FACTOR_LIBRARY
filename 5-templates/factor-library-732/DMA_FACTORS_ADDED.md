# DMA/MADMA因子添加说明

## 📅 更新日期
2026-01-28

## 📋 更新概述

在732列因子库基础上新增DMA/MADMA技术指标及相关因子，总因子数从804列扩展到**822列**。

---

## 🆕 新增指标

### 1. DMA (Different of Moving Average)

**定义**：
```
DMA = EMA(close, short_period) - EMA(close, long_period)
```

**默认参数**：
- short_period = 10
- long_period = 50

**函数位置**：`indicators_numpy.py:532-555`

```python
def dma_numpy(close: np.ndarray, short_period: int = 10, long_period: int = 50) -> np.ndarray:
    """计算DMA (Different of Moving Average)"""
    ema_short = ema_numpy(close, short_period)
    ema_long = ema_numpy(close, long_period)
    dma = ema_short - ema_long
    return dma
```

### 2. MADMA (Moving Average of DMA)

**定义**：
```
MADMA = EMA(DMA, madma_period)
```

**默认参数**：
- madma_period = 10

**函数位置**：`indicators_numpy.py:558-583`

```python
def madma_numpy(close: np.ndarray, dma_short: int = 10, dma_long: int = 50,
                madma_period: int = 10) -> Tuple[np.ndarray, np.ndarray]:
    """计算DMA和MADMA"""
    dma = dma_numpy(close, dma_short, dma_long)
    madma = ema_numpy(dma, madma_period)
    return dma, madma
```

---

## 📊 新增因子（J64-J67）

### J64: DMA多空判断（对称）

**因子名**：
- `dma_long_flag_{suffix}` - 做多信号（DMA > MADMA）
- `dma_short_flag_{suffix}` - 做空信号（DMA < MADMA）

**计算逻辑**：
```python
factors[f'dma_long_flag_{suffix}'] = (dma > madma).astype(float)
factors[f'dma_short_flag_{suffix}'] = (dma < madma).astype(float)
```

**交易含义**：
- DMA > MADMA：短期动能强于长期，看涨信号
- DMA < MADMA：短期动能弱于长期，看跌信号

---

### J65: DMA金叉死叉（对称）

**因子名**：
- `dma_golden_cross_{suffix}` - 金叉信号（DMA上穿MADMA）
- `dma_death_cross_{suffix}` - 死叉信号（DMA下穿MADMA）

**计算逻辑**：
```python
dma_shifted = np.roll(dma, 1)
madma_shifted = np.roll(madma, 1)

# 金叉：当前DMA>MADMA，前一bar DMA<=MADMA
factors[f'dma_golden_cross_{suffix}'] = (
    (dma > madma) & (dma_shifted <= madma_shifted)
).astype(float)

# 死叉：当前DMA<MADMA，前一bar DMA>=MADMA
factors[f'dma_death_cross_{suffix}'] = (
    (dma < madma) & (dma_shifted >= madma_shifted)
).astype(float)
```

**交易含义**：
- 金叉：短期动能由弱转强，买入信号
- 死叉：短期动能由强转弱，卖出信号

---

### J66: DMA强度

**因子名**：
- `dma_strength_{suffix}`

**计算逻辑**：
```python
factors[f'dma_strength_{suffix}'] = (dma - madma) / (np.abs(madma) + 1e-10)
```

**交易含义**：
- 数值表示DMA相对MADMA的偏离强度
- 正值越大：多头动能越强
- 负值越大：空头动能越强

---

### J67: DMA价格一致性

**因子名**：
- `dma_price_consistency_{suffix}`

**计算逻辑**：
```python
dma_up = dma > dma_shifted
price_up = close > np.roll(close, 1)
factors[f'dma_price_consistency_{suffix}'] = (dma_up == price_up).astype(float)
```

**交易含义**：
- 1.0：DMA方向与价格方向一致（趋势确认）
- 0.0：DMA方向与价格方向背离（趋势减弱）

---

## 📈 因子统计

### 单周期因子数

| 因子编号 | 因子名称 | 因子数量 |
|---------|---------|---------|
| J64 | DMA多空判断 | 2个（long/short对称） |
| J65 | DMA金叉死叉 | 2个（golden/death对称） |
| J66 | DMA强度 | 1个 |
| J67 | DMA价格一致性 | 1个 |
| **小计** | | **6个** |

### 三周期总计

| 周期 | 因子数量 |
|-----|---------|
| 1m | 6个 |
| 5m | 6个 |
| 15m | 6个 |
| **总计** | **18个** |

---

## 🔧 代码位置

### 1. 指标函数

**文件**：`indicators_numpy.py`

**位置**：
- `dma_numpy()` - 第532-555行
- `madma_numpy()` - 第558-583行

**测试代码**：第593-601行（在 `if __name__ == "__main__"` 中）

### 2. 因子计算

**文件**：`numpy_baseline.py`

**位置**：`_calculate_class_J()` 方法，第863-887行

**代码段**：
```python
# ========== J64-J67: DMA/MADMA因子（6个因子，包含多空对称） ==========
dma, madma = madma_numpy(close, dma_short=10, dma_long=50, madma_period=10)
dma_shifted = np.roll(dma, 1)
madma_shifted = np.roll(madma, 1)

# J64: DMA多空判断（对称）
factors[f'dma_long_flag_{suffix}'] = (dma > madma).astype(float)
factors[f'dma_short_flag_{suffix}'] = (dma < madma).astype(float)

# J65: DMA金叉死叉（对称）
factors[f'dma_golden_cross_{suffix}'] = ((dma > madma) & (dma_shifted <= madma_shifted)).astype(float)
factors[f'dma_death_cross_{suffix}'] = ((dma < madma) & (dma_shifted >= madma_shifted)).astype(float)

# J66: DMA强度
factors[f'dma_strength_{suffix}'] = (dma - madma) / (np.abs(madma) + 1e-10)

# J67: DMA方向一致性
dma_up = dma > dma_shifted
price_up = close > np.roll(close, 1)
factors[f'dma_price_consistency_{suffix}'] = (dma_up == price_up).astype(float)
```

### 3. 测试脚本

**文件**：`test_dma_factors.py`（新增）

**功能**：
1. 测试DMA/MADMA指标函数
2. 测试J64-J67因子计算
3. 测试完整因子计算（验证DMA集成）

**运行**：
```bash
python test_dma_factors.py
```

**预期输出**：
```
================================================================================
✅ 所有DMA因子测试通过！
================================================================================

DMA因子清单:
  J64: dma_long_flag, dma_short_flag（多空判断，对称）
  J65: dma_golden_cross, dma_death_cross（金叉死叉，对称）
  J66: dma_strength（DMA强度）
  J67: dma_price_consistency（DMA方向一致性）

总计: 6个因子/周期 × 3周期 = 18个DMA因子
```

---

## ✅ 验证结果

### 完整因子计算测试

**输入数据**：1000条K线数据（1m/5m/15m三周期）

**输出结果**：
```
总因子数: 822 列
- 原有因子: 804列（A-L类，包含KDJ/SAR/CCI扩展）
- DMA因子: 18列（6个因子 × 3周期）
```

**DMA因子验证**：
```
找到 18 个DMA相关因子
预期: 6个因子 × 3周期 = 18列
✅ DMA因子数量正确
```

---

## 🎯 使用示例

### Python代码

```python
from numpy_baseline import FactorCalculatorNumPy
import pandas as pd

# 准备数据
df_1m = pd.read_csv('data_1m.csv')
df_5m = pd.read_csv('data_5m.csv')
df_15m = pd.read_csv('data_15m.csv')

# 计算所有因子（包含DMA）
calculator = FactorCalculatorNumPy()
df_factors = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

# 查看DMA因子
dma_columns = [col for col in df_factors.columns if 'dma' in col.lower()]
print(f"DMA因子: {len(dma_columns)} 个")
print(dma_columns)

# 提取DMA因子
df_dma = df_factors[dma_columns]
print(df_dma.head())
```

### 命令行

```bash
# 计算因子（自动包含DMA）
python main.py --mode numpy --n 1000

# 验证DMA因子
python test_dma_factors.py

# 导出因子（包含DMA）
python main.py --mode numba --export factors_with_dma.csv
```

---

## 📚 理论背景

### DMA指标原理

DMA（Different of Moving Average，平行线差指标）是一种趋势跟踪指标，通过两条不同周期EMA的差值来衡量市场动能。

**优势**：
1. 平滑性好：使用EMA而非SMA，对价格变化更敏感
2. 信号清晰：金叉死叉信号明确
3. 趋势确认：通过DMA与MADMA的位置关系判断趋势强弱

**应用场景**：
- 趋势跟踪策略
- 动量策略
- 多指标组合策略

---

## 🔄 与其他指标的关系

### vs MACD

| 指标 | 公式 | 特点 |
|-----|------|-----|
| MACD | EMA(12) - EMA(26) | 标准参数，固定周期 |
| DMA | EMA(10) - EMA(50) | 可调参数，更长周期 |

**区别**：
- DMA使用更长周期（50 vs 26），更适合捕捉中长期趋势
- MACD使用标准参数，更适合短期交易

### vs MA交叉

| 策略 | 信号来源 | 特点 |
|-----|---------|-----|
| MA交叉 | MA(10) vs MA(50) | 价格直接交叉，滞后性强 |
| DMA | DMA vs MADMA | 动能差值交叉，提前性好 |

**优势**：
- DMA通过动能差值提供更早的信号
- 减少虚假信号

---

## 🚀 后续扩展建议

### 可选扩展

1. **参数优化**：
   - 测试不同周期组合（如5/20、15/60等）
   - 动态参数调整

2. **组合策略**：
   - DMA + RSI组合
   - DMA + ADX趋势强度过滤
   - DMA + 成交量确认

3. **高级因子**：
   - DMA加速度（二阶导数）
   - DMA波动率
   - DMA与价格的协整关系

---

## 📝 更新记录

| 日期 | 版本 | 更新内容 |
|-----|------|---------|
| 2026-01-28 | v1.0 | 初始版本，添加J64-J67 DMA因子 |

---

## 📧 反馈

如有问题或建议，请通过以下方式反馈：
- GitHub Issues
- Skill文档讨论区

---

**最后更新**：2026-01-28
**作者**：CTA Quant Team
**状态**：✅ 已完成并验证
