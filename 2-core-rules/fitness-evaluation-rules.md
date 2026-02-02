# 适应度评估规则 - 遗传算法优化

## 📋 文档信息

**版本**: v1.0
**日期**: 2026-01-29
**适用范围**: 遗传算法适应度评估
**依赖文档**:
- `2-core-rules/vectorized_backtest_standard.md` - 向量化回测标准
- `2-core-rules/backtest_exit_strategy.md` - 反向信号出场规则
- `2-core-rules/factor-combination-rules.md` - 因子组合规则

---

## 🎯 核心评估规则

### ⚠️ 强制约束

```
✅ 必须: 训练期评估（收益50% + 夏普50%）
✅ 必须: 验证期筛选（每代选5个盈利最优）
✅ 必须: 按VnPy标准计算信号
✅ 必须: 反向信号出场（详见backtest_exit_strategy.md）
✅ 必须: CPU向量化回测（禁止GPU）
❌ 禁止: 止损止盈
❌ 禁止: 固定持仓周期
❌ 禁止: 未来函数
```

---

## 📊 适应度函数定义

### 1. 训练期适应度

**公式**:
```
训练期适应度 = 总收益率 × 50% + 夏普比率 × 50%
```

**标准化处理**:
```python
def calculate_train_fitness(total_return, sharpe_ratio):
    """
    计算训练期适应度

    参数:
        total_return: 总收益率（如0.35表示35%）
        sharpe_ratio: 夏普比率（如2.5）

    返回:
        float: 适应度分数（0-100分）
    """
    # 收益率标准化（假设最优收益率100%，映射到50分）
    return_score = min(total_return * 100 / 1.0, 50.0)

    # 夏普比率标准化（假设最优夏普5.0，映射到50分）
    sharpe_score = min(sharpe_ratio * 50 / 5.0, 50.0)

    # 总分
    fitness = return_score + sharpe_score

    return fitness
```

**示例**:
```python
# 策略1: 收益35%, 夏普2.5
fitness1 = calculate_train_fitness(0.35, 2.5)
# = min(35, 50) + min(2.5*10, 50) = 35 + 25 = 60分

# 策略2: 收益50%, 夏普1.5
fitness2 = calculate_train_fitness(0.50, 1.5)
# = min(50, 50) + min(1.5*10, 50) = 50 + 15 = 65分

# 策略3: 收益60%, 夏普3.0
fitness3 = calculate_train_fitness(0.60, 3.0)
# = min(60, 50) + min(3.0*10, 50) = 50 + 30 = 80分
```

---

### 2. 验证期筛选规则

**规则**: 每代选出盈利的最优5个进入验证区

```python
def select_top_profitable(population, train_fitness_list, top_n=5):
    """
    从训练期结果中选出盈利且适应度最高的个体

    参数:
        population: 种群列表
        train_fitness_list: 训练期适应度列表
        top_n: 选择数量（默认5个）

    返回:
        list: 选中的个体列表（用于验证期测试）
    """
    # 过滤出盈利的个体（总收益率>0）
    profitable_indices = [
        i for i, (individual, fitness) in enumerate(zip(population, train_fitness_list))
        if individual['train_return'] > 0
    ]

    if len(profitable_indices) == 0:
        print("⚠️ 警告：本代没有盈利个体！")
        return []

    # 按适应度排序
    profitable_indices_sorted = sorted(
        profitable_indices,
        key=lambda i: train_fitness_list[i],
        reverse=True
    )

    # 选择前top_n个
    selected_indices = profitable_indices_sorted[:top_n]

    selected_individuals = [population[i] for i in selected_indices]

    print(f"✅ 选出 {len(selected_individuals)} 个盈利个体进入验证期")
    for i, idx in enumerate(selected_indices):
        individual = population[idx]
        print(f"  #{i+1}: 收益={individual['train_return']:.2%}, "
              f"夏普={individual['train_sharpe']:.2f}, "
              f"适应度={train_fitness_list[idx]:.2f}")

    return selected_individuals
```

