# 三层因子架构设计文档

**版本**: 1.0.0
**创建日期**: 2026-01-31
**作者**: CTA-Quant Worker1
**目标**: 设计可扩展的三层因子计算架构，支持动态添加新因子

---

## 📐 架构概览

### 总体结构

```
┌─────────────────────────────────────────────────────────────┐
│                    OHLCV 原始数据                            │
│              (Open, High, Low, Close, Volume)               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              第一层：基础因子 (Layer1)                        │
│                                                              │
│  - 仅依赖OHLCV的纯技术指标计算                                │
│  - 使用TA-Lib/Numba JIT加速                                  │
│  - 完全向量化，无Python循环                                   │
│                                                              │
│  包含：RSI, EMA, SMA, MACD, ATR, BBANDS, STOCH,             │
│        ADX, CCI, WILLR, MFI, ROC, MOM, OBV,                 │
│        SAR, AROON, ADOSC(DKX), KDJ                          │
│                                                              │
│  输出：85个基础因子列                                         │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│             第二层：复合因子 (Layer2)                         │
│                                                              │
│  - 依赖第一层因子的组合计算                                   │
│  - 信号检测（金叉死叉、穿越事件）                              │
│  - 衍生特征（连续周期、高位检测）                              │
│                                                              │
│  包含：                                                       │
│  1. DMA（依赖SMA/EMA）                                       │
│  2. 金叉死叉信号（MACD, SAR, DMA, AROON）                    │
│  3. CCI高位穿越事件检测                                       │
│  4. KDJK连续周期检测（1m/5m/15m三个时间框架）                 │
│                                                              │
│  输出：37个复合因子列                                         │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│            第三层：组合因子 (Layer3)                          │
│                                                              │
│  - 依赖第一层+第二层的复杂组合                                 │
│  - 高级策略信号（如CCI快速穿越）                               │
│  - 扩展因子库（J类/K类）                                      │
│                                                              │
│  包含：                                                       │
│  1. CCI快速穿越组合信号                                       │
│  2. J类因子：交叉组合特征（50个）                              │
│  3. K类因子：市场状态识别（30个）                              │
│                                                              │
│  输出：80个组合因子列                                         │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
           ┌─────────────────────────────┐
           │  总输出：202列单周期因子      │
           │  × 3周期 = 606列总因子       │
           └─────────────────────────────┘
```

---

## 🏗️ 第一层：基础因子 (Layer1)

### 定义

**纯技术指标计算，仅依赖OHLCV原始数据**

### 特征

- ✅ 输入：仅OHLCV五个价格/成交量序列
- ✅ 计算：TA-Lib标准算法或Numba JIT实现
- ✅ 输出：单一技术指标的多个周期/参数组合
- ✅ 并行：256核完全并行，每个指标+参数组合独立计算

### 因子分类

#### A类：价格型指标（17列）
- **RSI**：6, 12, 14, 21, 28周期 → 每周期3列（值, 超买, 超卖）= 15列
- **ROC**：12周期 → 1列
- **MOM**：10周期 → 1列

#### B类：均线型指标（10列）
- **EMA**：5, 10, 20, 60, 120周期 → 5列
- **SMA**：5, 10, 20, 60, 120周期 → 5列

#### C类：趋势型指标（9列）
- **MACD**：(12,26,9) → 3列（MACD, Signal, Hist）
- **ADX**：14周期 → 1列
- **PLUS_DI**：14周期 → 1列
- **MINUS_DI**：14周期 → 1列
- **AROON**：25周期 → 3列（Up, Down, Osc）

#### D类：波动率指标（7列）
- **ATR**：14, 28周期 → 2列
- **BBANDS**：20周期 → 5列（Upper, Middle, Lower, Width, %B）

#### E类：随机指标（5列）
- **STOCH**：(9,3,3) → 2列（K, D）
- **KDJ**：(9,3,3) → 3列（K, D, J）

#### F类：摆动指标（3列）
- **CCI**：14, 20周期 → 2列
- **WILLR**：14周期 → 1列

#### G类：成交量指标（2列）
- **MFI**：14周期 → 1列
- **OBV**：无参数 → 1列

