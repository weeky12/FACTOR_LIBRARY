"""
染色体编码模块

实现遗传算法的染色体表示、初始化和验证功能

核心设计:
1. 分段染色体结构: [P0因子索引][非P0因子索引][阈值参数]
2. P0因子池: 0-95 (96个P0因子, 3周期×32)
3. 非P0因子池: 96-683 (588个非P0因子)
4. P0占比强制约束: 60% (例如20因子组合中12个P0因子)

数据结构:
- 使用numpy数组存储因子索引
- 使用dict存储阈值参数
- 支持序列化/反序列化

版本: v1.0
创建日期: 2026-02-01
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional
import random
import numpy as np


@dataclass
class FactorChromosome:
    """
    因子染色体类

    表示一个完整的因子组合解决方案

    属性:
        p0_factor_indices: P0因子索引数组 (0-95)
        nonp0_factor_indices: 非P0因子索引数组 (96-683)
        thresholds: 阈值配置字典
        combination_count: 因子总数 (10/20/30)
        p0_count: P0因子数量

        适应度信息 (评估后填充):
        train_return: 训练期收益率
        train_sharpe: 训练期夏普比率
        train_max_drawdown: 训练期最大回撤
        train_win_rate: 训练期胜率
        train_fitness: 训练期适应度分数

        验证期性能:
        val_return: 验证期收益率
        val_sharpe: 验证期夏普比率
        val_max_drawdown: 验证期最大回撤
        val_win_rate: 验证期胜率
    """

    # 基本属性
    p0_factor_indices: np.ndarray
    nonp0_factor_indices: np.ndarray
    thresholds: Dict[str, Any]
    combination_count: int
    p0_count: int

    # 训练期性能指标
    train_return: float = 0.0
    train_sharpe: float = 0.0
    train_max_drawdown: float = 0.0
    train_win_rate: float = 0.0
    train_fitness: float = 0.0

    # 验证期性能指标
    val_return: Optional[float] = None
    val_sharpe: Optional[float] = None
    val_max_drawdown: Optional[float] = None
    val_win_rate: Optional[float] = None

    def to_numpy(self) -> Tuple[np.ndarray, np.ndarray, Dict]:
        """
        序列化为numpy数组格式

        返回:
            tuple: (P0因子索引, 非P0因子索引, 阈值字典)
        """
        return (
            self.p0_factor_indices.copy(),
            self.nonp0_factor_indices.copy(),
            self.thresholds.copy()
        )

    @classmethod
    def from_numpy(
        cls,
        p0_indices: np.ndarray,
        nonp0_indices: np.ndarray,
        thresholds: Dict[str, Any],
        combination_count: int,
        p0_count: int
    ) -> 'FactorChromosome':
        """
        从numpy数组反序列化

        参数:
            p0_indices: P0因子索引数组
            nonp0_indices: 非P0因子索引数组
            thresholds: 阈值字典
            combination_count: 因子总数
            p0_count: P0因子数量

        返回:
            FactorChromosome: 染色体对象
        """
        return cls(
            p0_factor_indices=p0_indices.copy(),
            nonp0_factor_indices=nonp0_indices.copy(),
            thresholds=thresholds.copy(),
            combination_count=combination_count,
            p0_count=p0_count
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式 (用于保存和传输)

        返回:
            dict: 完整的染色体数据
        """
        return {
            'p0_factor_indices': self.p0_factor_indices.tolist(),
            'nonp0_factor_indices': self.nonp0_factor_indices.tolist(),
            'thresholds': self.thresholds,
            'combination_count': self.combination_count,
            'p0_count': self.p0_count,
            'train_return': self.train_return,
            'train_sharpe': self.train_sharpe,
            'train_max_drawdown': self.train_max_drawdown,
            'train_win_rate': self.train_win_rate,
            'train_fitness': self.train_fitness,
            'val_return': self.val_return,
            'val_sharpe': self.val_sharpe,
            'val_max_drawdown': self.val_max_drawdown,
            'val_win_rate': self.val_win_rate
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FactorChromosome':
        """
        从字典创建染色体

        参数:
            data: 染色体字典数据

        返回:
            FactorChromosome: 染色体对象
        """
        chromosome = cls(
            p0_factor_indices=np.array(data['p0_factor_indices'], dtype=np.int32),
            nonp0_factor_indices=np.array(data['nonp0_factor_indices'], dtype=np.int32),
            thresholds=data['thresholds'],
            combination_count=data['combination_count'],
            p0_count=data['p0_count']
        )

        # 恢复适应度信息
        chromosome.train_return = data.get('train_return', 0.0)
        chromosome.train_sharpe = data.get('train_sharpe', 0.0)
        chromosome.train_max_drawdown = data.get('train_max_drawdown', 0.0)
        chromosome.train_win_rate = data.get('train_win_rate', 0.0)
        chromosome.train_fitness = data.get('train_fitness', 0.0)

        chromosome.val_return = data.get('val_return')
        chromosome.val_sharpe = data.get('val_sharpe')
        chromosome.val_max_drawdown = data.get('val_max_drawdown')
        chromosome.val_win_rate = data.get('val_win_rate')

        return chromosome

    def copy(self) -> 'FactorChromosome':
        """
        深拷贝染色体

        返回:
            FactorChromosome: 新的染色体对象
        """
        return FactorChromosome.from_dict(self.to_dict())

    def get_all_indices(self) -> np.ndarray:
        """
        获取所有因子索引 (P0 + 非P0)

        返回:
            np.ndarray: 因子索引数组
        """
        return np.concatenate([self.p0_factor_indices, self.nonp0_factor_indices])

    def get_p0_ratio(self) -> float:
        """
        计算P0因子占比

        返回:
            float: P0占比 (0.0-1.0)
        """
        return len(self.p0_factor_indices) / self.combination_count


def init_chromosome(
    p0_factor_pool_size: int,
    nonp0_factor_pool_size: int,
    combination_count: int,
    p0_count: int,
    threshold_config: Dict[str, Any],
    factor_names: List[str],
    seed: Optional[int] = None
) -> FactorChromosome:
    """
    初始化单个染色体

    参数:
        p0_factor_pool_size: P0因子池大小 (96)
        nonp0_factor_pool_size: 非P0因子池大小 (588)
        combination_count: 因子组合数 (10/20/30)
        p0_count: P0因子数量 (60%约束)
        threshold_config: 阈值配置字典
        factor_names: 因子名称列表 (684个因子名)
        seed: 随机种子

    返回:
        FactorChromosome: 初始化的染色体

    示例:
        >>> chromosome = init_chromosome(
        ...     p0_factor_pool_size=96,
        ...     nonp0_factor_pool_size=588,
        ...     combination_count=20,
        ...     p0_count=12,
        ...     threshold_config={},
        ...     factor_names=['p0_dkx_1m', 'p0_dkx_5m', ...]
        ... )
        >>> len(chromosome.p0_factor_indices)
        12
        >>> len(chromosome.nonp0_factor_indices)
        8
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    # 随机选择P0因子 (从0-95中选择)
    p0_indices = np.random.choice(
        p0_factor_pool_size,
        size=p0_count,
        replace=False
    ).astype(np.int32)

    # 随机选择非P0因子 (从96-683中选择)
    nonp0_count = combination_count - p0_count
    nonp0_start = p0_factor_pool_size  # 96
    nonp0_end = p0_factor_pool_size + nonp0_factor_pool_size  # 684

    nonp0_indices = np.random.choice(
        np.arange(nonp0_start, nonp0_end),
        size=nonp0_count,
        replace=False
    ).astype(np.int32)

    # 生成阈值配置
    thresholds = {}

    # 合并所有因子索引
    all_indices = np.concatenate([p0_indices, nonp0_indices])

    for idx in all_indices:
        factor_name = factor_names[idx]

        # 如果因子在阈值配置中,随机选择一个阈值
        if factor_name in threshold_config:
            options = threshold_config[factor_name]['options']
            thresholds[factor_name] = random.choice(options)

    # 创建染色体
    chromosome = FactorChromosome(
        p0_factor_indices=p0_indices,
        nonp0_factor_indices=nonp0_indices,
        thresholds=thresholds,
        combination_count=combination_count,
        p0_count=p0_count
    )

    return chromosome


def validate_chromosome(
    chromosome: FactorChromosome,
    p0_factor_pool_size: int,
    total_factor_count: int,
    required_p0_ratio: float = 0.6,
    tolerance: float = 0.01
) -> Tuple[bool, List[str]]:
    """
    验证染色体有效性

    检查项:
    1. P0因子数量正确
    2. 非P0因子数量正确
    3. P0占比符合要求 (60% ± 1%)
    4. 因子索引不重复
    5. 因子索引在有效范围内

    参数:
        chromosome: 染色体对象
        p0_factor_pool_size: P0因子池大小 (96)
        total_factor_count: 总因子数量 (684)
        required_p0_ratio: 要求的P0占比 (0.6)
        tolerance: 允许的误差范围 (0.01)

    返回:
        tuple: (是否合法, 错误信息列表)

    示例:
        >>> is_valid, errors = validate_chromosome(chromosome, 96, 684)
        >>> if not is_valid:
        ...     print(f"验证失败: {errors}")
    """
    errors = []

    # 1. 检查P0因子数量
    actual_p0_count = len(chromosome.p0_factor_indices)
    if actual_p0_count != chromosome.p0_count:
        errors.append(
            f"P0因子数量不匹配: 实际{actual_p0_count} != 要求{chromosome.p0_count}"
        )

    # 2. 检查非P0因子数量
    expected_nonp0_count = chromosome.combination_count - chromosome.p0_count
    actual_nonp0_count = len(chromosome.nonp0_factor_indices)
    if actual_nonp0_count != expected_nonp0_count:
        errors.append(
            f"非P0因子数量不匹配: 实际{actual_nonp0_count} != 要求{expected_nonp0_count}"
        )

    # 3. 检查P0占比
    actual_p0_ratio = chromosome.get_p0_ratio()
    if abs(actual_p0_ratio - required_p0_ratio) > tolerance:
        errors.append(
            f"P0占比不符合要求: {actual_p0_ratio:.1%} "
            f"(要求 {required_p0_ratio:.1%} ± {tolerance:.1%})"
        )

    # 4. 检查因子索引不重复
    all_indices = chromosome.get_all_indices()
    if len(all_indices) != len(np.unique(all_indices)):
        duplicates = all_indices[np.where(np.bincount(all_indices) > 1)[0]]
        errors.append(f"发现重复因子索引: {duplicates.tolist()}")

    # 5. 检查P0因子索引在有效范围内
    if len(chromosome.p0_factor_indices) > 0:
        if (chromosome.p0_factor_indices < 0).any() or \
           (chromosome.p0_factor_indices >= p0_factor_pool_size).any():
            errors.append(
                f"P0因子索引超出范围 [0, {p0_factor_pool_size}): "
                f"{chromosome.p0_factor_indices.tolist()}"
            )

    # 6. 检查非P0因子索引在有效范围内
    if len(chromosome.nonp0_factor_indices) > 0:
        if (chromosome.nonp0_factor_indices < p0_factor_pool_size).any() or \
           (chromosome.nonp0_factor_indices >= total_factor_count).any():
            errors.append(
                f"非P0因子索引超出范围 [{p0_factor_pool_size}, {total_factor_count}): "
                f"{chromosome.nonp0_factor_indices.tolist()}"
            )

    # 7. 检查总因子数量
    total_factors = len(chromosome.p0_factor_indices) + len(chromosome.nonp0_factor_indices)
    if total_factors != chromosome.combination_count:
        errors.append(
            f"因子总数不匹配: 实际{total_factors} != 要求{chromosome.combination_count}"
        )

    return len(errors) == 0, errors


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
) -> List[FactorChromosome]:
    """
    初始化种群

    参数:
        population_size: 种群大小 (如20000)
        p0_factor_pool_size: P0因子池大小 (96)
        nonp0_factor_pool_size: 非P0因子池大小 (588)
        combination_count: 因子组合数 (10/20/30)
        p0_count: P0因子数量
        threshold_config: 阈值配置字典
        factor_names: 因子名称列表
        seed: 随机种子
        validate: 是否验证染色体

    返回:
        List[FactorChromosome]: 初始化的种群

    示例:
        >>> population = init_population(
        ...     population_size=20000,
        ...     p0_factor_pool_size=96,
        ...     nonp0_factor_pool_size=588,
        ...     combination_count=20,
        ...     p0_count=12,
        ...     threshold_config={},
        ...     factor_names=['p0_dkx_1m', ...]
        ... )
        >>> len(population)
        20000
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    population = []
    invalid_count = 0

    for i in range(population_size):
        # 创建染色体
        chromosome = init_chromosome(
            p0_factor_pool_size=p0_factor_pool_size,
            nonp0_factor_pool_size=nonp0_factor_pool_size,
            combination_count=combination_count,
            p0_count=p0_count,
            threshold_config=threshold_config,
            factor_names=factor_names,
            seed=None  # 不传种子,保证每个染色体不同
        )

        # 验证染色体
        if validate:
            is_valid, errors = validate_chromosome(
                chromosome,
                p0_factor_pool_size=p0_factor_pool_size,
                total_factor_count=p0_factor_pool_size + nonp0_factor_pool_size
            )

            if not is_valid:
                invalid_count += 1
                # 重新生成 (最多尝试3次)
                for _ in range(3):
                    chromosome = init_chromosome(
                        p0_factor_pool_size=p0_factor_pool_size,
                        nonp0_factor_pool_size=nonp0_factor_pool_size,
                        combination_count=combination_count,
                        p0_count=p0_count,
                        threshold_config=threshold_config,
                        factor_names=factor_names,
                        seed=None
                    )

                    is_valid, _ = validate_chromosome(
                        chromosome,
                        p0_factor_pool_size=p0_factor_pool_size,
                        total_factor_count=p0_factor_pool_size + nonp0_factor_pool_size
                    )

                    if is_valid:
                        break

        population.append(chromosome)

    if invalid_count > 0:
        print(f"警告: 初始化过程中发现 {invalid_count} 个无效染色体 (已重新生成)")

    return population


# 工具函数

def extract_period(factor_name: str) -> str:
    """
    从因子名称提取周期

    参数:
        factor_name: 因子名称 (如 'p0_dkx_cross_1m')

    返回:
        str: 周期字符串 ('1m', '5m', '15m')

    示例:
        >>> extract_period('p0_dkx_cross_1m')
        '1m'
        >>> extract_period('p0_rsi_5m')
        '5m'
        >>> extract_period('macd_15m')
        '15m'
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
        return '1m'  # 默认1分钟


if __name__ == '__main__':
    """
    单元测试
    """
    print("=" * 80)
    print("染色体模块单元测试")
    print("=" * 80)

    # 模拟因子名称列表
    factor_names = []

    # P0因子 (0-95): 32个P0因子 × 3周期
    p0_base_names = ['p0_dkx_cross', 'p0_dkx_death', 'p0_skdj_k', 'p0_rsi'] * 8  # 32个
    for period in ['1m', '5m', '15m']:
        for base_name in p0_base_names:
            factor_names.append(f"{base_name}_{period}")

    # 非P0因子 (96-683): 196个非P0因子 × 3周期
    nonp0_base_names = [f'factor_{i}' for i in range(196)]
    for period in ['1m', '5m', '15m']:
        for base_name in nonp0_base_names:
            factor_names.append(f"{base_name}_{period}")

    print(f"\n总因子数: {len(factor_names)}")
    print(f"P0因子数: 96 (32×3)")
    print(f"非P0因子数: 588 (196×3)")

    # 测试1: 初始化单个染色体
    print("\n" + "-" * 80)
    print("测试1: 初始化单个染色体")
    print("-" * 80)

    chromosome = init_chromosome(
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        seed=42
    )

    print(f"P0因子索引: {chromosome.p0_factor_indices}")
    print(f"非P0因子索引: {chromosome.nonp0_factor_indices}")
    print(f"P0占比: {chromosome.get_p0_ratio():.1%}")
    print(f"因子总数: {chromosome.combination_count}")

    # 测试2: 验证染色体
    print("\n" + "-" * 80)
    print("测试2: 验证染色体")
    print("-" * 80)

    is_valid, errors = validate_chromosome(
        chromosome,
        p0_factor_pool_size=96,
        total_factor_count=684
    )

    if is_valid:
        print("[PASS] 染色体验证通过")
    else:
        print("[FAIL] 染色体验证失败:")
        for error in errors:
            print(f"  - {error}")

    # 测试3: 序列化/反序列化
    print("\n" + "-" * 80)
    print("测试3: 序列化/反序列化")
    print("-" * 80)

    # to_dict / from_dict
    data = chromosome.to_dict()
    chromosome2 = FactorChromosome.from_dict(data)

    print(f"原始P0索引: {chromosome.p0_factor_indices}")
    print(f"恢复P0索引: {chromosome2.p0_factor_indices}")
    print(f"索引相同: {np.array_equal(chromosome.p0_factor_indices, chromosome2.p0_factor_indices)}")

    # 测试4: 初始化种群
    print("\n" + "-" * 80)
    print("测试4: 初始化种群")
    print("-" * 80)

    import time
    start_time = time.time()

    population = init_population(
        population_size=1000,  # 小规模测试
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        seed=42,
        validate=True
    )

    elapsed_time = time.time() - start_time

    print(f"种群大小: {len(population)}")
    print(f"初始化时间: {elapsed_time:.2f}秒")
    print(f"平均耗时: {elapsed_time / len(population) * 1000:.2f}ms/个体")

    # 检查P0占比分布
    p0_ratios = [chrom.get_p0_ratio() for chrom in population]
    print(f"P0占比统计: min={min(p0_ratios):.1%}, max={max(p0_ratios):.1%}, "
          f"mean={np.mean(p0_ratios):.1%}")

    print("\n" + "=" * 80)
    print("所有测试完成")
    print("=" * 80)
