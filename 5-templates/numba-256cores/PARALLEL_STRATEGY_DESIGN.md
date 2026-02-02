# 可插拔并行策略设计方案

**创建日期**: 2026-01-31
**目标目录**: C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores

---

## 一、当前并行实现分析

### 1.1 并行实现分布

| 文件 | 并行方式 | n_jobs默认值 | 说明 |
|------|----------|--------------|------|
| `factors_numba_parallel.py` | `multiprocessing.Pool.map` | 256 | 旧并行实现 |
| `layer1_base_calculator.py` | `multiprocessing.Pool.map` | 256 | Layer1因子计算 |
| `layer2_composite_calculator.py` | `multiprocessing.Pool.map` | 256 | Layer2复合因子 |
| `layer3_combination_calculator.py` | 无并行（向量化） | - | 因子数少，主要用Numba向量化 |
| `factors_3layer_main.py` | 调用上述模块 | 256 | 主控入口，不直接并行 |
| `multiperiod_calculator.py` | 无并行 | - | 仅数据聚合和索引对齐 |

### 1.2 核心并行代码模式

```python
# 当前实现（硬编码在各模块中）
from multiprocessing import Pool, cpu_count

def calculate_layer1_factors(df, config=None, suffix='', n_jobs=256):
    # ...
    available_cores = cpu_count()

    with Pool(processes=n_jobs, maxtasksperchild=10) as pool:
        results = pool.map(calculate_factor_task, tasks, chunksize=1)

    # ...
```

### 1.3 n_jobs参数传递链

```
calculate_all_factors_3layer(df_1m, n_jobs=256)
    ├── calculate_multiperiod_factors(df_1m, n_jobs=n_jobs)
    │   ├── calculate_single_period_factors(df_1m, suffix='_1m', n_jobs=n_jobs)
    │   │   ├── calculate_layer1_factors(df, suffix=suffix, n_jobs=n_jobs)
    │   │   ├── calculate_layer2_factors(..., n_jobs=n_jobs)
    │   │   └── calculate_layer3_factors(...)  # 不使用n_jobs
    │   ├── calculate_single_period_factors(df_5m, suffix='_5m', n_jobs=n_jobs)
    │   └── calculate_single_period_factors(df_15m, suffix='_15m', n_jobs=n_jobs)
```

### 1.4 关键优化机制

#### Numba预热（避免多进程编译冲突）
```python
_numba_warmed_up = False

def warmup_numba_functions():
    """
    关键优化：在创建进程池之前预热Numba
    避免256个进程同时JIT编译导致缓存冲突
    """
    global _numba_warmed_up
    if _numba_warmed_up:
        return

    # 预热所有Numba函数...
    _ = rsi_numba(test_close, 14)
    _ = ema_numba(test_close, 12)
    # ...

    _numba_warmed_up = True
```

### 1.5 当前问题

1. **硬编码**: 并行策略直接写在各模块中，难以切换
2. **重复代码**: Pool配置在多个文件中重复
3. **测试困难**: 无法轻松切换到单线程进行调试
4. **环境适配差**: 本地8核和服务器256核使用相同代码

---

## 二、策略接口设计

### 2.1 抽象基类

```python
# parallel_executor.py

from abc import ABC, abstractmethod
from typing import List, Callable, Any, TypeVar
from multiprocessing import Pool, cpu_count
from concurrent.futures import ThreadPoolExecutor as TPE

T = TypeVar('T')
R = TypeVar('R')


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
        """返回执行器名称（用于日志）"""
        pass

    @property
    @abstractmethod
    def worker_count(self) -> int:
        """返回工作线程/进程数"""
        pass
```

### 2.2 单线程执行器

```python
class SingleThreadExecutor(ParallelExecutor):
    """
    单线程执行器

    用途:
    - 调试: 便于断点调试和错误追踪
    - 对比基准: 测量并行加速比
    - 低资源环境: 避免多进程开销
    """

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
        return [func(task) for task in tasks]

    def get_name(self) -> str:
        return "SingleThread"

    @property
    def worker_count(self) -> int:
        return 1
```

### 2.3 多进程执行器（当前默认）

```python
class MultiProcessExecutor(ParallelExecutor):
    """
    多进程执行器（当前默认实现）

    特点:
    - 绕过GIL，真正的CPU并行
    - 适合CPU密集型计算（Numba因子计算）
    - 支持256核高并发

    参数:
        n_jobs: 进程数（默认256，自动适配可用核心）
        maxtasksperchild: 每个子进程最大任务数（防止内存泄漏）
        chunksize: 任务分块大小（1=最细粒度负载均衡）
    """

    def __init__(self, n_jobs: int = 256,
                 maxtasksperchild: int = 10,
                 chunksize: int = 1):
        self.n_jobs = n_jobs
        self.maxtasksperchild = maxtasksperchild
        self.chunksize = chunksize
        self._actual_jobs = min(n_jobs, cpu_count())

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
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
```

