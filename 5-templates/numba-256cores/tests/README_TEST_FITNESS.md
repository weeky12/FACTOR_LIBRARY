# fitness.py 单元测试使用指南

**文件**: `test_fitness.py`
**框架**: pytest
**创建日期**: 2026-02-01

---

## 快速开始

### 1. 运行所有测试

```bash
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores
python -m pytest tests/test_fitness.py -v
```

**预期输出**:
```
======================= test session starts ========================
collected 23 items

tests/test_fitness.py::TestSignalGeneration::test_signal_values_range PASSED
tests/test_fitness.py::TestSignalGeneration::test_signal_length_matches_data PASSED
...
======================= 23 passed, 2 warnings in 2.51s ============
```

### 2. 运行测试（不含性能测试）

```bash
python -m pytest tests/test_fitness.py -v -m "not slow"
```

### 3. 运行特定测试类

```bash
# 只测试信号生成
python -m pytest tests/test_fitness.py::TestSignalGeneration -v

# 只测试适应度计算
python -m pytest tests/test_fitness.py::TestFitnessCalculation -v

# 只测试个体评估
python -m pytest tests/test_fitness.py::TestEvaluateIndividual -v
```

### 4. 运行特定测试用例

```bash
python -m pytest tests/test_fitness.py::TestSignalGeneration::test_signal_values_range -v
```

---

## 测试结构

```
tests/test_fitness.py
├── Fixtures (数据准备)
│   ├── factor_data_fixture     # 684列因子数据
│   ├── prices_fixture          # 价格数据
│   ├── chromosome_fixture      # 测试染色体
│   ├── factor_names            # 因子名称
│   └── backtest_params         # 回测参数
│
├── TestSignalGeneration        # 信号生成测试（3个用例）
│   ├── test_signal_values_range
│   ├── test_signal_length_matches_data
│   └── test_multi_factor_voting_logic
│
├── TestSingleFactorSignal      # 单因子信号测试（3个用例）
│   ├── test_threshold_crossover_long
│   ├── test_threshold_crossover_short
│   └── test_no_crossover_neutral
│
├── TestFitnessCalculation      # 适应度计算测试（3个用例）
│   ├── test_fitness_returns_tuple
│   ├── test_fitness_range_reasonable
│   └── test_fitness_weights
│
├── TestEvaluateIndividual      # 个体评估测试（3个用例）
│   ├── test_evaluate_updates_chromosome
│   ├── test_evaluate_complete_flow
│   └── test_evaluate_boundary_conditions
│
├── TestVectorizedBacktestIntegration  # 回测集成测试（3个用例）
│   ├── test_backtest_called_with_signals
│   ├── test_backtest_params_passed
│   └── test_backtest_result_parsing
│
├── TestThresholdConfig         # 阈值配置测试（3个用例）
│   ├── test_default_threshold_used
│   ├── test_custom_threshold_applied
│   └── test_missing_threshold_handling
│
├── TestSignalConsistency       # 信号一致性测试（3个用例）
│   ├── test_same_chromosome_same_signal
│   ├── test_different_chromosome_different_signal
│   └── test_random_seed_reproducibility
│
└── TestPerformance (@pytest.mark.slow) # 性能测试（2个用例）
    ├── test_signal_generation_performance
    └── test_batch_evaluation_performance
```

---

## 测试用例说明

### 1. 信号生成测试

**目的**: 验证多因子投票信号生成逻辑

**测试内容**:
- 信号值范围限制在 [-1, 0, 1]
- 信号长度与数据长度匹配
- 多因子投票逻辑正确（多数做多→做多信号）

**示例**:
```python
signals = generate_signals(
    factor_data=factor_data_fixture,
    factor_indices=np.array([0, 1, 2]),
    thresholds={},
    factor_names=factor_names
)

assert all(v in [-1, 0, 1] for v in signals)
assert len(signals) == len(factor_data_fixture)
```

### 2. 单因子信号测试

**目的**: 验证单因子阈值穿越逻辑

**测试内容**:
- 因子值 > 阈值 → 做多信号 (1)
- 因子值 < -阈值 → 做空信号 (-1)
- |因子值| ≤ 阈值 → 空仓信号 (0)

**示例**:
```python
factor_values = np.array([-0.9, -0.3, 0.0, 0.3, 0.9])
threshold = 0.5

signals = calculate_single_factor_signal(factor_values, threshold)
# 期望: [-1, 0, 0, 0, 1]
```

### 3. 适应度计算测试

**目的**: 验证适应度分数计算公式

**测试内容**:
- 返回值为tuple格式（DEAP兼容）
- 正收益 → 正适应度，负收益 → 负适应度
- 权重参数影响适应度

