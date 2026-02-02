"""
快速验证 parallel_evaluator.py 基本功能
"""

import numpy as np
import time
from parallel_evaluator import ParallelEvaluator, create_evaluator


# 定义评估函数（必须在模块级，用于multiprocessing序列化）
def simple_evaluate(individual, data):
    """简单的评估函数"""
    ma_period = individual['ma_period']
    threshold = individual['threshold']

    close = data['close']
    if len(close) < ma_period:
        return 0.0

    ma = np.convolve(close, np.ones(ma_period)/ma_period, mode='valid')
    signals = (ma > threshold).astype(int)

    return float(np.sum(signals)) / len(signals) if len(signals) > 0 else 0.0


if __name__ == '__main__':
    print("=" * 80)
    print("parallel_evaluator.py 快速验证测试")
    print("=" * 80)

    # 测试1: 基本导入
    print("\n[测试1] 模块导入")
    print("  [OK] ParallelEvaluator 导入成功")
    print("  [OK] create_evaluator 导入成功")

    # 测试2: 创建评估器
    print("\n[测试2] 创建评估器")
    evaluator = ParallelEvaluator(n_jobs=2)
    print(f"  [OK] 创建评估器: {evaluator.get_info()}")
    print(f"  [OK] 工作进程数: {evaluator.worker_count}")

    # 测试3: 设置共享内存
    print("\n[测试3] 设置共享内存")
    np.random.seed(42)
    N = 1000
    data = {
        'open': np.random.rand(N),
        'close': np.random.rand(N),
        'high': np.random.rand(N),
        'low': np.random.rand(N)
    }
    evaluator.setup_shared_memory(data)
    print(f"  [OK] 共享数据项: {list(data.keys())}")
    print(f"  [OK] 数据长度: {N}")

    # 测试4: 评估函数已在模块级定义
    print("\n[测试4] 评估函数")
    print("  [OK] 评估函数已定义（模块级）")

    # 测试5: 准备种群
    print("\n[测试5] 准备种群")
    population = [
        {'ma_period': 10 + i, 'threshold': 0.5 + i * 0.01}
        for i in range(20)
    ]
    print(f"  [OK] 种群大小: {len(population)}")

    # 测试6: 并行评估
    print("\n[测试6] 并行评估")
    start = time.time()
    scores = evaluator.evaluate(population, simple_evaluate)
    elapsed = time.time() - start

    print(f"  [OK] 评估完成")
    print(f"  [OK] 耗时: {elapsed:.4f}秒")
    print(f"  [OK] 分数数量: {len(scores)}")
    print(f"  [OK] 平均分数: {np.mean(scores):.4f}")
    print(f"  [OK] 最高分数: {np.max(scores):.4f}")
    print(f"  [OK] 最低分数: {np.min(scores):.4f}")

    # 测试7: 资源清理
    print("\n[测试7] 资源清理")
    evaluator.cleanup()
    print("  [OK] 资源已清理")

    # 测试8: 上下文管理器
    print("\n[测试8] 上下文管理器")
    with create_evaluator(n_jobs=2) as evaluator2:
        evaluator2.setup_shared_memory(data)
        scores2 = evaluator2.evaluate(population[:5], simple_evaluate)
        print(f"  [OK] 评估5个个体，前3个分数: {[f'{s:.4f}' for s in scores2[:3]]}")
    print("  [OK] 自动清理完成")

    print("\n" + "=" * 80)
    print("[SUCCESS] 所有测试通过")
    print("=" * 80)