**验证期评估**:
```python
def evaluate_validation(selected_individuals, validation_data, backtest_func):
    """
    在验证期评估选中的个体

    参数:
        selected_individuals: 训练期选出的个体
        validation_data: 验证期数据
        backtest_func: 回测函数（引用vectorized_backtest_standard.md）

    返回:
        dict: 验证期结果
    """
    validation_results = []

    for individual in selected_individuals:
        # 生成信号
        signals = generate_signals(individual, validation_data)

        # 回测
        result = backtest_func(
            signals=signals,
            prices=validation_data['prices'],
            params=validation_data['backtest_params']
        )

        validation_results.append({
            'individual': individual,
            'val_return': result['total_pnl'] / result['capital'],
            'val_sharpe': result['sharpe_ratio'],
            'val_max_drawdown': result['max_drawdown'],
            'val_win_rate': result['win_rate']
        })

    # 按验证期夏普排序
    validation_results_sorted = sorted(
        validation_results,
        key=lambda x: x['val_sharpe'],
        reverse=True
    )

    return validation_results_sorted
```

---

## 🔄 VnPy信号转换标准

### 1. 信号生成规则

**引用**: `2-core-rules/backtest_exit_strategy.md`

```python
def generate_signals(chromosome, data):
    """
    根据染色体生成交易信号

    参数:
        chromosome: 因子组合染色体
        data: 多周期因子数据（DataFrame）

    返回:
        np.ndarray: 信号数组
            1 = 做多开仓
            -1 = 做空开仓
            0 = 空仓
    """
    # 获取因子信号（引用factor-combination-rules.md的信号组合逻辑）
    factor_signals = {}

    for factor_info in chromosome['factors']:
        factor_name = factor_info['name']

        # 获取因子数据
        if factor_name not in data.columns:
            print(f"⚠️ 因子不存在: {factor_name}")
            continue

        factor_values = data[factor_name].values

        # 生成信号
        long_sig, short_sig = generate_factor_signal(
            factor_name,
            factor_values,
            chromosome['thresholds'].get(factor_name)
        )

        factor_signals[factor_name] = (long_sig, short_sig)

    # 组合信号（使用factor-combination-rules.md的组合方式）
    long_signal, short_signal = combine_signals(
        factor_signals,
        chromosome,
        method='p0_and_nonp0_or'  # 可选：all_and, voting, weighted_voting
    )

    # 转换为VnPy标准信号
    signals = np.zeros(len(long_signal), dtype=np.int8)
    signals[long_signal] = 1   # 做多
    signals[short_signal] = -1 # 做空

    return signals

def generate_factor_signal(factor_name, factor_values, threshold=None):
    """
    生成单个因子的信号

    参数:
        factor_name: 因子名称
        factor_values: 因子值数组
        threshold: 阈值（如(80, 20)表示>80做多，<20做空）

    返回:
        tuple: (做多信号, 做空信号)
    """
    # 金叉类因子
    if 'cross' in factor_name or 'golden' in factor_name:
        long_sig = factor_values == 1.0
        short_sig = np.zeros(len(factor_values), dtype=bool)  # 金叉不做空

    # 死叉类因子
    elif 'death' in factor_name:
        long_sig = np.zeros(len(factor_values), dtype=bool)
        short_sig = factor_values == 1.0

    # 信号组合类因子（P10/P11）
    elif 'long_signal_combo' in factor_name:
        long_sig = factor_values == 1.0
        short_sig = np.zeros(len(factor_values), dtype=bool)

    elif 'short_signal_combo' in factor_name:
        long_sig = np.zeros(len(factor_values), dtype=bool)
        short_sig = factor_values == 1.0

    # 阈值类因子
    elif threshold is not None:
        upper, lower = threshold
        long_sig = factor_values > upper
        short_sig = factor_values < lower

    # 默认：大于0做多，小于0做空
    else:
        long_sig = factor_values > 0
        short_sig = factor_values < 0

    return long_sig, short_sig
```