**适应度公式**:
```python
fitness = (
    return_score * 0.4 +      # 收益权重40%
    sharpe_score * 0.4 -      # Sharpe权重40%
    drawdown_penalty * 0.1 +  # 回撤惩罚10%
    winrate_score * 0.1       # 胜率权重10%
)
```

**示例**:
```python
fitness = calculate_fitness(
    total_return=0.25,
    sharpe_ratio=2.5,
    max_drawdown=0.08,
    win_rate=0.65
)

assert isinstance(fitness, tuple)
assert len(fitness) == 1
assert fitness[0] > 0  # 正收益产生正适应度
```

### 4. 个体评估测试

**目的**: 验证完整的染色体评估流程

**测试内容**:
- 评估后染色体适应度更新
- 完整流程执行（信号→回测→适应度）
- 边界条件（1因子、30因子）

**评估流程**:
```
1. 获取染色体因子索引
2. 生成交易信号
3. 调用向量化回测
4. 更新染色体适应度指标
5. 计算综合适应度分数
```

**示例**:
```python
chromosome = chromosome_fixture

updated = evaluate_individual(
    chromosome=chromosome,
    factor_data=factor_data_fixture,
    price_data=prices_fixture,
    factor_names=factor_names,
    backtest_params=backtest_params
)

assert updated.train_fitness != 0.0
assert updated.train_return != 0.0
assert updated.train_sharpe != 0.0
```

### 5. 回测集成测试

**目的**: 验证向量化回测调用接口

**测试内容**:
- 回测函数接收信号、价格、参数
- 返回结果包含所需字段
- 参数正确传递

**回测接口**:
```python
result = vectorized_backtest(
    signals=signals,
    prices={'open': ..., 'high': ..., 'low': ..., 'close': ...},
    params={'multiplier': 20, 'commission': 0.0002, ...}
)

# 返回格式
{
    'total_return': float,
    'sharpe_ratio': float,
    'max_drawdown': float,
    'win_rate': float,
    'trade_count': int
}
```

### 6. 阈值配置测试

**目的**: 验证自定义阈值配置处理

**测试内容**:
- 默认阈值使用（未配置时）
- 自定义阈值应用（已配置时）
- 混合阈值处理（部分配置）

**示例**:
```python
# 默认阈值
signals1 = generate_signals(..., thresholds={})

# 自定义阈值
signals2 = generate_signals(
    ...,
    thresholds={
        'p0_dkx_cross_1m': 0.8,
        'p0_rsi_5m': 0.3
    }
)
```

### 7. 信号一致性测试

**目的**: 验证信号生成的可重复性和一致性

**测试内容**:
- 相同染色体多次评估生成相同信号
- 不同染色体生成不同信号
- 随机种子确保可重复性

**示例**:
```python
# 相同染色体，相同信号
signals1 = generate_signals(..., chromosome1)
signals2 = generate_signals(..., chromosome1)
assert np.array_equal(signals1, signals2)

# 不同染色体，不同信号
signals3 = generate_signals(..., chromosome2)
assert not np.array_equal(signals1, signals3)
```

### 8. 性能测试

**目的**: 验证计算性能满足要求

**测试内容**:
- 信号生成性能 < 100ms（1000条数据）
- 批量评估性能 < 10秒（100个个体）

**运行方法**:
```bash
# 运行所有测试（含性能测试）
python -m pytest tests/test_fitness.py -v
```

---

## Fixtures说明

### factor_data_fixture

**类型**: np.ndarray (1000, 684)

**说明**: 模拟684列因子数据，标准化到[-1, 1]范围

**使用**:
```python
def test_example(factor_data_fixture):
    assert factor_data_fixture.shape == (1000, 684)
```

### prices_fixture

**类型**: dict

**包含**:
- `open`: 开盘价数组
- `high`: 最高价数组
- `low`: 最低价数组
- `close`: 收盘价数组
- `volume`: 成交量数组

**使用**:
```python
def test_example(prices_fixture):
    assert 'close' in prices_fixture
    assert len(prices_fixture['close']) == 1000
```

### chromosome_fixture

**类型**: FactorChromosome

**配置**:
- 因子总数: 20
- P0因子数: 12 (60%)
- 非P0因子数: 8 (40%)
- 随机种子: 42

**使用**:
```python
def test_example(chromosome_fixture):
    assert chromosome_fixture.combination_count == 20
    assert len(chromosome_fixture.p0_factor_indices) == 12
```

### factor_names

**类型**: list[str]

**内容**: 684个因子名称
- P0因子 (0-95): `p0_{type}_{period}` (如 `p0_dkx_cross_1m`)
- 普通因子 (96-683): `factor_{idx}_{period}` (如 `factor_0_1m`)

**使用**:
```python
def test_example(factor_names):
    assert len(factor_names) == 684
    assert factor_names[0].startswith('p0_')
```

