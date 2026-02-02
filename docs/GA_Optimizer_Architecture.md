# GA Optimizer 架构设计

**版本**: v1.0
**创建日期**: 2026-02-01
**适用范围**: CTA量化策略遗传算法优化模块
**执行环境**: 服务器（256核CPU + 384GB内存）

---

## 📋 目录

1. [模块概览](#模块概览)
2. [模块详细设计](#模块详细设计)
   - [chromosome.py](#chromosomepy)
   - [operators.py](#operatorspy)
   - [fitness.py](#fitnesspy)
   - [parallel_evaluator.py](#parallel_evaluatorpy)
   - [checkpoint.py](#checkpointpy)
   - [config.py](#configpy)
   - [ga_main.py](#ga_mainpy)
3. [数据流图](#数据流图)
4. [并行评估流程](#并行评估流程)
5. [SharedMemory管理](#sharedmemory管理)
6. [性能优化策略](#性能优化策略)

---

## 模块概览

### 核心模块架构

```
ga_optimizer/
├── chromosome.py              # 染色体编码和验证
├── operators.py               # 遗传算子（选择、交叉、变异）
├── fitness.py                 # 适应度评估接口
├── parallel_evaluator.py      # 并行评估引擎（SharedMemory）
├── checkpoint.py              # 检查点保存与恢复
├── config.py                  # 配置管理
├── ga_main.py                 # 主控流程
└── utils/
    ├── memory_manager.py      # 内存管理工具
    ├── logger.py              # 日志工具
    └── visualizer.py          # 可视化工具（进化曲线、收益曲线）
```

### 模块职责分工

| 模块 | 职责 | 输入 | 输出 |
|------|------|------|------|
| **chromosome.py** | 染色体编码、初始化、验证 | 因子池、配置 | 染色体对象 |
| **operators.py** | 选择、交叉、变异算子 | 种群、适应度 | 新种群 |
| **fitness.py** | 适应度计算接口 | 染色体、数据 | 适应度分数 |
| **parallel_evaluator.py** | 多进程并行评估 | 种群、数据 | 评估后种群 |
| **checkpoint.py** | 训练检查点管理 | 当前状态 | 保存文件 |
| **config.py** | 参数配置加载 | 配置文件 | 配置对象 |
| **ga_main.py** | 主流程控制 | 配置、数据 | 最优解 |

### 模块依赖关系

```
ga_main.py
    ├── config.py
    ├── chromosome.py
    ├── operators.py
    ├── fitness.py
    ├── parallel_evaluator.py
    │       └── utils/memory_manager.py
    ├── checkpoint.py
    └── utils/
        ├── logger.py
        └── visualizer.py
```

---

## 模块详细设计

### chromosome.py

**职责**: 染色体编码、初始化、验证

#### 核心数据结构

```python
"""
染色体编码模块

负责因子组合的编码、初始化、验证
"""

from typing import Dict, List, Tuple, Any
import random
import numpy as np


class Chromosome:
    """
    染色体类

    表示一个完整的因子组合解决方案
    包含：
    - 因子列表（10/20/30个）
    - 阈值配置
    - P0因子占比
    """

    def __init__(
        self,
        factors: List[Dict[str, Any]],
        thresholds: Dict[str, Any],
        combination_count: int,
        p0_count: int
    ):
        """
        初始化染色体

        参数:
            factors: 因子列表
                [
                    {
                        'name': 'p0_dma10_1m',
                        'is_p0': True,
                        'period': '1m'
                    },
                    ...
                ]

            thresholds: 阈值配置
                {
                    'p0_skdj_k_1m': (80, 20),  # (上阈值, 下阈值)
                    'p0_rsi_5m': (70, 30),
                    'p0_dkx_cross_15m': True   # 布尔型阈值
                }

            combination_count: 因子总数（10/20/30）
            p0_count: P0因子数量（例如20个中12个）
        """
        self.factors = factors
        self.thresholds = thresholds
        self.combination_count = combination_count
        self.p0_count = p0_count

        # 适应度相关（评估后填充）
        self.train_fitness = None       # 训练期适应度
        self.train_return = None        # 训练期收益率
        self.train_sharpe = None        # 训练期夏普比率
        self.train_max_drawdown = None  # 训练期最大回撤
        self.train_win_rate = None      # 训练期胜率

        # 验证期性能（筛选后填充）
        self.val_return = None
        self.val_sharpe = None
        self.val_max_drawdown = None
        self.val_win_rate = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于保存和传输）"""
        return {
            'factors': self.factors,
            'thresholds': self.thresholds,
            'combination_count': self.combination_count,
            'p0_count': self.p0_count,
            'train_fitness': self.train_fitness,
            'train_return': self.train_return,
            'train_sharpe': self.train_sharpe,
            'train_max_drawdown': self.train_max_drawdown,
            'train_win_rate': self.train_win_rate,
            'val_return': self.val_return,
            'val_sharpe': self.val_sharpe,
            'val_max_drawdown': self.val_max_drawdown,
            'val_win_rate': self.val_win_rate
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Chromosome':
        """从字典创建染色体"""
        chromosome = cls(
            factors=data['factors'],
            thresholds=data['thresholds'],
            combination_count=data['combination_count'],
            p0_count=data['p0_count']
        )

        # 恢复适应度信息
        chromosome.train_fitness = data.get('train_fitness')
        chromosome.train_return = data.get('train_return')
        chromosome.train_sharpe = data.get('train_sharpe')
        chromosome.train_max_drawdown = data.get('train_max_drawdown')
        chromosome.train_win_rate = data.get('train_win_rate')
        chromosome.val_return = data.get('val_return')
        chromosome.val_sharpe = data.get('val_sharpe')
        chromosome.val_max_drawdown = data.get('val_max_drawdown')
        chromosome.val_win_rate = data.get('val_win_rate')

        return chromosome

    def copy(self) -> 'Chromosome':
        """深拷贝"""
        import copy
        return copy.deepcopy(self)

    def validate(self) -> Tuple[bool, str]:
        """
        验证染色体有效性

        返回:
            (是否有效, 错误信息)
        """
        # 1. 检查因子数量
        if len(self.factors) != self.combination_count:
            return False, f"因子数量错误: {len(self.factors)} != {self.combination_count}"

        # 2. 检查P0占比
        p0_factors = [f for f in self.factors if f['is_p0']]
        if len(p0_factors) != self.p0_count:
            return False, f"P0因子数量错误: {len(p0_factors)} != {self.p0_count}"

        # 3. 检查因子重复
        factor_names = [f['name'] for f in self.factors]
        if len(factor_names) != len(set(factor_names)):
            return False, "存在重复因子"

        # 4. 检查阈值有效性
        for factor_name, threshold in self.thresholds.items():
            if isinstance(threshold, tuple):
                if len(threshold) != 2:
                    return False, f"阈值格式错误: {factor_name}"
                upper, lower = threshold
                if upper <= lower:
                    return False, f"上阈值必须大于下阈值: {factor_name}"

        return True, ""


def initialize_population(
    p0_factors_pool: List[str],
    nonp0_factors_pool: List[str],
    combination_count: int,
    p0_count: int,
    threshold_config: Dict[str, Any],
    population_size: int,
    seed: int = None
) -> List[Chromosome]:
    """
    初始化种群

    参数:
        p0_factors_pool: P0因子池（96个 = 32×3周期）
        nonp0_factors_pool: 非P0因子池（约1500个）
        combination_count: 每个染色体的因子数量（10/20/30）
        p0_count: P0因子数量（60%占比）
        threshold_config: 阈值配置字典
        population_size: 种群大小（如20000）
        seed: 随机种子

    返回:
        List[Chromosome]: 初始化的种群
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    population = []

    for _ in range(population_size):
        # 随机选择P0因子
        selected_p0 = random.sample(p0_factors_pool, p0_count)

        # 随机选择非P0因子
        nonp0_count = combination_count - p0_count
        selected_nonp0 = random.sample(nonp0_factors_pool, nonp0_count)

        # 构建因子列表
        factors = []

        for factor_name in selected_p0:
            factors.append({
                'name': factor_name,
                'is_p0': True,
                'period': extract_period(factor_name)
            })

        for factor_name in selected_nonp0:
            factors.append({
                'name': factor_name,
                'is_p0': False,
                'period': extract_period(factor_name)
            })

        # 随机打乱顺序
        random.shuffle(factors)

        # 生成阈值配置
        thresholds = {}
        for factor in factors:
            factor_name = factor['name']
            if factor_name in threshold_config:
                options = threshold_config[factor_name]['options']
                thresholds[factor_name] = random.choice(options)

        # 创建染色体
        chromosome = Chromosome(
            factors=factors,
            thresholds=thresholds,
            combination_count=combination_count,
            p0_count=p0_count
        )

        # 验证
        is_valid, error_msg = chromosome.validate()
        if not is_valid:
            print(f"警告: 生成无效染色体 - {error_msg}")
            continue

        population.append(chromosome)

    return population


def extract_period(factor_name: str) -> str:
    """
    从因子名称提取周期

    示例:
        'p0_dma10_1m' -> '1m'
        'p0_rsi_5m' -> '5m'
        'macd_15m' -> '15m'

    参数:
        factor_name: 因子名称

    返回:
        str: 周期（'1m' / '5m' / '15m'）
    """
    if factor_name.endswith('_1m'):
        return '1m'
    elif factor_name.endswith('_5m'):
        return '5m'
    elif factor_name.endswith('_15m'):
        return '15m'
    else:
        return '1m'  # 默认1分钟
```

#### 关键接口

| 函数 | 功能 | 输入 | 输出 |
|------|------|------|------|
| `Chromosome.__init__()` | 创建染色体 | 因子、阈值 | 染色体对象 |
| `Chromosome.validate()` | 验证有效性 | - | (bool, str) |
| `Chromosome.to_dict()` | 序列化 | - | Dict |
| `Chromosome.from_dict()` | 反序列化 | Dict | Chromosome |
| `initialize_population()` | 初始化种群 | 因子池、配置 | 种群列表 |

---

### operators.py

**职责**: 遗传算子实现（选择、交叉、变异）

#### 核心算法

```python
"""
遗传算子模块

实现选择、交叉、变异算子
保持P0因子占比约束
"""

import random
from typing import List, Tuple, Dict, Any
from chromosome import Chromosome


def tournament_selection(
    population: List[Chromosome],
    fitness_list: List[float],
    tournament_size: int = 3
) -> Chromosome:
    """
    锦标赛选择算子

    从种群中随机选择tournament_size个个体
    返回其中适应度最高的个体

    参数:
        population: 当前种群
        fitness_list: 适应度列表
        tournament_size: 锦标赛大小（默认3）

    返回:
        Chromosome: 选中的个体（深拷贝）
    """
    # 随机选择参赛个体
    tournament_indices = random.sample(range(len(population)), tournament_size)

    # 找出适应度最高的
    best_idx = max(tournament_indices, key=lambda i: fitness_list[i])

    return population[best_idx].copy()


def select_parents(
    population: List[Chromosome],
    fitness_list: List[float],
    population_size: int,
    elitism_count: int = 5,
    tournament_size: int = 3
) -> List[Chromosome]:
    """
    选择父代种群

    策略：
    1. 精英保留：直接保留最优的elitism_count个个体
    2. 锦标赛选择：选择剩余个体

    参数:
        population: 当前种群
        fitness_list: 适应度列表
        population_size: 种群大小
        elitism_count: 精英保留数量
        tournament_size: 锦标赛大小

    返回:
        List[Chromosome]: 父代种群
    """
    # 精英保留
    sorted_indices = sorted(
        range(len(population)),
        key=lambda i: fitness_list[i],
        reverse=True
    )

    elite_parents = [
        population[i].copy()
        for i in sorted_indices[:elitism_count]
    ]

    # 锦标赛选择剩余个体
    remaining_count = population_size - elitism_count
    selected_parents = []

    for _ in range(remaining_count):
        parent = tournament_selection(
            population,
            fitness_list,
            tournament_size
        )
        selected_parents.append(parent)

    # 合并
    parents = elite_parents + selected_parents

    return parents


def crossover(
    parent1: Chromosome,
    parent2: Chromosome,
    crossover_rate: float = 0.8,
    p0_count: int = 12,
    combination_count: int = 20
) -> Tuple[Chromosome, Chromosome]:
    """
    交叉算子（保持P0占比约束）

    策略：
    1. 分别对P0因子和非P0因子进行交叉
    2. 保证子代P0占比不变
    3. 处理重复因子

    参数:
        parent1: 父代1
        parent2: 父代2
        crossover_rate: 交叉概率
        p0_count: P0因子数量
        combination_count: 因子总数

    返回:
        Tuple[Chromosome, Chromosome]: (子代1, 子代2)
    """
    # 随机决定是否交叉
    if random.random() > crossover_rate:
        return parent1.copy(), parent2.copy()

    # 分离P0和非P0因子
    p1_p0_factors = [f for f in parent1.factors if f['is_p0']]
    p1_nonp0_factors = [f for f in parent1.factors if not f['is_p0']]

    p2_p0_factors = [f for f in parent2.factors if f['is_p0']]
    p2_nonp0_factors = [f for f in parent2.factors if not f['is_p0']]

    # 交叉点
    p0_crossover_point = random.randint(1, len(p1_p0_factors) - 1)
    nonp0_crossover_point = random.randint(1, len(p1_nonp0_factors) - 1)

    # 生成子代1
    child1_p0 = p1_p0_factors[:p0_crossover_point] + p2_p0_factors[p0_crossover_point:]
    child1_nonp0 = p1_nonp0_factors[:nonp0_crossover_point] + p2_nonp0_factors[nonp0_crossover_point:]

    # 生成子代2
    child2_p0 = p2_p0_factors[:p0_crossover_point] + p1_p0_factors[p0_crossover_point:]
    child2_nonp0 = p2_nonp0_factors[:nonp0_crossover_point] + p1_nonp0_factors[nonp0_crossover_point:]

    # 去重并保持数量
    child1_p0 = remove_duplicates_and_fill(child1_p0, p0_count, is_p0=True)
    child1_nonp0 = remove_duplicates_and_fill(
        child1_nonp0,
        combination_count - p0_count,
        is_p0=False
    )

    child2_p0 = remove_duplicates_and_fill(child2_p0, p0_count, is_p0=True)
    child2_nonp0 = remove_duplicates_and_fill(
        child2_nonp0,
        combination_count - p0_count,
        is_p0=False
    )

    # 合并阈值
    child1_thresholds = merge_thresholds(parent1.thresholds, parent2.thresholds)
    child2_thresholds = merge_thresholds(parent2.thresholds, parent1.thresholds)

    # 构建子代染色体
    child1 = Chromosome(
        factors=child1_p0 + child1_nonp0,
        thresholds=child1_thresholds,
        combination_count=combination_count,
        p0_count=p0_count
    )

    child2 = Chromosome(
        factors=child2_p0 + child2_nonp0,
        thresholds=child2_thresholds,
        combination_count=combination_count,
        p0_count=p0_count
    )

    return child1, child2


def mutate(
    chromosome: Chromosome,
    mutation_rate: float,
    p0_factors_pool: List[str],
    nonp0_factors_pool: List[str],
    threshold_config: Dict[str, Any],
    p0_ratio: float = 0.6
) -> Chromosome:
    """
    变异算子

    变异类型：
    1. 替换因子（50%概率，保持P0占比）
    2. 修改阈值（50%概率）

    参数:
        chromosome: 待变异染色体
        mutation_rate: 变异概率
        p0_factors_pool: P0因子池
        nonp0_factors_pool: 非P0因子池
        threshold_config: 阈值配置
        p0_ratio: P0占比

    返回:
        Chromosome: 变异后的染色体
    """
    # 随机决定是否变异
    if random.random() > mutation_rate:
        return chromosome

    mutated = chromosome.copy()

    # 变异类型1: 替换因子（50%概率）
    if random.random() < 0.5:
        # 随机选择替换P0还是非P0因子
        if random.random() < p0_ratio:
            # 替换P0因子
            _mutate_p0_factor(mutated, p0_factors_pool)
        else:
            # 替换非P0因子
            _mutate_nonp0_factor(mutated, nonp0_factors_pool)

    # 变异类型2: 修改阈值（50%概率）
    else:
        _mutate_threshold(mutated, threshold_config)

    return mutated


def _mutate_p0_factor(chromosome: Chromosome, p0_factors_pool: List[str]):
    """替换P0因子"""
    p0_factors = [f for f in chromosome.factors if f['is_p0']]

    if not p0_factors:
        return

    # 随机选择一个P0因子替换
    old_factor = random.choice(p0_factors)

    # 当前已使用的P0因子
    current_p0_names = [f['name'] for f in p0_factors]

    # 可用的P0因子
    available_p0 = [f for f in p0_factors_pool if f not in current_p0_names]

    if not available_p0:
        return

    # 随机选择新因子
    new_factor_name = random.choice(available_p0)

    # 替换
    for i, f in enumerate(chromosome.factors):
        if f['name'] == old_factor['name']:
            from chromosome import extract_period
            chromosome.factors[i] = {
                'name': new_factor_name,
                'is_p0': True,
                'period': extract_period(new_factor_name)
            }
            break


def _mutate_nonp0_factor(chromosome: Chromosome, nonp0_factors_pool: List[str]):
    """替换非P0因子"""
    nonp0_factors = [f for f in chromosome.factors if not f['is_p0']]

    if not nonp0_factors:
        return

    old_factor = random.choice(nonp0_factors)
    current_nonp0_names = [f['name'] for f in nonp0_factors]
    available_nonp0 = [f for f in nonp0_factors_pool if f not in current_nonp0_names]

    if not available_nonp0:
        return

    new_factor_name = random.choice(available_nonp0)

    for i, f in enumerate(chromosome.factors):
        if f['name'] == old_factor['name']:
            from chromosome import extract_period
            chromosome.factors[i] = {
                'name': new_factor_name,
                'is_p0': False,
                'period': extract_period(new_factor_name)
            }
            break


def _mutate_threshold(chromosome: Chromosome, threshold_config: Dict[str, Any]):
    """修改阈值"""
    if not chromosome.thresholds:
        return

    # 随机选择一个阈值修改
    threshold_key = random.choice(list(chromosome.thresholds.keys()))

    if threshold_key in threshold_config:
        options = threshold_config[threshold_key]['options']
        # 随机选择新阈值
        chromosome.thresholds[threshold_key] = random.choice(options)


def merge_thresholds(
    thresholds1: Dict[str, Any],
    thresholds2: Dict[str, Any]
) -> Dict[str, Any]:
    """
    合并阈值配置

    策略：对于共同的键，随机选择一个
    """
    merged = {}
    all_keys = set(list(thresholds1.keys()) + list(thresholds2.keys()))

    for key in all_keys:
        if key in thresholds1 and key in thresholds2:
            # 随机选择
            merged[key] = random.choice([thresholds1[key], thresholds2[key]])
        elif key in thresholds1:
            merged[key] = thresholds1[key]
        else:
            merged[key] = thresholds2[key]

    return merged


def remove_duplicates_and_fill(
    factors: List[Dict[str, Any]],
    required_count: int,
    is_p0: bool
) -> List[Dict[str, Any]]:
    """
    去重并补充到所需数量

    参数:
        factors: 因子列表
        required_count: 所需数量
        is_p0: 是否为P0因子

    返回:
        List[Dict]: 去重并补充后的因子列表
    """
    seen = set()
    unique_factors = []

    for factor in factors:
        factor_name = factor['name']
        if factor_name not in seen:
            seen.add(factor_name)
            unique_factors.append(factor)

    # 如果去重后数量不足，需要补充
    # 注：实际实现需要访问因子池，这里简化处理
    # 建议在交叉前验证，避免重复

    return unique_factors[:required_count]
```

#### 关键接口

| 函数 | 功能 | 复杂度 |
|------|------|--------|
| `tournament_selection()` | 锦标赛选择 | O(k) k=锦标赛大小 |
| `select_parents()` | 选择父代 | O(N log N) N=种群大小 |
| `crossover()` | 交叉 | O(M) M=因子数 |
| `mutate()` | 变异 | O(M) |

---

### fitness.py

**职责**: 适应度评估接口封装

#### 核心逻辑

```python
"""
适应度评估模块

封装训练期和验证期的适应度计算
"""

from typing import List, Dict, Any
import numpy as np
from chromosome import Chromosome


def calculate_fitness(
    chromosome: Chromosome,
    factor_data: np.ndarray,
    factor_columns: List[str],
    backtest_params: Dict[str, Any],
    mode: str = 'train'
) -> Chromosome:
    """
    计算染色体适应度

    参数:
        chromosome: 待评估染色体
        factor_data: 因子数据数组（N×M，N=时间步，M=因子数）
        factor_columns: 因子列名列表
        backtest_params: 回测参数
        mode: 'train' 或 'validation'

    返回:
        Chromosome: 填充了适应度信息的染色体
    """
    # 1. 提取染色体使用的因子
    selected_factors = [f['name'] for f in chromosome.factors]

    # 2. 获取因子索引
    factor_indices = [
        factor_columns.index(fname)
        for fname in selected_factors
        if fname in factor_columns
    ]

    if len(factor_indices) != len(selected_factors):
        # 部分因子缺失
        print(f"警告: 染色体包含缺失因子")
        if mode == 'train':
            chromosome.train_fitness = 0.0
        return chromosome

    # 3. 提取对应列
    selected_factor_data = factor_data[:, factor_indices]

    # 4. 生成交易信号
    signals = generate_signals(
        selected_factor_data,
        chromosome.factors,
        chromosome.thresholds
    )

    # 5. 向量化回测
    backtest_result = vectorized_backtest(
        signals,
        factor_data,  # 包含价格数据
        backtest_params
    )

    # 6. 填充适应度
    if mode == 'train':
        chromosome.train_return = backtest_result['total_return']
        chromosome.train_sharpe = backtest_result['sharpe_ratio']
        chromosome.train_max_drawdown = backtest_result['max_drawdown']
        chromosome.train_win_rate = backtest_result['win_rate']

        # 适应度 = 收益50% + 夏普50%
        chromosome.train_fitness = (
            0.5 * chromosome.train_return +
            0.5 * chromosome.train_sharpe
        )

    elif mode == 'validation':
        chromosome.val_return = backtest_result['total_return']
        chromosome.val_sharpe = backtest_result['sharpe_ratio']
        chromosome.val_max_drawdown = backtest_result['max_drawdown']
        chromosome.val_win_rate = backtest_result['win_rate']

    return chromosome


def generate_signals(
    factor_data: np.ndarray,
    factors: List[Dict[str, Any]],
    thresholds: Dict[str, Any]
) -> np.ndarray:
    """
    根据因子值和阈值生成交易信号

    参数:
        factor_data: 因子数据（N×M）
        factors: 因子列表
        thresholds: 阈值配置

    返回:
        np.ndarray: 交易信号（N,）1=做多，-1=做空，0=空仓
    """
    n_bars = factor_data.shape[0]
    signals = np.zeros(n_bars, dtype=np.int8)

    # 多因子组合逻辑
    # 示例：简单投票机制
    long_votes = np.zeros(n_bars, dtype=np.int32)
    short_votes = np.zeros(n_bars, dtype=np.int32)

    for i, factor in enumerate(factors):
        factor_name = factor['name']
        factor_values = factor_data[:, i]

        if factor_name in thresholds:
            threshold = thresholds[factor_name]

            if isinstance(threshold, tuple):
                upper, lower = threshold
                # 因子值>上阈值 → 做多投票
                long_votes += (factor_values > upper).astype(np.int32)
                # 因子值<下阈值 → 做空投票
                short_votes += (factor_values < lower).astype(np.int32)

            elif isinstance(threshold, bool):
                # 布尔型阈值（如金叉信号）
                if threshold:
                    long_votes += (factor_values > 0).astype(np.int32)
                    short_votes += (factor_values < 0).astype(np.int32)

    # 投票决策
    # 策略1：简单多数（超过一半因子同意）
    n_factors = len(factors)
    threshold_votes = n_factors // 2

    signals[long_votes > threshold_votes] = 1
    signals[short_votes > threshold_votes] = -1

    return signals


def vectorized_backtest(
    signals: np.ndarray,
    factor_data: np.ndarray,
    backtest_params: Dict[str, Any]
) -> Dict[str, float]:
    """
    CPU向量化回测（反向信号出场）

    参数:
        signals: 交易信号
        factor_data: 因子数据（包含价格列）
        backtest_params: 回测参数

    返回:
        Dict: 回测结果
            {
                'total_return': 总收益率,
                'sharpe_ratio': 夏普比率,
                'max_drawdown': 最大回撤,
                'win_rate': 胜率
            }
    """
    # 引用 vectorized_backtest_standard.md 的实现
    # 这里简化为伪代码

    # 1. 提取价格数据
    # open_prices = factor_data[:, 价格列索引]
    # close_prices = factor_data[:, 价格列索引]

    # 2. 调用Numba优化的回测函数
    # result = backtest_reverse_signal_exit(signals, prices, params)

    # 3. 返回结果
    return {
        'total_return': 0.0,      # 示例值
        'sharpe_ratio': 0.0,
        'max_drawdown': 0.0,
        'win_rate': 0.0
    }


def select_top_profitable(
    population: List[Chromosome],
    top_n: int = 5
) -> List[Chromosome]:
    """
    筛选盈利的最优个体

    参数:
        population: 已评估的种群
        top_n: 选择数量

    返回:
        List[Chromosome]: 最优个体列表
    """
    # 只保留盈利个体
    profitable = [
        chrom for chrom in population
        if chrom.train_return is not None and chrom.train_return > 0
    ]

    if len(profitable) == 0:
        print("警告: 无盈利个体")
        return []

    # 按训练期适应度排序
    sorted_population = sorted(
        profitable,
        key=lambda c: c.train_fitness,
        reverse=True
    )

    return sorted_population[:top_n]
```

#### 关键接口

| 函数 | 功能 | 性能 |
|------|------|------|
| `calculate_fitness()` | 计算适应度 | O(N×M) N=时间步，M=因子数 |
| `generate_signals()` | 生成交易信号 | O(N×M) |
| `vectorized_backtest()` | 向量化回测 | O(N) Numba加速 |

---

### parallel_evaluator.py

**职责**: 多进程并行评估，SharedMemory管理

#### 核心实现

```python
"""
并行评估模块

使用multiprocessing.Pool实现多进程并行评估
使用SharedMemory实现零拷贝数据传递
"""

from multiprocessing import Pool, shared_memory
import numpy as np
from typing import List, Dict, Any
from functools import partial
from chromosome import Chromosome
from fitness import calculate_fitness


class ParallelEvaluator:
    """
    并行评估器

    功能：
    1. 创建因子数据共享内存
    2. 多进程并行评估种群
    3. 自动清理共享内存
    """

    def __init__(
        self,
        n_processes: int,
        factor_data: np.ndarray,
        factor_columns: List[str],
        backtest_params: Dict[str, Any]
    ):
        """
        初始化并行评估器

        参数:
            n_processes: 进程数（如256）
            factor_data: 因子数据（N×M）
            factor_columns: 因子列名
            backtest_params: 回测参数
        """
        self.n_processes = n_processes
        self.factor_columns = factor_columns
        self.backtest_params = backtest_params

        # 创建共享内存
        self.shm_metadata = self._create_shared_memory(factor_data)

    def _create_shared_memory(
        self,
        factor_data: np.ndarray
    ) -> Dict[str, Any]:
        """
        创建共享内存

        参数:
            factor_data: 因子数据（N×M）

        返回:
            Dict: 共享内存元数据
        """
        # 转换为float32节省内存
        factor_array = factor_data.astype(np.float32)

        # 创建共享内存
        shm = shared_memory.SharedMemory(
            create=True,
            size=factor_array.nbytes
        )

        # 写入共享内存
        shared_array = np.ndarray(
            factor_array.shape,
            dtype=factor_array.dtype,
            buffer=shm.buf
        )
        shared_array[:] = factor_array[:]

        print(f"✅ 因子数据已写入共享内存: {factor_array.nbytes / 1e9:.2f} GB")

        # 保存共享内存句柄
        self.shm = shm

        # 返回元数据
        return {
            'name': shm.name,
            'shape': factor_array.shape,
            'dtype': str(factor_array.dtype)
        }

    def evaluate_population(
        self,
        population: List[Chromosome],
        mode: str = 'train'
    ) -> List[Chromosome]:
        """
        并行评估种群

        参数:
            population: 待评估种群
            mode: 'train' 或 'validation'

        返回:
            List[Chromosome]: 评估后的种群
        """
        # 创建部分应用函数
        eval_func = partial(
            _evaluate_single_chromosome_worker,
            shm_metadata=self.shm_metadata,
            factor_columns=self.factor_columns,
            backtest_params=self.backtest_params,
            mode=mode
        )

        # 并行评估
        with Pool(self.n_processes) as pool:
            evaluated_population = pool.map(eval_func, population)

        return evaluated_population

    def cleanup(self):
        """清理共享内存"""
        if hasattr(self, 'shm'):
            self.shm.close()
            self.shm.unlink()
            print("✅ 共享内存已释放")


def _evaluate_single_chromosome_worker(
    chromosome: Chromosome,
    shm_metadata: Dict[str, Any],
    factor_columns: List[str],
    backtest_params: Dict[str, Any],
    mode: str
) -> Chromosome:
    """
    单个染色体评估（工作进程）

    参数:
        chromosome: 待评估染色体
        shm_metadata: 共享内存元数据
        factor_columns: 因子列名
        backtest_params: 回测参数
        mode: 'train' 或 'validation'

    返回:
        Chromosome: 评估后的染色体
    """
    # 1. 连接共享内存
    shm = shared_memory.SharedMemory(name=shm_metadata['name'])

    # 2. 创建numpy数组视图（零拷贝）
    factor_data = np.ndarray(
        shm_metadata['shape'],
        dtype=shm_metadata['dtype'],
        buffer=shm.buf
    )

    # 3. 计算适应度
    evaluated_chromosome = calculate_fitness(
        chromosome,
        factor_data,
        factor_columns,
        backtest_params,
        mode
    )

    # 4. 关闭共享内存句柄（不unlink）
    shm.close()

    return evaluated_chromosome
```

#### 性能优化

| 优化项 | 说明 | 效果 |
|--------|------|------|
| **SharedMemory** | 零拷贝数据传递 | 内存降低80-90% |
| **float32** | 数据类型优化 | 内存降低50% |
| **Pool.map** | 批量任务分配 | 减少进程启动开销 |
| **partial** | 部分应用函数 | 避免重复传参 |

---

### checkpoint.py

**职责**: 训练检查点保存与恢复

#### 核心实现

```python
"""
检查点管理模块

支持训练中断后恢复
"""

import os
import pickle
from typing import List, Dict, Any
from datetime import datetime
from chromosome import Chromosome


class CheckpointManager:
    """
    检查点管理器

    功能：
    1. 保存每代最优个体
    2. 保存完整种群（可选）
    3. 保存训练配置
    4. 恢复训练状态
    """

    def __init__(self, checkpoint_dir: str = './checkpoints'):
        """
        初始化检查点管理器

        参数:
            checkpoint_dir: 检查点保存目录
        """
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(checkpoint_dir, exist_ok=True)

    def save_generation(
        self,
        generation: int,
        population: List[Chromosome],
        best_individual: Chromosome,
        config: Dict[str, Any],
        save_full_population: bool = False
    ):
        """
        保存当前代

        参数:
            generation: 当前代数
            population: 当前种群
            best_individual: 最优个体
            config: 配置
            save_full_population: 是否保存完整种群
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 保存最优个体
        best_file = os.path.join(
            self.checkpoint_dir,
            f'gen_{generation:03d}_best_{timestamp}.pkl'
        )

        with open(best_file, 'wb') as f:
            pickle.dump({
                'generation': generation,
                'chromosome': best_individual.to_dict(),
                'config': config,
                'timestamp': timestamp
            }, f)

        print(f"✅ 第{generation}代最优个体已保存: {best_file}")

        # 保存完整种群（可选）
        if save_full_population:
            population_file = os.path.join(
                self.checkpoint_dir,
                f'gen_{generation:03d}_population_{timestamp}.pkl'
            )

            with open(population_file, 'wb') as f:
                pickle.dump({
                    'generation': generation,
                    'population': [c.to_dict() for c in population],
                    'config': config,
                    'timestamp': timestamp
                }, f)

            print(f"✅ 第{generation}代种群已保存: {population_file}")

    def load_latest_checkpoint(self) -> Dict[str, Any]:
        """
        加载最新检查点

        返回:
            Dict: 检查点数据
        """
        # 查找所有检查点文件
        checkpoint_files = [
            f for f in os.listdir(self.checkpoint_dir)
            if f.startswith('gen_') and f.endswith('.pkl')
        ]

        if not checkpoint_files:
            print("未找到检查点文件")
            return None

        # 排序并选择最新
        latest_file = sorted(checkpoint_files)[-1]
        latest_path = os.path.join(self.checkpoint_dir, latest_file)

        with open(latest_path, 'rb') as f:
            checkpoint_data = pickle.load(f)

        print(f"✅ 已加载检查点: {latest_file}")
        return checkpoint_data

    def resume_training(
        self,
        checkpoint_data: Dict[str, Any]
    ) -> tuple:
        """
        恢复训练

        参数:
            checkpoint_data: 检查点数据

        返回:
            (起始代数, 种群, 配置)
        """
        generation = checkpoint_data['generation']

        # 恢复种群
        if 'population' in checkpoint_data:
            population = [
                Chromosome.from_dict(c)
                for c in checkpoint_data['population']
            ]
        else:
            # 只有最优个体，需要重新初始化种群
            print("警告: 检查点只包含最优个体，无法恢复完整种群")
            population = None

        config = checkpoint_data['config']

        print(f"恢复训练从第{generation}代开始")

        return generation + 1, population, config
```

---

### config.py

**职责**: 配置管理

#### 配置结构

```python
"""
配置管理模块

统一管理遗传算法配置
"""

from typing import Dict, Any
import json


DEFAULT_CONFIG = {
    # ========== 种群参数 ==========
    'population_size': 20000,
    'generations': 10,
    'elitism_count': 5,

    # ========== 遗传算子参数 ==========
    'crossover_rate': 0.8,
    'mutation_rate': 0.1,
    'tournament_size': 3,

    # ========== 因子组合参数 ==========
    'combination_count': 20,
    'p0_count': 12,
    'p0_ratio': 0.6,

    # ========== 回测参数 ==========
    'backtest_params': {
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    },

    # ========== 并行参数 ==========
    'n_processes': 256,

    # ========== 检查点参数 ==========
    'save_every_gen': True,
    'save_full_population': False,
    'checkpoint_dir': './checkpoints',

    # ========== 输出参数 ==========
    'verbose': True,
    'output_dir': './ga_results'
}


class GAConfig:
    """遗传算法配置类"""

    def __init__(self, config_dict: Dict[str, Any] = None):
        """
        初始化配置

        参数:
            config_dict: 配置字典（覆盖默认配置）
        """
        self.config = DEFAULT_CONFIG.copy()

        if config_dict:
            self.config.update(config_dict)

    def __getitem__(self, key: str) -> Any:
        """支持字典访问"""
        return self.config[key]

    def __setitem__(self, key: str, value: Any):
        """支持字典赋值"""
        self.config[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self.config.get(key, default)

    @classmethod
    def from_json(cls, json_file: str) -> 'GAConfig':
        """从JSON文件加载配置"""
        with open(json_file, 'r', encoding='utf-8') as f:
            config_dict = json.load(f)
        return cls(config_dict)

    def save_to_json(self, json_file: str):
        """保存配置到JSON文件"""
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=4, ensure_ascii=False)
        print(f"✅ 配置已保存: {json_file}")
```

---

### ga_main.py

**职责**: 主流程控制

#### 主函数

```python
"""
遗传算法主流程

整合所有模块，实现完整的优化流程
"""

import pandas as pd
import numpy as np
from typing import Dict, Any
from datetime import datetime

from config import GAConfig
from chromosome import initialize_population
from operators import select_parents, crossover, mutate
from fitness import calculate_fitness, select_top_profitable
from parallel_evaluator import ParallelEvaluator
from checkpoint import CheckpointManager
from utils.logger import setup_logger
from utils.visualizer import plot_evolution_curve


def genetic_algorithm_optimization(
    train_data: pd.DataFrame,
    val_data: pd.DataFrame,
    config: GAConfig,
    resume_from_checkpoint: bool = False
) -> Dict[str, Any]:
    """
    遗传算法主函数

    参数:
        train_data: 训练期数据（包含多周期因子）
        val_data: 验证期数据
        config: GA配置
        resume_from_checkpoint: 是否从检查点恢复

    返回:
        Dict: 优化结果
    """
    # ========== 初始化 ==========
    logger = setup_logger(config['output_dir'])
    logger.info("遗传算法优化开始")

    # 检查点管理器
    checkpoint_mgr = CheckpointManager(config['checkpoint_dir'])

    # 准备因子池
    p0_factors_pool, nonp0_factors_pool = _prepare_factor_pools(train_data)

    # 阈值配置
    threshold_config = _get_threshold_config()

    # ========== 初始化或恢复种群 ==========
    if resume_from_checkpoint:
        checkpoint_data = checkpoint_mgr.load_latest_checkpoint()
        if checkpoint_data:
            start_gen, population, _ = checkpoint_mgr.resume_training(checkpoint_data)
        else:
            logger.warning("未找到检查点，从头开始训练")
            start_gen = 0
            population = _initialize_population(
                p0_factors_pool,
                nonp0_factors_pool,
                threshold_config,
                config
            )
    else:
        start_gen = 0
        population = _initialize_population(
            p0_factors_pool,
            nonp0_factors_pool,
            threshold_config,
            config
        )

    logger.info(f"初始种群大小: {len(population)}")

    # ========== 创建并行评估器 ==========
    train_array = train_data.values
    factor_columns = train_data.columns.tolist()

    evaluator = ParallelEvaluator(
        n_processes=config['n_processes'],
        factor_data=train_array,
        factor_columns=factor_columns,
        backtest_params=config['backtest_params']
    )

    # ========== 主循环 ==========
    best_individuals_per_gen = []

    for generation in range(start_gen, config['generations']):
        logger.info(f"\n{'='*60}")
        logger.info(f"第 {generation + 1}/{config['generations']} 代")
        logger.info(f"{'='*60}")

        # 1. 训练期评估
        logger.info(f"训练期评估中（{config['n_processes']}进程）...")
        population = evaluator.evaluate_population(population, mode='train')

        # 2. 提取适应度
        fitness_list = [c.train_fitness or 0.0 for c in population]

        # 3. 打印统计信息
        _print_generation_stats(population, generation + 1, logger)

        # 4. 验证期筛选
        logger.info("验证期筛选...")
        top_individuals = select_top_profitable(population, top_n=5)

        if top_individuals:
            # 验证期评估
            val_array = val_data.values
            val_evaluator = ParallelEvaluator(
                n_processes=config['n_processes'],
                factor_data=val_array,
                factor_columns=factor_columns,
                backtest_params=config['backtest_params']
            )

            top_individuals = val_evaluator.evaluate_population(
                top_individuals,
                mode='validation'
            )

            val_evaluator.cleanup()

            # 打印验证期结果
            _print_validation_stats(top_individuals, logger)

            # 保存本代最优
            best_individuals_per_gen.append(top_individuals[0])

        # 5. 保存检查点
        if config['save_every_gen']:
            checkpoint_mgr.save_generation(
                generation + 1,
                population,
                population[np.argmax(fitness_list)],
                config.config,
                save_full_population=config['save_full_population']
            )

        # 6. 遗传算子（如果不是最后一代）
        if generation < config['generations'] - 1:
            logger.info("遗传算子操作...")

            # 选择
            parents = select_parents(
                population,
                fitness_list,
                config['population_size'],
                config['elitism_count'],
                config['tournament_size']
            )

            # 交叉和变异
            new_population = _generate_offspring(
                parents,
                config,
                p0_factors_pool,
                nonp0_factors_pool,
                threshold_config
            )

            population = new_population
            logger.info(f"新种群大小: {len(population)}")

    # ========== 最终评估 ==========
    logger.info(f"\n{'='*60}")
    logger.info("最终评估")
    logger.info(f"{'='*60}")

    # 选出验证期夏普最高的个体
    best_overall = max(
        best_individuals_per_gen,
        key=lambda c: c.val_sharpe or 0.0
    )

    _print_final_results(best_overall, logger)

    # ========== 清理 ==========
    evaluator.cleanup()

    # ========== 返回结果 ==========
    return {
        'best_individual': best_overall,
        'best_per_generation': best_individuals_per_gen,
        'final_population': population
    }


def _prepare_factor_pools(data: pd.DataFrame) -> tuple:
    """准备因子池"""
    # 引用P0因子定义
    from factor_verification import P0_FACTORS_ALL

    # 多周期扩展
    p0_factors_pool = []
    for period in ['1m', '5m', '15m']:
        p0_factors_pool.extend([f + f'_{period}' for f in P0_FACTORS_ALL])

    # 非P0因子
    all_factors = data.columns.tolist()
    nonp0_factors_pool = [f for f in all_factors if f not in p0_factors_pool]

    return p0_factors_pool, nonp0_factors_pool


def _get_threshold_config() -> Dict[str, Any]:
    """获取阈值配置"""
    # 引用 factor-combination-rules.md
    return {
        'p0_skdj_k_1m': {
            'options': [(70, 30), (80, 20), (90, 10)]
        },
        'p0_rsi_1m': {
            'options': [(60, 40), (70, 30), (80, 20)]
        },
        # ... 更多阈值配置
    }


def _initialize_population(
    p0_factors_pool,
    nonp0_factors_pool,
    threshold_config,
    config
):
    """初始化种群"""
    return initialize_population(
        p0_factors_pool,
        nonp0_factors_pool,
        config['combination_count'],
        config['p0_count'],
        threshold_config,
        config['population_size']
    )


def _generate_offspring(
    parents,
    config,
    p0_factors_pool,
    nonp0_factors_pool,
    threshold_config
):
    """生成子代"""
    new_population = []

    # 精英保留
    elites = parents[:config['elitism_count']]
    new_population.extend(elites)

    # 交叉和变异
    import random
    while len(new_population) < config['population_size']:
        parent1, parent2 = random.sample(parents, 2)

        child1, child2 = crossover(
            parent1,
            parent2,
            config['crossover_rate'],
            config['p0_count'],
            config['combination_count']
        )

        child1 = mutate(
            child1,
            config['mutation_rate'],
            p0_factors_pool,
            nonp0_factors_pool,
            threshold_config,
            config['p0_ratio']
        )

        child2 = mutate(
            child2,
            config['mutation_rate'],
            p0_factors_pool,
            nonp0_factors_pool,
            threshold_config,
            config['p0_ratio']
        )

        new_population.append(child1)
        if len(new_population) < config['population_size']:
            new_population.append(child2)

    return new_population[:config['population_size']]


def _print_generation_stats(population, generation, logger):
    """打印代统计信息"""
    fitness_values = [c.train_fitness for c in population if c.train_fitness is not None]

    if fitness_values:
        logger.info(f"\n训练期统计:")
        logger.info(f"  平均适应度: {np.mean(fitness_values):.4f}")
        logger.info(f"  最大适应度: {np.max(fitness_values):.4f}")
        logger.info(f"  最小适应度: {np.min(fitness_values):.4f}")


def _print_validation_stats(individuals, logger):
    """打印验证期统计信息"""
    logger.info(f"\n验证期结果:")
    for i, ind in enumerate(individuals):
        logger.info(f"  Top{i+1}: 收益={ind.val_return:.2%}, 夏普={ind.val_sharpe:.2f}")


def _print_final_results(best, logger):
    """打印最终结果"""
    logger.info(f"\n最优个体:")
    logger.info(f"  训练期收益: {best.train_return:.2%}")
    logger.info(f"  训练期夏普: {best.train_sharpe:.2f}")
    logger.info(f"  验证期收益: {best.val_return:.2%}")
    logger.info(f"  验证期夏普: {best.val_sharpe:.2f}")
    logger.info(f"  验证期最大回撤: {best.val_max_drawdown:.2%}")
    logger.info(f"  验证期胜率: {best.val_win_rate:.2%}")
```

---

## 数据流图

### 整体数据流

```
输入数据（多周期因子）
        ↓
┌───────────────────────────────┐
│  初始化种群（20000个染色体）   │
│  - 随机选择因子组合            │
│  - 随机分配阈值                │
└───────────────────────────────┘
        ↓
┌───────────────────────────────┐
│  创建SharedMemory              │
│  - 因子数据写入共享内存        │
│  - 返回元数据                  │
└───────────────────────────────┘
        ↓
┌───────────────────────────────┐
│  并行评估（256进程）           │
│  - 每个进程连接SharedMemory    │
│  - 生成交易信号                │
│  - 向量化回测                  │
│  - 计算适应度                  │
└───────────────────────────────┘
        ↓
┌───────────────────────────────┐
│  验证期筛选（Top5）            │
│  - 选择盈利个体                │
│  - 验证期回测                  │
│  - 记录性能                    │
└───────────────────────────────┘
        ↓
┌───────────────────────────────┐
│  遗传算子操作                  │
│  - 选择（锦标赛+精英）         │
│  - 交叉（保持P0占比）          │
│  - 变异（替换因子/修改阈值）   │
└───────────────────────────────┘
        ↓
┌───────────────────────────────┐
│  检查点保存                    │
│  - 保存最优个体                │
│  - 保存种群（可选）            │
└───────────────────────────────┘
        ↓
    迭代10代
        ↓
┌───────────────────────────────┐
│  最终评估                      │
│  - 选出验证期最优              │
│  - 生成VnPy策略代码            │
│  - 输出完整报告                │
└───────────────────────────────┘
```

### 单代数据流

```
第N代种群 (20000个染色体)
        ↓
┌─────────────────────────────────────┐
│  ParallelEvaluator.evaluate_population()
│
│  ┌─── Worker 1 ───┐
│  │ 连接SharedMemory │
│  │ 评估Chromosome  │
│  │ 返回适应度      │
│  └─────────────────┘
│
│  ┌─── Worker 2 ───┐
│  │ ...            │
│  └─────────────────┘
│
│  ┌─── Worker 256 ──┐
│  │ ...            │
│  └─────────────────┘
└─────────────────────────────────────┘
        ↓
评估后种群 (包含适应度)
        ↓
┌─────────────────────────────────────┐
│  select_top_profitable()              │
│  - 筛选盈利个体                       │
│  - 排序                               │
│  - 返回Top5                           │
└─────────────────────────────────────┘
        ↓
Top5个体
        ↓
┌─────────────────────────────────────┐
│  验证期评估（再次并行）               │
│  - 使用验证期数据                     │
│  - 计算验证期性能                     │
└─────────────────────────────────────┘
        ↓
验证期结果
        ↓
┌─────────────────────────────────────┐
│  select_parents()                     │
│  - 精英保留（Top5）                   │
│  - 锦标赛选择（19995个）              │
└─────────────────────────────────────┘
        ↓
父代种群 (20000个)
        ↓
┌─────────────────────────────────────┐
│  交叉 + 变异                          │
│  - 随机配对                           │
│  - 交叉生成子代                       │
│  - 变异子代                           │
└─────────────────────────────────────┘
        ↓
第N+1代种群 (20000个染色体)
```

---

## 并行评估流程

### SharedMemory架构

```
主进程
├── 创建SharedMemory
│   └── 写入因子数据（2-5GB）
│
├── 启动256个Worker进程
│   └── 传递SharedMemory元数据（name, shape, dtype）
│
└── 等待所有Worker完成

Worker进程 1
├── 连接SharedMemory（零拷贝）
├── 创建numpy数组视图
├── 评估Chromosome 1
│   ├── 提取因子
│   ├── 生成信号
│   └── 向量化回测
├── 返回结果
└── 关闭SharedMemory句柄

Worker进程 2
├── 连接SharedMemory（零拷贝）
├── ...
└── 关闭SharedMemory句柄

...

Worker进程 256
├── 连接SharedMemory（零拷贝）
├── ...
└── 关闭SharedMemory句柄

主进程
├── 收集所有结果
├── 更新种群适应度
└── 清理SharedMemory（unlink）
```

### 并行性能分析

**假设**:
- 种群大小: 20,000
- 进程数: 256
- 单个回测时间: 0.1秒

**串行执行**:
```
总时间 = 20000 × 0.1秒 = 2000秒 ≈ 33分钟
```

**并行执行（256进程）**:
```
每个进程处理: 20000 / 256 ≈ 78个染色体
单进程时间: 78 × 0.1秒 = 7.8秒
总时间: 7.8秒 + 通信开销（约1秒） ≈ 9秒
```

**加速比**:
```
加速比 = 2000 / 9 ≈ 222倍
效率 = 222 / 256 ≈ 87%
```

---

## SharedMemory管理

### 内存生命周期

```
阶段1: 创建
┌─────────────────────────────────────┐
│  ParallelEvaluator.__init__()        │
│  - 转换数据为float32                 │
│  - 创建SharedMemory                  │
│  - 写入数据                          │
│  - 保存元数据                        │
└─────────────────────────────────────┘

阶段2: 使用
┌─────────────────────────────────────┐
│  evaluate_population()               │
│  - 启动Worker进程                    │
│  - 传递元数据                        │
│  - Worker连接SharedMemory            │
│  - Worker读取数据（零拷贝）          │
│  - Worker关闭句柄                    │
└─────────────────────────────────────┘

阶段3: 清理
┌─────────────────────────────────────┐
│  ParallelEvaluator.cleanup()         │
│  - 主进程关闭句柄                    │
│  - 主进程unlink（释放内存）          │
└─────────────────────────────────────┘
```

### 内存优化策略

| 优化项 | 实现 | 收益 |
|--------|------|------|
| **零拷贝** | SharedMemory | 避免N×数据大小 |
| **float32** | astype(np.float32) | 内存减半 |
| **按需连接** | Worker按需连接 | 减少内存占用 |
| **及时关闭** | Worker完成后立即close() | 释放句柄 |

### 内存预算（服务器384GB）

```
因子数据（SharedMemory）:     5 GB
种群数据（20000个体）:       20 GB
回测中间结果（256进程）:     50 GB
操作系统预留:               50 GB
----------------------------------------
总计:                      125 GB
可用buffer:                259 GB
```

**安全边界**: 内存使用<300GB时系统稳定运行

---

## 性能优化策略

### 1. CPU优化

| 优化项 | 实现 | 效果 |
|--------|------|------|
| **Numba JIT** | @njit装饰回测函数 | 10-100倍加速 |
| **向量化** | 避免Python循环 | 5-20倍加速 |
| **并行评估** | multiprocessing.Pool | 线性加速（256核） |
| **GIL释放** | @njit(nogil=True) | 真正并行 |

### 2. 内存优化

| 优化项 | 实现 | 效果 |
|--------|------|------|
| **SharedMemory** | 零拷贝数据传递 | 内存降低80-90% |
| **float32** | 数据类型优化 | 内存减半 |
| **及时释放** | 每代清理淘汰个体 | 避免内存泄漏 |
| **分批评估** | 大种群分批 | 降低峰值内存 |

### 3. I/O优化

| 优化项 | 实现 | 效果 |
|--------|------|------|
| **检查点** | 定期保存 | 避免重复计算 |
| **压缩存储** | pickle + gzip | 减少磁盘占用 |
| **异步写入** | 后台线程保存 | 不阻塞训练 |

### 4. 算法优化

| 优化项 | 实现 | 效果 |
|--------|------|------|
| **精英保留** | 保留Top5 | 加速收敛 |
| **自适应变异** | 动态调整变异率 | 平衡探索/利用 |
| **早停** | 连续N代无改进则停止 | 节省时间 |

---

## 总结

### 模块职责清晰

- **chromosome.py**: 数据结构和验证
- **operators.py**: 遗传算子实现
- **fitness.py**: 适应度评估
- **parallel_evaluator.py**: 并行计算和内存管理
- **checkpoint.py**: 训练状态管理
- **config.py**: 配置管理
- **ga_main.py**: 流程控制

### 关键技术点

1. **SharedMemory**: 零拷贝数据传递，内存优化90%
2. **多进程并行**: 256核CPU，加速200倍
3. **Numba JIT**: 向量化回测，加速10-100倍
4. **检查点机制**: 支持训练中断恢复
5. **P0占比约束**: 保证遗传算子有效性

### 性能指标

| 指标 | 目标值 |
|------|--------|
| 种群大小 | 20,000 |
| 迭代代数 | 10代 |
| 单代评估时间 | <10秒 |
| 总训练时间 | <2分钟 |
| 内存占用 | <300GB |

---

**文档结束**

📅 创建日期: 2026-02-01
✍️ 作者: Claude Code
📌 版本: v1.0