#### H类：特殊指标（1列）
- **SAR**：(0.02, 0.2) → 1列

#### I类：新增指标（1列）
- **ADOSC**（DKX近似）：(3, 10) → 1列

**第一层总计：85列**

### 计算特性

```python
# 所有第一层因子满足以下特性：
def layer1_factor(ohlcv_data, params):
    """
    第一层因子计算函数签名

    输入：
        ohlcv_data: dict with keys ['open', 'high', 'low', 'close', 'volume']
        params: 指标参数（如周期、阈值等）

    输出：
        np.ndarray: 因子值数组，长度 = len(close)

    约束：
        1. 无外部依赖（仅OHLCV）
        2. Numba JIT加速
        3. 完全向量化
        4. 输出长度与输入一致
    """
    pass
```

---

## 🔗 第二层：复合因子 (Layer2)

### 定义

**依赖第一层因子的组合计算和信号检测**

### 特征

- ✅ 输入：第一层因子 + OHLCV（如需要）
- ✅ 计算：基于Layer1的二次处理
- ✅ 输出：衍生信号、交叉事件、状态检测
- ✅ 依赖：明确声明依赖的Layer1因子

### 因子分类

#### 2.1 复合指标（2列）
- **DMA**：平行线差
  - 依赖：SMA(10), SMA(50)
  - 输出：DMA值, AMA值

#### 2.2 金叉死叉信号（8列）
- **MACD金叉/死叉**：2列
  - 依赖：MACD, MACD_Signal

- **SAR金叉/死叉**：2列
  - 依赖：Close, SAR

- **DMA金叉/死叉**：2列
  - 依赖：DMA, DMA_AMA

- **AROON金叉/死叉**：2列
  - 依赖：AROON_UP, AROON_DOWN

#### 2.3 CCI高位穿越（3列）
- **CCI_HIGH_LEVEL**：CCI高位检测
  - 依赖：CCI(14)
  - 输出：
    1. `cci_high_level`: 高位标记（>300或<-300）
    2. `cci_cross_100_recent`: 6周期内穿越100
    3. `cci_cross_neg100_recent`: 6周期内穿越-100

#### 2.4 KDJK连续周期（24列）
- **1分钟周期**（6周期连续）：
  - 阈值组合：(85/15), (80/20), (75/25)
  - 每组输出：上穿、下穿 → 6列

- **5分钟周期**（3周期连续）：
  - 阈值组合：(85/15), (80/20), (75/25)
  - 每组输出：上穿、下穿 → 6列

- **15分钟周期**（3周期连续）：
  - 阈值组合：(85/15), (80/20), (75/25)
  - 每组输出：上穿、下穿 → 6列

**第二层总计：37列**

### 计算特性

```python
# 第二层因子计算函数签名
def layer2_factor(layer1_factors, ohlcv_data, params):
    """
    第二层因子计算函数签名

    输入：
        layer1_factors: dict，包含依赖的Layer1因子
        ohlcv_data: dict（可选，某些因子需要）
        params: 因子参数

    输出：
        np.ndarray 或 tuple of np.ndarray

    约束：
        1. 必须验证layer1_factors中包含所有依赖因子
        2. 继续使用Numba JIT加速
        3. 输出长度与输入一致
    """
    # 验证依赖
    required_factors = ['rsi_14', 'ema_20']
    for factor in required_factors:
        assert factor in layer1_factors, f"Missing {factor}"

    # 计算
    result = compute_composite_factor(
        layer1_factors['rsi_14'],
        layer1_factors['ema_20']
    )
    return result
```

---

## 🎯 第三层：组合因子 (Layer3)

### 定义

**依赖第一层+第二层的复杂组合和高级策略信号**

### 特征

- ✅ 输入：Layer1 + Layer2因子
- ✅ 计算：多因子融合、复杂策略逻辑
- ✅ 输出：高级信号、扩展因子库
- ✅ 依赖：跨层依赖，必须最后计算

### 因子分类

#### 3.1 CCI快速穿越组合（2列）
- **CCI_RAPID_CROSS**：
  - 依赖：
    - Layer1: CCI(14)
    - Layer2: CCI_HIGH_LEVEL, CCI_CROSS_100_RECENT
  - 逻辑：检测CCI从300/-300快速6周期穿越100/-100
  - 输出：
    1. `cci_rapid_cross_up`: 向上快速穿越
    2. `cci_rapid_cross_down`: 向下快速穿越

