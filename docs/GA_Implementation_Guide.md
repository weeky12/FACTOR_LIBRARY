# GA Optimizer 实施指南

**版本**: v1.0
**创建日期**: 2026-02-01
**适用范围**: CTA遗传算法因子优化系统
**执行环境**: 服务器（256核CPU + 384GB内存）

---

## 📋 文档概述

本指南提供遗传算法优化器的完整实施方案，包括4个阶段的开发步骤、详细的代码框架、验证清单和性能优化建议。

### 依赖文档

- `4-guides/genetic-algorithm-optimization.md` - 遗传算法主控文档
- `2-core-rules/factor-combination-rules.md` - 因子组合规则
- `2-core-rules/fitness-evaluation-rules.md` - 适应度评估规则
- `2-core-rules/vectorized_backtest_standard.md` - 向量化回测标准
- `2-core-rules/backtest_exit_strategy.md` - 反向信号出场规则

---

## 🎯 实施阶段

### 阶段概览

| 阶段 | 名称 | 核心任务 | 预计工期 | 验证标准 |
|------|------|---------|---------|---------|
| **阶段1** | 基础框架 | 染色体编码、种群初始化 | 2天 | 单元测试通过 |
| **阶段2** | 评估模块 | 信号生成、回测评估 | 3天 | 回测结果正确 |
| **阶段3** | 辅助功能 | 内存管理、日志输出 | 2天 | 内存稳定 |
| **阶段4** | 集成测试 | 完整流程、服务器验证 | 3天 | 10代优化成功 |

**总工期**: 10天

---

### 阶段1: 基础框架

#### 1.1 目标

- 实现染色体编码结构
- 实现遗传算子（选择、交叉、变异）
- 实现种群初始化
- 实现配置管理

#### 1.2 核心文件

```
ga_optimizer/
├── chromosome.py          # 染色体编码
├── operators.py           # 遗传算子
├── config.py             # 配置管理
└── utils.py              # 工具函数
```

#### 1.3 开发顺序

1. **第1天上午**: `chromosome.py` + `config.py`
2. **第1天下午**: `utils.py` + 单元测试
3. **第2天上午**: `operators.py` (选择算子)
4. **第2天下午**: `operators.py` (交叉、变异算子) + 单元测试

#### 1.4 验证标准

- [ ] 染色体编码/解码正确
- [ ] P0占比验证通过
- [ ] 因子不重复验证通过
- [ ] 遗传算子输出合法
- [ ] 种群初始化2万个体<10秒

---

### 阶段2: 评估模块

#### 2.1 目标

- 实现信号生成逻辑
- 实现适应度评估
- 集成向量化回测引擎
- 实现并行评估

#### 2.2 核心文件

```
ga_optimizer/
├── signal_generator.py    # 信号生成
├── fitness_evaluator.py   # 适应度评估
└── backtest_wrapper.py    # 回测封装
```

#### 2.3 开发顺序

1. **第1天上午**: `signal_generator.py` (单因子信号)
2. **第1天下午**: `signal_generator.py` (信号组合)
3. **第2天上午**: `backtest_wrapper.py` (回测集成)
4. **第2天下午**: `fitness_evaluator.py` (适应度计算)
5. **第3天**: 并行评估 + 单元测试

#### 2.4 验证标准

- [ ] 信号生成逻辑正确
- [ ] 反向信号出场实现正确
- [ ] 适应度计算符合公式
- [ ] 单个体评估<1秒
- [ ] 2万个体并行评估<5分钟(256核)

---

### 阶段3: 辅助功能

#### 3.1 目标

- 实现共享内存管理
- 实现内存自动释放
- 实现日志和报告
- 实现进度监控

#### 3.2 核心文件

```
ga_optimizer/
├── memory_manager.py      # 内存管理
├── logger.py             # 日志系统
└── reporter.py           # 报告生成
```

#### 3.3 开发顺序

1. **第1天上午**: `memory_manager.py` (共享内存)
2. **第1天下午**: `memory_manager.py` (自动释放)
3. **第2天上午**: `logger.py` + `reporter.py`
4. **第2天下午**: 集成测试

#### 3.4 验证标准

- [ ] 共享内存创建成功
- [ ] 内存占用稳定(<100GB)
- [ ] 淘汰个体自动释放
- [ ] 日志输出完整
- [ ] 报告格式正确

---

### 阶段4: 集成测试

#### 4.1 目标

- 完整流程测试
- 服务器验证
- 性能优化
- 文档完善

#### 4.2 核心文件

```
ga_optimizer/
├── main.py               # 主入口
├── optimizer.py          # 优化器主类
└── tests/                # 测试脚本
```

#### 4.3 开发顺序

1. **第1天**: 本地完整测试(小数据集)
2. **第2天**: 服务器部署和验证
3. **第3天**: 性能优化和文档

#### 4.4 验证标准

- [ ] 本地10代优化成功
- [ ] 服务器10代优化成功
- [ ] 内存稳定性验证
- [ ] 性能达标(见性能基准)
- [ ] 文档完整

---

## 📝 开发指南

### chromosome.py 开发指南

#### 文件职责

实现染色体的编码、解码、验证功能。

#### 核心类和方法

