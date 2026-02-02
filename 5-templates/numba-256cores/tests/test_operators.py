"""
operators.py 单元测试

测试覆盖:
    1. test_selection() - 测试锦标赛选择
    2. test_crossover_preserves_constraint() - 测试交叉保持P0 60%
    3. test_mutation_preserves_constraint() - 测试变异保持P0 60%
    4. test_crossover_no_duplicate() - 测试交叉后无重复因子
    5. test_mutation_no_duplicate() - 测试变异后无重复因子
    6. test_elite_preserve() - 测试精英保留
    7. test_threshold_mutation() - 测试阈值变异范围

所有测试包含:
    - 清晰的中文文档字符串
    - 多次随机测试（验证随机性）
    - assert断言验证
    - P0约束严格验证
"""

import sys
import os
import pytest
import numpy as np

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ga_optimizer.operators import (
    selection,
    crossover,
    mutation,
    elite_preserve,
    _fix_duplicates_with_p0_constraint
)
from ga_optimizer.config import GAConfig


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def basic_config():
    """
    基础GA配置fixture

    返回:
        GAConfig: 基础配置对象
            - population_size: 100
            - n_factors: 10
            - elite_size: 5
            - tournament_size: 3
            - p0_ratio: 0.6
    """
    return GAConfig(
        population_size=100,
        n_factors=10,
        elite_size=5,
        tournament_size=3,
        p0_ratio=0.6
    )


@pytest.fixture
def test_data(basic_config):
    """
    测试数据fixture

    生成模拟的种群、适应度、P0索引等测试数据

    返回:
        dict: 包含所有测试数据的字典
            - population: 种群数组
            - fitness: 适应度数组
            - p0_indices: P0因子索引
            - total_factors: 总因子数量
    """
    total_factors = 200
    p0_indices = np.arange(0, 60)  # 前60个是P0因子

    population_size = basic_config.population_size
    min_p0_count = int(np.ceil(basic_config.n_factors * basic_config.p0_ratio))

    # 创建初始种群（确保每个个体满足P0约束）
    population = []
    for _ in range(population_size):
        # 先从P0池中选择min_p0_count个因子
        p0_selected = np.random.choice(p0_indices, min_p0_count, replace=False)

        # 再从全部因子池中选择剩余因子
        remaining_count = basic_config.n_factors - min_p0_count
        non_p0_pool = np.setdiff1d(np.arange(total_factors), p0_selected)
        other_selected = np.random.choice(non_p0_pool, remaining_count, replace=False)

        # 合并并打乱
        factors = np.concatenate([p0_selected, other_selected])
        np.random.shuffle(factors)

        # 添加阈值
        thresholds = np.array([0.6, -0.6, -0.3, 0.3])
        individual = np.concatenate([factors, thresholds])
        population.append(individual)

    population = np.array(population)

    # 随机适应度
    fitness = np.random.rand(population_size)

    return {
        "population": population,
        "fitness": fitness,
        "p0_indices": p0_indices,
        "total_factors": total_factors,
        "config": basic_config
    }


# ============================================================================
# 辅助函数测试
# ============================================================================

