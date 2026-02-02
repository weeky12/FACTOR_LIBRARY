# 遗传算法因子优化 - 主控文档

**版本**: v2.0.1 (2026-02-02)


> **关键词**: 遗传算法, 因子优化, 参数优化, 种群优化, 共享内存, 内存管理
> **自动加载**: 当用户提到"遗传算法"、"参数优化"、"因子组合"时应被加载

## 📋 文档信息

**版本**: v1.0
**日期**: 2026-01-29
**适用范围**: 遗传算法优化因子组合
**执行环境**: 服务器（256核CPU + 384GB内存）

---

## 📚 文档体系

本优化方案由3个核心文档组成，相互引用，避免重复：

### 核心文档

1. **本文档（主控）**: `4-guides/genetic-algorithm-optimization.md`
   - 遗传算法整体流程
   - 参数配置
   - 遗传算子实现
   - 完整使用示例

2. **因子组合规则**: `2-core-rules/factor-combination-rules.md`
   - P0/非P0占比规则（10个中6个P0）
   - 组合数配置（10/20/30）
   - 阈值组合规则（KDJ 70/30, 80/20, 90/10）
   - 染色体编码方式
   - 信号组合逻辑

3. **适应度评估规则**: `2-core-rules/fitness-evaluation-rules.md`
   - 训练期评估（收益50% + 夏普50%）
   - 验证期筛选（每代选5个）
   - VnPy信号转换
   - 回测接口调用

### 引用文档

4. **P0因子定义**: `2-core-rules/594_factors_verification.md`
   - P0因子列表（32个）
   - 因子验证函数

5. **因子计算**: `4-guides/factor-computation-optimization.md`
   - 多周期因子计算
   - 三层因子架构

6. **回测标准**: `2-core-rules/vectorized_backtest_standard.md`
   - 向量化回测引擎
   - CPU并行优化

7. **出场策略**: `2-core-rules/backtest_exit_strategy.md`
   - 反向信号出场
   - 信号驱动规则

---

## 🎯 优化目标

通过遗传算法自动搜索最优因子组合，最大化策略收益和夏普比率。

### 优化参数

| 参数 | 值 | 说明 |
|------|-----|------|
| **种群大小** | 20,000 | 每代个体数量 |
| **迭代代数** | 10 | 总共迭代次数 |
| **因子组合数** | 10/20/30 | 每个个体包含的因子数 |
| **P0占比** | 60% | P0因子占比（如10个中6个）|
| **训练期评估** | 收益50% + 夏普50% | 适应度计算权重 |
| **验证期筛选** | 每代选5个 | 盈利最优个体进入验证 |

---

## 📊 整体流程图

```
┌─────────────────────────────────────────────────────┐
│  阶段1: 数据准备                                     │
│  - 加载多周期因子数据（1m/5m/15m）                   │
│  - 识别P0因子（34个×3周期=96个）                     │
│  - 分割训练期/验证期                                  │
│  引用: factor-computation-optimization.md            │
│        594_factors_verification.md                   │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段2: 初始化种群                                   │
│  - 随机生成20,000个染色体                            │
│  - 每个染色体包含10/20/30个因子                      │
│  - P0因子占60%（如10个中6个）                        │
│  - 随机分配阈值（如KDJ 70/30或80/20）                │
│  引用: factor-combination-rules.md                   │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段3: 训练期评估（每代）                           │
│  - 生成交易信号                                       │
│  - 过滤信号（只记录第一个）                          │
│  - CPU向量化回测                                      │
│  - 计算适应度（收益50% + 夏普50%）                   │
│  引用: fitness-evaluation-rules.md                   │
│        vectorized_backtest_standard.md               │
│        backtest_exit_strategy.md                     │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段4: 验证期筛选（每代）                           │
│  - 选出盈利的最优5个个体                             │
│  - 在验证期回测                                       │
│  - 记录验证期性能                                     │
│  引用: fitness-evaluation-rules.md                   │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段5: 遗传算子操作                                 │
│  - 选择（锦标赛选择）                                │
│  - 交叉（保持P0占比约束）                            │
│  - 变异（替换因子/修改阈值）                         │
│  - 精英保留（保留最优5个）                           │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段6: 迭代10代                                     │
│  - 重复阶段3-5，共10代                               │
│  - 记录每代最优个体                                   │
│  - 生成进化曲线                                       │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│  阶段7: 最终评估                                     │
│  - 选出10代中验证期最优个体                          │
│  - 生成VnPy策略代码                                  │
│  - 输出完整报告                                       │
└─────────────────────────────────────────────────────┘
```

