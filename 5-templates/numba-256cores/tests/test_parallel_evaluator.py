"""
parallel_evaluator.py 单元测试

测试覆盖率目标: > 80%

测试用例：
1. test_parallel_evaluator_init - 测试初始化
2. test_shared_memory_setup - 测试SharedMemory设置
3. test_shared_memory_access - 测试SharedMemory访问
4. test_parallel_evaluation - 测试并行评估
5. test_worker_function - 测试工作进程函数
6. test_cleanup - 测试资源释放
7. test_performance - 测试性能（慢速测试）
8. test_error_handling - 测试错误处理

作者: Claude Code
创建时间: 2026-02-01
"""

import pytest
import numpy as np
import time
from unittest.mock import Mock, patch, MagicMock
from multiprocessing.shared_memory import SharedMemory
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parallel_evaluator import (
    ParallelEvaluator,
    _evaluate_worker,
    create_evaluator
)


# ===================== 测试夹具 (Fixtures) =====================

@pytest.fixture
def sample_data():
    """
    生成测试用的样本数据

    返回:
        数据字典: {'open': array, 'close': array, ...}
    """
    # 设置随机种子保证可重现性
    np.random.seed(42)
    N = 1000  # 小规模数据，测试用
    return {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }


@pytest.fixture
def sample_population():
    """
    生成测试用的种群

    返回:
        种群列表: [{'ma_period': 10, 'threshold': 0.5}, ...]
    """
    return [
        {'ma_period': 10 + i, 'threshold': 0.5 + i * 0.01}
        for i in range(10)
    ]


# ===================== 全局测试函数（可被pickle） =====================

def simple_evaluate_func(individual, data):
    """
    简单的评估函数（用于测试）

    注意：必须是模块级函数才能被multiprocessing序列化

    参数:
        individual: 个体参数字典
        data: 数据字典

    返回:
        适应度分数
    """
    ma_period = individual['ma_period']
    threshold = individual['threshold']

    # 简单均线计算
    close = data['close']
    if len(close) < ma_period:
        return 0.0

    ma = np.convolve(close, np.ones(ma_period)/ma_period, mode='valid')
    signals = (ma > threshold).astype(int)

    # 返回信号比例作为分数
    return float(np.sum(signals)) / len(signals) if len(signals) > 0 else 0.0


def always_fail_func(individual, data):
    """
    总是失败的评估函数（用于测试错误处理）
    """
    raise ValueError("强制失败")


def simple_func(individual, data):
    """
    极简评估函数（用于边界测试）
    """
    return float(data['close'][0])


def performance_evaluate(individual, data):
    """
    性能测试用评估函数（简单均线）
    """
    ma_period = individual['ma_period']
    ma = np.convolve(data['close'], np.ones(ma_period)/ma_period, mode='valid')
    return float(np.mean(ma))


def cpu_intensive_evaluate(individual, data):
    """
    CPU密集型评估函数（用于测试CPU利用率）
    """
    result = 0.0
    for _ in range(1000):
        result += np.sum(data['close'] * individual['param'])
    return result


# ===================== 测试1: 初始化 =====================

def test_parallel_evaluator_init():
    """测试ParallelEvaluator初始化"""
    # 测试默认参数
    evaluator = ParallelEvaluator()
    assert evaluator.n_jobs == 256
    assert evaluator.maxtasksperchild == 10
    assert evaluator._actual_jobs <= 256  # 不超过系统核心数
    assert evaluator._pool is None  # 延迟创建
    assert len(evaluator._shm_dict) == 0
    assert len(evaluator._shm_metadata) == 0

    # 测试自定义参数
    evaluator = ParallelEvaluator(n_jobs=8, maxtasksperchild=5)
    assert evaluator.n_jobs == 8
    assert evaluator.maxtasksperchild == 5
    assert evaluator._actual_jobs <= 8

    # 测试worker_count属性
    assert evaluator.worker_count == evaluator._actual_jobs


def test_parallel_evaluator_get_info():
    """测试get_info方法"""
    evaluator = ParallelEvaluator(n_jobs=4)
    info = evaluator.get_info()

    assert "ParallelEvaluator" in info
    assert "n_jobs=" in info
    assert "shm_count=0" in info  # 初始无共享内存


# ===================== 测试2: SharedMemory设置 =====================