---

### 2. 只记录第一个信号

**说明**: "只记录第一个"指的是避免重复开仓，在已有持仓时不再开新仓

```python
def filter_first_signal_only(signals):
    """
    过滤信号，只保留第一个开仓信号

    避免在已有持仓时重复开仓

    参数:
        signals: 原始信号数组（1=做多，-1=做空，0=空仓）

    返回:
        np.ndarray: 过滤后的信号数组
    """
    filtered_signals = np.zeros_like(signals)
    current_position = 0  # 0=空仓，1=多头，-1=空头

    for i in range(len(signals)):
        if signals[i] == 0:
            # 空仓信号，不变
            filtered_signals[i] = 0

        elif signals[i] == 1:
            # 做多信号
            if current_position == 0:
                # 当前空仓，可以开多
                filtered_signals[i] = 1
                current_position = 1
            elif current_position == -1:
                # 当前持有空头，平空开多（反向信号出场）
                filtered_signals[i] = 1
                current_position = 1
            else:
                # 当前持有多头，忽略信号
                filtered_signals[i] = 0

        elif signals[i] == -1:
            # 做空信号
            if current_position == 0:
                # 当前空仓，可以开空
                filtered_signals[i] = -1
                current_position = -1
            elif current_position == 1:
                # 当前持有多头，平多开空（反向信号出场）
                filtered_signals[i] = -1
                current_position = -1
            else:
                # 当前持有空头，忽略信号
                filtered_signals[i] = 0

    return filtered_signals
```

---

## 🚀 回测接口调用

### 1. 向量化回测标准

**引用**: `2-core-rules/vectorized_backtest_standard.md`

```python
from numba import njit, prange
import numpy as np

@njit(nogil=True)
def backtest_reverse_signal_exit(signals, open_prices, close_prices, params):
    """
    CPU向量化回测（反向信号出场）

    完整实现详见: 2-core-rules/vectorized_backtest_standard.md

    参数:
        signals: 交易信号数组（1=做多，-1=做空，0=空仓）
        open_prices: 开盘价数组
        close_prices: 收盘价数组
        params: 回测参数
            - multiplier: 合约乘数
            - commission: 手续费
            - slippage: 滑点
            - capital: 初始资金

    返回:
        dict: 回测结果
            - total_pnl: 总盈亏
            - trade_count: 交易次数
            - win_rate: 胜率
            - sharpe_ratio: 夏普比率
            - max_drawdown: 最大回撤
            - ...
    """
    # 实现细节详见vectorized_backtest_standard.md
    pass  # 此处省略，避免重复

def calculate_performance_metrics(equity_curve):
    """
    计算性能指标

    参数:
        equity_curve: 权益曲线数组

    返回:
        dict: 性能指标
    """
    # 总收益率
    total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0]

    # 计算每日收益率
    returns = np.diff(equity_curve) / equity_curve[:-1]

    # 夏普比率（假设无风险利率0）
    sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0

    # 最大回撤
    cummax = np.maximum.accumulate(equity_curve)
    drawdown = (equity_curve - cummax) / cummax
    max_drawdown = np.abs(np.min(drawdown))

    return {
        'total_return': total_return,
        'sharpe_ratio': sharpe_ratio,
        'max_drawdown': max_drawdown,
        'annual_return': total_return * 252 / len(equity_curve)
    }
```

---

### 2. 完整评估流程

