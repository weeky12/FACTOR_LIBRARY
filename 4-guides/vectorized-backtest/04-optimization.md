# 参数优化方法

## 元数据

**拆分来源**: `向量化开发完整指南.md`
**版本**: v2.0
**创建日期**: 2026-01-23
**更新日期**: 2026-01-24
**适用范围**: 向量化回测参数优化阶段
**内容说明**: 包含遗传算法优化、256核并行计算、CPU优化（nogil+Pool重用）、参数空间定义、性能指标选择

---

## 📋 目录

1. [优化目标](#优化目标)
2. [参数空间定义](#参数空间定义)
3. [遗传算法优化](#遗传算法优化)
4. [并行计算与CPU优化](#并行计算与cpu优化)
5. [完整示例](#完整示例)

---

## 优化目标

### 优化目标选择

**主要优化目标**:
1. **Sharpe比率**: 风险调整后收益
2. **总收益率**: 绝对收益
3. **Calmar比率**: 收益/最大回撤
4. **综合指标**: 多目标加权组合

**示例: 综合指标**:
```python
def fitness_function(result):
    """
    适应度函数（综合指标）

    参数:
        result (dict): 回测结果

    返回:
        float: 适应度分数（越大越好）
    """
    # 权重配置
    w_return = 0.3
    w_sharpe = 0.4
    w_drawdown = 0.3

    # 计算综合得分
    score = (
        w_return * result['total_return'] +
        w_sharpe * result['sharpe'] / 10.0 +  # 归一化
        w_drawdown * (1 - result['max_drawdown'])  # 回撤越小越好
    )

    return score
```

### 约束条件

**必须满足的约束**:
```python
def check_constraints(result):
    """
    检查回测结果是否满足约束条件

    参数:
        result (dict): 回测结果

    返回:
        bool: True表示满足约束
    """
    # 最小交易次数
    if result['trade_count'] < 10:
        return False

    # 最大回撤限制
    if result['max_drawdown'] > 0.3:  # 最大回撤不超过30%
        return False

    # 最小胜率
    if result['win_rate'] < 0.4:  # 胜率不低于40%
        return False

    return True
```

---

## 参数空间定义

### 因子权重空间

**连续参数空间**:
```python
import numpy as np

def generate_random_weights(n_factors):
    """
    生成随机因子权重

    参数:
        n_factors (int): 因子数量

    返回:
        np.ndarray: 归一化的因子权重
    """
    # 生成随机权重
    weights = np.random.uniform(-1, 1, size=n_factors)

    # L2归一化（可选）
    weights = weights / (np.linalg.norm(weights) + 1e-8)

    return weights

# 示例
n_factors = 60
weights = generate_random_weights(n_factors)
print(f"权重范围: [{weights.min():.3f}, {weights.max():.3f}]")
```

### 阈值参数空间

**离散参数空间**:
```python
def generate_threshold_grid():
    """
    生成阈值参数网格

    返回:
        list: 阈值候选列表
    """
    # 阈值范围
    thresholds = np.arange(0.0005, 0.01, 0.0005)

    return thresholds.tolist()

# 示例
thresholds = generate_threshold_grid()
print(f"阈值候选: {len(thresholds)} 个")
print(f"范围: {thresholds[0]:.4f} ~ {thresholds[-1]:.4f}")
```

### 完整参数空间

```python
class ParameterSpace:
    """参数空间定义"""

    def __init__(self, n_factors):
        self.n_factors = n_factors

        # 因子权重范围
        self.weight_min = -1.0
        self.weight_max = 1.0

        # 阈值范围
        self.threshold_min = 0.0005
        self.threshold_max = 0.01

    def generate_random_params(self):
        """
        生成随机参数组合

        返回:
            dict: 参数字典
                'weights': 因子权重数组
                'threshold': 入场阈值
        """
        # 随机因子权重
        weights = np.random.uniform(
            self.weight_min,
            self.weight_max,
            size=self.n_factors
        )

        # 归一化
        weights = weights / (np.linalg.norm(weights) + 1e-8)

        # 随机阈值
        threshold = np.random.uniform(
            self.threshold_min,
            self.threshold_max
        )

        return {
            'weights': weights,
            'threshold': threshold
        }

# 使用示例
param_space = ParameterSpace(n_factors=60)
params = param_space.generate_random_params()
print(f"权重形状: {params['weights'].shape}")
print(f"阈值: {params['threshold']:.4f}")
```

---

## 遗传算法优化

### ⚠️ 遗传算法参数配置引用

**完整配置规范**: `7-configs/standard_parameters.md` 第2章

**推荐配置**:
- **快速验证**: 10,000个体 × 10代（1-2分钟，服务器）⭐当前使用
- **标准优化**: 10,000个体 × 100代（10-20分钟，服务器）
- **极致性能**: 100,000个体 × 100代（2-5分钟，服务器+CPU优化）

**参数选择指南**: 详见 `7-configs/standard_parameters.md` 第2.4节
**性能基准**: 详见 `7-configs/standard_parameters.md` 第7.1节

---

### 基础遗传算法

**简单GA实现**:
```python
import numpy as np
from joblib import Parallel, delayed

class GeneticAlgorithm:
    """遗传算法优化器"""

    def __init__(self, backtest_func, param_space, population_size=100,
                 n_generations=100, mutation_rate=0.1):
        """
        初始化遗传算法

        参数:
            backtest_func: 回测函数
            param_space: 参数空间
            population_size: 种群大小
            n_generations: 迭代代数
            mutation_rate: 变异率
        """
        self.backtest_func = backtest_func
        self.param_space = param_space
        self.population_size = population_size
        self.n_generations = n_generations
        self.mutation_rate = mutation_rate

    def initialize_population(self):
        """初始化种群"""
        population = []
        for _ in range(self.population_size):
            params = self.param_space.generate_random_params()
            population.append(params)
        return population

    def evaluate_fitness(self, params):
        """评估个体适应度"""
        result = self.backtest_func(params)

        # 检查约束
        if not check_constraints(result):
            return -1e9  # 惩罚不满足约束的个体

        # 计算适应度
        fitness = fitness_function(result)
        return fitness

    def selection(self, population, fitness_scores):
        """选择操作（锦标赛选择）"""
        selected = []
        for _ in range(len(population)):
            # 随机选择3个个体
            candidates = np.random.choice(len(population), size=3, replace=False)
            # 选择适应度最高的
            winner = candidates[np.argmax([fitness_scores[i] for i in candidates])]
            selected.append(population[winner])
        return selected

    def crossover(self, parent1, parent2):
        """交叉操作（单点交叉）"""
        # 权重交叉
        crossover_point = np.random.randint(1, len(parent1['weights']))
        child_weights = np.concatenate([
            parent1['weights'][:crossover_point],
            parent2['weights'][crossover_point:]
        ])

        # 阈值交叉（平均）
        child_threshold = (parent1['threshold'] + parent2['threshold']) / 2

        return {
            'weights': child_weights,
            'threshold': child_threshold
        }

    def mutate(self, params):
        """变异操作"""
        # 权重变异
        if np.random.rand() < self.mutation_rate:
            mutation_idx = np.random.randint(len(params['weights']))
            params['weights'][mutation_idx] += np.random.normal(0, 0.1)

        # 阈值变异
        if np.random.rand() < self.mutation_rate:
            params['threshold'] += np.random.normal(0, 0.001)
            params['threshold'] = np.clip(
                params['threshold'],
                self.param_space.threshold_min,
                self.param_space.threshold_max
            )

        return params

    def evolve(self):
        """执行进化"""
        # 初始化种群
        population = self.initialize_population()

        best_fitness_history = []

        for generation in range(self.n_generations):
            # 评估适应度
            fitness_scores = [self.evaluate_fitness(p) for p in population]

            # 记录最优个体
            best_idx = np.argmax(fitness_scores)
            best_fitness = fitness_scores[best_idx]
            best_params = population[best_idx]
            best_fitness_history.append(best_fitness)

            print(f"代数 {generation+1}/{self.n_generations}: 最优适应度 = {best_fitness:.4f}")

            # 选择
            selected = self.selection(population, fitness_scores)

            # 交叉和变异
            next_population = []
            for i in range(0, len(selected), 2):
                parent1 = selected[i]
                parent2 = selected[i+1] if i+1 < len(selected) else selected[0]

                # 交叉
                child1 = self.crossover(parent1, parent2)
                child2 = self.crossover(parent2, parent1)

                # 变异
                child1 = self.mutate(child1)
                child2 = self.mutate(child2)

                next_population.extend([child1, child2])

            population = next_population[:self.population_size]

        return best_params, best_fitness_history

# 使用示例
ga = GeneticAlgorithm(
    backtest_func=my_backtest_function,
    param_space=param_space,
    population_size=100,
    n_generations=100,
    mutation_rate=0.1
)

best_params, history = ga.evolve()
```

---


---

## 并行计算与CPU优化

### ⚠️ CPU优化完整方案（强制引用）

**CPU优化权威文档**: `SKILL_UPDATE_CPU256.md`（已自动加载）

**核心技术**（256核服务器）:
1. **@njit(nogil=True)** - 释放GIL，调动全部256核
2. **Pool重用** - 在`__init__`创建，避免每代重复创建256进程
3. **SharedMemory** - 大数据零拷贝传递

**性能提升**:
- CPU使用率: 30% → 80-100%
- 评估速度: 8,000-12,000个体/秒
- 总加速比: 10-30倍

**完整内容包括**:
- 问题诊断和解决方案
- 完整代码模板（600+行）
- CPU优化检查清单
- 性能监控方法
- 实战示例

**📖 详细说明**: 参考 `SKILL_UPDATE_CPU256.md`
- 第3.1节: CPU优化关键点
- 第3.2节: CPU优化完整模板
- 第3.3节: CPU优化检查清单
- 第3.4节: 性能监控

---

## 完整示例

### CPU优化完整流程

```python
"""
完整参数优化流程（CPU优化版 + Pending Signal机制）
保存为: temp/research/ga_optimization_cpu_optimized.py

⚠️ 回测函数要求：
- 必须使用Pending Signal机制
- 详见：5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py
- 验证报告：5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md

关键优化：
1. @njit(nogil=True) - 释放GIL
2. Pool在__init__创建 - 避免重复创建
3. SharedMemory - 零拷贝数据传递
4. Pending Signal机制 - 确保与VnPy一致
"""

import numpy as np
import pandas as pd
from multiprocessing import Pool, cpu_count
from multiprocessing.shared_memory import SharedMemory
from functools import partial

# [前面定义的backtest_core_numba、evaluate_individual_shm、ParallelGeneticAlgorithmCPUOptimized]
# ⚠️ 注意：backtest_core_numba必须使用Pending Signal机制

if __name__ == '__main__':
    print("="*80)
    print("FG00 遗传算法优化 - CPU优化版（256核）")
    print("="*80)

    # 1. 加载数据
    print("\n[1] 加载数据...")
    df = pd.read_parquet('/home/mingrui/data/fg00_factors_clean.parquet')
    n_samples = len(df)
    print(f"  数据点数: {n_samples:,}")

    # 2. 准备因子和价格数据
    print("\n[2] 准备因子数据...")
    exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'returns']
    factor_cols = [col for col in df.columns if col not in exclude_cols]
    factors_array = df[factor_cols].values.astype(np.float64)
    open_prices = df['open'].values.astype(np.float64)
    close_prices = df['close'].values.astype(np.float64)
    print(f"  因子数量: {len(factor_cols)}")

    # 3. 创建共享内存
    print("\n[3] 创建共享内存...")
    shm_factors = SharedMemory(create=True, size=factors_array.nbytes)
    shm_factors_array = np.ndarray(factors_array.shape, dtype=np.float64, buffer=shm_factors.buf)
    shm_factors_array[:] = factors_array[:]

    shm_prices = SharedMemory(create=True, size=(open_prices.nbytes + close_prices.nbytes))
    shm_open = np.ndarray(open_prices.shape, dtype=np.float64, buffer=shm_prices.buf, offset=0)
    shm_close = np.ndarray(close_prices.shape, dtype=np.float64, buffer=shm_prices.buf, offset=open_prices.nbytes)
    shm_open[:] = open_prices[:]
    shm_close[:] = close_prices[:]

    print(f"  共享内存: {(shm_factors.size + shm_prices.size) / 1024 / 1024:.1f} MB")

    # 4. 共享内存元数据
    shm_metadata = {
        'factors_shm_name': shm_factors.name,
        'factors_shape': factors_array.shape,
        'prices_shm_name': shm_prices.name,
        'n_samples': n_samples
    }

    # 5. Worker函数
    worker_func = partial(evaluate_individual_shm, shm_metadata=shm_metadata)

    # 6. 定义参数空间
    param_space = ParameterSpace(n_factors=len(factor_cols))

    # 7. 执行CPU优化GA
    try:
        ga = ParallelGeneticAlgorithmCPUOptimized(
            backtest_func=worker_func,
            param_space=param_space,
            population_size=100000,  # 10万种群
            n_generations=10,
            mutation_rate=0.1
        )

        print("\n[4] 开始GA优化...")
        best_params, history = ga.evolve()

        # 清理进程池
        ga.cleanup()

        # 8. 保存结果
        print("\n[5] 保存结果...")
        np.save('/home/mingrui/results/best_weights.npy', best_params['weights'])
        np.save('/home/mingrui/results/best_threshold.npy', best_params['threshold'])
        np.save('/home/mingrui/results/fitness_history.npy', history)

        print(f"\n[OK] 优化完成")
        print(f"最优阈值: {best_params['threshold']:.4f}")
        print(f"最优适应度: {history[-1]:.4f}")

    finally:
        # 9. 清理共享内存
        print("\n清理共享内存...")
        shm_factors.close()
        shm_factors.unlink()
        shm_prices.close()
        shm_prices.unlink()
        print("共享内存已释放")
```

---

## 参考文档

- **`vectorized_backtest_standard.md`** - CPU模式回测标准
- **`server_config.md`** - 服务器配置和并行计算
- **`best-practices.md`** - 最佳实践

---

## 注意事项

### 优化建议

1. **优化目标**: 根据策略特点选择合适的优化目标（Sharpe/收益率/Calmar）
2. **约束条件**: 必须设置合理的约束条件，避免过拟合
3. **参数空间**: 参数范围不宜过大，避免搜索空间爆炸
4. **并行核心数**: 服务器256核，使用80%（204进程）
5. **过拟合风险**: 使用交叉验证或样本外测试验证优化结果

### CPU优化要点

6. **必须使用 `@njit(nogil=True)`**: 这是调动CPU的关键！
7. **Pool在`__init__`创建**: 避免每代重复创建200+进程
8. **共享内存传递数据**: 大数据集（>100MB）必须使用共享内存
9. **监控CPU使用率**: 运行时使用htop确保CPU>80%
10. **性能基准**: 256核服务器应达到8000-12000个体/秒

---

**文档更新**: 2026-01-24
**版本**: v2.0 - 添加CPU优化详细说明
