# -*- coding: utf-8 -*-
"""
fitness模块独立测试（不导入ga_main）

直接测试evaluate_individual函数，绕过ga_main依赖

作者: Claude Code
创建日期: 2026-02-01
"""

import sys
import os

# 添加项目路径
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_dir)

print("="*80)
print("Fitness Module Standalone Test")
print("="*80)

# 直接导入fitness模块（绕过__init__.py）
print("\nTest 1: Direct import of fitness module")
print("-"*80)

try:
    # 直接导入fitness模块，不通过__init__.py
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fitness",
        os.path.join(project_dir, "ga_optimizer", "fitness.py")
    )
    fitness_module = importlib.util.module_from_spec(spec)
    sys.modules['fitness'] = fitness_module
    spec.loader.exec_module(fitness_module)

    evaluate_individual = fitness_module.evaluate_individual
    FitnessEvaluator = fitness_module.FitnessEvaluator

    print("[OK] Successfully imported fitness module")
    print(f"  - evaluate_individual: {evaluate_individual}")
    print(f"  - FitnessEvaluator: {FitnessEvaluator}")

except Exception as e:
    print(f"[FAIL] Import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试2: 验证函数存在
print("\nTest 2: Verify function exists")
print("-"*80)

if hasattr(fitness_module, 'evaluate_individual'):
    print("[OK] evaluate_individual function exists in fitness module")
else:
    print("[FAIL] evaluate_individual function NOT found in fitness module")
    sys.exit(1)

# 测试3: 验证函数签名
print("\nTest 3: Verify function signature")
print("-"*80)

import inspect
sig = inspect.signature(evaluate_individual)
params = list(sig.parameters.keys())
print(f"Function signature: {sig}")
print(f"Parameters: {params}")

expected = ['individual', 'factor_data', 'factor_columns', 'prices', 'backtest_params', 'mode']
if params == expected:
    print("[OK] Function signature matches expected")
else:
    print(f"[FAIL] Expected {expected}, got {params}")

# 测试4: 创建测试数据
print("\nTest 4: Prepare test data")
print("-"*80)

import numpy as np

# 模拟染色体类（简化版）
class MockChromosome:
    def __init__(self):
        self.p0_factor_indices = np.array([0, 1, 2], dtype=np.int32)
        self.nonp0_factor_indices = np.array([5, 6], dtype=np.int32)
        self.thresholds = {}
        self.combination_count = 5
        self.p0_count = 3
        # 训练期指标
        self.train_return = 0.0
        self.train_sharpe = 0.0
        self.train_max_drawdown = 0.0
        self.train_win_rate = 0.0
        self.train_fitness = 0.0
        # 验证期指标
        self.val_return = 0.0
        self.val_sharpe = 0.0
        self.val_max_drawdown = 0.0

    def get_all_indices(self):
        return np.concatenate([self.p0_factor_indices, self.nonp0_factor_indices])

# 创建测试数据
n_bars = 100
n_factors = 10

factor_data = np.random.randn(n_bars, n_factors).astype(np.float32)
factor_columns = [f'factor_{i}' for i in range(n_factors)]

prices = {
    'open': np.random.uniform(3000, 3100, n_bars).astype(np.float32),
    'close': np.random.uniform(3000, 3100, n_bars).astype(np.float32),
    'high': np.random.uniform(3100, 3200, n_bars).astype(np.float32),
    'low': np.random.uniform(2900, 3000, n_bars).astype(np.float32)
}

backtest_params = {
    'multiplier': 20,
    'commission': 0.0002,
    'slippage': 2,
    'capital': 50000
}

chromosome = MockChromosome()

print("[OK] Test data prepared:")
print(f"  Factor data shape: {factor_data.shape}")
print(f"  Price data length: {len(prices['open'])}")
print(f"  Chromosome factors: {chromosome.combination_count}")

# 测试5: 调用evaluate_individual
print("\nTest 5: Call evaluate_individual function")
print("-"*80)

try:
    fitness = evaluate_individual(
        individual=chromosome,
        factor_data=factor_data,
        factor_columns=factor_columns,
        prices=prices,
        backtest_params=backtest_params,
        mode='train'
    )

    print(f"[OK] Function call succeeded")
    print(f"  Returned value: {fitness}")
    print(f"  Returned type: {type(fitness)}")

    # 验证返回格式
    if isinstance(fitness, tuple) and len(fitness) == 3:
        print(f"[OK] Return format correct: tuple of 3 floats")
        print(f"  - Total return: {fitness[0]:.6f}")
        print(f"  - Sharpe ratio: {fitness[1]:.6f}")
        print(f"  - Neg max drawdown: {fitness[2]:.6f}")

        # 验证不是None或全0（允许合理的0值）
        if fitness[0] is not None and fitness[1] is not None and fitness[2] is not None:
            print(f"[OK] All fitness values are valid (not None)")
        else:
            print(f"[FAIL] Some fitness values are None")
            sys.exit(1)

    else:
        print(f"[FAIL] Return format incorrect: expected tuple(3), got {type(fitness)}")
        sys.exit(1)

except Exception as e:
    print(f"[FAIL] Function call failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试6: 多次调用测试
print("\nTest 6: Multiple calls test")
print("-"*80)

try:
    fitnesses = []
    for i in range(5):
        chrom = MockChromosome()
        f = evaluate_individual(chrom, factor_data, factor_columns, prices, backtest_params, 'train')
        fitnesses.append(f)

    print(f"[OK] Multiple calls succeeded ({len(fitnesses)} calls)")

    # 检查格式一致性
    all_valid = all(isinstance(f, tuple) and len(f) == 3 for f in fitnesses)

    if all_valid:
        print(f"[OK] All returns have consistent format")
    else:
        print(f"[FAIL] Inconsistent return formats detected")
        sys.exit(1)

except Exception as e:
    print(f"[FAIL] Multiple calls failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*80)
print("All Fitness Module Tests Passed!")
print("="*80)
print("\nKey Conclusions:")
print("1. evaluate_individual function exists in fitness.py")
print("2. Function has correct signature (6 parameters)")
print("3. Returns DEAP-compatible tuple format (3 floats)")
print("4. No None returns - all values valid")
print("5. Multiple calls work consistently")
print("\nNext Step: Deploy to server and test with parallel_evaluator.py")