```python
def evaluate_chromosome(chromosome, train_data, val_data, backtest_params):
    """
    完整评估染色体的适应度

    参数:
        chromosome: 因子组合染色体
        train_data: 训练期数据
        val_data: 验证期数据（可选）
        backtest_params: 回测参数

    返回:
        dict: 评估结果
    """
    # ========== 训练期评估 ==========

    # 1. 生成信号
    train_signals = generate_signals(chromosome, train_data)

    # 2. 过滤信号（只保留第一个）
    train_signals_filtered = filter_first_signal_only(train_signals)

    # 3. 回测
    train_result = backtest_reverse_signal_exit(
        signals=train_signals_filtered,
        open_prices=train_data['open'].values,
        close_prices=train_data['close'].values,
        params=backtest_params
    )

    # 4. 计算性能指标
    train_metrics = calculate_performance_metrics(train_result['equity_curve'])

    # 5. 计算适应度
    train_fitness = calculate_train_fitness(
        train_metrics['total_return'],
        train_metrics['sharpe_ratio']
    )

    # 保存训练期结果
    chromosome['train_return'] = train_metrics['total_return']
    chromosome['train_sharpe'] = train_metrics['sharpe_ratio']
    chromosome['train_max_drawdown'] = train_metrics['max_drawdown']
    chromosome['train_fitness'] = train_fitness

    # ========== 验证期评估（如果提供）==========

    if val_data is not None:
        val_signals = generate_signals(chromosome, val_data)
        val_signals_filtered = filter_first_signal_only(val_signals)

        val_result = backtest_reverse_signal_exit(
            signals=val_signals_filtered,
            open_prices=val_data['open'].values,
            close_prices=val_data['close'].values,
            params=backtest_params
        )

        val_metrics = calculate_performance_metrics(val_result['equity_curve'])

        chromosome['val_return'] = val_metrics['total_return']
        chromosome['val_sharpe'] = val_metrics['sharpe_ratio']
        chromosome['val_max_drawdown'] = val_metrics['max_drawdown']

    return chromosome
```

---

## 📈 并行评估优化

### CPU多进程评估

```python
from multiprocessing import Pool
from functools import partial

def evaluate_population_parallel(population, train_data, backtest_params, n_processes=256):
    """
    并行评估整个种群

    参数:
        population: 种群列表（2万个个体）
        train_data: 训练期数据
        backtest_params: 回测参数
        n_processes: 进程数（服务器256核）

    返回:
        list: 评估后的种群
    """
    # 创建部分应用函数
    eval_func = partial(
        evaluate_chromosome,
        train_data=train_data,
        val_data=None,
        backtest_params=backtest_params
    )

    # 并行评估
    with Pool(n_processes) as pool:
        evaluated_population = pool.map(eval_func, population)

    return evaluated_population
```

---

## 📈 共享内存优化（大规模训练）

### 使用共享内存避免数据重复

**问题**: 因子数据可能达到数GB，每个进程传统方式会复制一份，导致内存爆炸。

**解决方案**: 使用`multiprocessing.shared_memory`实现零拷贝

