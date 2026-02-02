"""
检查点管理模块

负责遗传算法训练过程中的检查点保存与恢复，支持自动保存和压缩存储。
"""

import os
import pickle
import glob
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class GACheckpoint:
    """
    遗传算法检查点数据结构

    包含完整的训练状态，支持中断恢复
    """
    generation: int                              # 当前代数
    population: List[Any]                        # 种群（染色体列表）
    best_individual: Any                         # 当前最优个体
    best_fitness: float                          # 当前最优适应度
    fitness_history: List[Dict[str, float]]      # 适应度历史记录
    config: Dict[str, Any]                       # 训练配置
    timestamp: str                               # 保存时间戳
    elapsed_time: float                          # 已用时间（秒）
    metadata: Dict[str, Any] = field(default_factory=dict)  # 元数据

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式

        返回:
            dict: 检查点数据字典
        """
        return {
            'generation': self.generation,
            'population': self.population,
            'best_individual': self.best_individual,
            'best_fitness': self.best_fitness,
            'fitness_history': self.fitness_history,
            'config': self.config,
            'timestamp': self.timestamp,
            'elapsed_time': self.elapsed_time,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GACheckpoint':
        """
        从字典创建检查点对象

        参数:
            data: 检查点数据字典

        返回:
            GACheckpoint: 检查点对象
        """
        return cls(
            generation=data['generation'],
            population=data['population'],
            best_individual=data['best_individual'],
            best_fitness=data['best_fitness'],
            fitness_history=data['fitness_history'],
            config=data['config'],
            timestamp=data['timestamp'],
            elapsed_time=data['elapsed_time'],
            metadata=data.get('metadata', {})
        )


class CheckpointManager:
    """
    检查点管理器

    负责检查点的保存、加载、列表和清理功能。
    """

    def __init__(self, checkpoint_dir: str = 'checkpoints', auto_save_interval: int = 10):
        """
        初始化检查点管理器

        参数:
            checkpoint_dir: 检查点保存目录（默认: 'checkpoints'）
            auto_save_interval: 自动保存间隔（代数，默认: 10）
        """
        self.checkpoint_dir = checkpoint_dir
        self.auto_save_interval = auto_save_interval

        # 创建检查点目录
        os.makedirs(checkpoint_dir, exist_ok=True)

        print(f"检查点管理器已初始化")
        print(f"  保存目录: {os.path.abspath(checkpoint_dir)}")
        print(f"  自动保存间隔: 每 {auto_save_interval} 代")

    def save_checkpoint(
        self,
        checkpoint: GACheckpoint,
        filename: Optional[str] = None,
        compress: bool = False
    ) -> str:
        """
        保存检查点

        参数:
            checkpoint: GACheckpoint对象
            filename: 文件名（可选，默认: gen_XXXX.pkl）
            compress: 是否压缩存储（默认: False）

        返回:
            str: 保存的文件路径
        """
        # 生成文件名
        if filename is None:
            filename = f"gen_{checkpoint.generation:04d}.pkl"

        # 完整路径
        filepath = os.path.join(self.checkpoint_dir, filename)

        # 保存检查点
        try:
            with open(filepath, 'wb') as f:
                pickle.dump(checkpoint.to_dict(), f)

            # 获取文件大小
            file_size_mb = os.path.getsize(filepath) / (1024 * 1024)

            print(f"检查点已保存: {filename}")
            print(f"  代数: {checkpoint.generation}")
            print(f"  最优适应度: {checkpoint.best_fitness:.4f}")
            print(f"  文件大小: {file_size_mb:.2f} MB")
            print(f"  路径: {filepath}")

            return filepath

        except Exception as e:
            print(f"保存检查点失败: {e}")
            raise

    def load_checkpoint(
        self,
        filename_or_generation: [str, int]
    ) -> GACheckpoint:
        """
        加载检查点

        参数:
            filename_or_generation: 文件名或代数
                - 如果是int，自动构造文件名: gen_XXXX.pkl
                - 如果是str，直接使用该文件名

        返回:
            GACheckpoint: 检查点对象
        """
        # 确定文件名
        if isinstance(filename_or_generation, int):
            filename = f"gen_{filename_or_generation:04d}.pkl"
        else:
            filename = filename_or_generation

        # 完整路径
        filepath = os.path.join(self.checkpoint_dir, filename)

        # 检查文件是否存在
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"检查点文件不存在: {filepath}")

        # 加载检查点
        try:
            with open(filepath, 'rb') as f:
                checkpoint_data = pickle.load(f)

            checkpoint = GACheckpoint.from_dict(checkpoint_data)

            print(f"检查点已加载: {filename}")
            print(f"  代数: {checkpoint.generation}")
            print(f"  种群大小: {len(checkpoint.population)}")
            print(f"  最优适应度: {checkpoint.best_fitness:.4f}")
            print(f"  保存时间: {checkpoint.timestamp}")

            return checkpoint

        except Exception as e:
            print(f"加载检查点失败: {e}")
            raise

    def get_latest_checkpoint(self) -> Optional[GACheckpoint]:
        """
        获取最新的检查点

        返回:
            GACheckpoint: 最新的检查点对象，如果不存在则返回None
        """
        checkpoints = self.list_checkpoints()

        if not checkpoints:
            print("未找到任何检查点")
            return None

        # 获取最后一个文件（按文件名排序）
        latest_file = checkpoints[-1]
        latest_basename = os.path.basename(latest_file)

        print(f"找到最新检查点: {latest_basename}")

        return self.load_checkpoint(latest_basename)

    def list_checkpoints(self) -> List[str]:
        """
        列出所有检查点文件

        返回:
            List[str]: 检查点文件路径列表（已排序）
        """
        # 查找所有gen_*.pkl文件
        pattern = os.path.join(self.checkpoint_dir, 'gen_*.pkl')
        files = glob.glob(pattern)

        # 按文件名排序
        files_sorted = sorted(files)

        return files_sorted

    def cleanup_old_checkpoints(self, keep_last_n: int = 10) -> int:
        """
        清理旧检查点，只保留最新N个

        参数:
            keep_last_n: 保留的检查点数量（默认: 10）

        返回:
            int: 删除的文件数量
        """
        checkpoints = self.list_checkpoints()

        if len(checkpoints) <= keep_last_n:
            print(f"当前检查点数量 ({len(checkpoints)}) <= 保留数量 ({keep_last_n})，无需清理")
            return 0

        # 需要删除的文件
        files_to_delete = checkpoints[:-keep_last_n]

        deleted_count = 0
        for filepath in files_to_delete:
            try:
                os.remove(filepath)
                deleted_count += 1
                print(f"已删除旧检查点: {os.path.basename(filepath)}")
            except Exception as e:
                print(f"删除检查点失败 ({filepath}): {e}")

        print(f"清理完成，删除 {deleted_count} 个旧检查点，保留最新 {keep_last_n} 个")

        return deleted_count

    def should_auto_save(self, generation: int) -> bool:
        """
        判断是否应该自动保存

        参数:
            generation: 当前代数

        返回:
            bool: 是否应该保存
        """
        return generation % self.auto_save_interval == 0

    def get_checkpoint_info(self, filename_or_generation: [str, int]) -> Dict[str, Any]:
        """
        获取检查点信息（不加载完整数据）

        参数:
            filename_or_generation: 文件名或代数

        返回:
            dict: 检查点信息
                - generation: 代数
                - best_fitness: 最优适应度
                - timestamp: 时间戳
                - file_size_mb: 文件大小（MB）
        """
        # 确定文件名
        if isinstance(filename_or_generation, int):
            filename = f"gen_{filename_or_generation:04d}.pkl"
        else:
            filename = filename_or_generation

        filepath = os.path.join(self.checkpoint_dir, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"检查点文件不存在: {filepath}")

        # 获取文件大小
        file_size_mb = os.path.getsize(filepath) / (1024 * 1024)

        # 加载检查点（只加载元数据）
        with open(filepath, 'rb') as f:
            checkpoint_data = pickle.load(f)

        return {
            'generation': checkpoint_data['generation'],
            'best_fitness': checkpoint_data['best_fitness'],
            'timestamp': checkpoint_data['timestamp'],
            'elapsed_time': checkpoint_data['elapsed_time'],
            'file_size_mb': file_size_mb,
            'population_size': len(checkpoint_data['population']),
            'filepath': filepath
        }

    def resume_training(
        self,
        checkpoint: Optional[GACheckpoint] = None
    ) -> tuple:
        """
        恢复训练

        参数:
            checkpoint: 检查点对象（可选，默认加载最新检查点）

        返回:
            tuple: (起始代数, 种群, 配置, 适应度历史)
        """
        if checkpoint is None:
            checkpoint = self.get_latest_checkpoint()

        if checkpoint is None:
            raise ValueError("未找到可恢复的检查点")

        print(f"\n正在恢复训练...")
        print(f"  从第 {checkpoint.generation} 代恢复")
        print(f"  种群大小: {len(checkpoint.population)}")
        print(f"  最优适应度: {checkpoint.best_fitness:.4f}")
        print(f"  已用时间: {checkpoint.elapsed_time:.2f} 秒")

        # 返回恢复所需的数据
        return (
            checkpoint.generation + 1,        # 从下一代开始
            checkpoint.population,            # 种群
            checkpoint.config,                # 配置
            checkpoint.fitness_history        # 适应度历史
        )


def create_checkpoint(
    generation: int,
    population: List[Any],
    best_individual: Any,
    best_fitness: float,
    fitness_history: List[Dict[str, float]],
    config: Dict[str, Any],
    elapsed_time: float,
    metadata: Optional[Dict[str, Any]] = None
) -> GACheckpoint:
    """
    创建检查点对象（辅助函数）

    参数:
        generation: 当前代数
        population: 种群
        best_individual: 最优个体
        best_fitness: 最优适应度
        fitness_history: 适应度历史
        config: 配置
        elapsed_time: 已用时间
        metadata: 元数据（可选）

    返回:
        GACheckpoint: 检查点对象
    """
    return GACheckpoint(
        generation=generation,
        population=population,
        best_individual=best_individual,
        best_fitness=best_fitness,
        fitness_history=fitness_history,
        config=config,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        elapsed_time=elapsed_time,
        metadata=metadata or {}
    )


if __name__ == '__main__':
    """
    测试代码
    """
    print("=" * 60)
    print("检查点管理器测试")
    print("=" * 60)

    # 创建管理器
    manager = CheckpointManager(checkpoint_dir='./test_checkpoints', auto_save_interval=5)

    # 创建测试检查点
    test_checkpoint = create_checkpoint(
        generation=10,
        population=[{'id': i} for i in range(100)],  # 模拟100个个体
        best_individual={'id': 0, 'fitness': 95.5},
        best_fitness=95.5,
        fitness_history=[
            {'generation': i, 'best': 80 + i, 'avg': 60 + i}
            for i in range(11)
        ],
        config={'population_size': 100, 'generations': 50},
        elapsed_time=123.45,
        metadata={'experiment': 'test_run_1'}
    )

    # 保存检查点
    print("\n1. 保存检查点测试")
    saved_path = manager.save_checkpoint(test_checkpoint)

    # 列出检查点
    print("\n2. 列出检查点测试")
    checkpoints = manager.list_checkpoints()
    print(f"找到 {len(checkpoints)} 个检查点:")
    for cp in checkpoints:
        print(f"  - {os.path.basename(cp)}")

    # 加载检查点
    print("\n3. 加载检查点测试")
    loaded_checkpoint = manager.load_checkpoint(10)

    # 获取检查点信息
    print("\n4. 获取检查点信息测试")
    info = manager.get_checkpoint_info(10)
    print("检查点信息:")
    for key, value in info.items():
        print(f"  {key}: {value}")

    # 恢复训练
    print("\n5. 恢复训练测试")
    start_gen, pop, cfg, history = manager.resume_training(loaded_checkpoint)
    print(f"恢复成功，将从第 {start_gen} 代继续训练")

    # 清理测试
    print("\n6. 清理旧检查点测试")
    manager.cleanup_old_checkpoints(keep_last_n=5)

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
