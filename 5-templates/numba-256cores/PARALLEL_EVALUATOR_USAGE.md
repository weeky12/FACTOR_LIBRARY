# parallel_evaluator.py 使用指南

**版本**: v1.0
**创建日期**: 2026-02-01

---

## 快速开始

### 基本用法

```python
import numpy as np
from parallel_evaluator import ParallelEvaluator

# 1. 准备数据（大规模K线数据）
data = {
    'open': np.random.rand(50000),
    'close': np.random.rand(50000),
    'high': np.random.rand(50000),
    'low': np.random.rand(50000)
}

# 2. 创建评估器（256核）
evaluator = ParallelEvaluator(n_jobs=256)

# 3. 设置共享内存
evaluator.setup_shared_memory(data)

# 4. 定义评估函数
def evaluate_strategy(individual, data):
    """
    评估单个策略个体

    参数:
        individual: 参数字典，例如 {'ma_period': 20, 'threshold': 0.5}
        data: 数据字典，例如 {'open': array, 'close': array, ...}

    返回:
        适应度分数（浮点数）
    """
    # 使用个体参数计算策略
    ma_period = individual['ma_period']
    threshold = individual['threshold']

    # 计算技术指标
    close = data['close']
    ma = np.convolve(close, np.ones(ma_period)/ma_period, mode='valid')

    # 生成交易信号
    signals = (ma > threshold).astype(int)

    # 回测并返回收益率（这里简化为信号比例）
    return float(np.sum(signals)) / len(signals)

# 5. 准备种群
population = [
    {'ma_period': 10 + i, 'threshold': 0.5 + i * 0.01}
    for i in range(100)
]

# 6. 并行评估
fitness_scores = evaluator.evaluate(population, evaluate_strategy)

# 7. 清理资源
evaluator.cleanup()

# 8. 查看结果
print(f"评估了 {len(fitness_scores)} 个个体")
print(f"最高分数: {max(fitness_scores):.4f}")
print(f"平均分数: {np.mean(fitness_scores):.4f}")
```

---

## 上下文管理器用法

推荐使用上下文管理器，自动清理资源：

```python
from parallel_evaluator import create_evaluator

# 准备数据
data = {'close': np.random.rand(50000)}

# 准备种群
population = [{'param': i} for i in range(100)]

# 定义评估函数
def evaluate(individual, data):
    return float(np.mean(data['close'] * individual['param']))

# 使用上下文管理器（自动清理）
with create_evaluator(n_jobs=256) as evaluator:
    evaluator.setup_shared_memory(data)
    scores = evaluator.evaluate(population, evaluate)

    print(f"评估完成，得分: {scores[:5]}...")
# 退出上下文时自动调用 cleanup()
```

---

## 遗传算法集成

### 与遗传算法集成示例

```python
import numpy as np
from parallel_evaluator import ParallelEvaluator
from genetic_algorithm import GeneticAlgorithm  # 假设的遗传算法类

# 加载数据
data = load_kline_data()  # 加载K线数据

# 定义适应度评估函数
def fitness_function(individual, data):
    """
    计算个体的适应度

    个体包含:
        - ma_short: 短期均线周期
        - ma_long: 长期均线周期
        - entry_threshold: 入场阈值
        - exit_threshold: 出场阈值

    返回:
        Sharpe比率（适应度分数）
    """
    # 提取参数
    ma_short = individual['ma_short']
    ma_long = individual['ma_long']
    entry_threshold = individual['entry_threshold']
    exit_threshold = individual['exit_threshold']

    # 计算双均线策略信号
    close = data['close']
    ma_s = np.convolve(close, np.ones(ma_short)/ma_short, mode='valid')
    ma_l = np.convolve(close, np.ones(ma_long)/ma_long, mode='valid')

    # 对齐长度
    min_len = min(len(ma_s), len(ma_l))
    ma_s = ma_s[-min_len:]
    ma_l = ma_l[-min_len:]

    # 生成信号
    diff = ma_s - ma_l
    signals = np.where(diff > entry_threshold, 1,
                      np.where(diff < exit_threshold, -1, 0))

    # 计算收益（简化）
    returns = np.diff(close[-min_len:]) / close[-min_len:-1]
    strategy_returns = signals[:-1] * returns

    # 计算Sharpe比率
    if np.std(strategy_returns) == 0:
        return 0.0
    sharpe = np.mean(strategy_returns) / np.std(strategy_returns) * np.sqrt(252)

    return float(sharpe)

# 创建并行评估器
evaluator = ParallelEvaluator(n_jobs=256)
evaluator.setup_shared_memory(data)

# 创建遗传算法
ga = GeneticAlgorithm(
    population_size=1000,
    generations=100,
    gene_ranges={
        'ma_short': (5, 50),
        'ma_long': (20, 200),
        'entry_threshold': (0.0, 0.05),
        'exit_threshold': (-0.05, 0.0)
    }
)

# 优化循环
for generation in range(ga.generations):
    # 获取当前种群
    population = ga.get_population()

    # 并行评估适应度
    fitness_scores = evaluator.evaluate(population, fitness_function)

    # 更新遗传算法
    ga.update_fitness(fitness_scores)

    # 选择、交叉、变异
    ga.evolve()

    # 输出进度
    best_fitness = max(fitness_scores)
    avg_fitness = np.mean(fitness_scores)
    print(f"代数 {generation}: 最佳={best_fitness:.4f}, 平均={avg_fitness:.4f}")

# 清理资源
evaluator.cleanup()

# 获取最优个体
best_individual = ga.get_best_individual()
print(f"最优参数: {best_individual}")
```

