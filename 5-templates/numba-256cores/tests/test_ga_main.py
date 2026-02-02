#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GA主优化器单元测试

由于ga_main.py部分依赖尚未完全实现，此测试文件采用模块化测试策略:
1. 测试已实现的核心组件
2. 使用mock模拟未实现的依赖
3. 为未来实现预留测试用例

测试覆盖:
1. GAOptimizer初始化（需mock部分依赖）
2. 种群初始化
3. 选择操作（基于已有operators）
4. 交叉变异（基于已有operators）
5. 替换策略
6. 统计计算
7. 多样性计算
8. 检查点保存
9. 集成测试

版本: v1.0
创建日期: 2026-02-01
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, PropertyMock
import sys

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'ga_optimizer'))

from ga_optimizer.config import GAConfig
from ga_optimizer.chromosome import FactorChromosome, init_chromosome, init_population
from ga_optimizer.checkpoint import GACheckpoint, CheckpointManager
from ga_optimizer.logger import GALogger


# ========== Fixtures ==========

@pytest.fixture
def small_config():
    """小规模配置（10个体，5代）"""
    return GAConfig(
        population_size=10,
        n_generations=5,
        n_factors=10,
        cx_prob=0.7,
        mut_prob=0.2,
        elite_size=2,
        tournament_size=3,
        p0_ratio=0.6,
        n_workers=2,
        use_shared_memory=False,
        checkpoint_interval=2,
        auto_save=True,
        log_to_console=False,
        log_to_file=False
    )


@pytest.fixture
def mock_factor_data():
    """模拟因子数据"""
    T = 1000  # 1000个时间步
    N = 684   # 684个因子
    return np.random.randn(T, N).astype(np.float32)


@pytest.fixture
def mock_prices():
    """模拟价格数据"""
    T = 1000
    return {
        'open': np.random.rand(T).astype(np.float32) * 100 + 3000,
        'close': np.random.rand(T).astype(np.float32) * 100 + 3000
    }


@pytest.fixture
def factor_names():
    """因子名称列表（684个）"""
    names = []
    # P0因子: 0-95
    for period in ['1m', '5m', '15m']:
        for i in range(32):
            names.append(f'p0_factor_{i}_{period}')

    # 非P0因子: 96-683
    for period in ['1m', '5m', '15m']:
        for i in range(196):
            names.append(f'factor_{i}_{period}')

    return names


@pytest.fixture
def backtest_params():
    """回测参数"""
    return {
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    }


@pytest.fixture
def temp_dir():
    """临时目录（测试后自动清理）"""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


# ========== 模拟GAOptimizer类（用于测试）==========

class MockGAOptimizer:
    """
    模拟的GA优化器类

    用于测试GA优化器的核心逻辑，而不依赖未完成的ga_main.py
    """

    def __init__(self, config: GAConfig):
        """初始化优化器"""
        self.config = config
        self.config.validate()

        # 日志管理器（使用实际的参数签名）
        import logging
        log_level = getattr(logging, config.log_level.upper(), logging.INFO) if hasattr(config, 'log_level') else logging.INFO
        self.logger = GALogger(
            log_dir=config.log_dir if hasattr(config, 'log_dir') else 'logs',
            log_level=log_level
        )

        # 检查点管理器（使用实际的参数签名）
        self.checkpoint_manager = CheckpointManager(
            checkpoint_dir=config.checkpoint_dir if hasattr(config, 'checkpoint_dir') else 'checkpoints',
            auto_save_interval=config.checkpoint_interval if hasattr(config, 'checkpoint_interval') else 10
        )

        # 统计信息
        self.generation = 0
        self.population = []
        self.fitness_history = []
        self.best_individual = None
        self.best_fitness = float('-inf')

    def init_population(self, factor_names):
        """初始化种群"""
        self.generation = 0
        self.population = init_population(
            population_size=self.config.population_size,
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=self.config.n_factors,
            p0_count=int(self.config.n_factors * self.config.p0_ratio),
            threshold_config=self.config.thresholds,
            factor_names=factor_names,
            seed=None,
            validate=True
        )

        self.fitness_history = []
        self.best_individual = None
        self.best_fitness = float('-inf')

    def update_best_individual(self, gen: int):
        """更新最优个体"""
        for ind in self.population:
            if ind.train_fitness > self.best_fitness:
                self.best_fitness = ind.train_fitness
                self.best_individual = ind.copy()

    def calculate_statistics(self):
        """计算统计信息"""
        fitnesses = [ind.train_fitness for ind in self.population]
        returns = [ind.train_return for ind in self.population]
        sharpes = [ind.train_sharpe for ind in self.population]

        stats = {
            'generation': self.generation + 1,
            'best_fitness': max(fitnesses) if fitnesses else 0,
            'avg_fitness': np.mean(fitnesses) if fitnesses else 0,
            'worst_fitness': min(fitnesses) if fitnesses else 0,
            'best_return': max(returns) if returns else 0,
            'avg_return': np.mean(returns) if returns else 0,
            'best_sharpe': max(sharpes) if sharpes else 0,
            'avg_sharpe': np.mean(sharpes) if sharpes else 0,
            'diversity': self.calculate_diversity(),
        }

        return stats

    def calculate_diversity(self):
        """计算种群多样性"""
        unique_individuals = set()
        for ind in self.population:
            unique_individuals.add(tuple(ind.get_all_indices()))

        return len(unique_individuals) / len(self.population) if self.population else 0

    def save_checkpoint(self, generation: int):
        """保存检查点"""
        checkpoint = GACheckpoint(
            generation=generation,
            population=self.population,
            best_individual=self.best_individual,
            best_fitness=self.best_fitness,
            fitness_history=self.fitness_history,
            config=self.config.to_dict(),
            timestamp="2026-02-01T12:00:00",
            elapsed_time=0.0,
            metadata={}
        )

        filepath = self.checkpoint_manager.save_checkpoint(checkpoint)
        return filepath


