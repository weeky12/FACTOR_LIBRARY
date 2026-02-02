"""
ParallelEvaluator 模块测试

测试内容：
1. 基本导入测试
2. SharedMemory创建和释放
3. 内存优化验证
4. 性能基准测试

作者: Claude Code
创建日期: 2026-02-01
"""

import pytest
import numpy as np
from parallel_evaluator import ParallelEvaluator


class TestParallelEvaluatorBasics:
    """基础功能测试"""

    def test_import(self):
        """测试模块导入"""
        from parallel_evaluator import ParallelEvaluator
        assert ParallelEvaluator is not None

    def test_initialization(self):
        """测试初始化"""
        evaluator = ParallelEvaluator(n_workers=4, verbose=False)

        assert evaluator.n_workers == 4
        assert evaluator.shm_factor_data is None
        assert evaluator.shm_prices is None
        assert evaluator.pool is None

        # 清理
        evaluator.cleanup()

    def test_setup_and_cleanup(self):
        """测试setup和cleanup"""
        evaluator = ParallelEvaluator(n_workers=4, verbose=False)

        # 准备测试数据
        T = 1000
        M = 100
        factor_data = np.random.randn(T, M).astype(np.float32)
        factor_columns = [f'factor_{i}' for i in range(M)]

        prices = {
            'open': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'close': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'high': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'low': np.random.rand(T).astype(np.float32) * 5000 + 3000
        }

        backtest_params = {
            'multiplier': 20,
            'commission': 0.0002,
            'slippage': 2,
            'capital': 50000
        }

        # Setup
        evaluator.setup(
            factor_data=factor_data,
            factor_columns=factor_columns,
            prices=prices,
            backtest_params=backtest_params
        )

        # 验证共享内存已创建
        assert evaluator.shm_factor_data is not None
        assert evaluator.shm_prices is not None
        assert evaluator.pool is not None

        # Cleanup
        evaluator.cleanup()

        # 验证资源已释放
        assert evaluator.shm_factor_data is None
        assert evaluator.shm_prices is None
        assert evaluator.pool is None


class TestSharedMemory:
    """SharedMemory功能测试"""

    def test_factor_shared_memory(self):
        """测试因子数据共享内存"""
        evaluator = ParallelEvaluator(n_workers=4, verbose=False)

        # 创建测试数据
        T = 1000
        M = 100
        factor_data = np.random.randn(T, M).astype(np.float32)

        # 创建共享内存
        evaluator.factor_data_shape = factor_data.shape
        evaluator._create_factor_shared_memory(factor_data)

        # 验证
        assert evaluator.shm_factor_data is not None
        assert evaluator.factor_data_shape == factor_data.shape

        # 验证数据一致性
        from multiprocessing import shared_memory
        shm = shared_memory.SharedMemory(name=evaluator.shm_factor_data.name)
        shared_array = np.ndarray(
            factor_data.shape,
            dtype=np.float32,
            buffer=shm.buf
        )

        assert np.allclose(shared_array, factor_data)

        shm.close()

        # 清理
        evaluator.cleanup()

    def test_price_shared_memory(self):
        """测试价格数据共享内存"""
        evaluator = ParallelEvaluator(n_workers=4, verbose=False)

        # 创建测试数据
        T = 1000
        prices = {
            'open': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'close': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'high': np.random.rand(T).astype(np.float32) * 5000 + 3000,
            'low': np.random.rand(T).astype(np.float32) * 5000 + 3000
        }

        # 创建共享内存
        evaluator._create_price_shared_memory(prices)

        # 验证
        assert evaluator.shm_prices is not None
        assert evaluator.prices_shape == (T, 4)

        # 验证数据一致性
        from multiprocessing import shared_memory
        shm = shared_memory.SharedMemory(name=evaluator.shm_prices.name)
        price_array = np.ndarray(
            (T, 4),
            dtype=np.float32,
            buffer=shm.buf
        )

        assert np.allclose(price_array[:, 0], prices['open'])
        assert np.allclose(price_array[:, 1], prices['close'])
        assert np.allclose(price_array[:, 2], prices['high'])
        assert np.allclose(price_array[:, 3], prices['low'])

        shm.close()

        # 清理
        evaluator.cleanup()


class TestMemoryOptimization:
    """内存优化测试"""

    def test_float32_conversion(self):
        """测试float32内存优化"""
        # 创建float64数据
        T = 10000
        M = 684
        factor_data_f64 = np.random.randn(T, M)  # float64

        # 转换为float32
        factor_data_f32 = factor_data_f64.astype(np.float32)

        # 验证内存减半
        assert factor_data_f32.nbytes == factor_data_f64.nbytes / 2

        print(f"float64内存: {factor_data_f64.nbytes / 1e6:.2f} MB")
        print(f"float32内存: {factor_data_f32.nbytes / 1e6:.2f} MB")
        print(f"节省: {(1 - factor_data_f32.nbytes / factor_data_f64.nbytes) * 100:.1f}%")


class TestPerformance:
    """性能测试"""

    def test_shared_memory_speed(self):
        """测试SharedMemory访问速度"""
        import time

        T = 50000
        M = 684
        factor_data = np.random.randn(T, M).astype(np.float32)

        evaluator = ParallelEvaluator(n_workers=4, verbose=False)
        evaluator.factor_data_shape = factor_data.shape
        evaluator._create_factor_shared_memory(factor_data)

        # 测试访问速度
        from multiprocessing import shared_memory

        start = time.time()
        for _ in range(100):
            shm = shared_memory.SharedMemory(name=evaluator.shm_factor_data.name)
            arr = np.ndarray(factor_data.shape, dtype=np.float32, buffer=shm.buf)
            _ = arr[0, 0]  # 读取一个元素
            shm.close()
        elapsed = time.time() - start

        print(f"\n100次SharedMemory访问: {elapsed:.4f}秒")
        print(f"平均每次: {elapsed / 100 * 1000:.2f}毫秒")

        # 清理
        evaluator.cleanup()


# ========================================
# 运行测试
# ========================================

if __name__ == '__main__':
    """
    运行所有测试

    使用方法:
        python test_parallel_evaluator.py
        或
        pytest test_parallel_evaluator.py -v
    """
    print("="*60)
    print("ParallelEvaluator 模块测试")
    print("="*60)

    # 运行pytest
    pytest.main([__file__, '-v', '-s'])

    print("\n✅ 测试完成")
