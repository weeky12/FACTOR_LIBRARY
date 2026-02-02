"""
GA主优化器模块

实现遗传算法的完整优化循环
整合所有模块：config, chromosome, operators, fitness, parallel_evaluator, checkpoint, logger

版本: v1.0
创建日期: 2026-02-01
"""

import time
import gc
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path

from .config import GAConfig
from .chromosome import (
    FactorChromosome,
    init_population,
    validate_chromosome
)
from .operators import (
    selection,
    crossover,
    mutation,
    elite_preserve,
    select_tournament,
    select_best
)
from .fitness import FitnessEvaluator
from .parallel_evaluator import ParallelEvaluator
from .checkpoint import CheckpointManager, GACheckpoint
from .logger import GALogger


class GAOptimizer:
    """
    遗传算法主优化器

    功能:
    1. 初始化种群
    2. 训练期并行评估
    3. 验证期筛选
    4. 遗传算子操作（选择、交叉、变异）
    5. 精英保留
    6. 检查点保存和恢复
    7. 日志记录

    使用示例:
        >>> config = GAConfig()
        >>> optimizer = GAOptimizer(config)
        >>> best_individual = optimizer.optimize(
        ...     factor_data=train_data,
        ...     prices={'open': open_arr, 'close': close_arr},
        ...     resume_from='checkpoint_gen_50.pkl'
        ... )
    """

    def __init__(self, config: GAConfig):
        """
        初始化遗传算法优化器

        参数:
            config: GAConfig配置对象
        """
        self.config = config
        self.config.validate()

        # 日志管理器
        self.logger = GALogger(
            log_dir=config.log_dir,
            log_level=config.log_level
        )

        # 检查点管理器
        self.checkpoint_manager = CheckpointManager(
            checkpoint_dir=config.checkpoint_dir,
            auto_save_interval=config.checkpoint_interval
        )

        # 并行评估器（在optimize时初始化）
        self.evaluator: Optional[ParallelEvaluator] = None

        # 统计信息
        self.generation = 0
        self.population: List[FactorChromosome] = []
        self.fitness_history: List[Dict] = []
        self.best_individual: Optional[FactorChromosome] = None
        self.best_fitness = float('-inf')

        # 时间统计
        self.start_time = 0.0
        self.total_time = 0.0

    def optimize(
        self,
        factor_data: np.ndarray,
        factor_names: List[str],
        prices: Dict[str, np.ndarray],
        backtest_params: Dict,
        resume_from: Optional[str] = None
    ) -> FactorChromosome:
        """
        运行遗传算法优化

        参数:
            factor_data: (T, 684) 因子数据数组
            factor_names: 因子名称列表（684个）
            prices: 价格数据字典
                - 'open': 开盘价数组 (T,)
                - 'close': 收盘价数组 (T,)
            backtest_params: 回测参数字典
                - 'multiplier': 合约乘数
                - 'commission': 手续费
                - 'slippage': 滑点
                - 'capital': 初始资金
            resume_from: 检查点文件名（可选，用于断点续训）

        返回:
            FactorChromosome: 最优染色体
        """
        self.start_time = time.time()

        # ========== 1. 恢复或初始化 ==========
        if resume_from:
            self._resume_from_checkpoint(resume_from, factor_names)
        else:
            self._initialize_population(factor_names)

        # ========== 2. 初始化并行评估器 ==========
        self.logger.info("初始化并行评估器...")
        self.evaluator = ParallelEvaluator(
            n_workers=self.config.n_workers
        )
        self.evaluator.setup(factor_data, factor_names, prices, backtest_params)

        # ========== 3. 主循环 ==========
        try:
            for gen in range(self.generation, self.config.n_generations):
                self._run_generation(gen, factor_names)

        except KeyboardInterrupt:
            self.logger.warning("优化被用户中断")
            self._save_checkpoint(self.generation)

        except Exception as e:
            self.logger.error(f"优化过程中发生错误: {e}")
            self._save_checkpoint(self.generation)
            raise

        finally:
            # 4. 清理资源
            if self.evaluator:
                self.evaluator.cleanup()

        # 5. 记录完成
        self.total_time = time.time() - self.start_time
        self._log_finish()

        return self.best_individual

    def _initialize_population(self, factor_names: List[str]) -> None:
        """初始化种群"""
        self.logger.info("初始化种群...")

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

        self.logger.info(f"种群初始化完成: {len(self.population)} 个个体")

    def _resume_from_checkpoint(
        self,
        checkpoint_file: str,
        factor_names: List[str]
    ) -> None:
        """从检查点恢复训练"""
        self.logger.info(f"从检查点恢复: {checkpoint_file}")

        checkpoint = self.checkpoint_manager.load_checkpoint(checkpoint_file)

        self.generation = checkpoint.generation + 1
        self.population = checkpoint.population
        self.fitness_history = checkpoint.fitness_history
        self.best_individual = checkpoint.best_individual
        self.best_fitness = checkpoint.best_fitness

        self.logger.info(f"恢复训练从第 {self.generation} 代开始")

    def _run_generation(self, gen: int, factor_names: List[str]) -> None:
        """运行单代优化"""
        gen_start = time.time()


        # 3.1 评估适应度
        self._evaluate_population(gen)

        # 3.2 更新最优个体
        self._update_best_individual(gen)

        # 3.3 记录统计信息
        stats = self._calculate_statistics(gen_start)
        self.fitness_history.append(stats)
        self.logger.log_generation(gen + 1, stats)

        # 3.4 保存检查点
        if self.config.auto_save and (gen + 1) % self.config.checkpoint_interval == 0:
            self._save_checkpoint(gen)

        # 3.5 遗传算子操作（如果不是最后一代）
        if gen < self.config.n_generations - 1:
            self._genetic_operations(factor_names)

        # 3.6 内存清理
        gc.collect()

        self.generation = gen + 1

    def _evaluate_population(self, gen: int) -> None:
        """评估种群适应度"""
        self.logger.info(
            f"评估种群适应度 ({self.config.n_workers} workers)..."
        )

        # 并行评估
        eval_start = time.time()
        fitnesses = self.evaluator.evaluate_population(self.population)
        eval_time = time.time() - eval_start

        # 更新适应度
        for ind, fit in zip(self.population, fitnesses):
            ind.train_fitness = fit[0]
            ind.train_return = fit[1]
            ind.train_sharpe = fit[2]
            ind.train_max_drawdown = fit[3]
            ind.train_win_rate = fit[4]

        self.logger.info(
            f"评估完成: {len(self.population)} 个个体, "
            f"耗时 {eval_time:.2f}s"
        )

    def _update_best_individual(self, gen: int) -> None:
        """更新最优个体"""
        for ind in self.population:
            if ind.train_fitness > self.best_fitness:
                self.best_fitness = ind.train_fitness
                self.best_individual = ind.copy()

                self.logger.log_best_individual(ind)

    def _calculate_statistics(self, gen_start_time: float) -> Dict:
        """计算每代统计信息"""
        fitnesses = [ind.train_fitness for ind in self.population]
        returns = [ind.train_return for ind in self.population]
        sharpes = [ind.train_sharpe for ind in self.population]

        stats = {
            'generation': self.generation + 1,
            'best_fitness': max(fitnesses),
            'avg_fitness': np.mean(fitnesses),
            'worst_fitness': min(fitnesses),
            'best_return': max(returns),
            'avg_return': np.mean(returns),
            'best_sharpe': max(sharpes),
            'avg_sharpe': np.mean(sharpes),
            'diversity': self._calculate_diversity(),
            'gen_time': time.time() - gen_start_time,
            'elapsed_time': time.time() - gen_start_time,
            'total_time': time.time() - self.start_time
        }

        return stats

    def _calculate_diversity(self) -> float:
        """计算种群多样性"""
        unique_individuals = set()
        for ind in self.population:
            # 使用因子索引的元组作为唯一标识
            unique_individuals.add(tuple(ind.get_all_indices()))

        return len(unique_individuals) / len(self.population)

    def _genetic_operations(self, factor_names: List[str]) -> None:
        """遗传算子操作"""
        self.logger.info("执行遗传算子操作...")

        # 选择
        parents = self._selection()

        # 交叉和变异
        offspring = self._variation(parents, factor_names)

        # 精英保留 + 更新种群
        self.population = self._replacement(offspring)

        self.logger.info(f"新种群大小: {len(self.population)}")

    def _selection(self) -> List[FactorChromosome]:
        """锦标赛选择"""
        # 使用select_tournament函数（接受List格式）
        parents = select_tournament(
            population=self.population,
            k=self.config.population_size,
            tournsize=self.config.tournament_size
        )
        return parents
    def _variation(
        self,
        parents: List[FactorChromosome],
        factor_names: List[str]
    ) -> List[FactorChromosome]:
        """交叉和变异（简化版本）"""
        import random
        import numpy as np

        offspring = []
        
        # 获取P0因子索引
        p0_factors = set()
        for name in factor_names:
            if 'P0_' in name:
                try:
                    idx = factor_names.index(name)
                    p0_factors.add(idx)
                except ValueError:
                    pass
        
        p0_indices = np.array(list(p0_factors), dtype=np.int32)
        total_factors = len(factor_names)

        for i in range(0, len(parents), 2):
            parent1 = parents[i]
            parent2 = parents[i + 1] if i + 1 < len(parents) else parents[0]

            # 交叉：简单地交换一半的因子
            if random.random() < self.config.cx_prob:
                child1 = parent1.copy()
                child2 = parent2.copy()
                
                # 交换前10个因子索引
                swap_count = self.config.n_factors // 2
                for j in range(swap_count):
                    # 交换p0因子
                    if j < len(child1.p0_factor_indices) and j < len(child2.p0_factor_indices):
                        temp = child1.p0_factor_indices[j]
                        child1.p0_factor_indices[j] = child2.p0_factor_indices[j]
                        child2.p0_factor_indices[j] = temp
            else:
                child1, child2 = parent1.copy(), parent2.copy()

            # 变异：随机替换一个因子
            if random.random() < self.config.mut_prob:
                if len(child1.p0_factor_indices) > 0:
                    pos = random.randint(0, len(child1.p0_factor_indices) - 1)
                    available = list(p0_indices)
                    if available:
                        child1.p0_factor_indices[pos] = random.choice(available)

            if random.random() < self.config.mut_prob:
                if len(child2.p0_factor_indices) > 0:
                    pos = random.randint(0, len(child2.p0_factor_indices) - 1)
                    available = list(p0_indices)
                    if available:
                        child2.p0_factor_indices[pos] = random.choice(available)

            offspring.append(child1)
            offspring.append(child2)

        return offspring
    def _replacement(
        self,
        offspring: List[FactorChromosome]
    ) -> List[FactorChromosome]:
        """精英保留替换策略"""
        # 精英保留
        elites = select_best(
            population=self.population,
            k=self.config.elite_size
        )

        # 合并精英和后代
        new_population = elites + offspring[:self.config.population_size - self.config.elite_size]

        return new_population

    def _save_checkpoint(self, generation: int) -> None:
        """保存检查点"""
        checkpoint = GACheckpoint(
            generation=generation,
            population=self.population,
            best_individual=self.best_individual,
            best_fitness=self.best_fitness,
            fitness_history=self.fitness_history,
            config=self.config.to_dict(),
            timestamp=datetime.now().isoformat(),
            elapsed_time=time.time() - self.start_time,
            metadata={}
        )

        filepath = self.checkpoint_manager.save_checkpoint(checkpoint)
        self.logger.log_checkpoint(generation, filepath)

        # 清理旧检查点
        self.checkpoint_manager.cleanup_old_checkpoints(
            self.config.keep_last_n_checkpoints
        )

    def _log_finish(self) -> None:
        """记录优化完成"""
        self.logger.log_finish(
            self.total_time,
            self.best_fitness,
            self.best_individual
        )

    def get_best_individual(self) -> FactorChromosome:
        """获取最优个体"""
        return self.best_individual

    def get_fitness_history(self) -> List[Dict]:
        """获取适应度历史"""
        return self.fitness_history

    def get_population(self) -> List[FactorChromosome]:
        """获取当前种群"""
        return self.population


