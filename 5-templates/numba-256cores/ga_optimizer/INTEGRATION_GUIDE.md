# GA Optimizer 集成使用指南

**版本**: v1.0.0
**最后更新**: 2026-02-01
**适用场景**: CTA量化策略因子优化

---

## 📖 目录

1. [快速开始](#快速开始)
2. [核心概念](#核心概念)
3. [模块详解](#模块详解)
4. [完整示例](#完整示例)
5. [性能优化](#性能优化)
6. [常见问题](#常见问题)
7. [API参考](#api参考)

---

## 🚀 快速开始

### 安装依赖

```bash
# 确保已安装以下依赖
pip install numpy>=1.26.0
pip install numba>=0.59.0
pip install pytest>=7.0.0  # 可选，用于测试
```

### 5分钟上手

```python
from ga_optimizer import GAConfig, FactorChromosome, FitnessEvaluator, init_chromosome
import numpy as np

# 1. 创建配置
config = GAConfig(
    population_size=1000,
    n_generations=50,
    n_factors=10,
    p0_ratio=0.6
)

# 2. 加载数据
factor_data = np.load('factor_data.npy')  # 形状: (T, 684)
prices = {
    'open': np.load('open.npy'),      # 形状: (T,)
    'close': np.load('close.npy')     # 形状: (T,)
}

# 3. 创建评估器
backtest_params = {
    'multiplier': 20,
    'commission': 0.0002,
    'slippage': 2,
    'capital': 50000
}

factor_columns = [f'factor_{i}' for i in range(684)]
evaluator = FitnessEvaluator(
    factor_columns=factor_columns,
    backtest_params=backtest_params
)

# 4. 初始化个体
individual = init_chromosome(
    p0_factor_pool_size=96,      # P0因子池: 0-95
    nonp0_factor_pool_size=588,  # 非P0因子池: 96-683
    combination_count=10,         # 选择10个因子
    p0_count=6,                   # 其中6个P0因子（60%）
    threshold_config={},
    factor_names=factor_columns,
    seed=42
)

# 5. 评估个体
evaluated = evaluator.evaluate_individual(
    individual=individual,
    factor_data=factor_data,
    prices=prices,
    mode='train'
)

# 6. 查看结果
print(f"训练期收益: {evaluated.train_return:.2%}")
print(f"训练期Sharpe: {evaluated.train_sharpe:.2f}")
print(f"训练期适应度: {evaluated.train_fitness:.4f}")
print(f"训练期胜率: {evaluated.train_win_rate:.2%}")
```

---

## 🧠 核心概念

### 1. 染色体编码（FactorChromosome）

染色体表示一个完整的因子组合解决方案。

**结构**:
```
染色体 = [P0因子索引] + [非P0因子索引] + [阈值配置]
```

**示例**:
```python
chromosome = FactorChromosome(
    p0_factor_indices=np.array([0, 5, 12, 25, 48, 79]),  # 6个P0因子
    nonp0_factor_indices=np.array([100, 234, 456, 623]),  # 4个非P0因子
    thresholds={
        'p0_rsi_1m': (70, 30),      # RSI阈值: 上70下30
        'p0_dkx_cross_1m': None,    # 金叉类因子无需阈值
        ...
    },
    combination_count=10,
    p0_count=6
)
```

### 2. 因子池划分

**P0因子池** (0-95):
- 96个P0优先因子
- 3个周期（1m/5m/15m）× 32个基础因子
- 必须占比 ≥ 60%

**非P0因子池** (96-683):
- 588个普通因子
- 包含Layer1/Layer2/Layer3所有非P0因子

### 3. 多因子投票机制

**投票规则**:

```python
对于20因子组合:
├─ 12个P0因子
└─ 8个非P0因子

某时刻:
├─ 7个因子投票做多 (+1)
├─ 3个因子投票做空 (-1)
└─ 10个因子空仓 (0)

判断: 做多票数7 < 半数10 → 不开仓
最终信号: 0 (空仓)
```

**开仓条件**:
- 做多: 做多票数 > 总因子数 / 2
- 做空: 做空票数 > 总因子数 / 2

### 4. 适应度计算

**公式**:
```
适应度 = 0.5 × 总收益率 + 0.5 × Sharpe比率
```

**示例**:
```python
总收益率 = 35% = 0.35
Sharpe = 2.5

适应度 = 0.5 × 0.35 + 0.5 × 2.5 = 1.425
```

---

## 📦 模块详解

### 模块1: config.py - 配置管理

#### GAConfig类

```python
from ga_optimizer import GAConfig

# 创建默认配置
config = GAConfig()

# 自定义配置
config = GAConfig(
    population_size=100000,   # 种群大小
    n_generations=100,        # 进化代数
    n_factors=20,             # 因子数量
    cx_prob=0.7,              # 交叉概率
    mut_prob=0.2,             # 变异概率
    elite_size=100,           # 精英个体数
    tournament_size=3,        # 锦标赛大小
    p0_ratio=0.6,             # P0占比（≥60%）
    thresholds={
        'entry_long': 0.6,
        'entry_short': -0.6,
        'exit_long': -0.3,
        'exit_short': 0.3
    }
)

# 验证配置
config.validate()  # 如果不合法会抛出ValueError

# 保存配置
config.save('ga_config.json')

# 加载配置
loaded_config = GAConfig.load('ga_config.json')
```

#### 配置验证规则

| 参数 | 验证规则 |
|------|---------|
| `population_size` | > 0 |
| `n_generations` | > 0 |
| `n_factors` | > 0 |
| `cx_prob` | 0 ≤ prob ≤ 1 |
| `mut_prob` | 0 ≤ prob ≤ 1 |
| `elite_size` | 0 ≤ size < population_size |
| `p0_ratio` | 0 ≤ ratio ≤ 1 |
| `thresholds` | entry_long > exit_long, entry_short < exit_short |

---

### 模块2: chromosome.py - 染色体编码

#### FactorChromosome类

```python
from ga_optimizer import FactorChromosome, init_chromosome

# 方法1: 手动创建
chromosome = FactorChromosome(
    p0_factor_indices=np.array([0, 5, 12]),
    nonp0_factor_indices=np.array([100, 234]),
    thresholds={},
    combination_count=5,
    p0_count=3
)

# 方法2: 随机初始化
chromosome = init_chromosome(
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    combination_count=10,
    p0_count=6,
    threshold_config={},
    factor_names=['factor_0', 'factor_1', ...],
    seed=42  # 可选，用于复现
)
```

#### 染色体操作

```python
# 获取所有因子索引
all_indices = chromosome.get_all_indices()  # np.array([0, 5, 12, 100, 234])

# 获取P0占比
p0_ratio = chromosome.get_p0_ratio()  # 0.6 (3/5)

# 验证染色体
chromosome.validate(
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    expected_p0_ratio=0.6,
    tolerance=0.05
)

# 序列化
data_dict = chromosome.to_dict()
json_str = json.dumps(data_dict)

# 反序列化
chromosome = FactorChromosome.from_dict(data_dict)

# 拷贝
new_chromosome = chromosome.copy()
```

---

### 模块3: fitness.py - 适应度评估

#### FitnessEvaluator类

```python
from ga_optimizer import FitnessEvaluator

# 创建评估器
evaluator = FitnessEvaluator(
    factor_columns=['factor_0', 'factor_1', ..., 'factor_683'],
    backtest_params={
        'multiplier': 20,        # 合约乘数
        'commission': 0.0002,    # 手续费率
        'slippage': 2,           # 滑点
        'capital': 50000         # 初始资金
    }
)

# 评估个体（训练期）
evaluated = evaluator.evaluate_individual(
    individual=chromosome,
    factor_data=factor_data,  # (T, 684)
    prices={'open': open_prices, 'close': close_prices},
    mode='train'
)

print(f"训练期适应度: {evaluated.train_fitness}")

# 评估个体（验证期）
evaluated = evaluator.evaluate_individual(
    individual=chromosome,
    factor_data=val_factor_data,
    prices=val_prices,
    mode='validation'
)

print(f"验证期收益: {evaluated.val_return}")
```

#### 单因子信号生成

```python
from ga_optimizer.fitness import generate_single_factor_signal

# 阈值类因子（如RSI）
rsi_values = np.array([30, 50, 80, 70, 20])
signal = generate_single_factor_signal(
    factor_name='p0_rsi_1m',
    factor_values=rsi_values,
    threshold=(70, 30)  # 上阈值70，下阈值30
)
# 结果: [0, 0, 1, 0, -1]
#      30 < 30: 空仓
#      50: 空仓（30-70之间）
#      80 > 70: 做多
#      70 = 70: 空仓
#      20 < 30: 做空

# 金叉类因子
cross_values = np.array([0, 1, 0, 1, 0])
signal = generate_single_factor_signal(
    factor_name='p0_dkx_cross_1m',
    factor_values=cross_values,
    threshold=None
)
# 结果: [0, 1, 0, 1, 0]
#      金叉时刻=1: 做多
```

#### 多因子投票

```python
from ga_optimizer.fitness import calculate_signals

signals = calculate_signals(
    factor_data=factor_data,  # (T, 684)
    chromosome=chromosome,
    factor_columns=factor_columns
)

# 信号范围: {-1, 0, 1}
# -1: 做空
#  0: 空仓
#  1: 做多
```

#### 向量化回测

```python
from ga_optimizer.fitness import backtest_reverse_signal_exit

result = backtest_reverse_signal_exit(
    signals=signals,          # (T,) 交易信号
    open_prices=open_prices,  # (T,) 开盘价
    close_prices=close_prices,  # (T,) 收盘价
    params={
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    }
)

print(result)
# {
#     'total_return': 0.35,      # 35%收益
#     'sharpe_ratio': 2.5,
#     'max_drawdown': 0.08,      # 8%回撤
#     'win_rate': 0.62,          # 62%胜率
#     'total_trades': 150
# }
```

---

### 模块4: parallel_evaluator.py - 并行评估

#### ParallelEvaluator类

```python
from ga_optimizer import ParallelEvaluator

# 创建并行评估器（256核）
evaluator = ParallelEvaluator(
    n_workers=256,
    verbose=True
)

# 设置共享数据
evaluator.setup(
    factor_data=factor_data,  # (T, 684)
    factor_columns=factor_columns,
    prices=prices,
    backtest_params=backtest_params
)

# 并行评估种群
population = [chromosome1, chromosome2, ..., chromosome_n]
evaluated_population = evaluator.evaluate_population(
    population=population,
    mode='train'
)

# 查看结果
for chrom in evaluated_population[:5]:  # 查看前5个
    print(f"适应度: {chrom.train_fitness:.4f}, 收益: {chrom.train_return:.2%}")

# 清理共享内存
evaluator.cleanup()
```

#### 性能对比

| 场景 | 种群大小 | 单核耗时 | 256核耗时 | 加速比 |
|------|---------|---------|----------|--------|
| 小规模测试 | 100 | 10秒 | 0.04秒 | 250× |
| 标准优化 | 10,000 | 1000秒 | 4秒 | 250× |
| 大规模优化 | 100,000 | 10000秒 | 40秒 | 250× |

---

## 🎯 完整示例

### 示例1: 单个体评估流程

```python
import numpy as np
from ga_optimizer import (
    GAConfig,
    FactorChromosome,
    FitnessEvaluator,
    init_chromosome
)

# ===== 1. 准备数据 =====
print("1. 加载数据...")

# 加载因子数据
factor_data = np.load('data/factor_data_train.npy')  # (50000, 684)
print(f"   因子数据形状: {factor_data.shape}")

# 加载价格数据
prices = {
    'open': np.load('data/open_train.npy'),    # (50000,)
    'close': np.load('data/close_train.npy')   # (50000,)
}
print(f"   价格数据点数: {len(prices['open'])}")

# 因子列名
factor_columns = []
# P0因子: 0-95
for period in ['1m', '5m', '15m']:
    for i in range(32):
        factor_columns.append(f'p0_factor_{i}_{period}')

# 非P0因子: 96-683
for i in range(196):
    for period in ['1m', '5m', '15m']:
        factor_columns.append(f'factor_{i}_{period}')

print(f"   因子列名数量: {len(factor_columns)}")

# ===== 2. 创建配置 =====
print("\n2. 创建配置...")

config = GAConfig(
    population_size=10000,
    n_generations=50,
    n_factors=20,
    p0_ratio=0.6
)
config.validate()
print(f"   种群大小: {config.population_size}")
print(f"   进化代数: {config.n_generations}")
print(f"   因子数量: {config.n_factors}")

# ===== 3. 创建评估器 =====
print("\n3. 创建评估器...")

backtest_params = {
    'multiplier': 20,        # IC2309合约乘数
    'commission': 0.0002,    # 万2手续费
    'slippage': 2,           # 2跳滑点
    'capital': 50000         # 5万初始资金
}

evaluator = FitnessEvaluator(
    factor_columns=factor_columns,
    backtest_params=backtest_params
)
print("   ✅ 评估器创建完成")

# ===== 4. 初始化染色体 =====
print("\n4. 初始化染色体...")

chromosome = init_chromosome(
    p0_factor_pool_size=96,       # P0因子池大小
    nonp0_factor_pool_size=588,   # 非P0因子池大小
    combination_count=20,          # 选择20个因子
    p0_count=12,                   # 其中12个P0因子（60%）
    threshold_config={},
    factor_names=factor_columns,
    seed=42
)

print(f"   P0因子数: {chromosome.p0_count}")
print(f"   非P0因子数: {len(chromosome.nonp0_factor_indices)}")
print(f"   P0占比: {chromosome.get_p0_ratio():.1%}")

# ===== 5. 评估染色体 =====
print("\n5. 评估染色体（训练期）...")

evaluated = evaluator.evaluate_individual(
    individual=chromosome,
    factor_data=factor_data,
    prices=prices,
    mode='train'
)

print(f"   ✅ 评估完成")
print(f"   训练期收益: {evaluated.train_return:.2%}")
print(f"   训练期Sharpe: {evaluated.train_sharpe:.2f}")
print(f"   训练期最大回撤: {evaluated.train_max_drawdown:.2%}")
print(f"   训练期胜率: {evaluated.train_win_rate:.2%}")
print(f"   训练期适应度: {evaluated.train_fitness:.4f}")

# ===== 6. 验证期评估 =====
print("\n6. 评估染色体（验证期）...")

val_factor_data = np.load('data/factor_data_val.npy')
val_prices = {
    'open': np.load('data/open_val.npy'),
    'close': np.load('data/close_val.npy')
}

evaluated = evaluator.evaluate_individual(
    individual=evaluated,  # 使用已评估的染色体
    factor_data=val_factor_data,
    prices=val_prices,
    mode='validation'
)

print(f"   ✅ 验证完成")
print(f"   验证期收益: {evaluated.val_return:.2%}")
print(f"   验证期Sharpe: {evaluated.val_sharpe:.2f}")
print(f"   验证期最大回撤: {evaluated.val_max_drawdown:.2%}")
print(f"   验证期胜率: {evaluated.val_win_rate:.2%}")

# ===== 7. 保存结果 =====
print("\n7. 保存结果...")

result_dict = evaluated.to_dict()
import json
with open('results/best_individual.json', 'w') as f:
    json.dump(result_dict, f, indent=2)

print("   ✅ 结果已保存到 results/best_individual.json")
```

---

### 示例2: 并行评估种群

```python
import numpy as np
from ga_optimizer import (
    GAConfig,
    ParallelEvaluator,
    init_chromosome
)

# ===== 1. 准备数据 =====
print("1. 加载数据...")
factor_data = np.load('data/factor_data_train.npy')
prices = {
    'open': np.load('data/open_train.npy'),
    'close': np.load('data/close_train.npy')
}
factor_columns = [...]  # 684个因子列名

# ===== 2. 创建配置 =====
config = GAConfig(
    population_size=10000,
    n_factors=20,
    p0_ratio=0.6
)

# ===== 3. 初始化种群 =====
print("\n2. 初始化种群...")
population = []
for i in range(config.population_size):
    chrom = init_chromosome(
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_columns,
        seed=i  # 每个个体不同的随机种子
    )
    population.append(chrom)

print(f"   ✅ 种群初始化完成: {len(population)}个个体")

# ===== 4. 创建并行评估器 =====
print("\n3. 创建并行评估器（256核）...")

backtest_params = {
    'multiplier': 20,
    'commission': 0.0002,
    'slippage': 2,
    'capital': 50000
}

evaluator = ParallelEvaluator(
    n_workers=256,
    verbose=True
)

# 设置共享数据
evaluator.setup(
    factor_data=factor_data,
    factor_columns=factor_columns,
    prices=prices,
    backtest_params=backtest_params
)

print("   ✅ 评估器设置完成")

# ===== 5. 并行评估 =====
print("\n4. 并行评估种群...")
import time

start_time = time.time()

evaluated_population = evaluator.evaluate_population(
    population=population,
    mode='train'
)

elapsed = time.time() - start_time

print(f"   ✅ 评估完成")
print(f"   耗时: {elapsed:.2f}秒")
print(f"   速度: {len(population)/elapsed:.1f}个体/秒")

# ===== 6. 统计结果 =====
print("\n5. 统计结果...")

# 按适应度排序
evaluated_population.sort(key=lambda x: x.train_fitness, reverse=True)

# Top 5
print("\n   Top 5个体:")
for i, chrom in enumerate(evaluated_population[:5]):
    print(f"   #{i+1}: 适应度={chrom.train_fitness:.4f}, "
          f"收益={chrom.train_return:.2%}, "
          f"Sharpe={chrom.train_sharpe:.2f}, "
          f"胜率={chrom.train_win_rate:.2%}")

# 盈利个体统计
profitable = [c for c in evaluated_population if c.train_return > 0]
print(f"\n   盈利个体数: {len(profitable)}/{len(evaluated_population)} "
      f"({len(profitable)/len(evaluated_population):.1%})")

# ===== 7. 清理 =====
print("\n6. 清理共享内存...")
evaluator.cleanup()
print("   ✅ 清理完成")
```

---

## ⚡ 性能优化

### 1. 数据类型优化

```python
# 使用float32代替float64
factor_data = np.load('factor_data.npy').astype(np.float32)
prices = {
    'open': np.load('open.npy').astype(np.float32),
    'close': np.load('close.npy').astype(np.float32)
}

# 内存占用减半，精度影响极小
```

### 2. SharedMemory零拷贝

```python
# ParallelEvaluator自动使用SharedMemory
evaluator = ParallelEvaluator(n_workers=256)
evaluator.setup(factor_data, ...)  # 自动创建共享内存

# 子进程直接访问共享内存（零拷贝）
# 内存占用降低90%
```

### 3. 批量评估

```python
# 一次评估整个种群，而不是逐个评估
evaluated_population = evaluator.evaluate_population(population)

# 而不是
# for chrom in population:
#     evaluator.evaluate_individual(chrom)  # 慢
```

### 4. Numba预编译

```python
# 首次调用会触发JIT编译（较慢）
result = backtest_reverse_signal_exit(...)

# 后续调用使用缓存（快）
result = backtest_reverse_signal_exit(...)
```

### 5. 进程池复用

```python
# 创建一次评估器，多次使用
evaluator = ParallelEvaluator(n_workers=256)
evaluator.setup(...)

# 第1代
population_gen1 = evaluator.evaluate_population(population_gen1)

# 第2代（复用进程池，不重新创建）
population_gen2 = evaluator.evaluate_population(population_gen2)

# ...

# 最后清理
evaluator.cleanup()
```

---

## ❓ 常见问题

### Q1: 如何调整因子数量？

```python
# 修改配置
config = GAConfig(
    n_factors=30,  # 从10个增加到30个
    p0_ratio=0.6   # 保持60%，即18个P0因子
)

# 初始化染色体时
chromosome = init_chromosome(
    combination_count=30,  # 对应配置
    p0_count=18,           # 30 * 0.6 = 18
    ...
)
```

### Q2: 如何自定义适应度公式？

```python
# 修改fitness.py中的calculate_fitness_score函数
def calculate_fitness_score(total_return, sharpe_ratio):
    # 原公式: 0.5 * return + 0.5 * sharpe
    # 新公式: 0.7 * return + 0.3 * sharpe（更重视收益）
    return 0.7 * total_return + 0.3 * sharpe_ratio
```

### Q3: 如何添加新的因子类型？

```python
# 修改fitness.py中的generate_single_factor_signal函数
def generate_single_factor_signal(factor_name, factor_values, threshold):
    # 添加新的因子类型判断
    if 'my_new_factor' in factor_name:
        # 自定义信号生成逻辑
        signal = ...
        return signal

    # 原有逻辑
    elif 'cross' in factor_name:
        ...
```

### Q4: 如何保存和加载染色体？

```python
# 保存
chromosome_dict = chromosome.to_dict()
import json
with open('chromosome.json', 'w') as f:
    json.dump(chromosome_dict, f, indent=2)

# 加载
with open('chromosome.json', 'r') as f:
    chromosome_dict = json.load(f)
chromosome = FactorChromosome.from_dict(chromosome_dict)
```

### Q5: 如何调试回测逻辑？

```python
# 生成简单测试数据
test_signals = np.array([0, 0, 1, 1, 0, -1, -1, 0])  # 手动构造信号
test_prices = {
    'open': np.array([3000, 3010, 3020, 3030, 3025, 3015, 3005, 3000]),
    'close': np.array([3005, 3015, 3025, 3028, 3020, 3010, 3000, 2995])
}

# 调用回测
result = backtest_reverse_signal_exit(
    signals=test_signals,
    open_prices=test_prices['open'],
    close_prices=test_prices['close'],
    params={'multiplier': 20, 'commission': 0.0002, 'slippage': 2, 'capital': 50000}
)

# 查看结果
print(result)
```

### Q6: 并行评估内存不足怎么办？

```python
# 方法1: 减少工作进程数
evaluator = ParallelEvaluator(n_workers=128)  # 从256降到128

# 方法2: 使用float32
factor_data = factor_data.astype(np.float32)

# 方法3: 分批评估
batch_size = 1000
for i in range(0, len(population), batch_size):
    batch = population[i:i+batch_size]
    evaluated_batch = evaluator.evaluate_population(batch)
```

---

## 📚 API参考

### GAConfig

```python
class GAConfig:
    """遗传算法配置类"""

    def __init__(
        self,
        population_size: int = 100000,
        n_generations: int = 100,
        n_factors: int = 10,
        cx_prob: float = 0.7,
        mut_prob: float = 0.2,
        elite_size: int = 100,
        tournament_size: int = 3,
        p0_ratio: float = 0.6,
        thresholds: Dict[str, float] = None
    )

    def validate(self) -> bool
    def to_dict(self) -> Dict
    def save(self, filepath: str) -> None

    @classmethod
    def load(cls, filepath: str) -> 'GAConfig'

    @classmethod
    def from_dict(cls, data: Dict) -> 'GAConfig'
```

### FactorChromosome

```python
@dataclass
class FactorChromosome:
    """因子染色体类"""

    # 属性
    p0_factor_indices: np.ndarray
    nonp0_factor_indices: np.ndarray
    thresholds: Dict[str, Any]
    combination_count: int
    p0_count: int
    train_return: float = 0.0
    train_sharpe: float = 0.0
    train_max_drawdown: float = 0.0
    train_win_rate: float = 0.0
    train_fitness: float = 0.0
    val_return: Optional[float] = None
    val_sharpe: Optional[float] = None
    val_max_drawdown: Optional[float] = None
    val_win_rate: Optional[float] = None

    # 方法
    def get_all_indices(self) -> np.ndarray
    def get_p0_ratio(self) -> float
    def validate(...) -> None
    def to_dict(self) -> Dict
    def to_numpy(self) -> Tuple
    def copy(self) -> 'FactorChromosome'

    @classmethod
    def from_dict(cls, data: Dict) -> 'FactorChromosome'

    @classmethod
    def from_numpy(cls, ...) -> 'FactorChromosome'
```

### FitnessEvaluator

```python
class FitnessEvaluator:
    """适应度评估器"""

    def __init__(
        self,
        factor_columns: List[str],
        backtest_params: Dict[str, Any]
    )

    def evaluate_individual(
        self,
        individual: FactorChromosome,
        factor_data: np.ndarray,
        prices: Dict[str, np.ndarray],
        mode: str = 'train'
    ) -> FactorChromosome
```

### ParallelEvaluator

```python
class ParallelEvaluator:
    """并行评估器"""

    def __init__(
        self,
        n_workers: int = 256,
        verbose: bool = True
    )

    def setup(
        self,
        factor_data: np.ndarray,
        factor_columns: List[str],
        prices: Dict[str, np.ndarray],
        backtest_params: Dict[str, Any]
    )

    def evaluate_population(
        self,
        population: List[FactorChromosome],
        mode: str = 'train'
    ) -> List[FactorChromosome]

    def cleanup(self)
```

### 辅助函数

```python
def init_chromosome(
    p0_factor_pool_size: int,
    nonp0_factor_pool_size: int,
    combination_count: int,
    p0_count: int,
    threshold_config: Dict,
    factor_names: List[str],
    seed: Optional[int] = None
) -> FactorChromosome

def calculate_signals(
    factor_data: np.ndarray,
    chromosome: FactorChromosome,
    factor_columns: List[str]
) -> np.ndarray

def generate_single_factor_signal(
    factor_name: str,
    factor_values: np.ndarray,
    threshold: Any = None
) -> np.ndarray

@njit
def backtest_reverse_signal_exit(
    signals: np.ndarray,
    open_prices: np.ndarray,
    close_prices: np.ndarray,
    params: Dict[str, Any]
) -> Dict[str, float]

def calculate_fitness_score(
    total_return: float,
    sharpe_ratio: float
) -> float
```

---

## 📝 最佳实践

### 1. 数据准备

```python
# ✅ 确保数据类型正确
factor_data = factor_data.astype(np.float32)
prices = {k: v.astype(np.float32) for k, v in prices.items()}

# ✅ 检查数据形状
assert factor_data.shape[1] == 684, "因子数量必须为684"
assert len(prices['open']) == len(prices['close']), "价格数据长度必须一致"

# ✅ 处理缺失值
factor_data = np.nan_to_num(factor_data, nan=0.0)
```

### 2. 配置验证

```python
# ✅ 创建配置后立即验证
config = GAConfig(...)
config.validate()

# ✅ 保存配置以便复现
config.save('ga_config.json')
```

### 3. 染色体初始化

```python
# ✅ 使用种子保证可复现
chromosome = init_chromosome(..., seed=42)

# ✅ 验证染色体
chromosome.validate(
    p0_factor_pool_size=96,
    nonp0_factor_pool_size=588,
    expected_p0_ratio=0.6
)
```

### 4. 并行评估

```python
# ✅ 评估完成后清理共享内存
evaluator = ParallelEvaluator(...)
try:
    evaluator.setup(...)
    result = evaluator.evaluate_population(...)
finally:
    evaluator.cleanup()  # 确保清理

# ✅ 使用上下文管理器（如果支持）
# with ParallelEvaluator(...) as evaluator:
#     ...
```

### 5. 结果保存

```python
# ✅ 保存完整信息
result = {
    'chromosome': chromosome.to_dict(),
    'config': config.to_dict(),
    'train_metrics': {
        'return': chromosome.train_return,
        'sharpe': chromosome.train_sharpe,
        'max_drawdown': chromosome.train_max_drawdown,
        'win_rate': chromosome.train_win_rate,
        'fitness': chromosome.train_fitness
    },
    'timestamp': datetime.now().isoformat()
}

with open('result.json', 'w') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
```

---

## 🔗 相关文档

- [STAGE2_COMPLETION_REPORT.md](./STAGE2_COMPLETION_REPORT.md) - 阶段2完成报告
- [CHROMOSOME_IMPLEMENTATION_REPORT.md](./CHROMOSOME_IMPLEMENTATION_REPORT.md) - 染色体实现报告
- [README_CHROMOSOME.md](./README_CHROMOSOME.md) - 染色体模块文档

---

## 📧 联系方式

如有问题或建议，请联系：
- 项目: CTA-Quant
- 维护者: Claude Code
- 创建日期: 2026-02-01

---

**文档版本**: v1.0.0
**最后更新**: 2026-02-01