```python
"""
染色体编码模块

实现遗传算法的染色体表示和验证
"""

import random
from typing import List, Dict, Tuple, Any
import numpy as np


class Chromosome:
    """
    染色体类

    表示一个因子组合方案，包含：
    - 因子列表（10/20/30个）
    - 阈值配置
    - 适应度信息
    """

    def __init__(self, factors: List[Dict], thresholds: Dict[str, Any],
                 combination_count: int, p0_count: int):
        """
        初始化染色体

        参数:
            factors: 因子列表
                [{'name': 'p0_dkx_cross_1m', 'is_p0': True, 'period': '1m'}, ...]
            thresholds: 阈值配置
                {'p0_skdj_k_5m': (80, 20), ...}
            combination_count: 因子组合数（10/20/30）
            p0_count: P0因子数量
        """
        self.factors = factors
        self.thresholds = thresholds
        self.combination_count = combination_count
        self.p0_count = p0_count

        # 适应度信息（评估后填充）
        self.train_return = 0.0
        self.train_sharpe = 0.0
        self.train_max_drawdown = 0.0
        self.train_fitness = 0.0

        self.val_return = None
        self.val_sharpe = None
        self.val_max_drawdown = None

    def to_dict(self) -> Dict:
        """
        转换为字典格式

        返回:
            dict: 染色体字典表示
        """
        return {
            'factors': self.factors,
            'thresholds': self.thresholds,
            'combination_count': self.combination_count,
            'p0_count': self.p0_count,
            'train_return': self.train_return,
            'train_sharpe': self.train_sharpe,
            'train_max_drawdown': self.train_max_drawdown,
            'train_fitness': self.train_fitness,
            'val_return': self.val_return,
            'val_sharpe': self.val_sharpe,
            'val_max_drawdown': self.val_max_drawdown
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Chromosome':
        """
        从字典创建染色体

        参数:
            data: 染色体字典

        返回:
            Chromosome: 染色体对象
        """
        chromosome = cls(
            factors=data['factors'],
            thresholds=data['thresholds'],
            combination_count=data['combination_count'],
            p0_count=data['p0_count']
        )

        # 恢复适应度信息
        chromosome.train_return = data.get('train_return', 0.0)
        chromosome.train_sharpe = data.get('train_sharpe', 0.0)
        chromosome.train_max_drawdown = data.get('train_max_drawdown', 0.0)
        chromosome.train_fitness = data.get('train_fitness', 0.0)

        chromosome.val_return = data.get('val_return')
        chromosome.val_sharpe = data.get('val_sharpe')
        chromosome.val_max_drawdown = data.get('val_max_drawdown')

        return chromosome

    def copy(self) -> 'Chromosome':
        """
        深拷贝染色体

        返回:
            Chromosome: 新的染色体对象
        """
        import copy
        return Chromosome.from_dict(copy.deepcopy(self.to_dict()))

    def get_factor_names(self) -> List[str]:
        """
        获取所有因子名称

        返回:
            list: 因子名称列表
        """
        return [f['name'] for f in self.factors]

    def get_p0_factors(self) -> List[Dict]:
        """
        获取P0因子列表

        返回:
            list: P0因子列表
        """
        return [f for f in self.factors if f['is_p0']]

    def get_nonp0_factors(self) -> List[Dict]:
        """
        获取非P0因子列表

        返回:
            list: 非P0因子列表
        """
        return [f for f in self.factors if not f['is_p0']]


class ChromosomeValidator:
    """
    染色体验证器

    验证染色体是否符合约束条件
    """

    @staticmethod
    def validate_p0_ratio(chromosome: Chromosome, required_ratio: float = 0.6,
                         tolerance: float = 0.05) -> Tuple[bool, str]:
        """
        验证P0因子占比

        参数:
            chromosome: 染色体对象
            required_ratio: 要求的P0占比（默认60%）
            tolerance: 允许的误差范围（默认±5%）

        返回:
            tuple: (是否合法, 错误信息)
        """
        total = len(chromosome.factors)
        p0_count = len(chromosome.get_p0_factors())

        actual_ratio = p0_count / total if total > 0 else 0

        if abs(actual_ratio - required_ratio) > tolerance:
            return False, f"P0占比不符合要求: {actual_ratio:.1%} (要求 {required_ratio:.1%})"

        return True, ""

    @staticmethod
    def validate_no_duplicate(chromosome: Chromosome) -> Tuple[bool, str]:
        """
        验证因子不重复

        参数:
            chromosome: 染色体对象

        返回:
            tuple: (是否合法, 错误信息)
        """
        factor_names = chromosome.get_factor_names()
        unique_names = set(factor_names)

        if len(factor_names) != len(unique_names):
            duplicates = [name for name in factor_names if factor_names.count(name) > 1]
            return False, f"发现重复因子: {set(duplicates)}"

        return True, ""

    @staticmethod
    def validate_threshold_range(chromosome: Chromosome,
                                threshold_config: Dict) -> Tuple[bool, str]:
        """
        验证阈值在预定义范围内

        参数:
            chromosome: 染色体对象
            threshold_config: 阈值配置

        返回:
            tuple: (是否合法, 错误信息)
        """
        for factor_name, threshold in chromosome.thresholds.items():
            if factor_name not in threshold_config:
                return False, f"未定义的因子阈值: {factor_name}"

            valid_options = threshold_config[factor_name]['options']
            if threshold not in valid_options:
                return False, f"阈值不在预定义范围: {factor_name} = {threshold}"

        return True, ""

    @staticmethod
    def validate(chromosome: Chromosome, config: Dict) -> Tuple[bool, List[str]]:
        """
        完整验证染色体

        参数:
            chromosome: 染色体对象
            config: 配置字典
                - p0_ratio: P0占比要求
                - threshold_config: 阈值配置
                - p0_factors: P0因子池
                - all_factors: 所有因子池

        返回:
            tuple: (是否合法, 错误信息列表)
        """
        errors = []

        # 验证P0占比
        is_valid, error = ChromosomeValidator.validate_p0_ratio(
            chromosome, config.get('p0_ratio', 0.6)
        )
        if not is_valid:
            errors.append(error)

        # 验证因子不重复
        is_valid, error = ChromosomeValidator.validate_no_duplicate(chromosome)
        if not is_valid:
            errors.append(error)

        # 验证阈值范围
        is_valid, error = ChromosomeValidator.validate_threshold_range(
            chromosome, config.get('threshold_config', {})
        )
        if not is_valid:
            errors.append(error)

        # 验证因子存在性
        p0_pool = set(config.get('p0_factors', []))
        all_pool = set(config.get('all_factors', []))

        for factor in chromosome.factors:
            if factor['is_p0'] and factor['name'] not in p0_pool:
                errors.append(f"P0因子不存在: {factor['name']}")
            elif not factor['is_p0'] and factor['name'] not in all_pool:
                errors.append(f"非P0因子不存在: {factor['name']}")

        return len(errors) == 0, errors


def extract_period(factor_name: str) -> str:
    """
    从因子名称提取周期

    参数:
        factor_name: 因子名称（如 'p0_dkx_cross_1m'）

    返回:
        str: 周期字符串（'1m', '5m', '15m'等）
    """
    if '_1m' in factor_name:
        return '1m'
    elif '_5m' in factor_name:
        return '5m'
    elif '_15m' in factor_name:
        return '15m'
    elif '_30m' in factor_name:
        return '30m'
    elif '_1h' in factor_name:
        return '1h'
    else:
        return '1m'  # 默认


def create_random_chromosome(p0_factors: List[str], nonp0_factors: List[str],
                            combination_count: int, p0_count: int,
                            threshold_config: Dict) -> Chromosome:
    """
    创建随机染色体

    参数:
        p0_factors: P0因子池
        nonp0_factors: 非P0因子池
        combination_count: 因子组合数
        p0_count: P0因子数量
        threshold_config: 阈值配置

    返回:
        Chromosome: 随机生成的染色体
    """
    # 随机选择P0因子
    p0_selected = random.sample(p0_factors, p0_count)

    # 随机选择非P0因子
    nonp0_count = combination_count - p0_count
    nonp0_selected = random.sample(nonp0_factors, nonp0_count)

    # 构建因子列表
    factors = []
    thresholds = {}

    # 添加P0因子
    for factor_name in p0_selected:
        factors.append({
            'name': factor_name,
            'is_p0': True,
            'period': extract_period(factor_name)
        })

        # 随机选择阈值（如果有）
        if factor_name in threshold_config:
            options = threshold_config[factor_name]['options']
            thresholds[factor_name] = random.choice(options)

    # 添加非P0因子
    for factor_name in nonp0_selected:
        factors.append({
            'name': factor_name,
            'is_p0': False,
            'period': extract_period(factor_name)
        })

    return Chromosome(factors, thresholds, combination_count, p0_count)
```

