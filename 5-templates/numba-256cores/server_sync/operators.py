"""
遗传算法遗传操作模块

实现遗传算法的核心遗传操作:
    - selection: 锦标赛选择
    - crossover: 单点交叉（保持P0约束）
    - mutation: 因子变异和阈值变异（保持P0约束）
    - elite_preserve: 精英保留

所有操作必须保证:
    1. P0优先因子占比 >= 60%
    2. 因子组合内无重复
    3. 阈值在合理范围内
"""

import numpy as np
import random
from typing import List, Tuple, Any
from .config import GAConfig


def selection(population: np.ndarray, fitness: np.ndarray, config: GAConfig) -> np.ndarray:
    """
    锦标赛选择（Tournament Selection）

    从种群中随机选择tournament_size个个体，选择其中适应度最高的

    参数:
        population: 种群数组，形状 (population_size, chromosome_length)
            chromosome_length = n_factors + 4 (因子索引 + 4个阈值)
        fitness: 适应度数组，形状 (population_size,)
        config: GA配置对象

    返回:
        np.ndarray: 选中的父代个体，形状 (population_size, chromosome_length)
    """
    population_size = len(population)
    chromosome_length = population.shape[1]
    parents = np.zeros((population_size, chromosome_length), dtype=population.dtype)

    for i in range(population_size):
        # 随机选择tournament_size个竞争者
        candidates_idx = np.random.choice(population_size, config.tournament_size, replace=False)

        # 选择适应度最高的个体
        best_idx = candidates_idx[np.argmax(fitness[candidates_idx])]
        parents[i] = population[best_idx]

    return parents