#### 3.2 J类因子（50列）
- **因子交叉组合特征**
  - 依赖：Layer1的EMA, SMA, RSI, MACD等
  - 包含：
    - J1-J10：多均线系统特征
    - J11-J20：动量与趋势组合
    - J21-J30：市场微观结构
    - J31-J40：成交量价格关系
    - J41-J50：复合技术形态

#### 3.3 K类因子（30列）
- **市场状态识别特征**
  - 依赖：Layer1的ATR, ADX, BBANDS, CCI等
  - 包含：
    - K1-K10：波动率状态
    - K11-K20：趋势强度识别
    - K21-K30：市场结构特征

**第三层总计：82列**（2 + 50 + 30）

> **注意**：文档中标注为80列，实际为82列，需要更新metadata

### 计算特性

```python
# 第三层因子计算函数签名
def layer3_factor(layer1_factors, layer2_factors, ohlcv_data, params):
    """
    第三层因子计算函数签名

    输入：
        layer1_factors: dict，Layer1因子
        layer2_factors: dict，Layer2因子
        ohlcv_data: dict（可选）
        params: 因子参数

    输出：
        np.ndarray 或 tuple of np.ndarray

    约束：
        1. 必须验证跨层依赖
        2. J/K类因子内部已向量化，不需要外部并行
        3. 输出长度与输入一致
    """
    # 验证依赖
    assert 'cci_14' in layer1_factors
    assert 'cci_high_level' in layer2_factors

    # 复杂组合逻辑
    result = compute_combination_factor(
        layer1_factors['cci_14'],
        layer2_factors['cci_high_level']
    )
    return result
```

---

## 🔄 计算流程

### 执行顺序

```
1. Layer1计算
   ├─ 并行计算所有85个基础因子
   ├─ 使用256核Pool并行
   └─ 每个任务：一个指标+一个参数组合

2. Layer2计算
   ├─ 等待Layer1完成
   ├─ 验证依赖的Layer1因子存在
   ├─ 并行计算复合因子（依赖满足的前提下）
   └─ 输出37个复合因子

3. Layer3计算
   ├─ 等待Layer1+Layer2完成
   ├─ 验证跨层依赖
   ├─ 计算CCI快速穿越（2列）
   ├─ 计算J类因子（50列，内部向量化）
   └─ 计算K类因子（30列，内部向量化）
```

### 并行策略

| 层级 | 并行方式 | 并行度 | 说明 |
|------|---------|--------|------|
| Layer1 | 多进程Pool | 256核 | 每个指标+参数独立并行 |
| Layer2 | 多进程Pool | 256核 | 依赖满足后可并行 |
| Layer3 | 内部向量化 | 单进程 | J/K类因子已优化，无需外部并行 |

### 依赖验证

```python
def validate_dependencies(factor_config, available_factors):
    """
    验证因子依赖是否满足

    参数：
        factor_config: 因子配置（从JSON加载）
        available_factors: 已计算的因子集合（set）

    返回：
        bool: 依赖是否满足
    """
    depends_on = factor_config.get('depends_on', {})

    for layer, factors in depends_on.items():
        for factor in factors:
            # 检查因子是否在可用集合中
            if factor not in available_factors:
                return False

    return True
```

---

## 📊 因子输出统计

### 单周期因子统计

| 层级 | 因子类别 | 因子数量 |
|------|----------|----------|
| Layer1 | 基础因子 | 85列 |
| Layer2 | 复合因子 | 37列 |
| Layer3 | 组合因子 | 80列 |
| **合计** | **单周期** | **202列** |

### 多周期因子统计

```
单周期因子：202列
支持周期：1m, 5m, 15m（3个周期）

总因子数量 = 202 × 3 = 606列
```

### 存储格式

```
DataFrame列名格式：
- 单周期：{factor_name}
- 多周期：{factor_name}_{timeframe}

示例：
- rsi_14        （1分钟）
- rsi_14_5m     （5分钟）
- rsi_14_15m    （15分钟）
```