#### 单元测试

```python
"""
chromosome.py 单元测试
"""

import unittest
from chromosome import (
    Chromosome, ChromosomeValidator,
    create_random_chromosome, extract_period
)


class TestChromosome(unittest.TestCase):
    """染色体类测试"""

    def setUp(self):
        """测试前准备"""
        self.factors = [
            {'name': 'p0_dkx_cross_1m', 'is_p0': True, 'period': '1m'},
            {'name': 'p0_skdj_k_5m', 'is_p0': True, 'period': '5m'},
            {'name': 'sma_5_1m', 'is_p0': False, 'period': '1m'},
        ]
        self.thresholds = {'p0_skdj_k_5m': (80, 20)}

    def test_init(self):
        """测试初始化"""
        chrom = Chromosome(self.factors, self.thresholds, 3, 2)
        self.assertEqual(chrom.combination_count, 3)
        self.assertEqual(chrom.p0_count, 2)

    def test_to_dict(self):
        """测试字典转换"""
        chrom = Chromosome(self.factors, self.thresholds, 3, 2)
        data = chrom.to_dict()
        self.assertIn('factors', data)
        self.assertIn('thresholds', data)

    def test_from_dict(self):
        """测试从字典创建"""
        chrom1 = Chromosome(self.factors, self.thresholds, 3, 2)
        data = chrom1.to_dict()
        chrom2 = Chromosome.from_dict(data)
        self.assertEqual(chrom1.combination_count, chrom2.combination_count)

    def test_copy(self):
        """测试深拷贝"""
        chrom1 = Chromosome(self.factors, self.thresholds, 3, 2)
        chrom2 = chrom1.copy()
        self.assertIsNot(chrom1, chrom2)
        self.assertEqual(chrom1.combination_count, chrom2.combination_count)


class TestValidator(unittest.TestCase):
    """验证器测试"""

    def test_validate_p0_ratio(self):
        """测试P0占比验证"""
        factors = [
            {'name': 'p0_dkx_1m', 'is_p0': True, 'period': '1m'},
            {'name': 'p0_skdj_1m', 'is_p0': True, 'period': '1m'},
            {'name': 'sma_5_1m', 'is_p0': False, 'period': '1m'},
        ]
        chrom = Chromosome(factors, {}, 3, 2)

        is_valid, error = ChromosomeValidator.validate_p0_ratio(chrom, 0.6)
        self.assertTrue(is_valid)

    def test_validate_no_duplicate(self):
        """测试重复验证"""
        factors = [
            {'name': 'p0_dkx_1m', 'is_p0': True, 'period': '1m'},
            {'name': 'p0_dkx_1m', 'is_p0': True, 'period': '1m'},  # 重复
        ]
        chrom = Chromosome(factors, {}, 2, 2)

        is_valid, error = ChromosomeValidator.validate_no_duplicate(chrom)
        self.assertFalse(is_valid)


class TestUtils(unittest.TestCase):
    """工具函数测试"""

    def test_extract_period(self):
        """测试周期提取"""
        self.assertEqual(extract_period('p0_dkx_1m'), '1m')
        self.assertEqual(extract_period('p0_dkx_5m'), '5m')
        self.assertEqual(extract_period('sma_5'), '1m')  # 默认

    def test_create_random_chromosome(self):
        """测试随机染色体生成"""
        p0_factors = ['p0_a_1m', 'p0_b_1m', 'p0_c_1m']
        nonp0_factors = ['f1_1m', 'f2_1m']

        chrom = create_random_chromosome(
            p0_factors, nonp0_factors,
            combination_count=3, p0_count=2,
            threshold_config={}
        )

        self.assertEqual(len(chrom.factors), 3)
        self.assertEqual(len(chrom.get_p0_factors()), 2)


if __name__ == '__main__':
    unittest.main()
```