```python
from multiprocessing import shared_memory
import gc

def evaluate_population_with_shared_memory(population, factor_metadata, backtest_params, n_processes=256):
    """
    使用共享内存并行评估种群

    参数:
        population: 种群列表
        factor_metadata: 共享内存元数据（包含name、shape、dtype）
        backtest_params: 回测参数
        n_processes: 进程数

    返回:
        list: 评估后的种群
    """
    from functools import partial

    # 创建部分应用函数（传递元数据而非数据）
    eval_func = partial(
        evaluate_chromosome_with_shm,
        factor_metadata=factor_metadata,
        backtest_params=backtest_params
    )

    # 并行评估
    with Pool(n_processes) as pool:
        evaluated_population = pool.map(eval_func, population)

    return evaluated_population

def evaluate_chromosome_with_shm(chromosome, factor_metadata, backtest_params):
    """
    使用共享内存评估单个染色体

    参数:
        chromosome: 染色体对象
        factor_metadata: 共享内存元数据
        backtest_params: 回测参数

    返回:
        dict: 评估后的染色体
    """
    # 1. 从共享内存加载因子数据（零拷贝）
    shm = shared_memory.SharedMemory(name=factor_metadata['name'])

    factor_array = np.ndarray(
        factor_metadata['shape'],
        dtype=factor_metadata['dtype'],
        buffer=shm.buf
    )

    # 2. 根据染色体选择因子列
    selected_factors = [f['name'] for f in chromosome['factors']]
    factor_indices = [factor_metadata['factor_names'].index(name) for name in selected_factors]

    # 提取选中的因子（视图，不复制）
    selected_factor_data = factor_array[:, factor_indices]

    # 3. 生成信号
    signals = generate_signals_from_array(
        selected_factor_data,
        chromosome,
        factor_metadata
    )

    # 4. 回测
    result = backtest_reverse_signal_exit(
        signals=signals,
        open_prices=factor_array[:, factor_metadata['open_index']],
        close_prices=factor_array[:, factor_metadata['close_index']],
        params=backtest_params
    )

    # 5. 计算性能指标
    metrics = calculate_performance_metrics(result['equity_curve'])

    # 6. 计算适应度
    fitness = calculate_train_fitness(
        metrics['total_return'],
        metrics['sharpe_ratio']
    )

    # 7. 保存结果
    chromosome['train_return'] = metrics['total_return']
    chromosome['train_sharpe'] = metrics['sharpe_ratio']
    chromosome['train_max_drawdown'] = metrics['max_drawdown']
    chromosome['train_fitness'] = fitness

    # 8. 关闭共享内存句柄（不unlink）
    shm.close()

    # 9. 显式删除大对象
    del factor_array, selected_factor_data, signals, result
    gc.collect()

    return chromosome

def generate_signals_from_array(factor_data, chromosome, metadata):
    """
    从因子数组生成信号（适配共享内存）

    参数:
        factor_data: 选中的因子数据（n_rows, n_factors）
        chromosome: 染色体对象
        metadata: 元数据

    返回:
        np.ndarray: 信号数组
    """
    # 获取因子信号
    factor_signals = {}

    for i, factor_info in enumerate(chromosome['factors']):
        factor_name = factor_info['name']
        factor_values = factor_data[:, i]

        # 生成信号
        long_sig, short_sig = generate_factor_signal(
            factor_name,
            factor_values,
            chromosome['thresholds'].get(factor_name)
        )

        factor_signals[factor_name] = (long_sig, short_sig)

    # 组合信号
    long_signal, short_signal = combine_signals(
        factor_signals,
        chromosome,
        method='p0_and_nonp0_or'
    )

    # 转换为VnPy标准信号
    signals = np.zeros(len(long_signal), dtype=np.int8)
    signals[long_signal] = 1
    signals[short_signal] = -1

    # 过滤信号（只记录第一个）
    signals_filtered = filter_first_signal_only(signals)

    return signals_filtered
```

---

### 内存管理最佳实践

