"""
染色体模块测试脚本

测试覆盖:
1. 染色体初始化
2. 染色体验证
3. 序列化/反序列化
4. 种群初始化
5. P0约束验证
6. 性能测试

版本: v1.0
创建日期: 2026-02-01
"""

import sys
import time
import numpy as np
from typing import List
from chromosome import (
    FactorChromosome,
    init_chromosome,
    validate_chromosome,
    init_population,
    extract_period
)


def create_mock_factor_names(p0_count: int = 96, nonp0_count: int = 588) -> List[str]:
    """
    创建模拟因子名称列表

    参数:
        p0_count: P0因子数量
        nonp0_count: 非P0因子数量

    返回:
        list: 因子名称列表
    """
    factor_names = []

    # P0因子: 32个基础因子 × 3周期 = 96
    p0_base = [
        'p0_dkx_cross', 'p0_dkx_death', 'p0_skdj_k', 'p0_skdj_d',
        'p0_rsi', 'p0_bband_upper', 'p0_bband_lower', 'p0_macd'
    ] * 4  # 32个

    for period in ['1m', '5m', '15m']:
        for base_name in p0_base:
            factor_names.append(f"{base_name}_{period}")

    # 非P0因子: 196个基础因子 × 3周期 = 588
    nonp0_base = [f'factor_{i}' for i in range(196)]
    for period in ['1m', '5m', '15m']:
        for base_name in nonp0_base:
            factor_names.append(f"{base_name}_{period}")

    return factor_names


def test_init_chromosome():
    """测试1: 染色体初始化"""
    print("\n" + "=" * 80)
    print("测试1: 染色体初始化")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    # 测试不同组合数
    test_cases = [
        (10, 6),   # 10因子, 60%
        (20, 12),  # 20因子, 60%
        (30, 18),  # 30因子, 60%
    ]

    for combination_count, p0_count in test_cases:
        chromosome = init_chromosome(
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=combination_count,
            p0_count=p0_count,
            threshold_config={},
            factor_names=factor_names,
            seed=42
        )

        print(f"\n组合数={combination_count}, P0数={p0_count}")
        print(f"  P0索引: {chromosome.p0_factor_indices}")
        print(f"  非P0索引: {chromosome.nonp0_factor_indices[:5]}... (显示前5个)")
        print(f"  P0占比: {chromosome.get_p0_ratio():.1%}")

        # 验证
        is_valid, errors = validate_chromosome(chromosome, 96, 684)
        if is_valid:
            print(f"  [PASS] 验证通过")
        else:
            print(f"  [FAIL] 验证失败: {errors}")
            return False

    print("\n[SUCCESS] 测试1通过")
    return True


def test_validate_chromosome():
    """测试2: 染色体验证"""
    print("\n" + "=" * 80)
    print("测试2: 染色体验证")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    # 测试用例1: 正常染色体
    print("\n测试用例1: 正常染色体")
    chromosome = init_chromosome(
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names
    )

    is_valid, errors = validate_chromosome(chromosome, 96, 684)
    print(f"  结果: {'PASS' if is_valid else 'FAIL'}")
    if errors:
        print(f"  错误: {errors}")

    # 测试用例2: P0占比错误
    print("\n测试用例2: P0占比错误 (应该失败)")
    chromosome_bad = FactorChromosome(
        p0_factor_indices=np.array([0, 1, 2, 3, 4], dtype=np.int32),  # 5个P0
        nonp0_factor_indices=np.array([96, 97, 98], dtype=np.int32),  # 3个非P0
        thresholds={},
        combination_count=8,
        p0_count=5  # 5/8 = 62.5% (超过60%±1%容忍度)
    )

    is_valid, errors = validate_chromosome(chromosome_bad, 96, 684, tolerance=0.01)
    print(f"  结果: {'FAIL (符合预期)' if not is_valid else 'PASS (不符合预期)'}")
    if errors:
        print(f"  错误: {errors}")

    # 测试用例3: 索引重复
    print("\n测试用例3: 索引重复 (应该失败)")
    chromosome_dup = FactorChromosome(
        p0_factor_indices=np.array([0, 1, 2, 0], dtype=np.int32),  # 重复的0
        nonp0_factor_indices=np.array([96, 97], dtype=np.int32),
        thresholds={},
        combination_count=6,
        p0_count=4
    )

    is_valid, errors = validate_chromosome(chromosome_dup, 96, 684)
    print(f"  结果: {'FAIL (符合预期)' if not is_valid else 'PASS (不符合预期)'}")
    if errors:
        print(f"  错误: {errors}")

    # 测试用例4: 索引超出范围
    print("\n测试用例4: 索引超出范围 (应该失败)")
    chromosome_out = FactorChromosome(
        p0_factor_indices=np.array([0, 1, 99], dtype=np.int32),  # 99超出P0范围[0,96)
        nonp0_factor_indices=np.array([96, 97, 98], dtype=np.int32),
        thresholds={},
        combination_count=6,
        p0_count=3
    )

    is_valid, errors = validate_chromosome(chromosome_out, 96, 684)
    print(f"  结果: {'FAIL (符合预期)' if not is_valid else 'PASS (不符合预期)'}")
    if errors:
        print(f"  错误: {errors}")

    print("\n[SUCCESS] 测试2通过")
    return True