---

## 高级用法

### 1. 自定义进程数

```python
# 本地开发（8核）
evaluator = ParallelEvaluator(n_jobs=8)

# 服务器部署（256核）
evaluator = ParallelEvaluator(n_jobs=256)

# 自动检测
from parallel_evaluator import create_evaluator
evaluator = create_evaluator()  # 自动使用256或cpu_count
```

### 2. 调整任务分块大小

```python
# 默认 chunksize=1（最细粒度负载均衡）
scores = evaluator.evaluate(population, evaluate_func, chunksize=1)

# 大规模种群可以增加 chunksize 减少通信开销
scores = evaluator.evaluate(population, evaluate_func, chunksize=10)
```

### 3. 调整子进程重启频率

```python
# 默认每个子进程处理10个任务后重启（防止内存泄漏）
evaluator = ParallelEvaluator(n_jobs=256, maxtasksperchild=10)

# 短周期任务可以增加这个值
evaluator = ParallelEvaluator(n_jobs=256, maxtasksperchild=50)

# 长周期任务应该减少这个值
evaluator = ParallelEvaluator(n_jobs=256, maxtasksperchild=5)
```

### 4. 错误处理

```python
def robust_evaluate(individual, data):
    """
    带错误处理的评估函数
    """
    try:
        # 策略计算逻辑
        result = calculate_strategy(individual, data)

        # 检查结果有效性
        if np.isnan(result) or np.isinf(result):
            return -1e10  # 无效结果返回极低分数

        return result
    except Exception as e:
        # 发生异常时返回极低分数
        print(f"评估失败: {individual}, 错误: {str(e)}")
        return -1e10
```

---

## 性能优化建议

### 1. 数据预处理

将数据预处理放在共享内存设置之前：

```python
# ✅ 好的做法：预先计算
data = {
    'close': raw_close,
    'returns': np.diff(raw_close) / raw_close[:-1],  # 预先计算收益率
    'log_returns': np.log(raw_close[1:] / raw_close[:-1])  # 预先计算对数收益
}
evaluator.setup_shared_memory(data)

# ❌ 不好的做法：在评估函数中重复计算
def bad_evaluate(individual, data):
    returns = np.diff(data['close']) / data['close'][:-1]  # 每次都计算
    ...
```

### 2. 使用Numba加速评估函数

```python
from numba import njit

@njit
def calculate_signals(close, ma_period, threshold):
    """使用Numba加速信号计算"""
    n = len(close)
    signals = np.zeros(n)

    for i in range(ma_period, n):
        ma = np.mean(close[i-ma_period:i])
        if ma > threshold:
            signals[i] = 1

    return signals

def evaluate_with_numba(individual, data):
    """使用Numba加速的评估函数"""
    signals = calculate_signals(
        data['close'],
        individual['ma_period'],
        individual['threshold']
    )
    # 计算收益...
    return fitness_score
```

### 3. 批量评估优化

对于大规模种群，使用合适的 chunksize：