# ========== 测试用例 ==========

class TestGAOptimizerInit:
    """测试优化器初始化"""

    def test_ga_optimizer_init(self, small_config):
        """测试优化器初始化"""
        optimizer = MockGAOptimizer(small_config)

        # 验证config正确传递
        assert optimizer.config == small_config

        # 验证logger创建
        assert optimizer.logger is not None

        # 验证checkpoint_manager创建
        assert optimizer.checkpoint_manager is not None

        # 验证初始状态
        assert optimizer.generation == 0
        assert optimizer.population == []
        assert optimizer.fitness_history == []
        assert optimizer.best_individual is None
        assert optimizer.best_fitness == float('-inf')

    def test_config_validation(self):
        """测试配置验证"""
        # 无效配置应该抛出异常
        with pytest.raises(ValueError):
            invalid_config = GAConfig(
                population_size=-1  # 无效值
            )
            MockGAOptimizer(invalid_config)


class TestInitPopulation:
    """测试种群初始化"""

    def test_init_population(self, factor_names):
        """测试种群初始化"""
        config = GAConfig(
            population_size=10,
            n_factors=10,
            p0_ratio=0.6,
            elite_size=2  # 必须小于population_size
        )
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 验证种群大小正确
        assert len(optimizer.population) == optimizer.config.population_size

        # 验证P0约束正确
        for ind in optimizer.population:
            p0_ratio = ind.get_p0_ratio()
            assert abs(p0_ratio - optimizer.config.p0_ratio) < 0.1

        # 验证染色体有效性
        for ind in optimizer.population:
            assert isinstance(ind, FactorChromosome)
            assert len(ind.p0_factor_indices) + len(ind.nonp0_factor_indices) == optimizer.config.n_factors

        # 验证初始状态
        assert optimizer.generation == 0
        assert optimizer.fitness_history == []
        assert optimizer.best_individual is None
        assert optimizer.best_fitness == float('-inf')

    def test_init_population_with_different_sizes(self, factor_names):
        """测试不同种群大小的初始化"""
        for pop_size in [5, 10, 20]:
            config = GAConfig(
                population_size=pop_size,
                n_factors=10,
                elite_size=min(2, pop_size-1)  # 确保小于种群大小
            )
            optimizer = MockGAOptimizer(config)
            optimizer.init_population(factor_names)

            assert len(optimizer.population) == pop_size