---

## 🧬 遗传算法参数配置

### 1. 标准配置

```python
# genetic_config.py

GENETIC_CONFIG = {
    # ========== 种群参数 ==========
    'population_size': 20000,      # 种群大小
    'generations': 10,             # 迭代代数
    'elitism_count': 5,            # 精英保留数量

    # ========== 遗传算子参数 ==========
    'crossover_rate': 0.8,         # 交叉概率
    'mutation_rate': 0.1,          # 变异概率
    'selection_method': 'tournament',  # 选择方法
    'tournament_size': 3,          # 锦标赛大小

    # ========== 因子组合参数 ==========
    'combination_count': 20,       # 因子组合数（10/20/30可选）
    'p0_count': 12,                # P0因子数量（60%占比）
    'p0_ratio': 0.6,               # P0占比

    # ========== 回测参数 ==========
    'backtest_params': {
        'multiplier': 20,          # 合约乘数（FG玻璃）
        'commission': 0.0002,      # 手续费（万分之2）
        'slippage': 2,             # 滑点（2个价格跳动）
        'capital': 50000           # 初始资金
    },

    # ========== 并行参数 ==========
    'n_processes': 256,            # CPU进程数（服务器256核）

    # ========== 输出参数 ==========
    'verbose': True,               # 是否打印详细信息
    'save_every_gen': True,        # 是否保存每代结果
    'output_dir': './ga_results'   # 输出目录
}
```

---

## 🔧 遗传算子实现

### 1. 选择算子（Tournament Selection）

```python
import random

def tournament_selection(population, fitness_list, tournament_size=3):
    """
    锦标赛选择

    从种群中随机选择tournament_size个个体
    返回其中适应度最高的个体

    参数:
        population: 种群列表
        fitness_list: 适应度列表
        tournament_size: 锦标赛大小

    返回:
        dict: 选中的个体
    """
    # 随机选择参赛个体
    tournament_indices = random.sample(range(len(population)), tournament_size)

    # 找出适应度最高的
    best_idx = max(tournament_indices, key=lambda i: fitness_list[i])

    return population[best_idx].copy()

def select_parents(population, fitness_list, config):
    """
    选择父代种群

    参数:
        population: 当前种群
        fitness_list: 适应度列表
        config: 配置字典

    返回:
        list: 父代种群
    """
    population_size = config['population_size']
    elitism_count = config['elitism_count']

    # 精英保留：直接复制最优的elitism_count个个体
    sorted_indices = sorted(range(len(population)),
                          key=lambda i: fitness_list[i],
                          reverse=True)

    elite_parents = [population[i].copy() for i in sorted_indices[:elitism_count]]

    # 锦标赛选择剩余个体
    remaining_count = population_size - elitism_count
    selected_parents = []

    for _ in range(remaining_count):
        parent = tournament_selection(
            population,
            fitness_list,
            config['tournament_size']
        )
        selected_parents.append(parent)

    # 合并精英和选择的个体
    parents = elite_parents + selected_parents

    return parents
```

---

### 2. 交叉算子（保持P0占比）