---

### operators.py 开发指南

#### 文件职责

实现遗传算法的三大算子：选择、交叉、变异。

#### 核心函数

```python
"""
遗传算子模块

实现选择、交叉、变异算子
"""

import random
from typing import List, Tuple, Dict
import numpy as np
from chromosome import Chromosome, create_random_chromosome


# ========== 选择算子 ==========

def tournament_selection(population: List[Chromosome],
                        fitness_list: List[float],
                        tournament_size: int = 3) -> Chromosome:
    """
    锦标赛选择

    从种群中随机选择tournament_size个个体
    返回其中适应度最高的个体

    参数:
        population: 种群列表
        fitness_list: 适应度列表
        tournament_size: 锦标赛大小

    返回:
        Chromosome: 选中的个体
    """
    # 随机选择参赛个体
    tournament_indices = random.sample(range(len(population)), tournament_size)

    # 找出适应度最高的
    best_idx = max(tournament_indices, key=lambda i: fitness_list[i])

    return population[best_idx].copy()


def select_parents(population: List[Chromosome],
                   fitness_list: List[float],
                   config: Dict) -> List[Chromosome]:
    """
    选择父代种群

    参数:
        population: 当前种群
        fitness_list: 适应度列表
        config: 配置字典
            - population_size: 种群大小
            - elitism_count: 精英保留数量
            - tournament_size: 锦标赛大小

    返回:
        list: 父代种群
    """
    population_size = config['population_size']
    elitism_count = config['elitism_count']

    # 精英保留：直接复制最优的elitism_count个个体
    sorted_indices = sorted(
        range(len(population)),
        key=lambda i: fitness_list[i],
        reverse=True
    )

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


# ========== 交叉算子 ==========

def crossover(parent1: Chromosome, parent2: Chromosome,
             config: Dict) -> Tuple[Chromosome, Chromosome]:
    """
    交叉算子（保持P0占比约束）

    参数:
        parent1: 父代1
        parent2: 父代2
        config: 配置字典
            - crossover_rate: 交叉概率
            - combination_count: 因子组合数
            - p0_count: P0因子数量

    返回:
        tuple: (子代1, 子代2)
    """
    # 随机决定是否交叉
    if random.random() > config.get('crossover_rate', 0.8):
        return parent1.copy(), parent2.copy()

    # 分离P0和非P0因子
    p1_p0_factors = parent1.get_p0_factors()
    p1_nonp0_factors = parent1.get_nonp0_factors()

    p2_p0_factors = parent2.get_p0_factors()
    p2_nonp0_factors = parent2.get_nonp0_factors()

    # 交叉点（保持各自的P0和非P0数量）
    if len(p1_p0_factors) > 1:
        p0_crossover_point = random.randint(1, len(p1_p0_factors) - 1)
    else:
        p0_crossover_point = 0

    if len(p1_nonp0_factors) > 1:
        nonp0_crossover_point = random.randint(1, len(p1_nonp0_factors) - 1)
    else:
        nonp0_crossover_point = 0

    # 生成子代1
    child1_p0 = p1_p0_factors[:p0_crossover_point] + p2_p0_factors[p0_crossover_point:]
    child1_nonp0 = p1_nonp0_factors[:nonp0_crossover_point] + p2_nonp0_factors[nonp0_crossover_point:]

    # 生成子代2
    child2_p0 = p2_p0_factors[:p0_crossover_point] + p1_p0_factors[p0_crossover_point:]
    child2_nonp0 = p2_nonp0_factors[:nonp0_crossover_point] + p1_nonp0_factors[nonp0_crossover_point:]

    # 去重（保持所需数量）
    child1_p0 = remove_duplicates_keep_order(child1_p0, config['p0_count'])
    child1_nonp0 = remove_duplicates_keep_order(
        child1_nonp0,
        config['combination_count'] - config['p0_count']
    )

    child2_p0 = remove_duplicates_keep_order(child2_p0, config['p0_count'])
    child2_nonp0 = remove_duplicates_keep_order(
        child2_nonp0,
        config['combination_count'] - config['p0_count']
    )

    # 构建子代染色体
    child1 = Chromosome(
        factors=child1_p0 + child1_nonp0,
        thresholds=merge_thresholds(parent1.thresholds, parent2.thresholds),
        combination_count=config['combination_count'],
        p0_count=config['p0_count']
    )

    child2 = Chromosome(
        factors=child2_p0 + child2_nonp0,
        thresholds=merge_thresholds(parent2.thresholds, parent1.thresholds),
        combination_count=config['combination_count'],
        p0_count=config['p0_count']
    )

    return child1, child2


def remove_duplicates_keep_order(factors: List[Dict],
                                 required_count: int) -> List[Dict]:
    """
    去重并保持所需数量

    参数:
        factors: 因子列表
        required_count: 所需数量

    返回:
        list: 去重后的因子列表
    """
    seen = set()
    unique_factors = []

    for factor in factors:
        factor_name = factor['name']
        if factor_name not in seen:
            seen.add(factor_name)
            unique_factors.append(factor)

    # 如果去重后数量不足，保持原样（后续会补充）
    return unique_factors[:required_count]


def merge_thresholds(thresholds1: Dict, thresholds2: Dict) -> Dict:
    """
    合并阈值配置

    参数:
        thresholds1: 阈值配置1
        thresholds2: 阈值配置2

    返回:
        dict: 合并后的阈值配置
    """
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


# ========== 变异算子 ==========

def mutate(chromosome: Chromosome, config: Dict,
          p0_factors_pool: List[str], nonp0_factors_pool: List[str],
          threshold_config: Dict) -> Chromosome:
    """
    变异算子

    可能的变异操作：
    1. 替换因子（保持P0占比）
    2. 修改阈值

    参数:
        chromosome: 染色体
        config: 配置字典
            - mutation_rate: 变异概率
            - p0_ratio: P0占比
        p0_factors_pool: P0因子池
        nonp0_factors_pool: 非P0因子池
        threshold_config: 阈值配置

    返回:
        Chromosome: 变异后的染色体
    """
    # 随机决定是否变异
    if random.random() > config.get('mutation_rate', 0.1):
        return chromosome

    mutated = chromosome.copy()

    # 变异类型1: 替换因子（50%概率）
    if random.random() < 0.5:
        # 随机选择替换P0还是非P0因子
        if random.random() < config.get('p0_ratio', 0.6):
            # 替换P0因子
            p0_factors = mutated.get_p0_factors()
            if p0_factors:
                old_factor = random.choice(p0_factors)
                current_p0_names = [f['name'] for f in p0_factors]
                available_p0 = [f for f in p0_factors_pool if f not in current_p0_names]

                if available_p0:
                    new_factor_name = random.choice(available_p0)

                    # 替换
                    for i, f in enumerate(mutated.factors):
                        if f['name'] == old_factor['name']:
                            from chromosome import extract_period
                            mutated.factors[i] = {
                                'name': new_factor_name,
                                'is_p0': True,
                                'period': extract_period(new_factor_name)
                            }
                            break
        else:
            # 替换非P0因子
            nonp0_factors = mutated.get_nonp0_factors()
            if nonp0_factors:
                old_factor = random.choice(nonp0_factors)
                current_nonp0_names = [f['name'] for f in nonp0_factors]
                available_nonp0 = [f for f in nonp0_factors_pool if f not in current_nonp0_names]

                if available_nonp0:
                    new_factor_name = random.choice(available_nonp0)

                    for i, f in enumerate(mutated.factors):
                        if f['name'] == old_factor['name']:
                            from chromosome import extract_period
                            mutated.factors[i] = {
                                'name': new_factor_name,
                                'is_p0': False,
                                'period': extract_period(new_factor_name)
                            }
                            break

    # 变异类型2: 修改阈值（50%概率）
    else:
        if mutated.thresholds:
            # 随机选择一个阈值修改
            threshold_key = random.choice(list(mutated.thresholds.keys()))

            if threshold_key in threshold_config:
                options = threshold_config[threshold_key]['options']
                # 随机选择一个新阈值
                mutated.thresholds[threshold_key] = random.choice(options)

    return mutated


# ========== 种群初始化 ==========

def initialize_population(config: Dict, population_size: int) -> List[Chromosome]:
    """
    初始化种群

    参数:
        config: 配置字典
            - p0_factors: P0因子池
            - nonp0_factors: 非P0因子池
            - combination_count: 因子组合数
            - p0_count: P0因子数量
            - threshold_config: 阈值配置
        population_size: 种群大小

    返回:
        list: 初始种群
    """
    from chromosome import ChromosomeValidator

    population = []

    for _ in range(population_size):
        # 创建随机染色体
        chromosome = create_random_chromosome(
            p0_factors=config['p0_factors'],
            nonp0_factors=config['nonp0_factors'],
            combination_count=config['combination_count'],
            p0_count=config['p0_count'],
            threshold_config=config.get('threshold_config', {})
        )

        # 验证染色体（如果不合法，重新生成）
        is_valid, _ = ChromosomeValidator.validate(chromosome, config)

        if is_valid:
            population.append(chromosome)
        else:
            # 重新生成（简化处理，实际中可能需要更复杂的逻辑）
            population.append(create_random_chromosome(
                p0_factors=config['p0_factors'],
                nonp0_factors=config['nonp0_factors'],
                combination_count=config['combination_count'],
                p0_count=config['p0_count'],
                threshold_config=config.get('threshold_config', {})
            ))

    return population
```

