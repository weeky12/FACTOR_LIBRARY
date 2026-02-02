# 标准参数配置规范

## 版本: v1.0
## 创建日期: 2026-01-25
## 适用范围: 数据挖掘、模型训练、参数优化

---

## 📋 目录

1. [时间序列分割标准](#1-时间序列分割标准)
2. [遗传算法参数标准](#2-遗传算法参数标准)
3. [XGBoost参数标准](#3-xgboost参数标准)
4. [回测参数标准](#4-回测参数标准)
5. [使用示例](#5-使用示例)
6. [参数调优指南](#6-参数调优指南)
7. [性能基准](#7-性能基准)

---

## 1. 时间序列分割标准

### 1.1 训练/验证比例

**推荐配置**（2.5年数据，当前使用）⭐:
```python
# 时间范围: 2023-01-01 至 2025-12-31（2.5年 = 30个月）

train_end = '2025-06-30'   # 训练集: 30个月（2023-01-01 至 2025-06-30，83%）
val_end = '2025-12-31'     # 验证集: 6个月（2025-07-01 至 2025-12-31，17%）

# 比例: Train:Val = 83:17
# ⚠️ 无测试集：验证集即为最终评估
```

**备选配置**（3年数据，含测试集）:
```python
# 时间范围: 2023-01-01 至 2025-12-31（3年）

train_end = '2024-06-30'   # 训练集: 18个月（50%）
val_end = '2024-12-31'     # 验证集: 6个月（17%）
                           # 测试集: 12个月（33%）

# 比例: Train:Val:Test = 50:17:33
```

**不同数据量的推荐比例**:

| 数据时长 | Train | Val | Test | 说明 |
|---------|-------|-----|------|------|
| 1-2年 | 70% | 15% | 15% | 数据稀缺，多用于训练 |
| 2.5年（当前）⭐ | 83% | 17% | 无 | 验证集作为最终评估 |
| 3年（标准） | 50% | 17% | 33% | 平衡配置，含测试集 |
| 5年+ | 60% | 20% | 20% | 数据充足，增加验证集 |

**代码示例**:
```python
from sklearn.model_selection import TimeSeriesSplit

# 方法1: 固定分割（当前配置）⭐
train_end = '2025-06-30'
val_end = '2025-12-31'

X_train = df_features.loc[:train_end]
y_train = y.loc[:train_end]

X_val = df_features.loc[train_end:val_end]
y_val = y.loc[train_end:val_end]

# ⚠️ 无测试集，验证集作为最终评估
# X_test = df_features.loc[val_end:]  # 如需测试集可取消注释
# y_test = y.loc[val_end:]

# 方法2: Walk-Forward验证（推荐）
tscv = TimeSeriesSplit(n_splits=5)
for train_idx, val_idx in tscv.split(X):
    X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
    y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
    # 训练模型...
```

### 1.2 目标变量定义

**收益率窗口配置**:

```python
# 未来N根bar的收益率
future_bars = {
    '1m': 5,      # 1分钟K线: 未来5bar（5分钟）
    '5m': 3,      # 5分钟K线: 未来3bar（15分钟）
    '15m': 2      # 15分钟K线: 未来2bar（30分钟）
}

# 计算目标变量
y = df['close'].pct_change(future_bars['1m']).shift(-future_bars['1m'])
y = y.fillna(0)
```

---

## 2. 遗传算法参数标准

### 2.1 快速验证配置（当前使用）⭐

```python
ga_params_quick = {
    'population_size': 10000,    # 种群: 1万个个体
    'n_generations': 10,         # 代数: 10代（快速验证）
    'mutation_rate': 0.1,        # 变异率: 10%
    'crossover_rate': 0.8,       # 交叉率: 80%
    'n_processes': 256           # 服务器: 256进程
}

# 预计时间: 1-2分钟（服务器256核）
# 适用场景: 快速验证策略可行性
# 执行环境: Ubuntu服务器（256核+384GB）
# ⚠️ 注意: 10代可能未充分收敛，观察收敛曲线决定是否增加代数
```

### 2.1.1 基础配置（本地测试）

```python
ga_params_basic = {
    'population_size': 100,      # 种群: 100个个体
    'n_generations': 10,         # 代数: 10代
    'mutation_rate': 0.1,        # 变异率: 10%
    'crossover_rate': 0.8,       # 交叉率: 80%
    'n_processes': 8             # 本地: 8进程
}

# 预计时间: 2-5分钟（本地）
# 适用场景: 本地快速测试
# 执行环境: 本地Windows/Mac
```

### 2.2 标准配置（服务器256核）

```python
ga_params_standard = {
    'population_size': 10000,    # 种群: 1万个个体
    'n_generations': 100,        # 代数: 100代
    'mutation_rate': 0.1,        # 变异率: 10%
    'crossover_rate': 0.8,       # 交叉率: 80%
    'n_processes': 256           # 服务器: 256进程
}

# 预计时间: 10-20分钟（服务器）
# 适用场景: 标准参数优化流程
# 执行环境: Ubuntu服务器（256核+384GB）
# 性能要求: 500-1000个体/秒
```

### 2.3 极致优化配置（大规模搜索）

```python
ga_params_extreme = {
    'population_size': 100000,   # 种群: 10万个个体
    'n_generations': 100,        # 代数: 100代
    'mutation_rate': 0.1,        # 变异率: 10%
    'crossover_rate': 0.8,       # 交叉率: 80%
    'n_processes': 256           # 服务器: 256进程
}

# 预计时间: 2-5分钟（⚠️ 需CPU优化！）
# 适用场景: 追求极致性能，大规模参数搜索
# 执行环境: Ubuntu服务器（256核+384GB）
# 性能要求: 8000-12000个体/秒
# ⚠️ 强制要求:
#    1. @njit(nogil=True) - 释放GIL
#    2. Pool重用 - 避免重复创建进程
#    3. SharedMemory - 大数据零拷贝
# 参考: 4-guides/vectorized-backtest/04-optimization.md
```

### 2.4 参数选择指南

| 参数 | 小规模 | 中规模 | 大规模 | 说明 |
|------|-------|-------|-------|------|
| **population_size** | 100 | 10,000 | 100,000 | 越大越能跳出局部最优，但计算成本线性增加 |
| **n_generations** | 50 | 100 | 100-200 | 代数过多易过拟合，观察收敛曲线决定 |
| **mutation_rate** | 0.1-0.2 | 0.1 | 0.05-0.1 | 大种群可降低变异率，避免破坏优秀个体 |
| **crossover_rate** | 0.7-0.9 | 0.8 | 0.8-0.9 | 一般固定0.8，影响较小 |
| **n_processes** | 4-8 | 32-64 | 256 | 匹配CPU核心数，避免过度订阅 |

**参数选择决策树**:

```
是否需要快速验证（1小时内）？
├─ 是 → 基础配置（100个体×50代）
└─ 否 → 是否在服务器上运行？
        ├─ 是 → 是否需要极致性能（Sharpe>2.5）？
        │       ├─ 是 → 极致配置（10万个体×100代）+ CPU优化
        │       └─ 否 → 标准配置（1万个体×100代）
        └─ 否 → 本地不适合大规模优化，使用基础配置
```

---

## 3. XGBoost参数标准

### 3.1 快速验证配置

```python
xgb_params_fast = {
    'objective': 'reg:squarederror',
    'max_depth': 3,              # 浅层树，避免过拟合
    'learning_rate': 0.1,        # 较大学习率，快速收敛
    'n_estimators': 100,         # 较少树
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'random_state': 42,
    'n_jobs': 256                # 服务器256核
}

# 预计时间: 1-2分钟
# Sharpe预期: 1.0-1.5
# 适用场景: 快速验证因子有效性
```

### 3.2 标准配置（推荐）

```python
xgb_params_standard = {
    'objective': 'reg:squarederror',
    'max_depth': 5,              # 标准深度
    'learning_rate': 0.05,       # 标准学习率
    'n_estimators': 200,         # 标准树数量
    'subsample': 0.8,            # 行采样比例
    'colsample_bytree': 0.8,     # 列采样比例
    'reg_alpha': 1.0,            # L1正则化
    'reg_lambda': 10.0,          # L2正则化
    'random_state': 42,
    'n_jobs': 256                # 服务器256核
}

# 预计时间: 10-20分钟
# Sharpe预期: 2.0-2.5
# 适用场景: 标准生产部署配置
```

### 3.3 高级配置（极致性能）

```python
xgb_params_advanced = {
    'objective': 'reg:squarederror',
    'max_depth': 6,              # 更深的树，捕捉复杂关系
    'learning_rate': 0.03,       # 更小的学习率，精细调整
    'n_estimators': 500,         # 更多树，提升表现
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 1.0,
    'reg_lambda': 10.0,
    'random_state': 42,
    'n_jobs': 256
}

# 预计时间: 30-60分钟
# Sharpe预期: 2.5-3.0
# 适用场景: 追求极致性能
```

### 3.4 参数调优建议

| 参数 | 作用 | 调优方向 |
|------|------|---------|
| **max_depth** | 树深度 | 3→5→6（逐步增加，观察验证集性能） |
| **learning_rate** | 学习率 | 0.1→0.05→0.03（降低学习率需增加n_estimators） |
| **n_estimators** | 树数量 | 100→200→500（配合early_stopping避免过拟合） |
| **reg_alpha/lambda** | 正则化 | L1控制稀疏性，L2控制过拟合 |

**Early Stopping（推荐）**:

```python
xgb_model.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    early_stopping_rounds=20,  # 20轮无提升则停止
    verbose=10
)
```

---

## 4. 回测参数标准

### 4.1 交易成本配置

```python
backtest_params = {
    'rate': 0.0001,      # 手续费率: 万分之一（默认）
    'slippage': 2,       # 滑点: 2跳（1分钟K线）
    'capital': 1000000   # 初始资金: 100万
}
```

### 4.2 不同品种的手续费率

| 品种 | 手续费率 | 说明 |
|------|---------|------|
| **IF/IC/IH/IM** | 0.000023 | 股指期货（万分之0.23） |
| **FG/SA** | 0.0001 | 玻璃/燃油（万分之一） |
| **rb** | 0.00005 | 螺纹钢（万分之0.5） |
| **其他** | 0.0001 | 默认值 |

**代码示例**:

```python
# 根据品种自动选择手续费率
def get_commission_rate(symbol):
    """根据品种代码获取手续费率"""
    rate_map = {
        'IF': 0.000023, 'IC': 0.000023, 'IH': 0.000023, 'IM': 0.000023,
        'FG': 0.0001, 'SA': 0.0001,
        'rb': 0.00005
    }

    # 提取品种代码（去除数字）
    symbol_code = ''.join([c for c in symbol if c.isalpha()])

    return rate_map.get(symbol_code, 0.0001)  # 默认万分之一

# 使用
symbol = 'FG00'
rate = get_commission_rate(symbol)
```

### 4.3 滑点配置

| K线周期 | 推荐滑点 | 说明 |
|---------|---------|------|
| **1分钟** | 2跳 | 流动性好，2跳足够 |
| **5分钟** | 3-5跳 | 适度增加 |
| **15分钟** | 5-10跳 | 周期长，滑点增加 |

---

## 5. 使用示例

### 5.1 完整工作流配置（当前使用）⭐

```python
"""
FG00 合约因子挖掘完整配置
参考: 7-configs/standard_parameters.md
"""

# 阶段1: 数据准备
data_config = {
    'symbol': 'FG00',
    'start': '2023-01-01',
    'end': '2025-12-31',
    'train_end': '2025-06-30',   # 引用: 第1.1节 当前配置
    'val_end': '2025-12-31'      # 验证集作为最终评估
}

# 阶段2: XGBoost训练
xgb_config = xgb_params_standard  # 引用: 第3.2节 标准配置

# 阶段3: 遗传算法优化（快速验证）
ga_config = ga_params_quick       # 引用: 第2.1节 快速验证配置
# ga_config = ga_params_extreme   # 如需极致性能可切换到第2.3节

# 阶段4: 回测验证
backtest_config = {
    'rate': get_commission_rate('FG00'),  # 引用: 第4.2节
    'slippage': 2,                        # 引用: 第4.3节
    'capital': 1000000
}
```

### 5.2 在现有代码中引用

**修改前**（硬编码）:
```python
# 03-model-training.md 示例代码
train_end = '2024-06-30'  # ❌ 无说明
val_end = '2024-12-31'
```

**修改后**（引用标准配置）⭐:
```python
# 引用标准参数配置（当前配置）
# 详见: 7-configs/standard_parameters.md 第1.1节
train_end = '2025-06-30'  # 训练集: 2023-01-01 至 2025-06-30（83%）
val_end = '2025-12-31'    # 验证集: 2025-07-01 至 2025-12-31（17%）
```

---

## 6. 参数调优指南

### 6.1 何时增加种群大小？

| 症状 | 原因 | 解决方案 |
|------|------|---------|
| 100代后仍在提升 | 搜索空间未充分探索 | population_size: 100 → 1,000 |
| 最优解波动大 | 种群多样性不足 | population_size: 1,000 → 10,000 |
| 陷入局部最优 | 早熟收敛 | 增加mutation_rate或population_size |
| Sharpe < 1.5 | 参数搜索不充分 | population_size: 10,000 → 100,000 |

### 6.2 何时增加代数？

| 症状 | 原因 | 解决方案 |
|------|------|---------|
| 最优解持续改善 | 收敛慢 | n_generations: 50 → 100 |
| 前50代无明显提升 | 已收敛或参数空间不佳 | 保持50代，优化参数空间定义 |
| 验证集性能下降 | 过拟合 | 减少代数或增加正则化 |

### 6.3 XGBoost调优路径

```
初始配置: fast配置（max_depth=3, n_estimators=100）
    ↓
验证Sharpe < 1.5？
    ├─ 是 → 标准配置（max_depth=5, n_estimators=200）
    │       ↓
    │   验证Sharpe < 2.0？
    │       ├─ 是 → 高级配置（max_depth=6, n_estimators=500）
    │       └─ 否 → 完成
    └─ 否 → 完成
```

---

## 7. 性能基准

### 7.1 遗传算法性能要求（256核服务器）

| 配置 | 评估速度 | 每代耗时 | 总耗时（100代） | CPU利用率 |
|------|---------|---------|----------------|----------|
| **基础**（100个体） | 100-200个体/秒 | <1秒 | <2分钟 | 30-50% |
| **标准**（1万个体） | 500-1000个体/秒 | 10-20秒 | 10-20分钟 | 60-80% |
| **极致**（10万个体） | 8000-12000个体/秒 | 10-12秒 | ~2分钟 | 80-100% |

**⚠️ 极致配置性能要求**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）

**核心技术**:
- `@njit(nogil=True)` - 释放GIL，调动256核
- Pool重用 - 避免重复创建进程
- SharedMemory - 大数据零拷贝传递

**性能基准**: 8,000-12,000个体/秒 | CPU 80-100% | 100代~2分钟

**完整优化方案**: 参考 `SKILL_UPDATE_CPU256.md` 第3章

### 7.2 XGBoost训练性能

| 配置 | 训练时间 | 预期Sharpe | 适用场景 |
|------|---------|-----------|---------|
| **快速**（100棵树） | 1-2分钟 | 1.0-1.5 | 快速验证 |
| **标准**（200棵树） | 10-20分钟 | 2.0-2.5 | 生产部署 |
| **高级**（500棵树） | 30-60分钟 | 2.5-3.0 | 极致性能 |

### 7.3 监控命令

**服务器性能监控**:
```bash
# CPU使用率（应该80-100%）
htop

# 进程数（极致配置应该200+）
ps aux | grep python | wc -l

# 实时监控
watch -n 1 'ps aux | grep python | wc -l'
```

---

## 📚 相关文档

### 核心规则
- `2-core-rules/vectorized_backtest_standard.md` - 向量化回测标准
- `2-core-rules/server_config.md` - 服务器配置

### 实现指南
- `4-guides/data-mining/03-model-training.md` - XGBoost训练实现
- `4-guides/vectorized-backtest/04-optimization.md` - 遗传算法实现

### 更新日志
- `SKILL_UPDATE_CPU256.md` - CPU优化完整更新说明

---

## ⚠️ 注意事项

### 执行环境约束

```
数据挖掘和参数优化 → 必须在服务器上执行

原因:
- 732列因子计算（内存密集）
- 遗传算法优化（CPU密集）
- 大规模并行计算（需要256核）

**服务器配置**: 详见 `2-core-rules/server_config.md`
- 256核CPU + 384GB内存 + RTX 4090
- 完整连接信息和并行配置参考权威文档
```

### CPU优化强制要求

**⚠️ CPU并行优化完整方案**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）

**核心要求**（极致配置必须）:
- `@njit(nogil=True)` - 释放GIL
- Pool在`__init__`创建 - 避免重复创建进程
- SharedMemory传递数据 - 零拷贝

**性能对比**:
- 未优化: 100-200个体/秒，100代需50-80分钟
- 已优化: 8000-12000个体/秒，100代仅需2分钟（提升10-30倍）

**完整优化方案**: 参考 `SKILL_UPDATE_CPU256.md` 第3章（包含代码模板、检查清单、性能监控）

---

**文档结束**