```python
def crossover(parent1, parent2, config):
    """
    交叉算子（保持P0占比约束）

    参数:
        parent1: 父代1
        parent2: 父代2
        config: 配置字典

    返回:
        tuple: (子代1, 子代2)
    """
    # 随机决定是否交叉
    if random.random() > config['crossover_rate']:
        return parent1.copy(), parent2.copy()

    # 分离P0和非P0因子
    p1_p0_factors = [f for f in parent1['factors'] if f['is_p0']]
    p1_nonp0_factors = [f for f in parent1['factors'] if not f['is_p0']]

    p2_p0_factors = [f for f in parent2['factors'] if f['is_p0']]
    p2_nonp0_factors = [f for f in parent2['factors'] if not f['is_p0']]

    # 交叉点（保持各自的P0和非P0数量）
    p0_crossover_point = random.randint(1, len(p1_p0_factors) - 1)
    nonp0_crossover_point = random.randint(1, len(p1_nonp0_factors) - 1)

    # 生成子代1
    child1_p0 = p1_p0_factors[:p0_crossover_point] + p2_p0_factors[p0_crossover_point:]
    child1_nonp0 = p1_nonp0_factors[:nonp0_crossover_point] + p2_nonp0_factors[nonp0_crossover_point:]

    # 生成子代2
    child2_p0 = p2_p0_factors[:p0_crossover_point] + p1_p0_factors[p0_crossover_point:]
    child2_nonp0 = p2_nonp0_factors[:nonp0_crossover_point] + p1_nonp0_factors[nonp0_crossover_point:]

    # 去重（如果交叉导致重复因子）
    child1_p0 = remove_duplicates_keep_order(child1_p0, config['p0_count'])
    child1_nonp0 = remove_duplicates_keep_order(child1_nonp0,
                                                  config['combination_count'] - config['p0_count'])

    child2_p0 = remove_duplicates_keep_order(child2_p0, config['p0_count'])
    child2_nonp0 = remove_duplicates_keep_order(child2_nonp0,
                                                  config['combination_count'] - config['p0_count'])

    # 构建子代染色体
    child1 = {
        'factors': child1_p0 + child1_nonp0,
        'thresholds': merge_thresholds(parent1['thresholds'], parent2['thresholds']),
        'combination_count': config['combination_count'],
        'p0_count': config['p0_count']
    }

    child2 = {
        'factors': child2_p0 + child2_nonp0,
        'thresholds': merge_thresholds(parent2['thresholds'], parent1['thresholds']),
        'combination_count': config['combination_count'],
        'p0_count': config['p0_count']
    }

    return child1, child2

def remove_duplicates_keep_order(factors, required_count):
    """去重并保持所需数量"""
    seen = set()
    unique_factors = []

    for factor in factors:
        factor_name = factor['name']
        if factor_name not in seen:
            seen.add(factor_name)
            unique_factors.append(factor)

    # 如果去重后数量不足，随机补充
    if len(unique_factors) < required_count:
        # 从因子池中随机补充
        pass  # 实现细节省略

    return unique_factors[:required_count]

def merge_thresholds(thresholds1, thresholds2):
    """合并阈值配置"""
    merged = {}
    all_keys = set(list(thresholds1.keys()) + list(thresholds2.keys()))

    for key in all_keys:
        if key in thresholds1 and key in thresholds2:
            # 随机选择一个
            merged[key] = random.choice([thresholds1[key], thresholds2[key]])
        elif key in thresholds1:
            merged[key] = thresholds1[key]
        else:
            merged[key] = thresholds2[key]

    return merged
```

---

### 3. 变异算子