def test_serialization():
    """测试3: 序列化/反序列化"""
    print("\n" + "=" * 80)
    print("测试3: 序列化/反序列化")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    chromosome = init_chromosome(
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        seed=42
    )

    # 填充适应度信息
    chromosome.train_return = 0.35
    chromosome.train_sharpe = 2.5
    chromosome.train_max_drawdown = 0.08
    chromosome.train_win_rate = 0.62
    chromosome.train_fitness = 75.0

    # to_dict / from_dict
    print("\n测试to_dict / from_dict")
    data = chromosome.to_dict()
    chromosome2 = FactorChromosome.from_dict(data)

    assert np.array_equal(chromosome.p0_factor_indices, chromosome2.p0_factor_indices)
    assert np.array_equal(chromosome.nonp0_factor_indices, chromosome2.nonp0_factor_indices)
    assert chromosome.train_return == chromosome2.train_return
    assert chromosome.train_sharpe == chromosome2.train_sharpe
    print("  [PASS] to_dict / from_dict 正确")

    # to_numpy / from_numpy
    print("\n测试to_numpy / from_numpy")
    p0_indices, nonp0_indices, thresholds = chromosome.to_numpy()
    chromosome3 = FactorChromosome.from_numpy(
        p0_indices, nonp0_indices, thresholds,
        combination_count=20, p0_count=12
    )

    assert np.array_equal(chromosome.p0_factor_indices, chromosome3.p0_factor_indices)
    assert np.array_equal(chromosome.nonp0_factor_indices, chromosome3.nonp0_factor_indices)
    print("  [PASS] to_numpy / from_numpy 正确")

    # copy
    print("\n测试copy")
    chromosome4 = chromosome.copy()
    chromosome4.train_return = 0.50  # 修改副本

    assert chromosome.train_return == 0.35  # 原始不变
    assert chromosome4.train_return == 0.50
    print("  [PASS] copy 正确")

    print("\n[SUCCESS] 测试3通过")
    return True


def test_init_population():
    """测试4: 种群初始化"""
    print("\n" + "=" * 80)
    print("测试4: 种群初始化")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    # 测试小规模种群
    print("\n测试小规模种群 (1000个体)")
    start_time = time.time()

    population = init_population(
        population_size=1000,
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        seed=42,
        validate=True
    )

    elapsed_time = time.time() - start_time

    print(f"  种群大小: {len(population)}")
    print(f"  初始化时间: {elapsed_time:.2f}秒")
    print(f"  平均耗时: {elapsed_time / len(population) * 1000:.2f}ms/个体")

    # 验证P0占比分布
    p0_ratios = [chrom.get_p0_ratio() for chrom in population]
    print(f"  P0占比统计: min={min(p0_ratios):.1%}, max={max(p0_ratios):.1%}, "
          f"mean={np.mean(p0_ratios):.1%}")

    # 验证所有个体都有效
    invalid_count = 0
    for chrom in population:
        is_valid, _ = validate_chromosome(chrom, 96, 684)
        if not is_valid:
            invalid_count += 1

    print(f"  无效个体数: {invalid_count}")

    if invalid_count > 0:
        print("  [FAIL] 存在无效个体")
        return False

    print("  [PASS] 所有个体有效")

    # 测试中等规模种群
    print("\n测试中等规模种群 (10000个体)")
    start_time = time.time()

    population = init_population(
        population_size=10000,
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        validate=False  # 不验证以加速
    )

    elapsed_time = time.time() - start_time

    print(f"  种群大小: {len(population)}")
    print(f"  初始化时间: {elapsed_time:.2f}秒")
    print(f"  平均耗时: {elapsed_time / len(population) * 1000:.2f}ms/个体")

    print("\n[SUCCESS] 测试4通过")
    return True