### 2.4 线程池执行器（可选）

```python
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
    - Numba nopython=False的函数（释放GIL）

    参数:
        n_jobs: 线程数（默认256）
    """

    def __init__(self, n_jobs: int = 256):
        self.n_jobs = n_jobs
        self._actual_jobs = min(n_jobs, cpu_count() * 2)  # 线程可以超过核心数

    def execute(self, func: Callable, tasks: List, **kwargs) -> List:
        if len(tasks) == 0:
            return []

        with TPE(max_workers=self._actual_jobs) as executor:
            return list(executor.map(func, tasks))

    def get_name(self) -> str:
        return f"ThreadPool(n_jobs={self._actual_jobs})"

    @property
    def worker_count(self) -> int:
        return self._actual_jobs
```

---

## 三、工厂模式与配置化

### 3.1 执行器工厂

```python
class ExecutorFactory:
    """
    执行器工厂 - 根据配置或环境创建执行器

    支持三种创建方式:
    1. create(config): 根据字典配置创建
    2. create_from_json(path): 从JSON配置文件创建
    3. create_from_env(): 根据环境自动选择
    """

    EXECUTORS = {
        'single': SingleThreadExecutor,
        'singlethread': SingleThreadExecutor,
        'multiprocess': MultiProcessExecutor,
        'threadpool': ThreadPoolExecutor,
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
        """
        executor_type = config.get('executor_type', 'multiprocess').lower()
        executor_class = cls.EXECUTORS.get(executor_type)

        if executor_class is None:
            raise ValueError(f"未知执行器类型: {executor_type}，"
                           f"支持: {list(cls.EXECUTORS.keys())}")

        # 提取参数（排除executor_type）
        params = {k: v for k, v in config.items() if k != 'executor_type'}
        return executor_class(**params)

    @classmethod
    def create_from_json(cls, config_path: str = 'factor_config.json') -> ParallelExecutor:
        """从JSON配置文件创建执行器"""
        import json
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        parallel_config = config.get('parallel_executor', {
            'executor_type': 'multiprocess',
            'n_jobs': 256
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
        - 低配环境 → MultiProcess(2-4)
        """
        cores = cpu_count()

        if cores >= 128:
            return MultiProcessExecutor(n_jobs=min(cores, 256))
        elif cores >= 64:
            return MultiProcessExecutor(n_jobs=cores)
        elif cores >= 8:
            return MultiProcessExecutor(n_jobs=cores)
        else:
            return MultiProcessExecutor(n_jobs=max(2, cores))
```

### 3.2 JSON配置示例

```json
// factor_config.json 新增配置节

{
    "parallel_executor": {
        "executor_type": "multiprocess",
        "n_jobs": 256,
        "maxtasksperchild": 10,
        "chunksize": 1
    },

    "layer1_base_factors": {
        // ... 现有配置
    },

    "layer2_composite_factors": {
        // ... 现有配置
    },

    "layer3_combination_factors": {
        // ... 现有配置
    }
}
```

---

## 四、重构方案

### 4.1 文件结构

```
numba-256cores/
├── parallel_executor.py          # [新增] 并行执行器模块
│   ├── ParallelExecutor (ABC)
│   ├── SingleThreadExecutor
│   ├── MultiProcessExecutor
│   ├── ThreadPoolExecutor
│   └── ExecutorFactory
│
├── factor_config.json            # [修改] 添加parallel_executor配置
│
├── layer1_base_calculator.py     # [修改] 注入执行器
├── layer2_composite_calculator.py # [修改] 注入执行器
├── layer3_combination_calculator.py # [保持] 不使用并行
│
├── factors_3layer_main.py        # [修改] 创建并传递执行器
├── multiperiod_calculator.py     # [保持] 不使用并行
│
└── factors_numba_parallel.py     # [废弃] 旧实现，保留兼容
```

### 4.2 接口修改示例

#### 修改前（layer1_base_calculator.py）
```python
def calculate_layer1_factors(df, config=None, suffix='', n_jobs=256):
    # ...
    with Pool(processes=n_jobs, maxtasksperchild=10) as pool:
        results = pool.map(calculate_factor_task, tasks, chunksize=1)
    # ...
```