# 便捷函数

def run_optimization(
    config: GAConfig,
    factor_data: np.ndarray,
    factor_names: List[str],
    prices: Dict[str, np.ndarray],
    backtest_params: Dict,
    resume_from: Optional[str] = None
) -> FactorChromosome:
    """
    运行遗传算法优化（便捷函数）

    参数:
        config: GA配置对象
        factor_data: 因子数据数组
        factor_names: 因子名称列表
        prices: 价格数据字典
        backtest_params: 回测参数
        resume_from: 检查点文件（可选）

    返回:
        FactorChromosome: 最优个体
    """
    optimizer = GAOptimizer(config)
    best_individual = optimizer.optimize(
        factor_data=factor_data,
        factor_names=factor_names,
        prices=prices,
        backtest_params=backtest_params,
        resume_from=resume_from
    )

    return best_individual


if __name__ == "__main__":
    """
    测试代码
    """
    print("=" * 80)
    print("GA主优化器测试")
    print("=" * 80)

    # 创建配置
    config = GAConfig(
        population_size=100,  # 小规模测试
        n_generations=5,
        n_factors=10,
        n_workers=4,  # 本地测试使用4个worker
        use_shared_memory=False,  # 本地测试关闭SharedMemory
        checkpoint_interval=2,
        auto_save=True
    )

    print("\n配置信息:")
    print(f"  种群大小: {config.population_size}")
    print(f"  进化代数: {config.n_generations}")
    print(f"  因子数量: {config.n_factors}")
    print(f"  并行worker: {config.n_workers}")

    # 创建模拟数据
    print("\n创建模拟数据...")
    T = 10000  # 10000个时间步
    N = 684    # 684个因子

    factor_data = np.random.randn(T, N).astype(np.float32)
    factor_names = [f'factor_{i}' for i in range(N)]

    prices = {
        'open': np.random.rand(T).astype(np.float32) * 1000 + 2000,
        'close': np.random.rand(T).astype(np.float32) * 1000 + 2000
    }

    backtest_params = {
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    }

    print(f"  因子数据形状: {factor_data.shape}")
    print(f"  价格数据形状: {len(prices['open'])}")

    # 运行优化
    print("\n" + "=" * 80)
    print("开始优化...")
    print("=" * 80)

    try:
        best_individual = run_optimization(
            config=config,
            factor_data=factor_data,
            factor_names=factor_names,
            prices=prices,
            backtest_params=backtest_params,
            resume_from=None
        )

        print("\n" + "=" * 80)
        print("优化完成")
        print("=" * 80)

        print(f"\n最优个体:")
        print(f"  适应度: {best_individual.train_fitness:.4f}")
        print(f"  训练期收益: {best_individual.train_return:.2%}")
        print(f"  训练期夏普: {best_individual.train_sharpe:.2f}")
        print(f"  P0因子数量: {len(best_individual.p0_factor_indices)}")
        print(f"  非P0因子数量: {len(best_individual.nonp0_factor_indices)}")

    except Exception as e:
        print(f"\n优化失败: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)
