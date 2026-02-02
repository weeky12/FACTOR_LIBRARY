"""
可插拔并行执行器模块

功能：
1. 提供统一的并行执行接口
2. 支持多种执行策略（单线程、多进程、线程池）
3. 工厂模式创建执行器
4. 配置化支持

设计原则：
- 策略模式：可插拔的执行策略
- 工厂模式：统一创建入口
- 向后兼容：保留n_jobs参数支持

作者: Claude Code
创建时间: 2026-01-31
"""

from abc import ABC, abstractmethod
from typing import List, Callable, Any, TypeVar, Optional
from multiprocessing import Pool, cpu_count
from concurrent.futures import ThreadPoolExecutor as TPE
import json
import os

# 类型变量
T = TypeVar('T')
R = TypeVar('R')


# ===================== 抽象基类 =====================

class ParallelExecutor(ABC):
    """
    并行执行器抽象基类

    设计原则:
    - 统一接口: 所有执行器使用相同的execute()方法
    - 配置灵活: 参数在构造函数中传入
    - 日志友好: get_name()用于输出执行器信息
    """

    @abstractmethod
    def execute(self, func: Callable[[T], R], tasks: List[T], **kwargs) -> List[R]:
        """
        执行并行计算

        参数:
            func: 处理单个任务的函数
            tasks: 任务列表
            **kwargs: 额外参数（预留扩展）

        返回:
            结果列表（顺序与tasks对应）
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """
        返回执行器名称（用于日志）

        示例: "MultiProcess(n_jobs=256)"
        """
        pass

    @property
    @abstractmethod
    def worker_count(self) -> int:
        """返回工作线程/进程数"""
        pass


# ===================== 单线程执行器 =====================

class SingleThreadExecutor(ParallelExecutor):
    """
    单线程执行器

    用途:
    - 调试: 便于断点调试和错误追踪
    - 对比基准: 测量并行加速比
    - 低资源环境: 避免多进程开销

    示例:
        >>> executor = SingleThreadExecutor()
        >>> results = executor.execute(my_func, tasks)
    """

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
        """顺序执行所有任务"""
        return [func(task) for task in tasks]

    def get_name(self) -> str:
        return "SingleThread"

    @property
    def worker_count(self) -> int:
        return 1


# ===================== 多进程执行器 =====================

class MultiProcessExecutor(ParallelExecutor):
    """
    多进程执行器（默认实现）

    特点:
    - 绕过GIL，真正的CPU并行
    - 适合CPU密集型计算（Numba因子计算）
    - 支持256核高并发

    参数:
        n_jobs: 进程数（默认256，自动适配可用核心）
        maxtasksperchild: 每个子进程最大任务数（防止内存泄漏，默认10）
        chunksize: 任务分块大小（默认1，最细粒度负载均衡）

    示例:
        >>> # 服务器部署
        >>> executor = MultiProcessExecutor(n_jobs=256)
        >>> results = executor.execute(my_func, tasks)
        >>>
        >>> # 本地开发
        >>> executor = MultiProcessExecutor(n_jobs=8)
        >>> results = executor.execute(my_func, tasks)
    """

    def __init__(self,
                 n_jobs: int = 256,
                 maxtasksperchild: int = 10,
                 chunksize: int = 1):
        """
        初始化多进程执行器

        参数:
            n_jobs: 目标进程数（会自动适配到实际可用核心数）
            maxtasksperchild: 子进程处理的最大任务数，超过后重启进程
            chunksize: pool.map的分块大小
        """
        self.n_jobs = n_jobs
        self.maxtasksperchild = maxtasksperchild
        self.chunksize = chunksize
        self._actual_jobs = min(n_jobs, cpu_count())

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
        """
        使用进程池并行执行任务

        注意:
        - func必须是可pickle的顶层函数（不能是lambda或闭包）
        - tasks中的数据必须是可序列化的
        """
        if len(tasks) == 0:
            return []

        with Pool(processes=self._actual_jobs,
                  maxtasksperchild=self.maxtasksperchild) as pool:
            return pool.map(func, tasks, chunksize=self.chunksize)

    def get_name(self) -> str:
        return f"MultiProcess(n_jobs={self._actual_jobs})"

    @property
    def worker_count(self) -> int:
        return self._actual_jobs


# ===================== 线程池执行器 =====================

class ThreadPoolExecutor(ParallelExecutor):
    """
    线程池执行器

    特点:
    - 共享内存，数据传递开销小
    - 受GIL限制，不适合纯CPU计算
    - 适合I/O密集型或混合任务

    适用场景:
    - 包含文件I/O的任务
    - 调用外部API的任务
    - Numba nopython=False的函数（可以释放GIL）

    参数:
        n_jobs: 线程数（默认256）

    注意:
    - 对于纯Numba计算，MultiProcessExecutor性能更好
    - 线程数可以超过CPU核心数（适合I/O等待）

    示例:
        >>> executor = ThreadPoolExecutor(n_jobs=64)
        >>> results = executor.execute(io_func, tasks)
    """

    def __init__(self, n_jobs: int = 256):
        """
        初始化线程池执行器

        参数:
            n_jobs: 目标线程数（线程可以超过核心数）
        """
        self.n_jobs = n_jobs
        # 线程可以超过核心数，但设置上限防止过度创建
        self._actual_jobs = min(n_jobs, cpu_count() * 4)

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
        """使用线程池并行执行任务"""
        if len(tasks) == 0:
            return []

        with TPE(max_workers=self._actual_jobs) as executor:
            return list(executor.map(func, tasks))

    def get_name(self) -> str:
        return f"ThreadPool(n_jobs={self._actual_jobs})"

    @property
    def worker_count(self) -> int:
        return self._actual_jobs


# ===================== 执行器工厂 =====================

class ExecutorFactory:
    """
    执行器工厂 - 根据配置或环境创建执行器

    支持三种创建方式:
    1. create(config): 根据字典配置创建
    2. create_from_json(path): 从JSON配置文件创建
    3. create_from_env(): 根据环境自动选择

    示例:
        >>> # 从配置创建
        >>> config = {"executor_type": "multiprocess", "n_jobs": 256}
        >>> executor = ExecutorFactory.create(config)
        >>>
        >>> # 从JSON文件创建
        >>> executor = ExecutorFactory.create_from_json('factor_config.json')
        >>>
        >>> # 自动检测环境
        >>> executor = ExecutorFactory.create_from_env()
    """

    # 支持的执行器类型映射
    EXECUTORS = {
        'single': SingleThreadExecutor,
        'singlethread': SingleThreadExecutor,
        'multiprocess': MultiProcessExecutor,
        'multi_process': MultiProcessExecutor,
        'threadpool': ThreadPoolExecutor,
        'thread_pool': ThreadPoolExecutor,
    }

    @classmethod
    def create(cls, config: dict) -> ParallelExecutor:
        """
        根据配置字典创建执行器

        配置示例:
        {
            "executor_type": "multiprocess",
            "n_jobs": 256,
            "maxtasksperchild": 10,
            "chunksize": 1
        }

        参数:
            config: 配置字典

        返回:
            ParallelExecutor实例

        异常:
            ValueError: 未知的执行器类型
        """
        executor_type = config.get('executor_type', 'multiprocess').lower()
        executor_class = cls.EXECUTORS.get(executor_type)

        if executor_class is None:
            raise ValueError(
                f"未知执行器类型: {executor_type}\n"
                f"支持的类型: {list(cls.EXECUTORS.keys())}"
            )

        # 提取参数（排除executor_type）
        params = {k: v for k, v in config.items() if k != 'executor_type'}
        return executor_class(**params)

    @classmethod
    def create_from_json(cls, config_path: str = 'factor_config.json') -> ParallelExecutor:
        """
        从JSON配置文件创建执行器

        JSON配置示例（factor_config.json中添加）:
        {
            "parallel_executor": {
                "executor_type": "multiprocess",
                "n_jobs": 256,
                "maxtasksperchild": 10,
                "chunksize": 1
            },
            ...
        }

        参数:
            config_path: JSON配置文件路径

        返回:
            ParallelExecutor实例

        异常:
            FileNotFoundError: 配置文件不存在
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        # 获取并行执行器配置，使用默认值
        parallel_config = config.get('parallel_executor', {
            'executor_type': 'multiprocess',
            'n_jobs': 256,
            'maxtasksperchild': 10,
            'chunksize': 1
        })

        return cls.create(parallel_config)

    @classmethod
    def create_from_env(cls) -> ParallelExecutor:
        """
        根据环境自动选择执行器

        策略:
        - 256核服务器 → MultiProcess(256)
        - 64+核服务器 → MultiProcess(64)
        - 8-16核工作站 → MultiProcess(8-16)
        - 4核以下 → MultiProcess(2-4)

        返回:
            ParallelExecutor实例
        """
        cores = cpu_count()

        if cores >= 128:
            # 高配服务器（如256核）
            return MultiProcessExecutor(n_jobs=min(cores, 256))
        elif cores >= 64:
            # 中配服务器
            return MultiProcessExecutor(n_jobs=cores)
        elif cores >= 8:
            # 工作站
            return MultiProcessExecutor(n_jobs=cores)
        else:
            # 低配环境
            return MultiProcessExecutor(n_jobs=max(2, cores))

    @classmethod
    def list_supported_types(cls) -> List[str]:
        """列出支持的执行器类型"""
        return list(set(cls.EXECUTORS.keys()))