def test_shared_memory_setup(sample_data):
    """测试SharedMemory设置"""
    evaluator = ParallelEvaluator(n_jobs=2)

    # 设置共享内存
    evaluator.setup_shared_memory(sample_data)

    # 验证共享内存创建
    assert len(evaluator._shm_dict) == len(sample_data)
    assert len(evaluator._shm_metadata) == len(sample_data)

    # 验证每个数据项
    for name, arr in sample_data.items():
        # 检查SharedMemory对象
        assert name in evaluator._shm_dict
        shm = evaluator._shm_dict[name]
        assert isinstance(shm, SharedMemory)
        assert shm.size == arr.nbytes

        # 检查元数据
        assert name in evaluator._shm_metadata
        shape, dtype = evaluator._shm_metadata[name]
        assert shape == arr.shape
        assert dtype == arr.dtype

    # 清理
    evaluator.cleanup()


def test_shared_memory_setup_invalid_data():
    """测试SharedMemory设置时传入无效数据"""
    evaluator = ParallelEvaluator(n_jobs=2)

    # 传入非numpy数组应报错
    invalid_data = {'prices': [1, 2, 3, 4, 5]}  # 列表而非numpy数组

    with pytest.raises(TypeError, match="必须是numpy数组"):
        evaluator.setup_shared_memory(invalid_data)

    evaluator.cleanup()


def test_get_shared_metadata(sample_data):
    """测试获取共享内存元数据"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 获取元数据
    metadata = evaluator.get_shared_metadata()

    # 验证元数据结构
    assert len(metadata) == len(sample_data)

    for name in sample_data.keys():
        assert name in metadata
        assert 'name' in metadata[name]
        assert 'shape' in metadata[name]
        assert 'dtype' in metadata[name]

        # 验证内容
        assert isinstance(metadata[name]['name'], str)
        assert metadata[name]['shape'] == sample_data[name].shape
        assert metadata[name]['dtype'] == sample_data[name].dtype

    evaluator.cleanup()


# ===================== 测试3: SharedMemory访问 =====================

def test_shared_memory_access(sample_data):
    """测试SharedMemory数据读写一致性"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 从共享内存读取数据
    for name, original_arr in sample_data.items():
        shm = evaluator._shm_dict[name]
        shape, dtype = evaluator._shm_metadata[name]

        # 重建数组
        shared_arr = np.ndarray(shape, dtype=dtype, buffer=shm.buf)

        # 验证数据一致性
        np.testing.assert_array_equal(shared_arr, original_arr)

    evaluator.cleanup()


def test_shared_memory_child_process_access(sample_data):
    """测试子进程访问SharedMemory（模拟_evaluate_worker）"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 获取元数据（传递给子进程）
    metadata = evaluator.get_shared_metadata()

    # 模拟子进程附加共享内存
    for name, meta in metadata.items():
        shm = SharedMemory(name=meta['name'])
        arr = np.ndarray(meta['shape'], dtype=meta['dtype'], buffer=shm.buf)

        # 验证数据一致性
        np.testing.assert_array_equal(arr, sample_data[name])

        # 注意：子进程不应close/unlink，由主进程负责

    evaluator.cleanup()


# ===================== 测试4: 并行评估 =====================

def test_parallel_evaluation(sample_data, sample_population):
    """测试并行评估功能"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 并行评估
    scores = evaluator.evaluate(sample_population, simple_evaluate_func)

    # 验证返回值
    assert len(scores) == len(sample_population)
    assert all(isinstance(score, float) for score in scores)
    assert all(0.0 <= score <= 1.0 for score in scores)  # 信号比例应在[0,1]

    evaluator.cleanup()


def test_parallel_evaluation_empty_population(sample_data):
    """测试空种群评估"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 空种群
    scores = evaluator.evaluate([], simple_evaluate_func)

    assert len(scores) == 0
    assert isinstance(scores, list)

    evaluator.cleanup()


def test_parallel_evaluation_single_individual(sample_data):
    """测试单个个体评估"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 单个个体
    population = [{'ma_period': 10, 'threshold': 0.5}]
    scores = evaluator.evaluate(population, simple_evaluate_func)

    assert len(scores) == 1
    assert isinstance(scores[0], float)

    evaluator.cleanup()


def test_parallel_evaluation_vs_sequential(sample_population):
    """测试并行评估结果的合理性和一致性"""
    # 使用固定数据
    np.random.seed(999)
    N = 1000
    fixed_data = {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }

    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(fixed_data)

    # 并行评估（运行两次，验证一致性）
    scores1 = evaluator.evaluate(sample_population, simple_evaluate_func)
    scores2 = evaluator.evaluate(sample_population, simple_evaluate_func)

    # 验证：
    # 1. 两次并行评估结果应该一致（使用相同的数据和参数）
    np.testing.assert_array_almost_equal(scores1, scores2, decimal=10)

    # 2. 所有分数应该在合理范围内
    assert all(isinstance(score, float) for score in scores1)
    assert all(0.0 <= score <= 1.0 for score in scores1)

    # 3. 不同参数应该有不同的分数（至少大部分不同）
    unique_scores = len(set(scores1))
    assert unique_scores >= len(sample_population) // 2  # 至少一半不同

    evaluator.cleanup()