def crossover(parent1: np.ndarray, parent2: np.ndarray, config: GAConfig,
              p0_indices: np.ndarray, total_factors: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    单点交叉（Single Point Crossover）

    在因子部分随机选择一个交叉点，交换两个父代的基因片段
    严格保持P0因子占比 >= 60%，并确保无重复因子

    参数:
        parent1: 父代1染色体，形状 (n_factors + 4,)
        parent2: 父代2染色体，形状 (n_factors + 4,)
        config: GA配置对象
        p0_indices: P0优先因子的索引数组
        total_factors: 总因子数量

    返回:
        Tuple[np.ndarray, np.ndarray]: 子代1和子代2

    约束:
        - P0因子占比 >= config.p0_ratio (默认60%)
        - 子代因子无重复
        - 阈值直接继承父代
    """
    n_factors = config.n_factors
    min_p0_count = int(np.ceil(n_factors * config.p0_ratio))

    # 复制父代
    child1 = parent1.copy()
    child2 = parent2.copy()

    # 分离因子和阈值
    p1_factors = parent1[:n_factors].astype(int)
    p2_factors = parent2[:n_factors].astype(int)

    # 随机选择交叉点（在因子部分）
    crossover_point = np.random.randint(1, n_factors)

    # 执行交叉
    c1_factors = np.concatenate([p1_factors[:crossover_point], p2_factors[crossover_point:]])
    c2_factors = np.concatenate([p2_factors[:crossover_point], p1_factors[crossover_point:]])

    # 修复重复因子（保持P0约束）
    c1_factors = _fix_duplicates_with_p0_constraint(c1_factors, p0_indices, min_p0_count, total_factors)
    c2_factors = _fix_duplicates_with_p0_constraint(c2_factors, p0_indices, min_p0_count, total_factors)

    # 更新子代
    child1[:n_factors] = c1_factors
    child2[:n_factors] = c2_factors

    return child1, child2


def mutation(individual: np.ndarray, config: GAConfig,
             p0_indices: np.ndarray, total_factors: int) -> np.ndarray:
    """
    变异操作（Mutation）

    对个体执行两种变异:
        1. 因子变异: 随机替换一个因子（保持P0约束）
        2. 阈值变异: 对阈值进行小幅度随机调整

    参数:
        individual: 个体染色体，形状 (n_factors + 4,)
        config: GA配置对象
        p0_indices: P0优先因子的索引数组
        total_factors: 总因子数量

    返回:
        np.ndarray: 变异后的个体
    """
    n_factors = config.n_factors
    min_p0_count = int(np.ceil(n_factors * config.p0_ratio))

    mutated = individual.copy()
    factors = mutated[:n_factors].astype(int)
    thresholds = mutated[n_factors:]

    # 1. 因子变异
    current_p0_count = np.sum(np.isin(factors, p0_indices))

    if current_p0_count < min_p0_count:
        # P0不足，必须从P0池中选择新因子
        available_p0 = np.setdiff1d(p0_indices, factors)
        if len(available_p0) > 0:
            non_p0_positions = np.where(~np.isin(factors, p0_indices))[0]
            if len(non_p0_positions) > 0:
                replace_pos = np.random.choice(non_p0_positions)
                new_factor = np.random.choice(available_p0)
                factors[replace_pos] = new_factor
    elif current_p0_count == min_p0_count:
        # P0刚好达标，只能替换非P0因子
        non_p0_positions = np.where(~np.isin(factors, p0_indices))[0]
        if len(non_p0_positions) > 0:
            replace_pos = np.random.choice(non_p0_positions)
            available_factors = np.setdiff1d(np.arange(total_factors), factors)
            if len(available_factors) > 0:
                new_factor = np.random.choice(available_factors)
                factors[replace_pos] = new_factor
    else:
        # P0充足（超过最低要求），可以替换任意因子
        available_factors = np.setdiff1d(np.arange(total_factors), factors)
        if len(available_factors) > 0:
            replace_pos = np.random.randint(n_factors)
            new_factor = np.random.choice(available_factors)
            # 如果替换后P0不足，重新选择
            test_factors = factors.copy()
            test_factors[replace_pos] = new_factor
            test_p0_count = np.sum(np.isin(test_factors, p0_indices))
            if test_p0_count >= min_p0_count:
                factors[replace_pos] = new_factor

    mutated[:n_factors] = factors

    # 2. 阈值变异（±10%的随机调整）
    threshold_mutation_prob = 0.3
    for i in range(4):
        if np.random.rand() < threshold_mutation_prob:
            delta = thresholds[i] * np.random.uniform(-0.1, 0.1)
            thresholds[i] += delta

            # 限制阈值范围
            if i == 0:  # entry_long
                thresholds[i] = np.clip(thresholds[i], 0.3, 0.9)
            elif i == 1:  # entry_short
                thresholds[i] = np.clip(thresholds[i], -0.9, -0.3)
            elif i == 2:  # exit_long
                thresholds[i] = np.clip(thresholds[i], -0.5, 0.0)
            elif i == 3:  # exit_short
                thresholds[i] = np.clip(thresholds[i], 0.0, 0.5)

    mutated[n_factors:] = thresholds

    return mutated


def elite_preserve(population: np.ndarray, fitness: np.ndarray, config: GAConfig) -> np.ndarray:
    """
    精英保留（Elitism）

    保留适应度最高的elite_size个个体，直接进入下一代

    参数:
        population: 当前种群，形状 (population_size, chromosome_length)
        fitness: 适应度数组，形状 (population_size,)
        config: GA配置对象

    返回:
        np.ndarray: 精英个体，形状 (elite_size, chromosome_length)
    """
    elite_size = config.elite_size

    # 获取适应度最高的elite_size个个体的索引
    elite_indices = np.argsort(fitness)[-elite_size:][::-1]

    # 返回精英个体
    elites = population[elite_indices]

    return elites


def _fix_duplicates_with_p0_constraint(factors: np.ndarray, p0_indices: np.ndarray,
                                        min_p0_count: int, total_factors: int) -> np.ndarray:
    """
    修复因子数组中的重复，同时保持P0约束
    """
    factors = factors.copy()
    n_factors = len(factors)
    p0_set = set(p0_indices)

    # 1. 修复重复
    unique_factors = []
    for factor in factors:
        if factor not in unique_factors:
            unique_factors.append(factor)

    # 2. 检查P0约束，即使没有重复也要检查
    current_p0_count = sum(1 for f in unique_factors if f in p0_set)

    # 如果P0不足，替换非P0因子
    if current_p0_count < min_p0_count:
        need_p0_count = min_p0_count - current_p0_count
        non_p0_factors = [f for f in unique_factors if f not in p0_set]
        used_factors = set(unique_factors)
        available_p0 = list(p0_set - used_factors)

        # 替换非P0因子为P0因子
        replace_count = min(need_p0_count, len(non_p0_factors), len(available_p0))
        for i in range(replace_count):
            # 找到非P0因子的位置并替换
            old_factor = non_p0_factors[i]
            factor_idx = unique_factors.index(old_factor)
            new_p0_factor = available_p0[i]
            unique_factors[factor_idx] = new_p0_factor
            used_factors.remove(old_factor)
            used_factors.add(new_p0_factor)

    # 3. 补充缺失的因子（如果有重复导致长度不足）
    used_factors = set(unique_factors)
    while len(unique_factors) < n_factors:
        current_p0_count = sum(1 for f in unique_factors if f in p0_set)

        if current_p0_count < min_p0_count:
            # P0不足，必须从P0池中选择
            available_p0 = list(p0_set - used_factors)
            if available_p0:
                new_factor = np.random.choice(available_p0)
            else:
                # P0池已用完，从全部池中选择
                all_available = [f for f in range(total_factors) if f not in used_factors]
                new_factor = np.random.choice(all_available) if all_available else np.random.randint(total_factors)
        else:
            # P0充足，从全部池中选择
            all_available = [f for f in range(total_factors) if f not in used_factors]
            if all_available:
                new_factor = np.random.choice(all_available)
            else:
                new_factor = np.random.randint(total_factors)

        unique_factors.append(new_factor)
        used_factors.add(new_factor)

    return np.array(unique_factors, dtype=factors.dtype)


def select_tournament(population: List[Any], k: int, tournsize: int) -> List[Any]:
    """
    锦标赛选择算子

    参数:
        population: 种群列表
        k: 选择个数
        tournsize: 锦标赛大小

    返回:
        List[Any]: 选中的个体列表
    """
    selected = []
    for _ in range(k):
        # 随机选择tournsize个个体
        tournament = random.sample(population, tournsize)
        # 选择适应度最高的
        winner = max(tournament, key=lambda ind: getattr(ind, 'train_fitness', 0.0))
        selected.append(winner)
    return selected


def select_best(population: List[Any], k: int) -> List[Any]:
    """
    最优选择算子

    参数:
        population: 种群列表
        k: 选择个数

    返回:
        List[Any]: 最优k个个体
    """
    sorted_pop = sorted(
        population,
        key=lambda ind: getattr(ind, 'train_fitness', 0.0),
        reverse=True
    )
    return sorted_pop[:k]