```python
def mutate(chromosome, config, p0_factors_pool, nonp0_factors_pool, threshold_config):
    """
    变异算子

    可能的变异操作：
    1. 替换因子（保持P0占比）
    2. 修改阈值

    参数:
        chromosome: 染色体
        config: 配置字典
        p0_factors_pool: P0因子池
        nonp0_factors_pool: 非P0因子池
        threshold_config: 阈值配置

    返回:
        dict: 变异后的染色体
    """
    # 随机决定是否变异
    if random.random() > config['mutation_rate']:
        return chromosome

    mutated = chromosome.copy()

    # 变异类型1: 替换因子（50%概率）
    if random.random() < 0.5:
        # 随机选择替换P0还是非P0因子
        if random.random() < config['p0_ratio']:
            # 替换P0因子
            p0_factors = [f for f in mutated['factors'] if f['is_p0']]
            if p0_factors:
                # 随机选择一个P0因子替换
                old_factor = random.choice(p0_factors)

                # 随机选择一个新的P0因子（不重复）
                current_p0_names = [f['name'] for f in p0_factors]
                available_p0 = [f for f in p0_factors_pool if f not in current_p0_names]

                if available_p0:
                    new_factor_name = random.choice(available_p0)

                    # 替换
                    for i, f in enumerate(mutated['factors']):
                        if f['name'] == old_factor['name']:
                            mutated['factors'][i] = {
                                'name': new_factor_name,
                                'is_p0': True,
                                'period': extract_period(new_factor_name)
                            }
                            break
        else:
            # 替换非P0因子（逻辑类似）
            nonp0_factors = [f for f in mutated['factors'] if not f['is_p0']]
            if nonp0_factors:
                old_factor = random.choice(nonp0_factors)
                current_nonp0_names = [f['name'] for f in nonp0_factors]
                available_nonp0 = [f for f in nonp0_factors_pool if f not in current_nonp0_names]

                if available_nonp0:
                    new_factor_name = random.choice(available_nonp0)

                    for i, f in enumerate(mutated['factors']):
                        if f['name'] == old_factor['name']:
                            mutated['factors'][i] = {
                                'name': new_factor_name,
                                'is_p0': False,
                                'period': extract_period(new_factor_name)
                            }
                            break

    # 变异类型2: 修改阈值（50%概率）
    else:
        if mutated['thresholds']:
            # 随机选择一个阈值修改
            threshold_key = random.choice(list(mutated['thresholds'].keys()))

            if threshold_key in threshold_config:
                options = threshold_config[threshold_key]['options']
                # 随机选择一个新阈值
                mutated['thresholds'][threshold_key] = random.choice(options)

    return mutated

def extract_period(factor_name):
    """从因子名称提取周期"""
    # 实现详见factor-combination-rules.md
    pass
```

---

## 🚀 完整优化流程

### 主函数