#### 修改后
```python
def calculate_layer1_factors(
    df,
    config=None,
    suffix='',
    n_jobs: int = 256,                    # 保留（向后兼容）
    executor: ParallelExecutor = None     # 新增（优先使用）
):
    """
    计算第一层基础因子

    参数:
        df: OHLCV数据DataFrame
        config: layer1配置
        suffix: 因子后缀
        n_jobs: 并行核心数（已废弃，使用executor替代）
        executor: 并行执行器（推荐使用）
    """
    # 向后兼容：如果未传入executor，根据n_jobs创建
    if executor is None:
        executor = MultiProcessExecutor(n_jobs=n_jobs)

    # 预热 Numba
    warmup_numba_functions()

    print(f"  >> 计算第一层基础因子{suffix}")
    print(f"     执行器: {executor.get_name()}")

    # 生成任务
    tasks = generate_layer1_tasks(df, config, suffix)

    # 使用执行器执行
    start_time = time.time()
    results = executor.execute(calculate_factor_task, tasks)
    elapsed = time.time() - start_time

    print(f"     [OK] 完成: {elapsed:.1f}秒")

    # ...
```

### 4.3 主控入口修改

```python
# factors_3layer_main.py

def calculate_all_factors_3layer(
    df_1m: pd.DataFrame,
    n_jobs: int = 256,                    # 保留向后兼容
    multiperiod: bool = True,
    warmup_periods: int = 100,
    executor: ParallelExecutor = None     # 新增
) -> pd.DataFrame:
    """
    计算完整三层因子

    参数:
        df_1m: 1分钟OHLCV数据
        n_jobs: 并行核心数（已废弃）
        multiperiod: 是否计算多周期因子
        warmup_periods: 预热期长度
        executor: 并行执行器（推荐）
    """
    # 创建执行器（优先使用传入的，否则从配置创建）
    if executor is None:
        try:
            executor = ExecutorFactory.create_from_json()
        except FileNotFoundError:
            executor = MultiProcessExecutor(n_jobs=n_jobs)

    # 传递给子模块
    if multiperiod:
        return calculate_multiperiod_factors(df_1m, executor=executor, ...)
    else:
        return calculate_single_period_factors(df_1m, executor=executor, ...)
```

---

## 五、使用示例

### 5.1 默认使用（自动检测环境）

```python
from factors_3layer_main import calculate_all_factors_3layer

# 自动从factor_config.json加载配置
factors = calculate_all_factors_3layer(df_1m)
```

### 5.2 指定执行器

```python
from factors_3layer_main import calculate_all_factors_3layer
from parallel_executor import SingleThreadExecutor, MultiProcessExecutor

# 调试模式：单线程
executor = SingleThreadExecutor()
factors = calculate_all_factors_3layer(df_1m, executor=executor)

# 本地开发：8核
executor = MultiProcessExecutor(n_jobs=8)
factors = calculate_all_factors_3layer(df_1m, executor=executor)

# 服务器部署：256核
executor = MultiProcessExecutor(n_jobs=256, maxtasksperchild=10)
factors = calculate_all_factors_3layer(df_1m, executor=executor)
```

### 5.3 从配置文件创建

```python
from parallel_executor import ExecutorFactory

# 从JSON配置创建
executor = ExecutorFactory.create_from_json('factor_config.json')

# 或根据环境自动选择
executor = ExecutorFactory.create_from_env()
```

---

## 六、性能对比预期

| 执行器 | 256核服务器 | 8核工作站 | 适用场景 |
|--------|-------------|-----------|----------|
| SingleThread | 基准 | 基准 | 调试、对比 |
| MultiProcess(256) | 50-100x加速 | - | 服务器生产 |
| MultiProcess(8) | - | 4-6x加速 | 本地开发 |
| ThreadPool(256) | 1-2x（GIL限制） | 1-2x | I/O混合任务 |

---

## 七、向后兼容性

1. **n_jobs参数保留**: 现有调用代码无需修改
2. **默认行为不变**: 未传入executor时自动创建MultiProcessExecutor
3. **渐进式迁移**: 可逐步将n_jobs替换为executor

---

## 八、下一步行动

1. [ ] 创建 `parallel_executor.py` 模块
2. [ ] 修改 `factor_config.json` 添加parallel_executor配置
3. [ ] 修改 `layer1_base_calculator.py` 注入执行器
4. [ ] 修改 `layer2_composite_calculator.py` 注入执行器
5. [ ] 修改 `factors_3layer_main.py` 创建并传递执行器
6. [ ] 编写单元测试验证三种执行器
7. [ ] 性能基准测试（单线程 vs 多进程）

---

**作者**: Claude Code
**版本**: v1.0