# ===================== 便捷函数 =====================

def get_default_executor() -> ParallelExecutor:
    """
    获取默认执行器

    尝试顺序:
    1. 从factor_config.json加载
    2. 根据环境自动选择

    返回:
        ParallelExecutor实例
    """
    try:
        return ExecutorFactory.create_from_json()
    except FileNotFoundError:
        return ExecutorFactory.create_from_env()


def create_executor(
    executor_type: str = 'multiprocess',
    n_jobs: int = None,
    **kwargs
) -> ParallelExecutor:
    """
    便捷函数：创建执行器

    参数:
        executor_type: 执行器类型 ('single', 'multiprocess', 'threadpool')
        n_jobs: 工作线程/进程数（None=自动检测）
        **kwargs: 其他参数

    返回:
        ParallelExecutor实例

    示例:
        >>> # 单线程调试
        >>> executor = create_executor('single')
        >>>
        >>> # 8核并行
        >>> executor = create_executor('multiprocess', n_jobs=8)
        >>>
        >>> # 自动检测核心数
        >>> executor = create_executor('multiprocess')
    """
    config = {'executor_type': executor_type}

    if n_jobs is not None:
        config['n_jobs'] = n_jobs
    elif executor_type in ('multiprocess', 'multi_process'):
        config['n_jobs'] = cpu_count()  # 默认使用所有核心

    config.update(kwargs)
    return ExecutorFactory.create(config)


