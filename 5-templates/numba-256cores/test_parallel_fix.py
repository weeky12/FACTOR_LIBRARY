"""
并行评估修复功能测试

使用小规模数据测试完整的并行评估流程
验证修复后所有个体都能正常评估（无None返回）

作者: Claude Code
创建日期: 2026-02-01
"""

import sys
import os
import numpy as np
import time

# 添加项目路径
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_dir)

print("=" * 80)
print("并行评估修复功能测试")
print("=" * 80)

# 导入必要模块
from ga_optimizer.chromosome import init_chromosome, FactorChromosome
from ga_optimizer.parallel_evaluator import ParallelEvaluator
from ga_optimizer.fitness import evaluate_individual

# 测试配置
POPULATION_SIZE = 100  # 种群大小
N_GENERATIONS = 5      # 代数
N_FACTORS = 20         # 因子数量
N_WORKERS = 4          # 工作进程数（本地测试用4核）
DATA_SIZE = 1000       # 数据点数

print(f"\n测试配置:")
print(f"  种群大小: {POPULATION_SIZE}")
print(f"  测试代数: {N_GENERATIONS}")
print(f"  因子数量: {N_FACTORS}")
print(f"  工作进程: {N_WORKERS}")
print(f"  数据点数: {DATA_SIZE}")

# 步骤1: 准备测试数据
print(f"\n{'='*60}")
print(f"步骤1: 准备测试数据")
print(f"{'='*60}")

# 创建因子数据（模拟684列因子）
n_total_factors = 684
factor_data = np.random.randn(DATA_SIZE, n_total_factors).astype(np.float32)
factor_columns = [f'factor_{i}' for i in range(n_total_factors)]

print(f"✅ 因子数据: {factor_data.shape} ({factor_data.nbytes/1e6:.2f} MB)")

# 创建价格数据
prices = {
    'open': np.random.uniform(3000, 3100, DATA_SIZE).astype(np.float32),
    'close': np.random.uniform(3000, 3100, DATA_SIZE).astype(np.float32),
    'high': np.random.uniform(3000, 3100, DATA_SIZE).astype(np.float32),
    'low': np.random.uniform(3000, 3100, DATA_SIZE).astype(np.float32)
}

print(f"✅ 价格数据: {len(prices['open'])} bars")

# 回测参数
backtest_params = {
    'multiplier': 20,
    'commission': 0.0002,
    'slippage': 2,
    'capital': 50000
}

print(f"✅ 回测参数: {backtest_params}")

# 步骤2: 初始化种群
print(f"\n{'='*60}")
print(f"步骤2: 初始化种群")
print(f"{'='*60}")

P0_POOL_SIZE = 96       # P0因子池大小
NONP0_POOL_SIZE = 588   # 非P0因子池大小
COMBINATION_COUNT = N_FACTORS  # 因子组合数量
P0_COUNT = int(N_FACTORS * 0.6)  # P0因子数量（60%）

print(f"染色体配置:")
print(f"  P0因子池: {P0_POOL_SIZE}")
print(f"  非P0因子池: {NONP0_POOL_SIZE}")
print(f"  组合数量: {COMBINATION_COUNT}")
print(f"  P0数量: {P0_COUNT} ({P0_COUNT/COMBINATION_COUNT:.0%})")

population = []
for i in range(POPULATION_SIZE):
    chromosome = init_chromosome(
        p0_factor_pool_size=P0_POOL_SIZE,
        nonp0_factor_pool_size=NONP0_POOL_SIZE,
        combination_count=COMBINATION_COUNT,
        p0_count=P0_COUNT,
        threshold_config={},
        factor_names=factor_columns,
        seed=i
    )
    population.append(chromosome)

print(f"✅ 种群初始化完成: {len(population)}个个体")

# 步骤3: 设置并行评估器
print(f"\n{'='*60}")
print(f"步骤3: 设置并行评估器")
print(f"{'='*60}")

evaluator = ParallelEvaluator(n_workers=N_WORKERS, verbose=True)

evaluator.setup(
    factor_data=factor_data,
    factor_columns=factor_columns,
    prices=prices,
    backtest_params=backtest_params
)

print(f"✅ 并行评估器设置完成")

# 步骤4: 并行评估测试
print(f"\n{'='*60}")
print(f"步骤4: 并行评估测试（{N_GENERATIONS}代）")
print(f"{'='*60}")

gen_stats = []