```python
# 小种群（< 100）: chunksize=1
scores = evaluator.evaluate(population[:100], func, chunksize=1)

# 中等种群（100-1000）: chunksize=5-10
scores = evaluator.evaluate(population[:1000], func, chunksize=5)

# 大种群（> 1000）: chunksize=10-20
scores = evaluator.evaluate(population, func, chunksize=10)
```

---

## 常见问题

### 1. "Can't pickle" 错误

**问题**: `AttributeError: Can't pickle local object`

**原因**: 评估函数是嵌套函数或lambda，无法被序列化

**解决方案**: 将评估函数定义为模块级函数

```python
# ❌ 错误：嵌套函数
def create_evaluator():
    def evaluate(individual, data):  # 无法pickle
        ...
    return evaluate

# ✅ 正确：模块级函数
def evaluate(individual, data):
    """可以被pickle序列化"""
    ...
```

### 2. SharedMemory泄漏

**问题**: 重复运行后内存占用增加

**原因**: 未调用 `cleanup()` 释放SharedMemory

**解决方案**: 使用上下文管理器或确保调用cleanup

```python
# ✅ 推荐：上下文管理器
with ParallelEvaluator(n_jobs=256) as evaluator:
    evaluator.setup_shared_memory(data)
    scores = evaluator.evaluate(population, func)
# 自动清理

# ✅ 手动清理
evaluator = ParallelEvaluator(n_jobs=256)
try:
    evaluator.setup_shared_memory(data)
    scores = evaluator.evaluate(population, func)
finally:
    evaluator.cleanup()  # 确保清理
```

### 3. 进程数过多导致性能下降

**问题**: 使用256核反而比8核慢

**原因**: 任务粒度太细，进程创建和通信开销大于计算收益

**解决方案**: 根据任务复杂度调整进程数

```python
# 简单任务（< 1ms/个体）: 使用较少进程
evaluator = ParallelEvaluator(n_jobs=8)

# 中等任务（1-100ms/个体）: 使用中等进程数
evaluator = ParallelEvaluator(n_jobs=64)

# 复杂任务（> 100ms/个体）: 使用全部核心
evaluator = ParallelEvaluator(n_jobs=256)
```

---

## 最佳实践

### 1. 资源管理

```python
# ✅ 推荐：上下文管理器
with create_evaluator(n_jobs=256) as evaluator:
    evaluator.setup_shared_memory(data)
    scores = evaluator.evaluate(population, func)
```

### 2. 错误处理

```python
def safe_evaluate(individual, data):
    """安全的评估函数"""
    try:
        result = calculate_fitness(individual, data)

        # 检查有效性
        if not np.isfinite(result):
            return -1e10

        return result
    except Exception:
        return -1e10  # 失败返回极低分数
```

### 3. 性能监控

```python
import time

start = time.time()
scores = evaluator.evaluate(population, func)
elapsed = time.time() - start

print(f"评估 {len(population)} 个个体耗时: {elapsed:.2f}秒")
print(f"平均每个体: {elapsed/len(population)*1000:.2f}毫秒")
```

### 4. 日志输出

```python
import logging

logger = logging.getLogger(__name__)

# 输出评估器信息
logger.info(f"使用评估器: {evaluator.get_info()}")
logger.info(f"工作进程数: {evaluator.worker_count}")

# 评估进度
logger.info(f"开始评估 {len(population)} 个个体...")
scores = evaluator.evaluate(population, func)
logger.info(f"评估完成，最高分: {max(scores):.4f}")
```

---

## 与其他模块集成

### 1. 与 `parallel_executor.py` 对比

| 特性 | parallel_evaluator.py | parallel_executor.py |
|------|----------------------|---------------------|
| 用途 | 遗传算法适应度评估 | 通用并行执行 |
| SharedMemory | ✅ 支持 | ❌ 不支持 |
| 策略模式 | ❌ 不支持 | ✅ 支持 |
| 上下文管理器 | ✅ 支持 | ❌ 不支持 |
| 零拷贝 | ✅ 是 | ❌ 否 |

### 2. 使用场景

- **parallel_evaluator.py**: 遗传算法、大规模数据并行评估
- **parallel_executor.py**: 因子计算、通用任务并行

---

**维护者**: Claude Code
**状态**: ✅ 已发布
**文档版本**: v1.0