### backtest_params

**类型**: dict

**参数**:
```python
{
    'multiplier': 20,        # 合约乘数
    'commission': 0.0002,    # 手续费
    'slippage': 2,           # 滑点
    'capital': 50000         # 初始资金
}
```

**使用**:
```python
def test_example(backtest_params):
    assert backtest_params['multiplier'] == 20
```

---

## 高级用法

### 1. 生成HTML测试报告

```bash
pip install pytest-html

python -m pytest tests/test_fitness.py --html=report.html --self-contained-html
```

生成的 `report.html` 包含：
- 测试通过/失败统计
- 每个用例执行时间
- 失败用例详细信息

### 2. 只运行失败的测试

```bash
# 首次运行
python -m pytest tests/test_fitness.py

# 只重跑失败的
python -m pytest tests/test_fitness.py --lf
```

### 3. 停止于首次失败

```bash
python -m pytest tests/test_fitness.py -x
```

### 4. 并行运行测试

```bash
pip install pytest-xdist

python -m pytest tests/test_fitness.py -n 4  # 4个并行进程
```

### 5. 详细输出（含print）

```bash
python -m pytest tests/test_fitness.py -v -s
```

### 6. 只看测试摘要

```bash
python -m pytest tests/test_fitness.py -q
```

---

## 常见问题

### Q1: 为什么有些测试被跳过？

**A**: 性能测试标记为 `@pytest.mark.slow`，默认运行时会跳过。

运行所有测试（含性能测试）:
```bash
python -m pytest tests/test_fitness.py -v
```

只运行性能测试:
```bash
python -m pytest tests/test_fitness.py -v -m "slow"
```

### Q2: 如何查看测试覆盖率？

**A**: 当前测试文件包含模拟实现，需要创建独立的fitness.py模块才能统计覆盖率。

创建模块后运行:
```bash
pip install pytest-cov

python -m pytest tests/test_fitness.py --cov=ga_optimizer.fitness --cov-report=html
```

### Q3: 如何调试失败的测试？

**A**: 使用 `--pdb` 标志在失败时进入调试器:
```bash
python -m pytest tests/test_fitness.py --pdb
```

或者在测试代码中添加断点:
```python
def test_example():
    import pdb; pdb.set_trace()
    ...
```

### Q4: 为什么测试速度慢？

**A**: 检查以下因素:
1. 是否运行了性能测试（`-m "not slow"` 跳过）
2. 是否使用了大规模数据（减少fixture数据量）
3. 是否有重复的setup操作（使用fixture缓存）

优化建议:
```bash
# 跳过慢速测试
python -m pytest tests/test_fitness.py -v -m "not slow"

# 并行运行
python -m pytest tests/test_fitness.py -n auto
```

### Q5: 如何在CI/CD中运行测试？

**A**: 示例配置（GitHub Actions）:
```yaml
- name: Run Tests
  run: |
    pip install pytest pytest-cov
    cd 5-templates/numba-256cores
    python -m pytest tests/test_fitness.py -v -m "not slow" --tb=short
```

---

## 贡献指南

### 添加新测试

1. **创建测试类**（遵循命名规范）:
```python
class TestNewFeature:
    """测试新功能"""

    def test_feature_basic(self):
        """基本功能测试"""
        pass

    def test_feature_edge_case(self):
        """边界条件测试"""
        pass
```

2. **使用现有fixtures**（避免重复创建数据）:
```python
def test_with_fixture(chromosome_fixture, factor_data_fixture):
    # 使用已有fixtures
    pass
```

3. **添加文档字符串**（说明测试目的和验证内容）:
```python
def test_example(self):
    """
    测试示例功能

    验证:
        - 功能点1
        - 功能点2
    """
    pass
```

4. **运行测试验证**:
```bash
python -m pytest tests/test_fitness.py::TestNewFeature -v
```

### 测试最佳实践

1. **测试独立性**: 每个测试应该独立运行，不依赖其他测试
2. **数据隔离**: 使用fixtures创建测试数据，避免修改全局状态
3. **明确断言**: 使用清晰的断言和错误消息
4. **边界覆盖**: 测试边界条件和异常情况
5. **可重复性**: 使用随机种子确保结果可重复

---

## 参考资料

- [pytest官方文档](https://docs.pytest.org/)
- [pytest fixtures](https://docs.pytest.org/en/stable/fixture.html)
- [pytest marks](https://docs.pytest.org/en/stable/mark.html)
- [chromosome模块文档](../ga_optimizer/README_CHROMOSOME.md)
- [测试报告](./TEST_FITNESS_REPORT.md)

---

**维护者**: Claude Sonnet 4.5
**最后更新**: 2026-02-01