for gen in range(N_GENERATIONS):
    print(f"\n第{gen+1}/{N_GENERATIONS}代:")
    print("-" * 60)

    start_time = time.time()

    # 并行评估
    fitnesses = evaluator.evaluate_population(
        population=population,
        mode='train'
    )

    elapsed = time.time() - start_time

    # 统计结果
    valid_count = sum(1 for f in fitnesses if f[0] is not None and f[0] != 0.0)
    none_count = POPULATION_SIZE - valid_count

    # 性能指标
    speed = POPULATION_SIZE / elapsed if elapsed > 0 else 0

    print(f"\n评估结果:")
    print(f"  总个体: {POPULATION_SIZE}")
    print(f"  有效个体: {valid_count}")
    print(f"  失败个体: {none_count}")
    print(f"  成功率: {valid_count/POPULATION_SIZE:.1%}")
    print(f"  用时: {elapsed:.2f}秒")
    print(f"  速度: {speed:.1f}个/秒")

    # 统计适应度分布
    if valid_count > 0:
        valid_fitnesses = [f for f in fitnesses if f[0] is not None and f[0] != 0.0]
        returns = [f[0] for f in valid_fitnesses]
        sharpes = [f[1] for f in valid_fitnesses]
        drawdowns = [-f[2] for f in valid_fitnesses]  # 转回正值

        print(f"\n适应度分布:")
        print(f"  收益率: 最小={min(returns):.2%}, 最大={max(returns):.2%}, 平均={np.mean(returns):.2%}")
        print(f"  夏普比率: 最小={min(sharpes):.2f}, 最大={max(sharpes):.2f}, 平均={np.mean(sharpes):.2f}")
        print(f"  最大回撤: 最小={min(drawdowns):.2%}, 最大={max(drawdowns):.2%}, 平均={np.mean(drawdowns):.2%}")

    # 记录统计
    gen_stats.append({
        'generation': gen + 1,
        'valid_count': valid_count,
        'none_count': none_count,
        'success_rate': valid_count / POPULATION_SIZE,
        'elapsed': elapsed,
        'speed': speed
    })

    # 检查是否所有评估都成功
    if none_count > 0:
        print(f"\n⚠️ 警告: 第{gen+1}代有{none_count}个个体评估失败")
    else:
        print(f"\n✅ 第{gen+1}代所有个体评估成功（无None返回）")

# 步骤5: 总结统计
print(f"\n{'='*60}")
print(f"步骤5: 总结统计")
print(f"{'='*60}")

total_evaluations = POPULATION_SIZE * N_GENERATIONS
total_valid = sum(stat['valid_count'] for stat in gen_stats)
total_none = sum(stat['none_count'] for stat in gen_stats)
avg_speed = np.mean([stat['speed'] for stat in gen_stats])
total_time = sum(stat['elapsed'] for stat in gen_stats)

print(f"\n总体性能:")
print(f"  总评估次数: {total_evaluations}")
print(f"  有效评估: {total_valid}")
print(f"  失败评估: {total_none}")
print(f"  总成功率: {total_valid/total_evaluations:.1%}")
print(f"  总用时: {total_time:.2f}秒")
print(f"  平均速度: {avg_speed:.1f}个/秒")

# 步骤6: 验证结果
print(f"\n{'='*60}")
print(f"步骤6: 验证结果")
print(f"{'='*60}")

success = True

# 检查1: 成功率必须100%
if total_none > 0:
    print(f"❌ 检查1失败: 有{total_none}个评估失败（成功率{total_valid/total_evaluations:.1%}）")
    success = False
else:
    print(f"✅ 检查1通过: 所有{total_evaluations}个评估都成功（成功率100%）")

# 检查2: 性能合理性
if avg_speed < 1:
    print(f"⚠️ 检查2警告: 评估速度过低（{avg_speed:.1f}个/秒）")
else:
    print(f"✅ 检查2通过: 评估速度合理（{avg_speed:.1f}个/秒）")

# 检查3: 返回值格式
sample_fitnesses = evaluator.evaluate_population(population[:5], mode='train')
format_ok = all(
    isinstance(f, tuple) and len(f) == 3
    for f in sample_fitnesses
)

if not format_ok:
    print(f"❌ 检查3失败: 返回值格式不正确")
    success = False
else:
    print(f"✅ 检查3通过: 返回值格式正确（tuple of 3 floats）")

# 步骤7: 清理资源
print(f"\n{'='*60}")
print(f"步骤7: 清理资源")
print(f"{'='*60}")

evaluator.cleanup()
print(f"✅ 并行评估器资源已释放")

# 最终结论
print(f"\n{'='*80}")
if success and total_none == 0:
    print(f"✅ 并行评估修复功能测试通过")
    print(f"{'='*80}")
    print(f"\n关键结论:")
    print(f"1. evaluate_individual函数修复成功")
    print(f"2. 所有{total_evaluations}个评估都返回有效结果（无None）")
    print(f"3. 并行评估性能正常（{avg_speed:.1f}个/秒）")
    print(f"4. 返回值格式符合DEAP要求")
    print(f"5. 可以部署到服务器进行256核性能测试")
    sys.exit(0)
else:
    print(f"❌ 并行评估修复功能测试失败")
    print(f"{'='*80}")
    print(f"\n问题:")
    print(f"1. 仍有{total_none}个评估失败")
    print(f"2. 需要进一步排查问题")
    sys.exit(1)