---

### signal_generator.py 开发指南

#### 文件职责

根据染色体生成交易信号。

#### 核心函数

```python
"""
信号生成模块

根据因子组合生成交易信号
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from chromosome import Chromosome


def generate_signals(chromosome: Chromosome, data: pd.DataFrame) -> np.ndarray:
    """
    根据染色体生成交易信号

    参数:
        chromosome: 因子组合染色体
        data: 多周期因子数据（DataFrame）
            列包含：open, close, high, low, volume, 因子1, 因子2, ...

    返回:
        np.ndarray: 信号数组
            1 = 做多开仓
            -1 = 做空开仓
            0 = 空仓
    """
    # 获取因子信号
    factor_signals = {}

    for factor_info in chromosome.factors:
        factor_name = factor_info['name']

        # 获取因子数据
        if factor_name not in data.columns:
            print(f"警告: 因子不存在: {factor_name}")
            continue

        factor_values = data[factor_name].values

        # 生成信号
        long_sig, short_sig = generate_factor_signal(
            factor_name,
            factor_values,
            chromosome.thresholds.get(factor_name)
        )

        factor_signals[factor_name] = (long_sig, short_sig)

    # 组合信号
    long_signal, short_signal = combine_signals_p0_and_nonp0_or(
        factor_signals,
        chromosome
    )

    # 转换为VnPy标准信号
    signals = np.zeros(len(long_signal), dtype=np.int8)
    signals[long_signal] = 1   # 做多
    signals[short_signal] = -1 # 做空

    # 过滤信号（只记录第一个）
    signals_filtered = filter_first_signal_only(signals)

    return signals_filtered


def generate_factor_signal(factor_name: str, factor_values: np.ndarray,
                          threshold: Tuple = None) -> Tuple[np.ndarray, np.ndarray]:
    """
    生成单个因子的信号

    参数:
        factor_name: 因子名称
        factor_values: 因子值数组
        threshold: 阈值（如(80, 20)表示>80做多，<20做空）

    返回:
        tuple: (做多信号, 做空信号) - 布尔数组
    """
    # 金叉类因子
    if 'cross' in factor_name or 'golden' in factor_name:
        long_sig = factor_values == 1.0
        short_sig = np.zeros(len(factor_values), dtype=bool)

    # 死叉类因子
    elif 'death' in factor_name:
        long_sig = np.zeros(len(factor_values), dtype=bool)
        short_sig = factor_values == 1.0

    # 信号组合类因子（P10/P11）
    elif 'long_signal_combo' in factor_name:
        long_sig = factor_values == 1.0
        short_sig = np.zeros(len(factor_values), dtype=bool)

    elif 'short_signal_combo' in factor_name:
        long_sig = np.zeros(len(factor_values), dtype=bool)
        short_sig = factor_values == 1.0

    # 阈值类因子
    elif threshold is not None:
        upper, lower = threshold
        long_sig = factor_values > upper
        short_sig = factor_values < lower

    # 默认：大于0做多，小于0做空
    else:
        long_sig = factor_values > 0
        short_sig = factor_values < 0

    return long_sig, short_sig


def combine_signals_p0_and_nonp0_or(factor_signals: Dict,
                                   chromosome: Chromosome) -> Tuple[np.ndarray, np.ndarray]:
    """
    P0全部AND + 非P0任意OR

    P0因子必须都满足，非P0因子至少满足一个

    参数:
        factor_signals: 因子信号字典
            {'factor_name': (long_sig, short_sig), ...}
        chromosome: 染色体对象

    返回:
        tuple: (做多信号, 做空信号)
    """
    if not factor_signals:
        # 没有信号，返回全False
        return np.array([False]), np.array([False])

    # 获取信号长度
    signal_length = len(list(factor_signals.values())[0][0])

    # P0因子全部AND
    p0_long = np.ones(signal_length, dtype=bool)
    p0_short = np.ones(signal_length, dtype=bool)

    p0_factor_names = [f['name'] for f in chromosome.get_p0_factors()]

    for factor_name in p0_factor_names:
        if factor_name in factor_signals:
            long_sig, short_sig = factor_signals[factor_name]
            p0_long &= long_sig
            p0_short &= short_sig

    # 非P0因子任意OR
    nonp0_long = np.zeros(signal_length, dtype=bool)
    nonp0_short = np.zeros(signal_length, dtype=bool)

    nonp0_factor_names = [f['name'] for f in chromosome.get_nonp0_factors()]

    for factor_name in nonp0_factor_names:
        if factor_name in factor_signals:
            long_sig, short_sig = factor_signals[factor_name]
            nonp0_long |= long_sig
            nonp0_short |= short_sig

    # 最终信号
    long_signal = p0_long & nonp0_long
    short_signal = p0_short & nonp0_short

    return long_signal, short_signal


def filter_first_signal_only(signals: np.ndarray) -> np.ndarray:
    """
    过滤信号，只保留第一个开仓信号

    避免在已有持仓时重复开仓（反向信号出场规则）

    参数:
        signals: 原始信号数组（1=做多，-1=做空，0=空仓）

    返回:
        np.ndarray: 过滤后的信号数组
    """
    filtered_signals = np.zeros_like(signals)
    current_position = 0  # 0=空仓，1=多头，-1=空头

    for i in range(len(signals)):
        if signals[i] == 0:
            # 空仓信号，不变
            filtered_signals[i] = 0

        elif signals[i] == 1:
            # 做多信号
            if current_position == 0:
                # 当前空仓，可以开多
                filtered_signals[i] = 1
                current_position = 1
            elif current_position == -1:
                # 当前持有空头，平空开多（反向信号出场）
                filtered_signals[i] = 1
                current_position = 1
            else:
                # 当前持有多头，忽略信号
                filtered_signals[i] = 0

        elif signals[i] == -1:
            # 做空信号
            if current_position == 0:
                # 当前空仓，可以开空
                filtered_signals[i] = -1
                current_position = -1
            elif current_position == 1:
                # 当前持有多头，平多开空（反向信号出场）
                filtered_signals[i] = -1
                current_position = -1
            else:
                # 当前持有空头，忽略信号
                filtered_signals[i] = 0

    return filtered_signals
```