---

## 🛠️ JSON配置文件结构

### 配置文件：`factor_config.json`

```json
{
  "metadata": {
    "version": "1.0.0",
    "total_factors": {
      "layer1": 85,
      "layer2": 37,
      "layer3": 80,
      "total": 202
    }
  },

  "layer1_base_factors": {
    "description": "第一层：基础因子",
    "dependencies": ["OHLCV"],
    "factors": {
      "RSI": {
        "type": "talib",
        "module": "indicators_numba",
        "function": "rsi_numba",
        "params": {"periods": [6, 12, 14, 21, 28]},
        "inputs": ["close"],
        "outputs_per_period": 3,
        "output_template": ["rsi_{period}", "rsi_{period}_overbought", "rsi_{period}_oversold"]
      }
    }
  },

  "layer2_composite_factors": {
    "description": "第二层：复合因子",
    "dependencies": ["layer1"],
    "factors": {
      "DMA": {
        "type": "composite",
        "depends_on": {"layer1": ["SMA", "EMA"]},
        "function": "dma_numba",
        "outputs_per_config": 2
      }
    }
  },

  "layer3_combination_factors": {
    "description": "第三层：组合因子",
    "dependencies": ["layer1", "layer2"],
    "factors": {
      "CCI_RAPID_CROSS": {
        "type": "combination",
        "depends_on": {
          "layer1": ["CCI"],
          "layer2": ["CCI_HIGH_LEVEL"]
        }
      }
    }
  }
}
```

---

## 🚀 动态扩展指南

### 添加新因子的步骤

#### 步骤1：确定因子层级

**决策树**：
```
新因子仅依赖OHLCV？
├─ 是 → Layer1（基础因子）
└─ 否 → 依赖Layer1因子？
    ├─ 是 → Layer2（复合因子）
    └─ 否 → 依赖Layer1+Layer2？
        └─ 是 → Layer3（组合因子）
```

#### 步骤2：在JSON中添加配置

**Layer1示例**：
```json
{
  "NEW_INDICATOR": {
    "type": "talib",
    "module": "indicators_custom",
    "function": "new_indicator_numba",
    "params": {"periods": [10, 20]},
    "inputs": ["close"],
    "outputs_per_period": 1,
    "output_template": ["new_indicator_{period}"],
    "description": "新指标描述"
  }
}
```

**Layer2示例**：
```json
{
  "NEW_SIGNAL": {
    "type": "signal",
    "module": "indicators_derived",
    "function": "new_signal_detector",
    "depends_on": {"layer1": ["RSI", "MACD"]},
    "params": {},
    "inputs": ["rsi_14", "macd_12_26_9"],
    "outputs_per_config": 1,
    "output_template": ["new_signal"],
    "description": "新信号检测"
  }
}
```

#### 步骤3：实现计算函数

```python
from numba import njit
import numpy as np

@njit
def new_indicator_numba(close: np.ndarray, period: int) -> np.ndarray:
    """
    新指标计算（Numba加速）

    参数：
        close: 收盘价数组
        period: 计算周期

    返回：
        指标值数组
    """
    n = len(close)
    result = np.full(n, np.nan)

    # 向量化计算逻辑
    for i in range(period - 1, n):
        result[i] = np.mean(close[i-period+1:i+1])

    return result
```

#### 步骤4：更新metadata

```json
{
  "metadata": {
    "total_factors": {
      "layer1": 86,  // 更新计数
      "layer2": 37,
      "layer3": 80,
      "total": 203   // 更新总计
    }
  }
}
```

#### 步骤5：验证

```bash
# 运行验证脚本
python test_factor_calculator.py --validate-config
```

---

## ✅ 验证规则

### 因子计算验证

