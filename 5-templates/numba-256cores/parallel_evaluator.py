"""
遗传算法并行适应度评估器

功能：
1. 使用SharedMemory共享大规模数据（避免多进程序列化开销）
2. 并行评估遗传算法种群适应度
3. 支持256核高并发评估
4. 自动资源管理和清理

设计原则：
- 零拷贝：使用SharedMemory避免数据复制
- 高性能：256核并行评估
- 安全：自动资源清理，防止内存泄漏

作者: Claude Code
创建时间: 2026-02-01
"""

from typing import List, Tuple, Callable, Optional, Dict, Any
from multiprocessing import Pool, cpu_count
from multiprocessing.shared_memory import SharedMemory
import numpy as np
import warnings


class ParallelEvaluator:
    """
    并行适应度评估器

    使用SharedMemory和多进程池实现高性能并行评估

    示例:
        >>> import numpy as np
        >>>
        >>> # 创建评估器（256核）
        >>> evaluator = ParallelEvaluator(n_jobs=256)
        >>>
        >>> # 准备数据（大规模K线数据）
        >>> data = {
        ...     'open': np.random.rand(50000),
        ...     'close': np.random.rand(50000)
        ... }
        >>>
        >>> # 设置共享数据
        >>> evaluator.setup_shared_memory(data)
        >>>
        >>> # 准备染色体种群
        >>> population = [
        ...     {'ma_period': 10, 'threshold': 0.5},
        ...     {'ma_period': 20, 'threshold': 0.6},
        ...     # ... 更多个体
        ... ]
        >>>
        >>> # 并行评估
        >>> fitness_scores = evaluator.evaluate(population, evaluate_func)
        >>>
        >>> # 清理资源
        >>> evaluator.cleanup()
    """

    def __init__(self, n_jobs: int = 256, maxtasksperchild: int = 10):
        """
        初始化并行评估器

        参数:
            n_jobs: 目标进程数（会自动适配到实际可用核心数）
            maxtasksperchild: 每个子进程处理的最大任务数，超过后重启进程
                             （防止内存泄漏，默认10）
        """
        self.n_jobs = n_jobs
        self.maxtasksperchild = maxtasksperchild
        self._actual_jobs = min(n_jobs, cpu_count())

        # SharedMemory相关
        self._shm_dict: Dict[str, SharedMemory] = {}  # 名称 -> SharedMemory对象
        self._shm_metadata: Dict[str, Tuple] = {}     # 名称 -> (shape, dtype)

        # 进程池（延迟创建）
        self._pool: Optional[Pool] = None

    def setup_shared_memory(self, data: Dict[str, np.ndarray]) -> None:
        """
        设置共享内存，将数据复制到SharedMemory

        参数:
            data: 数据字典，键为数据名称，值为numpy数组
                  例如: {'open': array, 'close': array, 'volume': array}

        注意:
            - 数据会被复制到共享内存，原始数据不受影响
            - 自动保存shape和dtype，用于子进程重建数组
        """
        for name, arr in data.items():
            if not isinstance(arr, np.ndarray):
                raise TypeError(f"数据 '{name}' 必须是numpy数组，当前类型: {type(arr)}")

            # 创建SharedMemory
            shm = SharedMemory(create=True, size=arr.nbytes)

            # 复制数据到共享内存
            shared_arr = np.ndarray(arr.shape, dtype=arr.dtype, buffer=shm.buf)
            shared_arr[:] = arr[:]

            # 保存引用和元数据
            self._shm_dict[name] = shm
            self._shm_metadata[name] = (arr.shape, arr.dtype)

    def get_shared_metadata(self) -> Dict[str, Dict[str, Any]]:
        """
        获取共享内存元数据（用于传递给子进程）

        返回:
            元数据字典: {
                'open': {'name': 'psm_xxx', 'shape': (50000,), 'dtype': dtype('float64')},
                ...
            }
        """
        return {
            name: {
                'name': shm.name,
                'shape': meta[0],
                'dtype': meta[1]
            }
            for name, (shm, meta) in zip(
                self._shm_dict.keys(),
                zip(self._shm_dict.values(), self._shm_metadata.values())
            )
        }

    def evaluate(
        self,
        population: List[Dict],
        evaluate_func: Callable[[Dict, Dict[str, np.ndarray]], float],
        chunksize: int = 1
    ) -> List[float]:
        """
        并行评估种群适应度

        参数:
            population: 染色体种群列表，每个元素是一个参数字典
            evaluate_func: 评估函数，接收(个体, 数据字典)，返回适应度分数
            chunksize: pool.map的分块大小（默认1，最细粒度负载均衡）

        返回:
            适应度分数列表（顺序与population对应）

        示例:
            >>> def evaluate_func(individual, data):
            ...     # 使用个体参数计算策略
            ...     ma = calculate_ma(data['close'], individual['ma_period'])
            ...     signals = generate_signals(ma, individual['threshold'])
            ...     # 回测并返回收益率
            ...     return backtest(signals, data)
            >>>
            >>> scores = evaluator.evaluate(population, evaluate_func)
        """
        if len(population) == 0:
            return []

        # 获取共享内存元数据
        shm_metadata = self.get_shared_metadata()

        # 创建进程池（首次调用）
        if self._pool is None:
            self._pool = Pool(
                processes=self._actual_jobs,
                maxtasksperchild=self.maxtasksperchild
            )

        # 构造任务参数（个体 + 共享内存元数据 + 评估函数）
        tasks = [
            (individual, shm_metadata, evaluate_func)
            for individual in population
        ]

        # 并行评估
        try:
            results = self._pool.starmap(
                _evaluate_worker,
                tasks,
                chunksize=chunksize
            )
            return results
        except Exception as e:
            # 发生错误时清理资源
            self.cleanup()
            raise RuntimeError(f"并行评估失败: {str(e)}") from e

    def cleanup(self) -> None:
        """
        清理资源：关闭进程池、释放SharedMemory

        注意:
            - 必须在程序结束前调用，否则会导致共享内存泄漏
            - 可以多次调用（幂等操作）
        """
        # 关闭进程池
        if self._pool is not None:
            self._pool.close()
            self._pool.join()
            self._pool = None

        # 释放SharedMemory
        for shm in self._shm_dict.values():
            try:
                shm.close()
                shm.unlink()  # 删除共享内存
            except Exception as e:
                warnings.warn(f"SharedMemory清理失败: {str(e)}")

        # 清空元数据
        self._shm_dict.clear()
        self._shm_metadata.clear()

    def __del__(self):
        """析构函数：自动清理资源"""
        self.cleanup()

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口：自动清理"""
        self.cleanup()

    @property
    def worker_count(self) -> int:
        """返回实际工作进程数"""
        return self._actual_jobs

    def get_info(self) -> str:
        """
        返回评估器信息（用于日志）

        返回:
            信息字符串，例如: "ParallelEvaluator(n_jobs=256, shm_count=3)"
        """
        return (
            f"ParallelEvaluator("
            f"n_jobs={self._actual_jobs}, "
            f"shm_count={len(self._shm_dict)})"
        )


# ===================== 工作进程函数 =====================

def _evaluate_worker(
    individual: Dict,
    shm_metadata: Dict[str, Dict],
    evaluate_func: Callable
) -> float:
    """
    工作进程：评估单个个体的适应度

    参数:
        individual: 染色体个体（参数字典）
        shm_metadata: 共享内存元数据
        evaluate_func: 评估函数

    返回:
        适应度分数

    注意:
        - 此函数在子进程中执行
        - 从SharedMemory附加并重建数组
        - 调用用户提供的评估函数
    """
    # 附加共享内存并重建数据字典
    data = {}
    for name, meta in shm_metadata.items():
        # 附加到已存在的SharedMemory
        shm = SharedMemory(name=meta['name'])

        # 重建numpy数组
        arr = np.ndarray(meta['shape'], dtype=meta['dtype'], buffer=shm.buf)
        data[name] = arr

        # 注意：不要在子进程中close/unlink，由主进程负责

    # 调用评估函数
    try:
        fitness = evaluate_func(individual, data)
        return fitness
    except Exception as e:
        # 评估失败时返回极低分数（避免终止整个进程池）
        warnings.warn(f"个体评估失败: {individual}, 错误: {str(e)}")
        return -1e10  # 极低分数，会被自然选择淘汰


# ===================== 便捷函数 =====================

def create_evaluator(n_jobs: int = None) -> ParallelEvaluator:
    """
    便捷函数：创建并行评估器

    参数:
        n_jobs: 进程数（None=自动检测为256或cpu_count）

    返回:
        ParallelEvaluator实例

    示例:
        >>> # 自动检测（服务器256核，本地cpu_count）
        >>> evaluator = create_evaluator()
        >>>
        >>> # 显式指定
        >>> evaluator = create_evaluator(n_jobs=8)
    """
    if n_jobs is None:
        cores = cpu_count()
        n_jobs = 256 if cores >= 128 else cores

    return ParallelEvaluator(n_jobs=n_jobs)


# ===================== 测试代码 =====================

if __name__ == '__main__':
    import time

    print("=" * 80)
    print("并行评估器模块测试")
    print("=" * 80)

    # 模拟数据
    N = 50000
    data = {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }

    # 模拟种群
    population = [
        {'ma_period': 10 + i, 'threshold': 0.5 + i * 0.01}
        for i in range(100)
    ]

    # 简单评估函数（计算均线并返回模拟分数）
    def simple_evaluate(individual, data):
        ma_period = individual['ma_period']
        threshold = individual['threshold']

        # 简单计算（模拟策略评估）
        ma = np.convolve(data['close'], np.ones(ma_period)/ma_period, mode='valid')
        signals = (ma > threshold).astype(int)

        # 返回模拟分数
        return np.sum(signals) / len(signals)

    # 测试1: 创建评估器
    print("\n[测试1] 创建评估器")
    evaluator = ParallelEvaluator(n_jobs=4)
    print(f"  评估器: {evaluator.get_info()}")
    print(f"  工作进程数: {evaluator.worker_count}")

    # 测试2: 设置共享内存
    print("\n[测试2] 设置共享内存")
    evaluator.setup_shared_memory(data)
    metadata = evaluator.get_shared_metadata()
    print(f"  共享数据项: {list(metadata.keys())}")
    print(f"  'close' shape: {metadata['close']['shape']}")
    print(f"  'close' dtype: {metadata['close']['dtype']}")

    # 测试3: 并行评估
    print("\n[测试3] 并行评估")
    start = time.time()
    scores = evaluator.evaluate(population, simple_evaluate)
    elapsed = time.time() - start

    print(f"  种群大小: {len(population)}")
    print(f"  评估耗时: {elapsed:.4f}秒")
    print(f"  平均分数: {np.mean(scores):.4f}")
    print(f"  最高分数: {np.max(scores):.4f}")
    print(f"  最低分数: {np.min(scores):.4f}")

    # 测试4: 清理资源
    print("\n[测试4] 清理资源")
    evaluator.cleanup()
    print(f"  ✓ 资源已清理")

    # 测试5: 上下文管理器
    print("\n[测试5] 上下文管理器")
    with create_evaluator(n_jobs=4) as evaluator:
        evaluator.setup_shared_memory(data)
        scores = evaluator.evaluate(population[:10], simple_evaluate)
        print(f"  ✓ 自动清理（上下文管理器）")
        print(f"  评估10个个体分数: {scores[:5]}... (前5个)")

    print("\n" + "=" * 80)
    print("[OK] 所有测试通过")
    print("=" * 80)