---

### fitness_evaluator.py 开发指南

#### 文件职责

评估染色体的适应度。

#### 核心函数

```python
"""
适应度评估模块

评估染色体的训练期和验证期性能
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from multiprocessing import Pool
from functools import partial

from chromosome import Chromosome
from signal_generator import generate_signals


def calculate_train_fitness(total_return: float, sharpe_ratio: float) -> float:
    """
    计算训练期适应度

    公式: 适应度 = 总收益率×50% + 夏普比率×50%

    参数:
        total_return: 总收益率（如0.35表示35%）
        sharpe_ratio: 夏普比率（如2.5）

    返回:
        float: 适应度分数（0-100分）
    """
    # 收益率标准化（假设最优收益率100%，映射到50分）
    return_score = min(total_return * 100 / 1.0, 50.0)

    # 夏普比率标准化（假设最优夏普5.0，映射到50分）
    sharpe_score = min(sharpe_ratio * 50 / 5.0, 50.0)

    # 总分
    fitness = return_score + sharpe_score

    return fitness


def calculate_performance_metrics(equity_curve: np.ndarray) -> Dict:
    """
    计算性能指标

    参数:
        equity_curve: 权益曲线数组

    返回:
        dict: 性能指标
            - total_return: 总收益率
            - sharpe_ratio: 夏普比率
            - max_drawdown: 最大回撤
            - annual_return: 年化收益
    """
    # 总收益率
    total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0]

    # 计算每日收益率
    returns = np.diff(equity_curve) / equity_curve[:-1]

    # 夏普比率（假设无风险利率0）
    if np.std(returns) > 0:
        sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252)
    else:
        sharpe_ratio = 0

    # 最大回撤
    cummax = np.maximum.accumulate(equity_curve)
    drawdown = (equity_curve - cummax) / cummax
    max_drawdown = np.abs(np.min(drawdown))

    return {
        'total_return': total_return,
        'sharpe_ratio': sharpe_ratio,
        'max_drawdown': max_drawdown,
        'annual_return': total_return * 252 / len(equity_curve)
    }


def evaluate_chromosome(chromosome: Chromosome, train_data: pd.DataFrame,
                       backtest_params: Dict) -> Chromosome:
    """
    评估单个染色体

    参数:
        chromosome: 染色体对象
        train_data: 训练期数据
        backtest_params: 回测参数
            - multiplier: 合约乘数
            - commission: 手续费
            - slippage: 滑点
            - capital: 初始资金

    返回:
        Chromosome: 评估后的染色体（填充了适应度信息）
    """
    # 生成信号
    signals = generate_signals(chromosome, train_data)

    # 回测（引用向量化回测引擎）
    from backtest_wrapper import backtest_reverse_signal_exit

    result = backtest_reverse_signal_exit(
        signals=signals,
        open_prices=train_data['open'].values,
        close_prices=train_data['close'].values,
        params=backtest_params
    )

    # 计算性能指标
    metrics = calculate_performance_metrics(result['equity_curve'])

    # 计算适应度
    fitness = calculate_train_fitness(
        metrics['total_return'],
        metrics['sharpe_ratio']
    )

    # 填充染色体信息
    chromosome.train_return = metrics['total_return']
    chromosome.train_sharpe = metrics['sharpe_ratio']
    chromosome.train_max_drawdown = metrics['max_drawdown']
    chromosome.train_fitness = fitness

    return chromosome


def evaluate_population_parallel(population: List[Chromosome],
                                train_data: pd.DataFrame,
                                backtest_params: Dict,
                                n_processes: int = 256) -> List[Chromosome]:
    """
    并行评估整个种群

    参数:
        population: 种群列表
        train_data: 训练期数据
        backtest_params: 回测参数
        n_processes: 进程数

    返回:
        list: 评估后的种群
    """
    # 创建部分应用函数
    eval_func = partial(
        evaluate_chromosome,
        train_data=train_data,
        backtest_params=backtest_params
    )

    # 并行评估
    with Pool(n_processes) as pool:
        evaluated_population = pool.map(eval_func, population)

    return evaluated_population


def select_top_profitable(population: List[Chromosome],
                         top_n: int = 5) -> List[Chromosome]:
    """
    选出盈利的最优个体

    参数:
        population: 种群列表
        top_n: 选择数量

    返回:
        list: 选中的个体列表
    """
    # 过滤出盈利的个体
    profitable = [ind for ind in population if ind.train_return > 0]

    if len(profitable) == 0:
        print("警告：本代没有盈利个体！")
        return []

    # 按适应度排序
    profitable_sorted = sorted(
        profitable,
        key=lambda x: x.train_fitness,
        reverse=True
    )

    # 选择前top_n个
    selected = profitable_sorted[:top_n]

    print(f"选出 {len(selected)} 个盈利个体进入验证期")
    for i, ind in enumerate(selected):
        print(f"  #{i+1}: 收益={ind.train_return:.2%}, "
              f"夏普={ind.train_sharpe:.2f}, "
              f"适应度={ind.train_fitness:.2f}")

    return selected
```