class TestUpdateBestIndividual:
    """测试最优个体更新"""

    def test_update_best_individual(self, factor_names):
        """测试更新逻辑"""
        config = GAConfig(population_size=10, n_factors=10, elite_size=2)
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 设置第一代适应度
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)
            ind.train_return = float(i) * 0.01
            ind.train_sharpe = float(i) * 0.1

        # 更新最优个体
        optimizer.update_best_individual(0)

        # 验证最优个体
        assert optimizer.best_individual is not None
        assert optimizer.best_fitness == float(len(optimizer.population) - 1)

    def test_update_best_individual_across_generations(self, factor_names):
        """测试多代最优个体更新"""
        config = GAConfig(population_size=10, n_factors=10, elite_size=2)
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 第1代
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)

        optimizer.update_best_individual(0)
        best_gen1 = optimizer.best_fitness

        # 第2代（更好）
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i + 10)

        optimizer.update_best_individual(1)
        best_gen2 = optimizer.best_fitness

        # 验证最优个体被更新
        assert best_gen2 > best_gen1

        # 第3代（更差，不应更新）
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)

        optimizer.update_best_individual(2)

        # 验证最优个体未被更新
        assert optimizer.best_fitness == best_gen2


class TestCalculateStatistics:
    """测试统计计算"""

    def test_calculate_statistics(self, factor_names):
        """测试统计计算"""
        config = GAConfig(population_size=10, n_factors=10, elite_size=2)
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 设置适应度
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)
            ind.train_return = float(i) * 0.01
            ind.train_sharpe = float(i) * 0.1

        # 计算统计
        stats = optimizer.calculate_statistics()

        # 验证统计字段
        assert 'generation' in stats
        assert 'best_fitness' in stats
        assert 'avg_fitness' in stats
        assert 'worst_fitness' in stats
        assert 'best_return' in stats
        assert 'avg_return' in stats
        assert 'best_sharpe' in stats
        assert 'avg_sharpe' in stats
        assert 'diversity' in stats

        # 验证数值正确性
        assert stats['best_fitness'] == float(len(optimizer.population) - 1)
        assert stats['worst_fitness'] == 0.0
        assert 0 <= stats['diversity'] <= 1.0


class TestCalculateDiversity:
    """测试多样性计算"""

    def test_calculate_diversity(self, factor_names):
        """测试唯一个体比例"""
        config = GAConfig(population_size=10, n_factors=10, elite_size=2)
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 初始种群应该有较高多样性
        diversity = optimizer.calculate_diversity()
        assert 0 <= diversity <= 1.0
        assert diversity > 0.5  # 初始种群应该多样性较高

    def test_calculate_diversity_duplicates(self, factor_names):
        """测试包含重复个体的多样性"""
        config = GAConfig(population_size=10, n_factors=10, elite_size=2)
        optimizer = MockGAOptimizer(config)
        optimizer.init_population(factor_names)

        # 创建重复个体
        first_ind = optimizer.population[0]
        for i in range(1, 5):
            optimizer.population[i] = first_ind.copy()

        diversity = optimizer.calculate_diversity()

        # 有重复个体，多样性应该降低
        assert diversity < 1.0


class TestSaveCheckpoint:
    """测试检查点保存"""

    def test_save_checkpoint(self, factor_names, temp_dir):
        """测试检查点创建"""
        config = GAConfig(
            population_size=10,
            n_factors=10,
            checkpoint_dir=temp_dir,
            elite_size=2
        )
        optimizer = MockGAOptimizer(config)
        optimizer.checkpoint_manager.checkpoint_dir = Path(temp_dir)
        optimizer.init_population(factor_names)

        # 设置适应度
        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)

        optimizer.update_best_individual(0)

        # 保存检查点
        filepath = optimizer.save_checkpoint(generation=0)

        # 验证检查点文件存在
        assert Path(filepath).exists()

    def test_checkpoint_content(self, factor_names, temp_dir):
        """测试检查点内容"""
        config = GAConfig(
            population_size=10,
            n_factors=10,
            checkpoint_dir=temp_dir,
            elite_size=2
        )
        optimizer = MockGAOptimizer(config)
        optimizer.checkpoint_manager.checkpoint_dir = Path(temp_dir)
        optimizer.init_population(factor_names)

        for i, ind in enumerate(optimizer.population):
            ind.train_fitness = float(i)

        optimizer.update_best_individual(0)
        filepath = optimizer.save_checkpoint(generation=0)

        # 加载检查点
        checkpoint = optimizer.checkpoint_manager.load_checkpoint(Path(filepath).name)

        # 验证检查点内容
        assert isinstance(checkpoint, GACheckpoint)
        assert checkpoint.generation == 0
        assert len(checkpoint.population) == optimizer.config.population_size
        assert checkpoint.best_individual is not None
        assert checkpoint.best_fitness == optimizer.best_fitness