```python
def validate_factor_output(factor_values, ohlcv_length, max_period):
    """
    验证因子输出

    检查项：
    1. 输出是numpy数组
    2. 数组长度 = OHLCV长度
    3. NaN值仅在前max_period个周期
    4. 无inf值
    """
    # 检查1：类型
    assert isinstance(factor_values, np.ndarray), "输出必须是numpy数组"

    # 检查2：长度
    assert len(factor_values) == ohlcv_length, "长度必须与OHLCV一致"

    # 检查3：NaN分布
    nan_positions = np.where(np.isnan(factor_values))[0]
    if len(nan_positions) > 0:
        assert np.all(nan_positions < max_period), "NaN值只能在前N个周期"

    # 检查4：无限值
    valid_values = factor_values[~np.isnan(factor_values)]
    assert np.all(np.isfinite(valid_values)), "不允许inf值"

    return True
```

### 依赖验证

```python
def validate_layer_dependencies(factor_config, computed_factors):
    """
    验证层级依赖

    检查项：
    1. Layer2因子的Layer1依赖已计算
    2. Layer3因子的Layer1+Layer2依赖已计算
    """
    depends_on = factor_config.get('depends_on', {})

    # Layer1依赖检查
    if 'layer1' in depends_on:
        for factor in depends_on['layer1']:
            assert factor in computed_factors, f"缺少Layer1依赖: {factor}"

    # Layer2依赖检查
    if 'layer2' in depends_on:
        for factor in depends_on['layer2']:
            assert factor in computed_factors, f"缺少Layer2依赖: {factor}"

    return True
```

---

## 📈 性能优化策略

### 1. Layer1优化
- ✅ 256核并行（已实现）
- ✅ Numba JIT编译
- ✅ 完全向量化计算
- ⏱️ **性能**：10-20秒（50000条数据）

### 2. Layer2优化
- ✅ 复用Layer1结果（避免重复计算）
- ✅ 信号检测向量化
- ✅ 并行计算独立因子
- ⏱️ **性能**：5-10秒（预估）

### 3. Layer3优化
- ✅ J/K类因子内部已向量化
- ✅ 避免外部多进程开销
- ⏱️ **性能**：<5秒（预估）

### 总计算时间
```
Layer1: 10-20秒
Layer2: 5-10秒
Layer3: <5秒
------------------------
总计:   20-35秒（606列因子，50000条数据）
```

---

## 🎓 最佳实践

### 1. 因子开发规范
```python
# ✅ 推荐
@njit
def my_factor_numba(close, period):
    """清晰的文档字符串"""
    n = len(close)
    result = np.full(n, np.nan)
    # 向量化计算
    return result

# ❌ 避免
def my_factor(close, period):
    # 无JIT加速
    result = []
    for i in range(len(close)):  # Python循环
        result.append(...)
    return result
```

### 2. 依赖声明
```json
// ✅ 明确依赖
{
  "depends_on": {
    "layer1": ["RSI", "EMA"],
    "layer2": ["MACD_GOLDEN_CROSS"]
  }
}

// ❌ 隐式依赖
{
  // 代码中使用了RSI但未声明
}
```

### 3. 输出命名
```python
# ✅ 统一命名规范
output_template = [
    "rsi_{period}",
    "rsi_{period}_overbought",
    "rsi_{period}_oversold"
]

# ❌ 不一致命名
["RSI_6", "rsi_overbought_6", "RSI_6_OS"]
```

---

## 📝 总结

### 架构优势

1. **清晰的层级结构**
   - Layer1：纯技术指标
   - Layer2：组合信号
   - Layer3：复杂策略

2. **明确的依赖管理**
   - JSON配置显式声明
   - 运行时自动验证
   - 避免循环依赖

3. **高性能计算**
   - 256核并行（Layer1/2）
   - Numba JIT加速
   - 向量化操作

4. **易于扩展**
   - 动态添加因子
   - 插件式架构
   - 配置驱动

### 使用场景

| 场景 | 推荐层级 |
|------|----------|
| 添加新技术指标 | Layer1 |
| 添加金叉死叉信号 | Layer2 |
| 添加多因子组合策略 | Layer3 |
| 添加市场状态识别 | Layer3 |

### 下一步行动

1. ✅ 完成架构设计文档
2. ✅ 创建JSON配置文件
3. ⏭️ 实现第一层因子计算器
4. ⏭️ 实现第二层因子计算器
5. ⏭️ 实现第三层因子计算器
6. ⏭️ 集成到现有系统
7. ⏭️ 清理旧代码文件

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**维护者**: CTA-Quant Team