---

## ✅ 验证清单

### 阶段1验证

- [ ] 染色体类：初始化、序列化、复制正常
- [ ] 验证器：P0占比、重复检查、阈值验证正常
- [ ] 遗传算子：选择、交叉、变异输出合法
- [ ] 种群初始化：2万个体<10秒，全部合法
- [ ] 单元测试：覆盖率>80%

### 阶段2验证

- [ ] 信号生成：单因子信号正确
- [ ] 信号组合：P0 AND + 非P0 OR逻辑正确
- [ ] 信号过滤：只记录第一个信号正确
- [ ] 回测集成：反向信号出场逻辑正确
- [ ] 适应度计算：公式正确（收益50% + 夏普50%）
- [ ] 并行评估：256核并行正常，结果一致

### 阶段3验证

- [ ] 共享内存：创建和加载成功
- [ ] 内存释放：淘汰个体自动释放
- [ ] 内存稳定：10代优化内存<100GB
- [ ] 日志输出：格式正确，信息完整
- [ ] 报告生成：训练期/验证期报告正确

### 阶段4验证

- [ ] 本地测试：小数据集10代优化成功
- [ ] 服务器测试：完整数据集10代优化成功
- [ ] 性能达标：见性能基准
- [ ] 内存稳定：无内存泄漏
- [ ] 结果可复现：相同种子得到相同结果