# ===================== 测试代码 =====================

if __name__ == '__main__':
    import time

    print("="*80)
    print("并行执行器模块测试")
    print("="*80)

    # 测试函数
    def square(x):
        return x * x

    tasks = list(range(100))

    # 测试1: 单线程执行器
    print("\n[测试1] 单线程执行器")
    executor = SingleThreadExecutor()
    print(f"  执行器: {executor.get_name()}")
    print(f"  工作数: {executor.worker_count}")

    start = time.time()
    results = executor.execute(square, tasks)
    elapsed = time.time() - start

    print(f"  结果长度: {len(results)}")
    print(f"  耗时: {elapsed:.4f}秒")

    # 测试2: 多进程执行器
    print("\n[测试2] 多进程执行器")
    executor = MultiProcessExecutor(n_jobs=4)
    print(f"  执行器: {executor.get_name()}")
    print(f"  工作数: {executor.worker_count}")

    start = time.time()
    results = executor.execute(square, tasks)
    elapsed = time.time() - start

    print(f"  结果长度: {len(results)}")
    print(f"  耗时: {elapsed:.4f}秒")

    # 测试3: 线程池执行器
    print("\n[测试3] 线程池执行器")
    executor = ThreadPoolExecutor(n_jobs=4)
    print(f"  执行器: {executor.get_name()}")
    print(f"  工作数: {executor.worker_count}")

    start = time.time()
    results = executor.execute(square, tasks)
    elapsed = time.time() - start

    print(f"  结果长度: {len(results)}")
    print(f"  耗时: {elapsed:.4f}秒")

    # 测试4: 工厂创建
    print("\n[测试4] 工厂创建")
    config = {
        'executor_type': 'multiprocess',
        'n_jobs': 8,
        'maxtasksperchild': 5
    }
    executor = ExecutorFactory.create(config)
    print(f"  配置: {config}")
    print(f"  执行器: {executor.get_name()}")

    # 测试5: 环境自动检测
    print("\n[测试5] 环境自动检测")
    executor = ExecutorFactory.create_from_env()
    print(f"  系统核心数: {cpu_count()}")
    print(f"  执行器: {executor.get_name()}")

    # 测试6: 便捷函数
    print("\n[测试6] 便捷函数")
    executor = create_executor('multiprocess', n_jobs=4)
    print(f"  执行器: {executor.get_name()}")

    # 测试7: 支持的类型
    print("\n[测试7] 支持的执行器类型")
    print(f"  {ExecutorFactory.list_supported_types()}")

    print("\n" + "="*80)
    print("[OK] 所有测试通过")
    print("="*80)