```python
class GeneticAlgorithmMemoryManager:
    """
    遗传算法内存管理器

    功能：
    1. 共享内存管理
    2. 淘汰个体内存释放
    3. 内存使用监控
    """

    def __init__(self, factor_data, config):
        """
        初始化内存管理器

        参数:
            factor_data: 因子DataFrame
            config: 配置字典
        """
        self.config = config
        self.shm = None
        self.factor_metadata = None

        # 创建共享内存
        self._create_shared_memory(factor_data)

    def _create_shared_memory(self, factor_data):
        """创建因子数据的共享内存"""
        # 转换为numpy数组
        factor_array = factor_data.values.astype(np.float32)

        # 创建共享内存
        self.shm = shared_memory.SharedMemory(
            create=True,
            size=factor_array.nbytes,
            name='ga_factors'
        )

        # 写入数据
        shared_array = np.ndarray(
            factor_array.shape,
            dtype=factor_array.dtype,
            buffer=self.shm.buf
        )
        shared_array[:] = factor_array[:]

        # 保存元数据
        self.factor_metadata = {
            'name': self.shm.name,
            'shape': factor_array.shape,
            'dtype': str(factor_array.dtype),
            'factor_names': factor_data.columns.tolist(),
            'open_index': factor_data.columns.tolist().index('open'),
            'close_index': factor_data.columns.tolist().index('close')
        }

        print(f"✅ 共享内存已创建: {factor_array.nbytes / 1e9:.2f} GB")

    def cleanup_generation(self, old_population, new_population):
        """
        清理淘汰的染色体内存

        参数:
            old_population: 旧种群
            new_population: 新种群
        """
        # 计算淘汰数量
        eliminated_count = len(old_population) - len(new_population)

        if eliminated_count > 0:
            print(f"淘汰 {eliminated_count} 个染色体，释放内存...")

            # 显式删除旧种群
            del old_population

            # 强制垃圾回收
            gc.collect()

            print(f"✅ 内存已释放")

    def cleanup(self):
        """清理所有资源"""
        if self.shm is not None:
            self.shm.close()
            self.shm.unlink()
            print("✅ 共享内存已释放")

    def get_memory_usage(self):
        """获取当前内存使用（GB）"""
        import psutil
        process = psutil.Process()
        return process.memory_info().rss / 1e9
```

---

### 完整使用示例

```python
def genetic_algorithm_with_memory_optimization(train_data, val_data, config):
    """
    带内存优化的遗传算法

    特性:
    1. 共享内存（因子数据零拷贝）
    2. 自动内存释放（淘汰个体）
    3. 内存监控和报警
    """
    # 创建内存管理器
    memory_manager = GeneticAlgorithmMemoryManager(train_data, config)

    print(f"初始内存使用: {memory_manager.get_memory_usage():.2f} GB")

    # 初始化种群
    population = initialize_population(config, config['population_size'])

    # 迭代优化
    for generation in range(config['generations']):
        print(f"\n{'='*60}")
        print(f"第 {generation + 1}/{config['generations']} 代")
        print(f"{'='*60}")

        # 并行评估（使用共享内存）
        population = evaluate_population_with_shared_memory(
            population,
            memory_manager.factor_metadata,
            config['backtest_params'],
            config['n_processes']
        )

        # 打印报告
        fitness_list = [ind.get('train_fitness', 0) for ind in population]
        print_train_report(population, generation + 1)

        # 遗传算子操作
        if generation < config['generations'] - 1:
            # 选择父代
            parents = select_parents(population, fitness_list, config)

            # 生成新种群
            new_population = []

            # 精英保留
            elite_count = config['elitism_count']
            sorted_indices = sorted(
                range(len(population)),
                key=lambda i: fitness_list[i],
                reverse=True
            )
            elites = [population[i] for i in sorted_indices[:elite_count]]
            new_population.extend(elites)

            # 交叉和变异
            while len(new_population) < config['population_size']:
                parent1, parent2 = random.sample(parents, 2)
                child1, child2 = crossover(parent1, parent2, config)
                child1 = mutate(child1, config, ...)
                child2 = mutate(child2, config, ...)
                new_population.append(child1)
                if len(new_population) < config['population_size']:
                    new_population.append(child2)

            # ========== 内存清理 ==========
            old_population = population
            population = new_population[:config['population_size']]

            # 清理淘汰的染色体
            memory_manager.cleanup_generation(old_population, population)

            print(f"当前内存使用: {memory_manager.get_memory_usage():.2f} GB")

            # 内存警戒检查
            if memory_manager.get_memory_usage() > 300:
                print("⚠️ 内存使用超过300GB，建议检查！")

    # 训练结束，清理资源
    memory_manager.cleanup()

    return population
```

**性能提升**:
- 内存占用：从256进程×5GB = 1.28TB 降低到 5GB
- 启动速度：避免数据序列化，提速10倍
- 内存泄漏：自动释放淘汰个体，避免累积

---

## 📊 评估结果输出

### 1. 训练期报告

