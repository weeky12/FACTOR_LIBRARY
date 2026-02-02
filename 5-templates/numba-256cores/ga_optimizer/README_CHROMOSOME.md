# Chromosome 模块使用指南

**版本**: v2.0.1 (2026-02-02)


**版本**: v1.0
**创建日期**: 2026-02-01
**模块**: `chromosome.py`

---

## 📋 模块概述

`chromosome.py` 实现了遗传算法的染色体编码、初始化和验证功能。

### 核心设计

1. **分段染色体结构**: [P0因子索引][非P0因子索引][阈值参数]
2. **P0因子池**: 0-95 (96个P0因子, 3周期×32)
3. **非P0因子池**: 96-683 (588个非P0因子)
4. **P0占比强制约束**: 60% (例如20因子组合中12个P0因子)

### 数据结构

- 使用 `numpy.ndarray` 存储因子索引
- 使用 `dict` 存储阈值参数
- 使用 `dataclass` 定义染色体类
- 支持序列化/反序列化

---

## 🎯 核心类和函数

### FactorChromosome

染色体类，表示一个完整的因子组合解决方案。

**属性**:

```python
@dataclass
class FactorChromosome:
    # 基本属性
    p0_factor_indices: np.ndarray      # P0因子索引 (0-95)
    nonp0_factor_indices: np.ndarray   # 非P0因子索引 (96-683)
    thresholds: Dict[str, Any]         # 阈值配置
    combination_count: int             # 因子总数 (10/20/30)
    p0_count: int                      # P0因子数量

    # 训练期性能指标
    train_return: float = 0.0          # 训练期收益率
    train_sharpe: float = 0.0          # 训练期夏普比率
    train_max_drawdown: float = 0.0    # 训练期最大回撤
    train_win_rate: float = 0.0        # 训练期胜率
    train_fitness: float = 0.0         # 训练期适应度分数

    # 验证期性能指标
    val_return: Optional[float] = None
    val_sharpe: Optional[float] = None
    val_max_drawdown: Optional[float] = None
    val_win_rate: Optional[float] = None
```

**主要方法**:

| 方法 | 功能 | 返回值 |
|------|------|--------|
| `to_numpy()` | 序列化为numpy格式 | (P0索引, 非P0索引, 阈值) |
| `from_numpy()` | 从numpy格式反序列化 | FactorChromosome |
| `to_dict()` | 转换为字典 | dict |
| `from_dict()` | 从字典创建 | FactorChromosome |
| `copy()` | 深拷贝 | FactorChromosome |
| `get_all_indices()` | 获取所有因子索引 | np.ndarray |
| `get_p0_ratio()` | 计算P0占比 | float |

---

## 🔧 核心函数

### init_chromosome()

初始化单个染色体。

**函数签名**:

```python
def init_chromosome(
    p0_factor_pool_size: int,
    nonp0_factor_pool_size: int,
    combination_count: int,
    p0_count: int,
    threshold_config: Dict[str, Any],
    factor_names: List[str],
    seed: Optional[int] = None
) -> FactorChromosome
```

**参数说明**:

- `p0_factor_pool_size`: P0因子池大小 (96)
- `nonp0_factor_pool_size`: 非P0因子池大小 (588)
- `combination_count`: 因子组合数 (10/20/30)
- `p0_count`: P0因子数量 (60%约束)
- `threshold_config`: 阈值配置字典
- `factor_names`: 因子名称列表 (690个)
- `seed`: 随机种子

**示例**:

```python
chromosome = init_chromosome(
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    combination_count=20,
    p0_count=12,
    threshold_config={
        'p0_skdj_k_1m': {'options': [(70, 30), (80, 20)]}
    },
    factor_names=['p0_dkx_1m', 'p0_dkx_5m', ...],
    seed=42
)

print(f"P0因子索引: {chromosome.p0_factor_indices}")
print(f"P0占比: {chromosome.get_p0_ratio():.1%}")
```

---

### validate_chromosome()

验证染色体有效性。

**函数签名**:

```python
def validate_chromosome(
    chromosome: FactorChromosome,
    p0_factor_pool_size: int,
    total_factor_count: int,
    required_p0_ratio: float = 0.6,
    tolerance: float = 0.01
) -> Tuple[bool, List[str]]
```

**检查项**:

1. P0因子数量正确
2. 非P0因子数量正确
3. P0占比符合要求 (60% ± 1%)
4. 因子索引不重复
5. 因子索引在有效范围内

**示例**:

```python
is_valid, errors = validate_chromosome(
    chromosome,
    p0_factor_pool_size=96,
    total_factor_count=684
)

if not is_valid:
    print(f"验证失败: {errors}")
else:
    print("验证通过")
```

---

### init_population()

初始化种群。

**函数签名**:

```python
def init_population(
    population_size: int,
    p0_factor_pool_size: int,
    nonp0_factor_pool_size: int,
    combination_count: int,
    p0_count: int,
    threshold_config: Dict[str, Any],
    factor_names: List[str],
    seed: Optional[int] = None,
    validate: bool = True
) -> List[FactorChromosome]
```

**参数说明**:

- `population_size`: 种群大小 (如20000)
- `validate`: 是否验证每个染色体

**性能基准**:

- 20000个体初始化: <2秒
- 平均耗时: <0.1ms/个体

**示例**:

```python
population = init_population(
    population_size=20000,
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    combination_count=20,
    p0_count=12,
    threshold_config={},
    factor_names=['p0_dkx_1m', ...],
    seed=42,
    validate=True
)

print(f"种群大小: {len(population)}")
```

---

## 📊 使用示例

### 示例1: 基本使用

```python
from chromosome import (
    FactorChromosome,
    init_chromosome,
    validate_chromosome,
    init_population
)

# 准备因子名称列表
factor_names = []
# P0因子: 34个 × 3周期 = 96
for period in ['1m', '5m', '15m']:
    for i in range(32):
        factor_names.append(f'p0_factor_{i}_{period}')
# 非P0因子: 196个 × 3周期 = 588
for period in ['1m', '5m', '15m']:
    for i in range(196):
        factor_names.append(f'factor_{i}_{period}')

# 初始化染色体
chromosome = init_chromosome(
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    combination_count=20,
    p0_count=12,
    threshold_config={},
    factor_names=factor_names
)

# 验证
is_valid, errors = validate_chromosome(chromosome, 96, 684)
print(f"有效: {is_valid}")
```

### 示例2: 种群初始化

```python
# 初始化20000个体
population = init_population(
    population_size=20000,
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    combination_count=20,
    p0_count=12,
    threshold_config={},
    factor_names=factor_names,
    validate=True
)

# 检查P0占比分布
p0_ratios = [chrom.get_p0_ratio() for chrom in population]
print(f"P0占比: min={min(p0_ratios):.1%}, max={max(p0_ratios):.1%}")
```

### 示例3: 序列化/反序列化

```python
# 填充适应度信息
chromosome.train_return = 0.35
chromosome.train_sharpe = 2.5
chromosome.train_fitness = 75.0

# 保存为字典
data = chromosome.to_dict()

# JSON序列化
import json
with open('chromosome.json', 'w') as f:
    json.dump(data, f)

# 加载
with open('chromosome.json', 'r') as f:
    loaded_data = json.load(f)

# 恢复染色体
chromosome2 = FactorChromosome.from_dict(loaded_data)
print(f"收益率: {chromosome2.train_return:.1%}")
```

---

## ⚠️ 重要约束

### P0因子60%约束

**强制要求**:

- 10因子组合: 6个P0 (60%)
- 20因子组合: 12个P0 (60%)
- 30因子组合: 18个P0 (60%)

**容忍度**: ±1% (默认)

**验证方式**:

```python
actual_p0_ratio = chromosome.get_p0_ratio()
required_p0_ratio = 0.6

if abs(actual_p0_ratio - required_p0_ratio) > 0.01:
    print("P0占比不符合要求")
```

### 因子索引范围

**P0因子**:
- 范围: [0, 96)
- 说明: 34个P0因子 × 3周期

**非P0因子**:
- 范围: [96, 684)
- 说明: 196个非P0因子 × 3周期

### 因子不重复

**检查方式**:

```python
all_indices = chromosome.get_all_indices()
unique_count = len(np.unique(all_indices))

if len(all_indices) != unique_count:
    print("发现重复因子")
```

---

## 🧪 测试

### 运行单元测试

```bash
# 基础测试
python chromosome.py

# 完整测试套件
python test_chromosome.py
```

### 测试覆盖

- [x] 染色体初始化
- [x] 染色体验证
- [x] 序列化/反序列化
- [x] 种群初始化
- [x] P0约束验证
- [x] 性能测试

### 性能基准

| 指标 | 目标值 | 实测值 |
|------|--------|--------|
| 单个体初始化 | <1ms | ~0.08ms |
| 1000个体初始化 | <1秒 | ~0.11秒 |
| 20000个体初始化 | <10秒 | ~1.53秒 |
| P0占比准确率 | 100% | 100% |

---

## 🔗 相关文档

- `GA_Optimizer_Architecture.md` - GA优化器架构设计
- `GA_Implementation_Guide.md` - 实施指南
- `genetic-algorithm-optimization.md` - 遗传算法主控文档
- `factor-combination-rules.md` - 因子组合规则

---

## 📝 更新日志

### v1.0 (2026-02-01)

- 初始版本
- 实现FactorChromosome类
- 实现init_chromosome()函数
- 实现validate_chromosome()函数
- 实现init_population()函数
- 完整单元测试
- 性能优化

---

**维护者**: CTA量化团队
**状态**: ✅ 已完成
**测试**: ✅ 全部通过