```python
def genetic_algorithm_optimization(train_data, val_data, config):
    """
    遗传算法优化主函数

    参数:
        train_data: 训练期数据（DataFrame，包含多周期因子）
        val_data: 验证期数据
        config: 配置字典

    返回:
        dict: 优化结果
    """
    from factor_combination_rules import (
        initialize_population, validate_chromosome
    )
    from fitness_evaluation_rules import (
        evaluate_chromosome, evaluate_population_parallel,
        select_top_profitable, evaluate_validation,
        print_train_report, print_validation_report
    )

    # ========== 阶段1: 准备因子池 ==========
    print("阶段1: 准备因子池...")

    # 引用594_factors_verification.md
    from factor_verification import P0_FACTORS_ALL

    # 多周期扩展
    p0_factors_pool = []
    for period in ['1m', '5m', '15m']:
        p0_factors_pool.extend([f + f'_{period}' for f in P0_FACTORS_ALL])

    # 所有因子（从train_data列名获取）
    all_factors = train_data.columns.tolist()
    nonp0_factors_pool = [f for f in all_factors if f not in p0_factors_pool]

    print(f"  P0因子数: {len(p0_factors_pool)}")
    print(f"  非P0因子数: {len(nonp0_factors_pool)}")

    # ========== 阶段2: 初始化种群 ==========
    print("\n阶段2: 初始化种群...")

    population = initialize_population(
        config={
            'p0_factors': p0_factors_pool,
            'nonp0_factors': nonp0_factors_pool,
            'combination_count': config['combination_count'],
            'p0_count': config['p0_count'],
            'threshold_config': config.get('threshold_config', {})
        },
        population_size=config['population_size']
    )

    print(f"  初始种群大小: {len(population)}")

    # ========== 阶段3-6: 迭代优化 ==========
    best_individuals_per_gen = []

    for generation in range(config['generations']):
        print(f"\n{'='*60}")
        print(f"第 {generation + 1}/{config['generations']} 代")
        print(f"{'='*60}")

        # 训练期评估
        print(f"\n训练期评估中（并行{config['n_processes']}进程）...")
        population = evaluate_population_parallel(
            population,
            train_data,
            config['backtest_params'],
            config['n_processes']
        )

        # 提取适应度
        fitness_list = [ind.get('train_fitness', 0) for ind in population]

        # 打印训练期报告
        print_train_report(population, generation + 1)

        # 验证期筛选
        print(f"\n验证期筛选...")
        selected_individuals = select_top_profitable(
            population,
            fitness_list,
            top_n=5
        )

        if selected_individuals:
            # 验证期评估
            validation_results = evaluate_validation(
                selected_individuals,
                val_data,
                backtest_func  # 引用vectorized_backtest_standard.md
            )

            # 打印验证期报告
            print_validation_report(validation_results)

            # 保存本代最优个体
            best_individuals_per_gen.append(validation_results[0])

        # 遗传算子操作（如果不是最后一代）
        if generation < config['generations'] - 1:
            print(f"\n遗传算子操作...")

            # 选择
            parents = select_parents(population, fitness_list, config)

            # 交叉和变异生成新种群
            new_population = []

            # 精英保留
            elite_count = config['elitism_count']
            sorted_indices = sorted(range(len(population)),
                                  key=lambda i: fitness_list[i],
                                  reverse=True)
            elites = [population[i].copy() for i in sorted_indices[:elite_count]]
            new_population.extend(elites)

            # 交叉和变异生成剩余个体
            while len(new_population) < config['population_size']:
                # 随机选择两个父代
                parent1, parent2 = random.sample(parents, 2)

                # 交叉
                child1, child2 = crossover(parent1, parent2, config)

                # 变异
                child1 = mutate(child1, config, p0_factors_pool,
                              nonp0_factors_pool, config.get('threshold_config', {}))
                child2 = mutate(child2, config, p0_factors_pool,
                              nonp0_factors_pool, config.get('threshold_config', {}))

                # 验证并添加
                if validate_chromosome(child1, config)[0]:
                    new_population.append(child1)
                if len(new_population) < config['population_size'] and validate_chromosome(child2, config)[0]:
                    new_population.append(child2)

            population = new_population[:config['population_size']]
            print(f"  新种群大小: {len(population)}")

    # ========== 阶段7: 最终评估 ==========
    print(f"\n{'='*60}")
    print(f"最终评估")
    print(f"{'='*60}")

    # 选出验证期夏普最高的个体
    best_overall = max(best_individuals_per_gen,
                       key=lambda x: x['val_sharpe'])

    print(f"\n最优个体（10代中验证期夏普最高）:")
    print(f"  训练期收益: {best_overall['individual']['train_return']:.2%}")
    print(f"  训练期夏普: {best_overall['individual']['train_sharpe']:.2f}")
    print(f"  验证期收益: {best_overall['val_return']:.2%}")
    print(f"  验证期夏普: {best_overall['val_sharpe']:.2f}")
    print(f"  验证期最大回撤: {best_overall['val_max_drawdown']:.2%}")
    print(f"  验证期胜率: {best_overall['val_win_rate']:.2%}")

    print(f"\n因子组合:")
    for i, factor in enumerate(best_overall['individual']['factors']):
        print(f"  {i+1}. {factor['name']} ({'P0' if factor['is_p0'] else '非P0'}, {factor['period']})")

    print(f"\n阈值配置:")
    for factor_name, threshold in best_overall['individual']['thresholds'].items():
        print(f"  {factor_name}: {threshold}")

    return {
        'best_individual': best_overall,
        'best_per_generation': best_individuals_per_gen,
        'final_population': population
    }
```

---

## 📊 使用示例

### 完整示例