---

## ⚠️ 风险和注意事项

### 1. 内存管理风险

**风险**: 2万个体×10代，可能导致内存泄漏

**解决方案**:
- 使用共享内存存储因子数据
- 每代结束显式释放淘汰个体
- 设置内存警戒线（300GB）
- 使用`gc.collect()`强制垃圾回收

**监控指标**:
```python
import psutil
process = psutil.Process()
memory_gb = process.memory_info().rss / 1e9
print(f"当前内存使用: {memory_gb:.2f} GB")
```

### 2. 并行评估风险

**风险**: 256进程并行可能导致系统资源耗尽

**解决方案**:
- 使用`multiprocessing.Pool(256)`
- 设置`maxtasksperchild=10`避免内存泄漏
- 监控CPU和内存使用率
- 必要时降低并行度

### 3. 数据一致性风险

**风险**: 共享内存数据被意外修改

**解决方案**:
- 子进程只读共享内存，不修改
- 使用`buffer=shm.buf`创建只读视图
- 主进程统一管理共享内存生命周期

### 4. 过拟合风险

**风险**: 训练期优化过度，验证期表现差

**解决方案**:
- 严格执行训练期/验证期分离
- 验证期筛选机制（每代选5个）
- 最终选择验证期夏普最高的个体
- 可选：增加测试期评估

### 5. 信号生成风险

**风险**: 信号逻辑错误导致回测结果不可信

**解决方案**:
- 单因子信号单元测试
- 信号组合逻辑单元测试
- 反向信号出场逻辑验证
- 手工验证典型案例

---

## 🚀 性能优化建议

### 性能基准

| 指标 | 目标值 | 说明 |
|------|--------|------|
| 种群初始化 | <10秒 | 2万个体 |
| 单个体评估 | <1秒 | 包含信号生成+回测 |
| 单代并行评估 | <5分钟 | 2万个体，256核 |
| 10代总时长 | <60分钟 | 包含验证期评估 |
| 内存峰值 | <100GB | 排除因子数据共享内存 |

### 优化策略

#### 1. 因子数据优化

```python
# 使用float32代替float64
factor_array = factor_data.values.astype(np.float32)

# 共享内存
from multiprocessing import shared_memory
shm = shared_memory.SharedMemory(create=True, size=factor_array.nbytes)
```

#### 2. 回测加速

```python
# 使用Numba JIT编译
from numba import njit

@njit(nogil=True)
def backtest_numba(signals, prices, params):
    # 向量化回测逻辑
    pass
```

#### 3. 并行优化

```python
# 使用进程池
from multiprocessing import Pool

with Pool(256) as pool:
    results = pool.map(eval_func, population)

# 或分批评估
batch_size = 5000
for i in range(0, len(population), batch_size):
    batch = population[i:i+batch_size]
    results = pool.map(eval_func, batch)
```

#### 4. 内存优化

```python
# 每代结束释放
del old_population
gc.collect()

# 监控内存
if memory_usage > 300:
    warnings.warn("内存使用过高")
    gc.collect()
```

---

## 📊 输出文件结构

```
ga_results/
├── generation_1/
│   ├── population.pkl          # 种群数据
│   ├── train_report.txt        # 训练期报告
│   └── validation_report.txt   # 验证期报告（前5个）
├── generation_2/
│   └── ...
├── ...
├── generation_10/
│   └── ...
├── best_individual.pkl         # 最优个体
├── best_per_generation.pkl     # 每代最优个体
├── optimization_report.md      # 完整优化报告
└── ga_config.json             # 配置备份
```

---

## 📞 技术支持

- **文档版本**: v1.0
- **创建日期**: 2026-02-01
- **维护者**: CTA量化团队
- **执行环境**: 服务器256核+384GB

---

**文档结束**
