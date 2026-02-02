"""
GA优化器配置管理模块

提供遗传算法参数配置的加载、保存和验证功能
"""

import json
from dataclasses import dataclass, field, asdict
from typing import Dict, Optional
from pathlib import Path


@dataclass
class GAConfig:
    """
    遗传算法配置类

    参数:
        population_size: 种群大小（个体数量）
        n_generations: 进化代数
        n_factors: 选择的因子数量
        cx_prob: 交叉概率（Crossover Probability）
        mut_prob: 变异概率（Mutation Probability）
        elite_size: 精英个体数量（直接进入下一代）
        tournament_size: 锦标赛选择的竞争者数量
        p0_ratio: P0优先因子的最低占比
        thresholds: 交易信号阈值配置
            - entry_long: 做多入场阈值
            - entry_short: 做空入场阈值
            - exit_long: 做多出场阈值
            - exit_short: 做空出场阈值
        checkpoint_dir: 检查点保存目录
        checkpoint_interval: 检查点保存间隔（代数）
        keep_last_n_checkpoints: 保留最新N个检查点
        auto_save: 是否自动保存检查点
        n_workers: 并行worker数量
        use_shared_memory: 是否使用SharedMemory加速
        log_dir: 日志保存目录
        log_level: 日志级别（DEBUG/INFO/WARNING/ERROR）
        log_to_console: 是否输出到控制台
        log_to_file: 是否输出到文件
    """

    # 遗传算法核心参数
    population_size: int = 100000
    n_generations: int = 100
    n_factors: int = 10

    # 遗传操作概率
    cx_prob: float = 0.7
    mut_prob: float = 0.2

    # 选择策略参数
    elite_size: int = 100
    tournament_size: int = 3

    # 因子选择约束
    p0_ratio: float = 0.6

    # 交易信号阈值
    thresholds: Dict[str, float] = field(default_factory=lambda: {
        "entry_long": 0.6,
        "entry_short": -0.6,
        "exit_long": -0.3,
        "exit_short": 0.3
    })

    # Checkpoint配置
    checkpoint_dir: str = 'checkpoints'
    checkpoint_interval: int = 10           # 每10代保存一次
    keep_last_n_checkpoints: int = 10       # 保留最新10个检查点
    auto_save: bool = True                  # 自动保存

    # Parallel配置
    n_workers: int = 256                    # 并行worker数量
    use_shared_memory: bool = True          # 使用SharedMemory

    # Logging配置
    log_dir: str = 'logs'
    log_level: str = 'INFO'                 # DEBUG, INFO, WARNING, ERROR
    log_to_console: bool = True
    log_to_file: bool = True

    def validate(self) -> bool:
        """
        验证配置参数的合法性

        返回:
            bool: 参数是否合法

        异常:
            ValueError: 参数不合法时抛出
        """
        # 验证种群大小
        if self.population_size <= 0:
            raise ValueError(f"种群大小必须为正数，当前值: {self.population_size}")

        # 验证进化代数
        if self.n_generations <= 0:
            raise ValueError(f"进化代数必须为正数，当前值: {self.n_generations}")

        # 验证因子数量
        if self.n_factors <= 0:
            raise ValueError(f"因子数量必须为正数，当前值: {self.n_factors}")

        # 验证概率范围
        if not (0 <= self.cx_prob <= 1):
            raise ValueError(f"交叉概率必须在[0, 1]范围内，当前值: {self.cx_prob}")

        if not (0 <= self.mut_prob <= 1):
            raise ValueError(f"变异概率必须在[0, 1]范围内，当前值: {self.mut_prob}")

        # 验证精英个体数量
        if self.elite_size < 0:
            raise ValueError(f"精英个体数量不能为负数，当前值: {self.elite_size}")

        if self.elite_size >= self.population_size:
            raise ValueError(
                f"精英个体数量({self.elite_size})必须小于种群大小({self.population_size})"
            )

        # 验证锦标赛大小
        if self.tournament_size <= 0:
            raise ValueError(f"锦标赛大小必须为正数，当前值: {self.tournament_size}")

        # 验证P0占比
        if not (0 <= self.p0_ratio <= 1):
            raise ValueError(f"P0占比必须在[0, 1]范围内，当前值: {self.p0_ratio}")

        # 验证checkpoint配置
        if self.checkpoint_interval <= 0:
            raise ValueError(f"检查点保存间隔必须为正数，当前值: {self.checkpoint_interval}")

        if self.keep_last_n_checkpoints < 0:
            raise ValueError(f"保留检查点数量不能为负数，当前值: {self.keep_last_n_checkpoints}")

        # 验证并行配置
        if self.n_workers <= 0:
            raise ValueError(f"并行worker数量必须为正数，当前值: {self.n_workers}")

        # 验证日志配置
        valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR"]
        if self.log_level.upper() not in valid_log_levels:
            raise ValueError(
                f"日志级别必须是 {valid_log_levels} 之一，当前值: {self.log_level}"
            )

        # 验证阈值配置
        required_thresholds = ["entry_long", "entry_short", "exit_long", "exit_short"]
        for key in required_thresholds:
            if key not in self.thresholds:
                raise ValueError(f"缺少阈值配置: {key}")

        # 验证阈值逻辑合理性
        if self.thresholds["entry_long"] <= self.thresholds["exit_long"]:
            raise ValueError(
                f"做多入场阈值({self.thresholds['entry_long']}) "
                f"必须大于出场阈值({self.thresholds['exit_long']})"
            )

        if self.thresholds["entry_short"] >= self.thresholds["exit_short"]:
            raise ValueError(
                f"做空入场阈值({self.thresholds['entry_short']}) "
                f"必须小于出场阈值({self.thresholds['exit_short']})"
            )

        return True

    def to_dict(self) -> Dict:
        """
        转换为字典格式

        返回:
            dict: 配置字典
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'GAConfig':
        """
        从字典创建配置对象

        参数:
            data: 配置字典

        返回:
            GAConfig: 配置对象
        """
        return cls(**data)

    def save(self, filepath: str) -> None:
        """
        保存配置到JSON文件

        参数:
            filepath: 文件路径
        """
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

        print(f"配置已保存到: {filepath}")

    @classmethod
    def load(cls, filepath: str) -> 'GAConfig':
        """
        从JSON文件加载配置

        参数:
            filepath: 文件路径

        返回:
            GAConfig: 配置对象
        """
        filepath = Path(filepath)

        if not filepath.exists():
            raise FileNotFoundError(f"配置文件不存在: {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        config = cls.from_dict(data)
        config.validate()

        print(f"配置已加载: {filepath}")
        return config


# 便捷函数
def load_config(filepath: str) -> GAConfig:
    """
    加载配置文件（便捷函数）

    参数:
        filepath: 配置文件路径

    返回:
        GAConfig: 配置对象
    """
    return GAConfig.load(filepath)


def save_config(config: GAConfig, filepath: str) -> None:
    """
    保存配置文件（便捷函数）

    参数:
        config: 配置对象
        filepath: 保存路径
    """
    config.save(filepath)


# 默认配置常量
DEFAULT_CONFIG = GAConfig()


if __name__ == "__main__":
    # 测试代码
    print("=== GA配置管理模块测试 ===\n")

    # 创建默认配置
    config = GAConfig()
    print("默认配置:")
    print(json.dumps(config.to_dict(), indent=2, ensure_ascii=False))

    # 验证配置
    print("\n验证配置...")
    config.validate()
    print("✅ 配置验证通过")

    # 保存配置
    test_path = "test_ga_config.json"
    config.save(test_path)

    # 加载配置
    loaded_config = GAConfig.load(test_path)
    print(f"\n✅ 配置加载成功: {test_path}")

    # 清理测试文件
    import os
    os.remove(test_path)
    print(f"✅ 测试完成，已删除测试文件: {test_path}")