```python
import pandas as pd
import numpy as np
from datetime import datetime

# ========== 1. 加载数据 ==========
print("加载多周期因子数据...")

# 引用factor-computation-optimization.md的计算结果
df_multi = pd.read_csv('/path/to/multi_timeframe_factors.csv', index_col=0, parse_dates=True)

# 数据包含：
# - 1m/5m/15m三个周期的594列因子
# - 总共1782列因子

print(f"数据形状: {df_multi.shape}")

# ========== 2. 分割训练期/验证期 ==========
train_end = '2025-06-30'
val_end = '2025-12-31'

train_data = df_multi.loc[:train_end]
val_data = df_multi.loc[train_end:val_end]

print(f"训练期: {len(train_data)} bars")
print(f"验证期: {len(val_data)} bars")

# ========== 3. 配置遗传算法 ==========
from genetic_config import GENETIC_CONFIG

# 使用标准配置（20个因子，12个P0）
config = GENETIC_CONFIG.copy()
config['combination_count'] = 20
config['p0_count'] = 12

print(f"\n遗传算法配置:")
print(f"  种群大小: {config['population_size']}")
print(f"  迭代代数: {config['generations']}")
print(f"  因子组合数: {config['combination_count']}")
print(f"  P0因子数: {config['p0_count']}")

# ========== 4. 运行优化 ==========
from genetic_algorithm_optimization import genetic_algorithm_optimization

results = genetic_algorithm_optimization(
    train_data=train_data,
    val_data=val_data,
    config=config
)

# ========== 5. 保存结果 ==========
import joblib

output_file = f"ga_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
joblib.dump(results, output_file)

print(f"\n结果已保存: {output_file}")

# ========== 6. 生成VnPy策略代码 ==========
from vnpy_strategy_generator import generate_vnpy_strategy

best_individual = results['best_individual']['individual']

strategy_code = generate_vnpy_strategy(
    factors=best_individual['factors'],
    thresholds=best_individual['thresholds'],
    strategy_name='GAOptimizedStrategy'
)

with open('ga_optimized_strategy.py', 'w', encoding='utf-8') as f:
    f.write(strategy_code)

print("VnPy策略代码已生成: ga_optimized_strategy.py")
```

---

## 📈 性能优化建议

### 1. 服务器执行

```bash
# SSH连接服务器
ssh mingrui@ip1.e0123.cn -p 1122

# 进入工作目录
cd /root/workspace/mingrui/strategy_v2_data

# 设置CPU线程数
export OMP_NUM_THREADS=256

# 运行优化
nohup python genetic_optimization_main.py > ga_output.log 2>&1 &

# 实时监控
tail -f ga_output.log
```

### 2. 并行优化

- ✅ 使用multiprocessing.Pool（256进程）
- ✅ 使用Numba @njit(nogil=True)释放GIL
- ✅ 避免Python for循环
- ❌ 禁止使用GPU（策略回测必须CPU）

### 3. 内存优化

#### 3.1 共享内存使用（因子数据）

**问题**: 遗传算法训练时，每个进程都需要访问完整的因子数据（可能数GB），传统方式会导致内存重复占用。

**解决方案**: 使用`multiprocessing.shared_memory`实现零拷贝数据传递

```python
from multiprocessing import shared_memory
import numpy as np
import gc

def create_factor_shared_memory(factor_data, name_prefix='factors'):
    """
    将因子数据放入共享内存

    参数:
        factor_data: DataFrame，多周期因子数据（1782列）
        name_prefix: 共享内存名称前缀

    返回:
        dict: 共享内存元数据
    """
    # 转换为numpy数组
    factor_array = factor_data.values.astype(np.float32)  # 使用float32节省内存
    n_rows, n_cols = factor_array.shape

    # 创建共享内存
    shm = shared_memory.SharedMemory(
        create=True,
        size=factor_array.nbytes,
        name=f"{name_prefix}_data"
    )

    # 写入共享内存
    shared_array = np.ndarray(
        factor_array.shape,
        dtype=factor_array.dtype,
        buffer=shm.buf
    )
    shared_array[:] = factor_array[:]

    print(f"✅ 因子数据已写入共享内存: {factor_array.nbytes / 1e9:.2f} GB")

    # 返回元数据（供子进程使用）
    metadata = {
        'name': shm.name,
        'shape': factor_array.shape,
        'dtype': str(factor_array.dtype)
    }

    return metadata, shm

def load_factors_from_shared_memory(metadata):
    """
    从共享内存加载因子数据（子进程中使用）

    参数:
        metadata: 共享内存元数据

    返回:
        np.ndarray: 因子数组（只读视图）
    """
    # 连接到共享内存
    shm = shared_memory.SharedMemory(name=metadata['name'])

    # 创建numpy数组视图
    factor_array = np.ndarray(
        metadata['shape'],
        dtype=metadata['dtype'],
        buffer=shm.buf
    )

    return factor_array, shm

# ========== 使用示例 ==========

# 主进程：创建共享内存
metadata, shm_main = create_factor_shared_memory(df_multi_factors)

# 子进程：加载共享内存（在evaluate_chromosome函数中）
def evaluate_chromosome_with_shm(chromosome, metadata, backtest_params):
    """使用共享内存评估染色体"""
    # 加载因子数据（零拷贝）
    factors, shm = load_factors_from_shared_memory(metadata)

    # ... 评估逻辑 ...

    # 关闭共享内存句柄（不unlink）
    shm.close()

    return result

# 训练结束后：释放共享内存
shm_main.close()
shm_main.unlink()
print("✅ 共享内存已释放")
```