```python
def print_train_report(population, generation):
    """
    打印训练期评估报告

    参数:
        population: 评估后的种群
        generation: 当前代数
    """
    # 按适应度排序
    population_sorted = sorted(
        population,
        key=lambda x: x.get('train_fitness', 0),
        reverse=True
    )

    print(f"\n{'='*60}")
    print(f"第 {generation} 代训练期评估报告")
    print(f"{'='*60}")

    # 统计信息
    fitness_list = [ind['train_fitness'] for ind in population]
    return_list = [ind['train_return'] for ind in population]
    sharpe_list = [ind['train_sharpe'] for ind in population]

    print(f"\n种群统计:")
    print(f"  平均适应度: {np.mean(fitness_list):.2f}")
    print(f"  最高适应度: {np.max(fitness_list):.2f}")
    print(f"  平均收益率: {np.mean(return_list):.2%}")
    print(f"  平均夏普: {np.mean(sharpe_list):.2f}")
    print(f"  盈利个体数: {sum(1 for r in return_list if r > 0)}")

    # Top 10个体
    print(f"\nTop 10个体:")
    print(f"{'排名':<6}{'收益率':<12}{'夏普':<10}{'最大回撤':<12}{'适应度':<10}")
    print(f"{'-'*60}")

    for i, ind in enumerate(population_sorted[:10]):
        print(f"{i+1:<6}"
              f"{ind['train_return']:>10.2%}  "
              f"{ind['train_sharpe']:>8.2f}  "
              f"{ind['train_max_drawdown']:>10.2%}  "
              f"{ind['train_fitness']:>8.2f}")

    print(f"{'='*60}\n")
```

### 2. 验证期报告

```python
def print_validation_report(validation_results):
    """
    打印验证期评估报告

    参数:
        validation_results: 验证期结果列表
    """
    print(f"\n{'='*60}")
    print(f"验证期评估报告（选出的{len(validation_results)}个个体）")
    print(f"{'='*60}")

    print(f"\n{'排名':<6}{'训练收益':<12}{'训练夏普':<10}{'验证收益':<12}{'验证夏普':<10}")
    print(f"{'-'*60}")

    for i, result in enumerate(validation_results):
        ind = result['individual']
        print(f"{i+1:<6}"
              f"{ind.get('train_return', 0):>10.2%}  "
              f"{ind.get('train_sharpe', 0):>8.2f}  "
              f"{result['val_return']:>10.2%}  "
              f"{result['val_sharpe']:>8.2f}")

    # 最优个体详情
    best = validation_results[0]
    print(f"\n最优个体详情:")
    print(f"  训练期收益: {best['individual']['train_return']:.2%}")
    print(f"  训练期夏普: {best['individual']['train_sharpe']:.2f}")
    print(f"  验证期收益: {best['val_return']:.2%}")
    print(f"  验证期夏普: {best['val_sharpe']:.2f}")
    print(f"  验证期最大回撤: {best['val_max_drawdown']:.2%}")
    print(f"  验证期胜率: {best['val_win_rate']:.2%}")

    print(f"\n因子组合:")
    for factor in best['individual']['factors']:
        print(f"  - {factor['name']} ({'P0' if factor['is_p0'] else '非P0'})")

    print(f"{'='*60}\n")
```

---

## 🔗 相关文档

1. **2-core-rules/vectorized_backtest_standard.md** ⭐
   - 向量化回测完整实现
   - CPU并行优化

2. **2-core-rules/backtest_exit_strategy.md** ⭐
   - 反向信号出场规则
   - 信号驱动约束

3. **2-core-rules/factor-combination-rules.md** ⭐
   - 因子组合规则
   - 信号组合逻辑

4. **4-guides/genetic-algorithm-optimization.md**
   - 遗传算法主控文档
   - 完整优化流程

---

## 📞 技术支持

- **文档版本**: v1.0
- **创建日期**: 2026-01-29
- **维护者**: CTA量化团队

---

**文档结束**
