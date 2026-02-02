"""
遗传算法优化器 - 日志模块

功能:
    - 控制台和文件双输出
    - 记录每代关键指标
    - 记录最优个体信息
    - 记录检查点保存

作者: Claude Code
创建日期: 2026-02-01
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any


class GALogger:
    """
    遗传算法日志记录器

    支持控制台和文件双输出，记录优化过程中的关键信息

    属性:
        log_dir (str): 日志文件目录
        logger (logging.Logger): Python标准日志器
    """

    def __init__(self, log_dir: str = 'logs', log_level: int = logging.INFO):
        """
        初始化日志记录器

        参数:
            log_dir: 日志文件目录，默认为'logs'
            log_level: 日志级别，默认为INFO
        """
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)

        # 配置日志器
        self.logger = logging.getLogger('GAOptimizer')
        self.logger.setLevel(log_level)

        # 清除已有的handlers（避免重复添加）
        self.logger.handlers.clear()

        # 控制台handler - 简洁格式
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter('[%(levelname)s] %(message)s')
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

        # 文件handler - 详细格式
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_filename = f'ga_optimizer_{timestamp}.log'
        file_handler = logging.FileHandler(
            os.path.join(log_dir, log_filename),
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)

        # 记录日志文件路径
        self.log_filepath = os.path.join(log_dir, log_filename)
        self.info(f"日志文件创建: {self.log_filepath}")

    def log_generation(self, generation: int, stats: Dict[str, Any]) -> None:
        """
        记录每代的统计信息

        参数:
            generation: 当前代数
            stats: 统计字典，包含以下键:
                - best_fitness (float): 最优适应度
                - avg_fitness (float): 平均适应度
                - worst_fitness (float): 最差适应度
                - diversity (float): 种群多样性（0-1）
                - elapsed_time (float): 本代耗时（秒）

        示例:
            >>> stats = {
            ...     'best_fitness': 2.34,
            ...     'avg_fitness': 1.56,
            ...     'worst_fitness': 0.78,
            ...     'diversity': 0.65,
            ...     'elapsed_time': 12.5
            ... }
            >>> logger.log_generation(10, stats)
        """
        msg = (
            f"第{generation:3d}代 | "
            f"最优: {stats['best_fitness']:7.4f} | "
            f"平均: {stats['avg_fitness']:7.4f} | "
            f"最差: {stats['worst_fitness']:7.4f} | "
            f"多样性: {stats['diversity']:5.2%} | "
            f"耗时: {stats['elapsed_time']:6.2f}秒"
        )
        self.logger.info(msg)

    def log_best_individual(self, individual: Any) -> None:
        """
        记录最优个体的详细信息

        参数:
            individual: 个体对象，需要包含以下属性:
                - train_fitness (float): 训练集适应度
                - train_return (float): 训练集收益率
                - train_sharpe (float): 训练集Sharpe比率
                - get_all_indices() (method): 返回所选因子索引列表

        示例:
            >>> logger.log_best_individual(best_individual)
        """
        factor_count = len(individual.get_all_indices())

        msg = (
            f"最优个体 | "
            f"适应度: {individual.train_fitness:7.4f} | "
            f"收益: {individual.train_return:7.2%} | "
            f"Sharpe: {individual.train_sharpe:6.2f} | "
            f"因子数: {factor_count:3d}"
        )
        self.logger.info(msg)

        # 记录详细的因子信息（调试级别）
        self.logger.debug(f"选中因子索引: {individual.get_all_indices()}")

    def log_checkpoint(self, generation: int, filepath: str) -> None:
        """
        记录检查点保存信息

        参数:
            generation: 当前代数
            filepath: 检查点文件路径

        示例:
            >>> logger.log_checkpoint(50, 'checkpoints/gen_50.pkl')
        """
        self.logger.info(f"保存检查点: 第{generation}代 -> {filepath}")

    def log_start(self, config: Dict[str, Any]) -> None:
        """
        记录优化开始信息

        参数:
            config: 优化配置字典，包含:
                - population_size (int): 种群大小
                - generations (int): 最大代数
                - crossover_prob (float): 交叉概率
                - mutation_prob (float): 变异概率
                - elite_size (int): 精英数量

        示例:
            >>> config = {'population_size': 100000, 'generations': 100}
            >>> logger.log_start(config)
        """
        self.logger.info("=" * 80)
        self.logger.info("遗传算法优化器启动")
        self.logger.info("=" * 80)

        for key, value in config.items():
            self.logger.info(f"  {key}: {value}")

        self.logger.info("=" * 80)

    def log_finish(self, total_time: float) -> None:
        """
        记录优化完成信息

        参数:
            total_time: 总耗时（秒）

        示例:
            >>> logger.log_finish(3600.5)
        """
        self.logger.info("=" * 80)
        self.logger.info(f"优化完成 | 总耗时: {total_time:.2f}秒 ({total_time/60:.1f}分钟)")
        self.logger.info("=" * 80)

    def info(self, msg: str) -> None:
        """
        记录一般信息

        参数:
            msg: 信息内容
        """
        self.logger.info(msg)

    def warning(self, msg: str) -> None:
        """
        记录警告信息

        参数:
            msg: 警告内容
        """
        self.logger.warning(msg)

    def error(self, msg: str) -> None:
        """
        记录错误信息

        参数:
            msg: 错误内容
        """
        self.logger.error(msg)

    def debug(self, msg: str) -> None:
        """
        记录调试信息

        参数:
            msg: 调试内容
        """
        self.logger.debug(msg)

    def get_log_filepath(self) -> str:
        """
        获取当前日志文件路径

        返回:
            str: 日志文件的绝对路径
        """
        return os.path.abspath(self.log_filepath)


def create_logger(log_dir: str = 'logs', log_level: int = logging.INFO) -> GALogger:
    """
    创建日志记录器的工厂函数

    参数:
        log_dir: 日志文件目录
        log_level: 日志级别

    返回:
        GALogger: 日志记录器实例

    示例:
        >>> logger = create_logger('logs', logging.DEBUG)
    """
    return GALogger(log_dir=log_dir, log_level=log_level)


if __name__ == '__main__':
    # 测试日志记录器
    print("测试GALogger...")

    # 创建日志记录器
    logger = create_logger('test_logs', logging.DEBUG)

    # 测试开始日志
    config = {
        'population_size': 100000,
        'generations': 100,
        'crossover_prob': 0.8,
        'mutation_prob': 0.2,
        'elite_size': 1000
    }
    logger.log_start(config)

    # 测试代统计日志
    for gen in range(1, 6):
        stats = {
            'best_fitness': 2.0 + gen * 0.1,
            'avg_fitness': 1.5 + gen * 0.05,
            'worst_fitness': 0.8 + gen * 0.02,
            'diversity': 0.7 - gen * 0.05,
            'elapsed_time': 10.0 + gen * 2.0
        }
        logger.log_generation(gen, stats)

    # 测试检查点日志
    logger.log_checkpoint(5, 'test_checkpoint.pkl')

    # 测试完成日志
    logger.log_finish(60.5)

    # 测试不同级别日志
    logger.info("这是一条信息")
    logger.warning("这是一条警告")
    logger.error("这是一条错误")
    logger.debug("这是一条调试信息")

    print(f"\n日志文件已保存到: {logger.get_log_filepath()}")