**性能提升**:
- 内存占用：从N×数据大小降低到1×数据大小（N=进程数）
- 启动速度：避免数据序列化和传输
- 适用场景：因子数据>100MB时必须使用

---

#### 3.2 淘汰因子组合的内存自动释放

**问题**: 遗传算法每代会淘汰大量个体，如果不及时释放内存，会导致内存泄漏。

**解决方案**: 自动内存管理机制

```python
import gc
import weakref

class ChromosomeMemoryManager:
    """
    染色体内存管理器

    功能：
    1. 自动追踪所有染色体对象
    2. 淘汰时自动释放内存
    3. 提供内存使用监控
    """

    def __init__(self):
        self.active_chromosomes = {}  # {id: weakref}
        self.memory_usage = 0

    def register(self, chromosome):
        """注册新染色体"""
        chromosome_id = id(chromosome)
        self.active_chromosomes[chromosome_id] = weakref.ref(
            chromosome,
            lambda ref: self._on_chromosome_deleted(chromosome_id)
        )

    def _on_chromosome_deleted(self, chromosome_id):
        """染色体被删除时的回调"""
        if chromosome_id in self.active_chromosomes:
            del self.active_chromosomes[chromosome_id]

    def cleanup_generation(self, surviving_chromosomes):
        """
        清理淘汰的染色体

        参数:
            surviving_chromosomes: 存活的染色体列表
        """
        surviving_ids = {id(c) for c in surviving_chromosomes}

        # 找出淘汰的染色体
        eliminated_ids = [
            cid for cid in self.active_chromosomes.keys()
            if cid not in surviving_ids
        ]

        print(f"淘汰 {len(eliminated_ids)} 个染色体，释放内存...")

        # 主动删除淘汰的染色体（Python会自动回收）
        for cid in eliminated_ids:
            if cid in self.active_chromosomes:
                del self.active_chromosomes[cid]

        # 强制垃圾回收
        gc.collect()

        print(f"✅ 当前活跃染色体数: {len(self.active_chromosomes)}")

    def get_memory_usage(self):
        """获取当前内存使用情况"""
        import psutil
        process = psutil.Process()
        mem_info = process.memory_info()
        return mem_info.rss / 1e9  # GB

# ========== 集成到遗传算法主循环 ==========

def genetic_algorithm_with_memory_management(train_data, val_data, config):
    """带内存管理的遗传算法"""

    # 创建内存管理器
    memory_manager = ChromosomeMemoryManager()

    # 创建共享内存（因子数据）
    factor_metadata, shm_main = create_factor_shared_memory(train_data)

    # 初始化种群
    population = initialize_population(config, config['population_size'])

    # 注册所有染色体
    for chromosome in population:
        memory_manager.register(chromosome)

    print(f"初始内存使用: {memory_manager.get_memory_usage():.2f} GB")

    # 迭代优化
    for generation in range(config['generations']):
        print(f"\n第 {generation + 1} 代")

        # 评估（使用共享内存）
        population = evaluate_population_parallel_with_shm(
            population,
            factor_metadata,
            config
        )

        # 遗传算子操作
        if generation < config['generations'] - 1:
            # 选择父代
            fitness_list = [ind.get('train_fitness', 0) for ind in population]
            parents = select_parents(population, fitness_list, config)

            # 生成新种群
            new_population = []

            # 精英保留
            elite_count = config['elitism_count']
            sorted_indices = sorted(
                range(len(population)),
                key=lambda i: fitness_list[i],
                reverse=True
            )
            elites = [population[i] for i in sorted_indices[:elite_count]]
            new_population.extend(elites)

            # 交叉和变异
            while len(new_population) < config['population_size']:
                parent1, parent2 = random.sample(parents, 2)
                child1, child2 = crossover(parent1, parent2, config)
                child1 = mutate(child1, config, ...)
                child2 = mutate(child2, config, ...)

                new_population.append(child1)
                if len(new_population) < config['population_size']:
                    new_population.append(child2)

            # ========== 内存清理 ==========
            old_population = population
            population = new_population[:config['population_size']]

            # 清理淘汰的染色体
            memory_manager.cleanup_generation(population)

            # 注册新染色体
            for chromosome in population:
                memory_manager.register(chromosome)

            # 显式删除旧种群
            del old_population
            gc.collect()

            print(f"当前内存使用: {memory_manager.get_memory_usage():.2f} GB")

    # 训练结束，释放共享内存
    shm_main.close()
    shm_main.unlink()
    print("✅ 共享内存已释放")

    return population

def evaluate_population_parallel_with_shm(population, factor_metadata, config):
    """
    使用共享内存并行评估种群

    参数:
        population: 种群列表
        factor_metadata: 共享内存元数据
        config: 配置字典

    返回:
        list: 评估后的种群
    """
    from multiprocessing import Pool
    from functools import partial

    # 创建部分应用函数
    eval_func = partial(
        evaluate_chromosome_with_shm,
        metadata=factor_metadata,
        backtest_params=config['backtest_params']
    )

    # 并行评估
    with Pool(config['n_processes']) as pool:
        evaluated_population = pool.map(eval_func, population)

    return evaluated_population
```