def test_fix_duplicates_preserves_p0_constraint(test_data):
    """
    测试_fix_duplicates_with_p0_constraint函数是否正确保持P0约束

    验证:
        1. 返回数组无重复元素
        2. P0因子数量 >= min_p0_count
        3. 数组长度正确
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]

    n_factors = config.n_factors
    min_p0_count = int(np.ceil(n_factors * config.p0_ratio))

    # 创建包含重复的因子数组
    factors_with_dup = np.array([0, 1, 2, 3, 4, 5, 5, 5, 8, 9])

    # 修复
    fixed = _fix_duplicates_with_p0_constraint(
        factors_with_dup, p0_indices, min_p0_count, total_factors
    )

    # 验证无重复
    assert len(np.unique(fixed)) == n_factors, "修复后应无重复因子"

    # 验证P0约束
    p0_count = np.sum(np.isin(fixed, p0_indices))
    assert p0_count >= min_p0_count, f"P0因子数量({p0_count})应 >= {min_p0_count}"

    # 验证长度
    assert len(fixed) == n_factors, "修复后长度应保持不变"


# ============================================================================
# 选择操作测试
# ============================================================================

def test_selection(test_data):
    """
    测试锦标赛选择函数

    验证:
        1. 返回形状正确
        2. 选择后的个体数量等于种群数量
        3. 多次运行结果不完全相同（随机性）
    """
    population = test_data["population"]
    fitness = test_data["fitness"]
    config = test_data["config"]

    # 执行选择
    parents = selection(population, fitness, config)

    # 验证形状
    assert parents.shape == population.shape, "选择后形状应与种群相同"

    # 验证个体数量
    assert len(parents) == config.population_size, "选择后个体数量应等于种群大小"

    # 多次选择，验证随机性
    parents2 = selection(population, fitness, config)
    different = not np.array_equal(parents, parents2)
    assert different, "多次选择结果应不完全相同（随机性）"


# ============================================================================
# 交叉操作测试
# ============================================================================

def test_crossover_preserves_constraint(test_data):
    """
    测试交叉操作是否保持P0约束（60%）

    验证:
        1. 子代的P0因子占比 >= 60%
        2. 多次随机测试（100次）
        3. P0约束严格验证
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]
    population = test_data["population"]

    min_p0_count = int(np.ceil(config.n_factors * config.p0_ratio))

    # 进行100次随机测试
    for _ in range(100):
        # 随机选择两个父代
        idx1, idx2 = np.random.choice(len(population), 2, replace=False)
        parent1 = population[idx1]
        parent2 = population[idx2]

        # 执行交叉
        child1, child2 = crossover(parent1, parent2, config, p0_indices, total_factors)

        # 验证子代1的P0约束
        c1_factors = child1[:config.n_factors].astype(int)
        c1_p0_count = np.sum(np.isin(c1_factors, p0_indices))
        assert c1_p0_count >= min_p0_count, \
            f"子代1的P0因子数量({c1_p0_count})应 >= {min_p0_count}"

        # 验证子代2的P0约束
        c2_factors = child2[:config.n_factors].astype(int)
        c2_p0_count = np.sum(np.isin(c2_factors, p0_indices))
        assert c2_p0_count >= min_p0_count, \
            f"子代2的P0因子数量({c2_p0_count})应 >= {min_p0_count}"


def test_crossover_no_duplicate(test_data):
    """
    测试交叉后子代无重复因子

    验证:
        1. 子代因子无重复
        2. 多次随机测试（100次）
        3. 因子数量正确
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]
    population = test_data["population"]

    # 进行100次随机测试
    for _ in range(100):
        # 随机选择两个父代
        idx1, idx2 = np.random.choice(len(population), 2, replace=False)
        parent1 = population[idx1]
        parent2 = population[idx2]

        # 执行交叉
        child1, child2 = crossover(parent1, parent2, config, p0_indices, total_factors)

        # 验证子代1无重复
        c1_factors = child1[:config.n_factors].astype(int)
        assert len(np.unique(c1_factors)) == config.n_factors, \
            "子代1应无重复因子"

        # 验证子代2无重复
        c2_factors = child2[:config.n_factors].astype(int)
        assert len(np.unique(c2_factors)) == config.n_factors, \
            "子代2应无重复因子"


# ============================================================================
# 变异操作测试
# ============================================================================

def test_mutation_preserves_constraint(test_data):
    """
    测试变异操作是否保持P0约束（60%）

    验证:
        1. 变异后P0因子占比 >= 60%
        2. 多次随机测试（100次）
        3. P0约束严格验证
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]
    population = test_data["population"]

    min_p0_count = int(np.ceil(config.n_factors * config.p0_ratio))

    # 进行100次随机测试
    for _ in range(100):
        # 随机选择一个个体
        idx = np.random.randint(len(population))
        individual = population[idx].copy()

        # 执行变异
        mutated = mutation(individual, config, p0_indices, total_factors)

        # 验证P0约束
        mutated_factors = mutated[:config.n_factors].astype(int)
        mutated_p0_count = np.sum(np.isin(mutated_factors, p0_indices))
        assert mutated_p0_count >= min_p0_count, \
            f"变异后P0因子数量({mutated_p0_count})应 >= {min_p0_count}"