# ===================== 测试5: 工作进程函数 =====================

def test_worker_function():
    """测试_evaluate_worker函数的基本功能"""
    # 使用固定数据
    np.random.seed(888)
    N = 1000
    fixed_data = {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }

    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(fixed_data)

    # 获取元数据
    metadata = evaluator.get_shared_metadata()

    # 测试个体
    individual = {'ma_period': 10, 'threshold': 0.5}

    # 多次调用工作函数，验证一致性
    score1 = _evaluate_worker(individual, metadata, simple_evaluate_func)
    score2 = _evaluate_worker(individual, metadata, simple_evaluate_func)

    # 验证返回值类型和范围
    assert isinstance(score1, float)
    assert isinstance(score2, float)
    assert 0.0 <= score1 <= 1.0
    assert 0.0 <= score2 <= 1.0

    # 验证多次调用一致性（使用相同参数应该得到相同结果）
    assert abs(score1 - score2) < 1e-10

    evaluator.cleanup()


def test_worker_function_error_handling(sample_data):
    """测试工作函数错误处理"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 获取元数据
    metadata = evaluator.get_shared_metadata()

    # 错误的评估函数（会抛出异常）
    def bad_evaluate_func(individual, data):
        raise ValueError("模拟评估错误")

    # 测试个体
    individual = {'ma_period': 10, 'threshold': 0.5}

    # 调用工作函数（应捕获异常并返回极低分数）
    with pytest.warns(UserWarning, match="个体评估失败"):
        score = _evaluate_worker(individual, metadata, bad_evaluate_func)

    assert score == -1e10  # 极低分数

    evaluator.cleanup()


# ===================== 测试6: 资源清理 =====================

def test_cleanup(sample_data):
    """测试资源清理功能"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 触发进程池创建
    evaluator.evaluate([{'ma_period': 10, 'threshold': 0.5}], simple_evaluate_func)

    # 验证资源已创建
    assert evaluator._pool is not None
    assert len(evaluator._shm_dict) > 0

    # 执行清理
    evaluator.cleanup()

    # 验证资源已释放
    assert evaluator._pool is None
    assert len(evaluator._shm_dict) == 0
    assert len(evaluator._shm_metadata) == 0