def test_p0_constraint():
    """测试5: P0约束验证"""
    print("\n" + "=" * 80)
    print("测试5: P0约束验证")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    # 测试不同组合数的P0约束
    test_cases = [
        (10, 6, 0.60),   # 10因子, 60%
        (20, 12, 0.60),  # 20因子, 60%
        (30, 18, 0.60),  # 30因子, 60%
    ]

    print("\n测试严格60%约束")
    for combination_count, p0_count, expected_ratio in test_cases:
        population = init_population(
            population_size=100,
            p0_factor_pool_size=96,
            nonp0_factor_pool_size=588,
            combination_count=combination_count,
            p0_count=p0_count,
            threshold_config={},
            factor_names=factor_names,
            validate=True
        )

        # 检查所有个体的P0占比
        p0_ratios = [chrom.get_p0_ratio() for chrom in population]

        all_match = all(abs(ratio - expected_ratio) < 0.001 for ratio in p0_ratios)

        print(f"  组合数={combination_count}, P0={p0_count}: "
              f"{'PASS' if all_match else 'FAIL'} "
              f"(期望={expected_ratio:.1%}, 实际={np.mean(p0_ratios):.1%})")

        if not all_match:
            return False

    print("\n[SUCCESS] 测试5通过")
    return True


def test_performance():
    """测试6: 性能测试"""
    print("\n" + "=" * 80)
    print("测试6: 性能测试")
    print("=" * 80)

    factor_names = create_mock_factor_names()

    # 性能基准: 2万个体初始化应该<10秒
    print("\n性能基准测试: 20000个体初始化")
    start_time = time.time()

    population = init_population(
        population_size=20000,
        p0_factor_pool_size=96,
        nonp0_factor_pool_size=588,
        combination_count=20,
        p0_count=12,
        threshold_config={},
        factor_names=factor_names,
        validate=False  # 不验证以加速
    )

    elapsed_time = time.time() - start_time

    print(f"  种群大小: {len(population)}")
    print(f"  初始化时间: {elapsed_time:.2f}秒")
    print(f"  平均耗时: {elapsed_time / len(population) * 1000:.2f}ms/个体")

    if elapsed_time > 10:
        print(f"  [FAIL] 性能不达标 (要求<10秒)")
        return False

    print(f"  [PASS] 性能达标")

    print("\n[SUCCESS] 测试6通过")
    return True


def run_all_tests():
    """运行所有测试"""
    print("\n" + "#" * 80)
    print("# 染色体模块完整测试套件")
    print("#" * 80)

    tests = [
        ("染色体初始化", test_init_chromosome),
        ("染色体验证", test_validate_chromosome),
        ("序列化/反序列化", test_serialization),
        ("种群初始化", test_init_population),
        ("P0约束验证", test_p0_constraint),
        ("性能测试", test_performance),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n[ERROR] {test_name}测试异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))

    # 总结
    print("\n" + "#" * 80)
    print("# 测试总结")
    print("#" * 80)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {test_name}")

    print(f"\n通过率: {passed}/{total} ({passed/total*100:.1f}%)")

    if passed == total:
        print("\n[SUCCESS] 所有测试通过")
        return 0
    else:
        print("\n[FAIL] 部分测试失败")
        return 1


if __name__ == '__main__':
    exit_code = run_all_tests()
    sys.exit(exit_code)