---

#### 3.3 内存监控和报警

```python
def monitor_memory_usage(memory_manager, threshold_gb=300):
    """
    内存使用监控

    参数:
        memory_manager: 内存管理器
        threshold_gb: 内存警戒线（GB）
    """
    current_memory = memory_manager.get_memory_usage()

    if current_memory > threshold_gb:
        print(f"⚠️ 内存使用过高: {current_memory:.2f} GB > {threshold_gb} GB")
        print(f"  当前活跃染色体数: {len(memory_manager.active_chromosomes)}")
        print(f"  建议: 减小种群大小或增加内存释放频率")

        # 强制垃圾回收
        gc.collect()

        new_memory = memory_manager.get_memory_usage()
        print(f"  垃圾回收后: {new_memory:.2f} GB")

    return current_memory

# 在主循环中定期监控
for generation in range(config['generations']):
    # ... 评估和遗传操作 ...

    # 内存监控
    monitor_memory_usage(memory_manager, threshold_gb=300)
```

---

#### 3.4 内存优化最佳实践

| 优化项 | 说明 | 效果 |
|--------|------|------|
| **共享内存** | 因子数据使用SharedMemory | 内存降低80-90% |
| **float32** | 使用float32代替float64 | 内存降低50% |
| **及时释放** | 每代结束清理淘汰个体 | 避免内存泄漏 |
| **分批评估** | 大种群分批评估 | 降低峰值内存 |
| **显式gc** | 关键节点强制垃圾回收 | 及时回收内存 |

**内存预算（服务器384GB）**:
```
因子数据（共享内存）: 2-5 GB
种群数据（2万个体）: 10-20 GB
回测中间结果: 50-100 GB
预留buffer: 200+ GB
```

**推荐配置**:
- 种群<20000，单代内存<100GB
- 使用共享内存，float32数据
- 每代结束强制gc.collect()
- 设置内存警戒线（300GB）

---

## 🔗 相关文档

### 核心文档

1. **2-core-rules/factor-combination-rules.md** ⭐
   - P0占比规则、阈值组合、染色体编码

2. **2-core-rules/fitness-evaluation-rules.md** ⭐
   - 适应度评估、验证期筛选、信号转换

### 引用文档

3. **2-core-rules/594_factors_verification.md**
   - P0因子定义（32个）

4. **4-guides/factor-computation-optimization.md**
   - 多周期因子计算

5. **2-core-rules/vectorized_backtest_standard.md**
   - 向量化回测引擎

6. **2-core-rules/backtest_exit_strategy.md**
   - 反向信号出场规则

---

## 📞 技术支持

- **文档版本**: v1.0
- **创建日期**: 2026-01-29
- **维护者**: CTA量化团队
- **执行环境**: 服务器256核+384GB

---

**文档结束**

🎉 遗传算法优化系统已完整搭建，相互引用，避免重复！