def test_cleanup_multiple_times(sample_data):
    """测试多次清理（幂等性）"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 第一次清理
    evaluator.cleanup()
    assert len(evaluator._shm_dict) == 0

    # 第二次清理（不应报错）
    evaluator.cleanup()
    assert len(evaluator._shm_dict) == 0


def test_context_manager(sample_data, sample_population):
    """测试上下文管理器自动清理"""
    with ParallelEvaluator(n_jobs=2) as evaluator:
        evaluator.setup_shared_memory(sample_data)
        scores = evaluator.evaluate(sample_population, simple_evaluate_func)

        assert len(scores) == len(sample_population)

    # 退出上下文后，资源应自动清理
    # （无法直接验证，但不应报错）


# ===================== 测试7: 性能测试（慢速） =====================

@pytest.mark.slow
def test_performance_large_population():
    """
    测试大规模种群评估性能

    要求:
        - 1000个体评估时间 < 30秒
        - 结果正确性验证
    """
    # 准备大规模数据
    np.random.seed(777)
    N = 50000
    data = {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }

    # 大规模种群
    population = [
        {'ma_period': 10 + i % 50, 'threshold': 0.5 + (i % 100) * 0.005}
        for i in range(1000)
    ]

    # 并行评估
    evaluator = ParallelEvaluator(n_jobs=8)  # 使用8核（避免测试机器过载）
    evaluator.setup_shared_memory(data)

    start = time.time()
    scores = evaluator.evaluate(population, performance_evaluate, chunksize=10)
    elapsed = time.time() - start

    # 验证性能
    assert elapsed < 30.0, f"评估耗时 {elapsed:.2f}秒 > 30秒"

    # 验证结果
    assert len(scores) == 1000
    assert all(isinstance(score, float) for score in scores)

    evaluator.cleanup()

    print(f"\n[性能测试] 1000个体评估耗时: {elapsed:.4f}秒")


@pytest.mark.slow
def test_performance_cpu_utilization():
    """
    测试CPU利用率（理论测试，需要手动观察）

    注意:
        - 此测试主要用于手动观察CPU使用情况
        - 自动化测试难以准确测量CPU利用率
    """
    np.random.seed(666)
    N = 10000
    data = {'close': np.random.rand(N)}

    population = [{'param': i} for i in range(100)]

    evaluator = ParallelEvaluator(n_jobs=4)
    evaluator.setup_shared_memory(data)

    start = time.time()
    scores = evaluator.evaluate(population, cpu_intensive_evaluate)
    elapsed = time.time() - start

    assert len(scores) == 100
    print(f"\n[CPU测试] 100个体CPU密集评估耗时: {elapsed:.4f}秒")

    evaluator.cleanup()


# ===================== 测试8: 错误处理 =====================

def test_error_handling_shm_creation_failure():
    """测试SharedMemory创建失败处理"""
    evaluator = ParallelEvaluator(n_jobs=2)

    # 创建超大数组（可能导致SharedMemory创建失败）
    # 注意：此测试可能在内存充足的机器上不会失败
    try:
        huge_data = {'huge': np.random.rand(10**9)}  # 8GB数组
        evaluator.setup_shared_memory(huge_data)
        evaluator.cleanup()
    except (MemoryError, OSError):
        # 预期错误
        pass


def test_error_handling_pool_exception(sample_data):
    """测试进程池异常处理"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    # 不可序列化的函数（lambda不能被pickle）
    # 注意：在实际使用中应避免lambda
    bad_func = lambda i, d: 0.5

    population = [{'param': 1}]

    # 应抛出异常
    with pytest.raises(RuntimeError, match="并行评估失败"):
        evaluator.evaluate(population, bad_func)

    # 验证资源已清理
    assert evaluator._pool is None


def test_error_handling_evaluate_func_failure(sample_data):
    """测试评估函数失败传播"""
    evaluator = ParallelEvaluator(n_jobs=2)
    evaluator.setup_shared_memory(sample_data)

    population = [{'ma_period': 10, 'threshold': 0.5} for i in range(5)]

    # 评估时应捕获异常并返回极低分数
    scores = evaluator.evaluate(population, always_fail_func)

    # 验证所有分数都是极低值
    assert all(score == -1e10 for score in scores)

    evaluator.cleanup()


# ===================== 测试9: 便捷函数 =====================

def test_create_evaluator_default():
    """测试create_evaluator默认参数"""
    evaluator = create_evaluator()

    assert isinstance(evaluator, ParallelEvaluator)
    assert evaluator.worker_count > 0


def test_create_evaluator_custom_jobs():
    """测试create_evaluator自定义进程数"""
    evaluator = create_evaluator(n_jobs=4)

    assert isinstance(evaluator, ParallelEvaluator)
    assert evaluator.worker_count <= 4


# ===================== 测试10: 边界情况 =====================

def test_edge_case_zero_length_array():
    """测试零长度数组"""
    evaluator = ParallelEvaluator(n_jobs=2)

    # 零长度数组（注意：SharedMemory需要至少1字节）
    # 此测试验证空数组处理
    try:
        data = {'close': np.array([])}
        evaluator.setup_shared_memory(data)
        assert len(evaluator._shm_dict) == 1
        evaluator.cleanup()
    except ValueError:
        # 某些系统可能不支持零字节SharedMemory
        pass


def test_edge_case_single_element_array():
    """测试单元素数组"""
    evaluator = ParallelEvaluator(n_jobs=2)

    data = {'close': np.array([1.0])}
    evaluator.setup_shared_memory(data)

    population = [{'param': 1}]
    scores = evaluator.evaluate(population, simple_func)

    assert len(scores) == 1
    assert scores[0] == 1.0

    evaluator.cleanup()


# ===================== 运行测试 =====================

if __name__ == '__main__':
    # 运行所有测试
    pytest.main([
        __file__,
        '-v',              # 详细输出
        '-s',              # 显示print输出
        '--tb=short',      # 简短的traceback
        '--cov=parallel_evaluator',  # 代码覆盖率
        '--cov-report=html',         # HTML报告
        '--cov-report=term-missing', # 终端显示缺失行
        '-m', 'not slow'   # 跳过慢速测试（快速验证）
    ])

    print("\n" + "=" * 80)
    print("运行慢速测试（性能测试）:")
    print("  pytest test_parallel_evaluator.py -v -m slow")
    print("=" * 80)