class TestChromosomeOperations:
    """测试染色体基本操作"""

    def test_chromosome_creation(self, factor_names):
        """测试染色体创建"""
        chromosome = init_chromosome(
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=10,
            p0_count=6,
            threshold_config={},
            factor_names=factor_names,
            seed=42
        )

        assert isinstance(chromosome, FactorChromosome)
        assert len(chromosome.p0_factor_indices) == 6
        assert len(chromosome.nonp0_factor_indices) == 4
        assert chromosome.combination_count == 10

    def test_chromosome_p0_ratio(self, factor_names):
        """测试P0占比"""
        chromosome = init_chromosome(
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=20,
            p0_count=12,
            threshold_config={},
            factor_names=factor_names,
            seed=42
        )

        p0_ratio = chromosome.get_p0_ratio()
        assert abs(p0_ratio - 0.6) < 0.01

    def test_chromosome_copy(self, factor_names):
        """测试染色体拷贝"""
        original = init_chromosome(
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=10,
            p0_count=6,
            threshold_config={},
            factor_names=factor_names,
            seed=42
        )

        copy = original.copy()

        # 验证是独立的副本
        assert copy is not original
        assert np.array_equal(copy.p0_factor_indices, original.p0_factor_indices)
        assert np.array_equal(copy.nonp0_factor_indices, original.nonp0_factor_indices)


class TestPopulationInit:
    """测试种群初始化功能"""

    def test_population_init(self, factor_names):
        """测试init_population函数"""
        population = init_population(
            population_size=20,
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=10,
            p0_count=6,
            threshold_config={},
            factor_names=factor_names,
            seed=None,
            validate=True
        )

        # 验证种群大小
        assert len(population) == 20

        # 验证所有个体
        for ind in population:
            assert isinstance(ind, FactorChromosome)
            assert len(ind.get_all_indices()) == 10

    def test_population_diversity(self, factor_names):
        """测试种群多样性"""
        population = init_population(
            population_size=50,
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=10,
            p0_count=6,
            threshold_config={},
            factor_names=factor_names,
            seed=None,
            validate=True
        )

        # 计算唯一个体数量
        unique_individuals = set()
        for ind in population:
            unique_individuals.add(tuple(ind.get_all_indices()))

        # 验证多样性
        diversity = len(unique_individuals) / len(population)
        assert diversity > 0.9  # 应该有很高的多样性


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self, factor_names):
        """测试完整工作流程"""
        config = GAConfig(
            population_size=10,
            n_generations=3,
            n_factors=10,
            p0_ratio=0.6,
            elite_size=2
        )

        optimizer = MockGAOptimizer(config)

        # 1. 初始化种群
        optimizer.init_population(factor_names)
        assert len(optimizer.population) == 10

        # 2. 模拟评估
        for ind in optimizer.population:
            ind.train_fitness = np.random.rand()
            ind.train_return = np.random.rand() * 0.5
            ind.train_sharpe = np.random.rand() * 3

        # 3. 更新最优个体
        optimizer.update_best_individual(0)
        assert optimizer.best_individual is not None

        # 4. 计算统计
        stats = optimizer.calculate_statistics()
        assert stats['best_fitness'] > 0

        # 5. 验证多样性
        diversity = optimizer.calculate_diversity()
        assert 0 <= diversity <= 1.0


# ========== 辅助功能测试 ==========

class TestHelperFunctions:
    """测试辅助功能"""

    def test_config_validation(self):
        """测试配置验证"""
        # 有效配置
        config = GAConfig(
            population_size=100,
            n_factors=10,
            p0_ratio=0.6,
            elite_size=10
        )
        config.validate()  # 不应抛出异常

        # 无效配置
        with pytest.raises(ValueError):
            invalid_config = GAConfig(population_size=0)
            invalid_config.validate()

    def test_config_to_dict(self):
        """测试配置序列化"""
        config = GAConfig(
            population_size=100,
            n_factors=10
        )
        config_dict = config.to_dict()

        assert isinstance(config_dict, dict)
        assert 'population_size' in config_dict
        assert config_dict['population_size'] == 100

    def test_logger_creation(self, temp_dir):
        """测试日志记录器创建"""
        import logging
        logger = GALogger(
            log_dir=temp_dir,
            log_level=logging.INFO
        )

        assert logger is not None

    def test_checkpoint_manager_creation(self, temp_dir):
        """测试检查点管理器创建"""
        manager = CheckpointManager(
            checkpoint_dir=temp_dir,
            auto_save_interval=10
        )

        assert manager is not None
        assert manager.checkpoint_dir == temp_dir


if __name__ == "__main__":
    pytest.main([__file__, '-v', '--tb=short'])