def test_mutation_no_duplicate(test_data):
    """
    测试变异后无重复因子

    验证:
        1. 变异后因子无重复
        2. 多次随机测试（100次）
        3. 因子数量正确
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]
    population = test_data["population"]

    # 进行100次随机测试
    for _ in range(100):
        # 随机选择一个个体
        idx = np.random.randint(len(population))
        individual = population[idx].copy()

        # 执行变异
        mutated = mutation(individual, config, p0_indices, total_factors)

        # 验证无重复
        mutated_factors = mutated[:config.n_factors].astype(int)
        assert len(np.unique(mutated_factors)) == config.n_factors, \
            "变异后应无重复因子"


# ============================================================================
# 阈值变异测试
# ============================================================================

def test_threshold_mutation(test_data):
    """
    测试阈值变异范围

    验证:
        1. entry_long 在 [0.3, 0.9] 范围内
        2. entry_short 在 [-0.9, -0.3] 范围内
        3. exit_long 在 [-0.5, 0.0] 范围内
        4. exit_short 在 [0.0, 0.5] 范围内
        5. 多次随机测试（100次）
    """
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]
    population = test_data["population"]

    # 进行100次随机测试
    for _ in range(100):
        # 随机选择一个个体
        idx = np.random.randint(len(population))
        individual = population[idx].copy()

        # 执行变异
        mutated = mutation(individual, config, p0_indices, total_factors)

        # 提取阈值
        thresholds = mutated[config.n_factors:]
        entry_long = thresholds[0]
        entry_short = thresholds[1]
        exit_long = thresholds[2]
        exit_short = thresholds[3]

        # 验证阈值范围
        assert 0.3 <= entry_long <= 0.9, \
            f"entry_long({entry_long})应在[0.3, 0.9]范围内"

        assert -0.9 <= entry_short <= -0.3, \
            f"entry_short({entry_short})应在[-0.9, -0.3]范围内"

        assert -0.5 <= exit_long <= 0.0, \
            f"exit_long({exit_long})应在[-0.5, 0.0]范围内"

        assert 0.0 <= exit_short <= 0.5, \
            f"exit_short({exit_short})应在[0.0, 0.5]范围内"


# ============================================================================
# 精英保留测试
# ============================================================================

def test_elite_preserve(test_data):
    """
    测试精英保留功能

    验证:
        1. 返回形状正确（elite_size个个体）
        2. 精英个体是适应度最高的
        3. 精英个体按适应度降序排列
    """
    population = test_data["population"]
    fitness = test_data["fitness"]
    config = test_data["config"]

    # 执行精英保留
    elites = elite_preserve(population, fitness, config)

    # 验证形状
    expected_shape = (config.elite_size, config.n_factors + 4)
    assert elites.shape == expected_shape, \
        f"精英个体形状应为{expected_shape}"

    # 验证精英是适应度最高的
    elite_indices = np.argsort(fitness)[-config.elite_size:][::-1]
    expected_elites = population[elite_indices]

    np.testing.assert_array_equal(elites, expected_elites,
                                   err_msg="精英个体应是适应度最高的")


# ============================================================================
# 集成测试
# ============================================================================

def test_full_ga_cycle(test_data):
    """
    测试完整的遗传算法循环

    模拟一代遗传算法的完整流程:
        1. 选择
        2. 交叉
        3. 变异
        4. 精英保留

    验证:
        整个流程能够正常执行，且结果满足所有约束
    """
    population = test_data["population"]
    fitness = test_data["fitness"]
    config = test_data["config"]
    p0_indices = test_data["p0_indices"]
    total_factors = test_data["total_factors"]

    min_p0_count = int(np.ceil(config.n_factors * config.p0_ratio))

    # 1. 精英保留
    elites = elite_preserve(population, fitness, config)

    # 2. 选择
    parents = selection(population, fitness, config)

    # 3. 交叉和变异生成子代
    offspring = []
    for i in range(0, len(parents) - 1, 2):
        parent1 = parents[i]
        parent2 = parents[i + 1]

        # 交叉
        if np.random.rand() < config.cx_prob:
            child1, child2 = crossover(parent1, parent2, config, p0_indices, total_factors)
        else:
            child1, child2 = parent1.copy(), parent2.copy()

        # 变异
        if np.random.rand() < config.mut_prob:
            child1 = mutation(child1, config, p0_indices, total_factors)
        if np.random.rand() < config.mut_prob:
            child2 = mutation(child2, config, p0_indices, total_factors)

        offspring.extend([child1, child2])

    offspring = np.array(offspring[:config.population_size - config.elite_size])

    # 4. 合并精英和子代
    new_population = np.vstack([elites, offspring])

    # 验证新种群
    assert len(new_population) == config.population_size, \
        "新种群大小应等于原种群"

    # 验证所有个体满足P0约束
    for individual in new_population:
        factors = individual[:config.n_factors].astype(int)
        p0_count = np.sum(np.isin(factors, p0_indices))
        assert p0_count >= min_p0_count, \
            f"所有个体的P0因子数量({p0_count})应 >= {min_p0_count}"

        # 验证无重复
        assert len(np.unique(factors)) == config.n_factors, \
            "所有个体应无重复因子"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
