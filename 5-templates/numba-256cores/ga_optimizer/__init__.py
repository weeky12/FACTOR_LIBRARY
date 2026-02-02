"""
GA优化器包

遗传算法优化器，用于CTA量化策略参数优化

主要功能:
    - 遗传算法优化引擎
    - Numba加速回测引擎
    - 配置管理和参数验证
    - 信号生成和评估

核心类:
    - GAOptimizer: 遗传算法优化器
    - BacktestEngine: 向量化回测引擎
    - GAConfig: 配置管理类

使用示例:
    >>> from ga_optimizer import GAOptimizer, GAConfig
    >>> config = GAConfig.load('ga_config.json')
    >>> optimizer = GAOptimizer(config)
    >>> best_solution = optimizer.run()
"""

__version__ = "1.0.0"
__author__ = "CTA-Quant Team"
__all__ = [
    "GAOptimizer",
    "BacktestEngine",
    "GAConfig",
    "load_config",
    "save_config",
    "ParallelEvaluator",
    "FactorChromosome",
    "FitnessEvaluator",
    "evaluate_individual",
    "init_chromosome",
    "CheckpointManager",
    "GACheckpoint",
    "GALogger",
]

# 配置管理
from .config import GAConfig, load_config, save_config

# 染色体类
from .chromosome import FactorChromosome, init_chromosome

# 适应度评估
from .fitness import FitnessEvaluator, evaluate_individual

# 并行评估器
from .parallel_evaluator import ParallelEvaluator

# 检查点管理
from .checkpoint import CheckpointManager, GACheckpoint

# 日志系统
from .logger import GALogger

# 核心优化器
from .ga_main import GAOptimizer

# 版本信息
def get_version():
    """获取当前版本号"""
    return __version__


# 包初始化信息
print(f"GA优化器包 v{__version__} 加载成功")
