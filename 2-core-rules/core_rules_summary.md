# CTA量化核心规则速查手册

> **版本**: v1.0
> **创建日期**: 2026-01-29
> **用途**: 核心规则快速参考，解决上下文遗忘问题
> **存储**: Memory MCP备份 (key: `cta_quant_core_rules`)

---

## 📌 文档说明

**本文档是所有详细规范的核心摘要**

- ✅ **始终保持活跃**: 会话开始时自动加载
- ✅ **Memory MCP备份**: 存储于Memory MCP，永不丢失
- ✅ **200-300行精简**: 只包含最关键的规则
- 📖 **详细文档按需加载**: 需要细节时加载完整文档

---

## 一、因子计算核心规则 ⭐⭐⭐

### 1.1 因子总览

**594列因子体系**:
```
594列因子 = 32个P0优先级因子 + 562个其他因子
```

**P0因子分类**（32个核心信号）:
- **P10-P19**: 做多信号组合（10个）
  - `P10_DKX金叉_KDJ金叉80以上`: DKX金叉 AND KDJ>80
  - `P11_DKX死叉_KDJ死叉20以下`: DKX死叉 AND KDJ<20
  - `P12_DMA金叉_RSI70以上`: DMA金叉 AND RSI>70
  - 等...

- **P20-P25**: 趋势强度因子（6个）
  - `P20_强趋势`: ADX>25 AND +DI>-DI
  - `P21_弱趋势`: ADX<20
  - 等...

- **P30-P41**: 形态突破因子（12个）
  - `P30_突破新高`: close > highest(20)
  - `P31_跌破新低`: close < lowest(20)
  - 等...

- **P50-P53**: 波动率因子（4个）

### 1.2 三层架构 ⭐

**必须按照三层顺序计算**:

```python
# 第一层：基础因子（TA-Lib计算）
基础因子 = calculate_base_factors(ohlcv)
# 包括: SMA, EMA, RSI, KDJ, MACD, ATR等

# 第二层：复合因子（基础因子组合）
复合因子 = calculate_composite_factors(基础因子)
# 包括: DKX, DMA, 趋势强度等

# 第三层：组合因子（P0信号）
P0因子 = calculate_combination_factors(基础因子, 复合因子)
# 包括: P10-P53的32个信号组合
```

### 1.3 性能优化核心

**TA-Lib多线程加速**:
```python
import os
os.environ['OMP_NUM_THREADS'] = '256'  # 256核CPU
```

**数据类型优化**:
```python
df = df.astype('float32')  # 强制float32节省内存50%
```

**禁止事项**:
- ❌ 不要用Python循环计算因子
- ❌ 不要用GPU计算因子（只能CPU）
- ❌ 不要跳过因子验证函数

---

## 二、XGBoost训练核心规则 ⭐⭐⭐

### 2.1 输出要求（强制）

**每次训练必须输出3样东西**:

1. **特征重要性表** (CSV文件)
   ```python
   importance_df.to_csv('feature_importance.csv')
   # 列: feature_name, importance_score, rank
   ```

2. **回测验证结果**
   - 训练期指标（83%数据）
   - 验证期指标（17%数据）
   - 收益、夏普、回撤、胜率

3. **训练报告** (Markdown)
   - 模型参数配置
   - 特征筛选过程
   - 回测对比表格

### 2.2 数据分割标准

**30个月训练 + 6个月验证**:
```python
train_months = 30  # 83%
val_months = 6     # 17%

# 时间窗口滚动验证
start_date = '2023-01-01'
train_end = start_date + 30 months
val_end = train_end + 6 months
```

### 2.3 强制验证

**训练前必须验证594因子**:
```python
from factor_verification import verify_594_factors

# 必须通过验证才能训练
is_valid, errors = verify_594_factors(factor_df)
if not is_valid:
    raise ValueError(f"因子验证失败: {errors}")
```

---

## 三、遗传算法优化核心规则 ⭐⭐⭐

### 3.1 种群配置（固定）

**20,000个体 × 10代**:
```python
config = {
    'population_size': 20000,
    'generations': 10,
    'elite_size': 1000,        # 前5%精英
    'crossover_rate': 0.8,
    'mutation_rate': 0.2
}
```

### 3.2 因子组合规则

**三种配置 × P0占比60%**:

| 配置 | 总数 | P0数量 | 非P0数量 |
|------|-----|--------|---------|
| 小组合 | 10 | 6 | 4 |
| 中组合 | 20 | 12 | 8 |
| 大组合 | 30 | 18 | 12 |

**随机组合示例**:
```python
def random_combination(n_total=10):
    n_p0 = int(n_total * 0.6)  # 6个P0
    n_other = n_total - n_p0    # 4个非P0

    p0_factors = random.sample(P0_FACTORS, n_p0)
    other_factors = random.sample(OTHER_FACTORS, n_other)

    return p0_factors + other_factors
```

### 3.3 适应度评估

**训练期 (83%数据)**:
```python
fitness = (total_return * 0.5) + (sharpe_ratio * 0.5)
```

**验证期选择**:
```python
# 每代选出盈利的最优5个进入下一代
top_5 = sorted(population, key=lambda x: x.val_profit)[-5:]
```

### 3.4 内存优化 ⭐

**共享内存（因子数据）**:
```python
from multiprocessing import shared_memory

# 创建共享内存
shm = shared_memory.SharedMemory(create=True, size=factor_array.nbytes)
shared_factors = np.ndarray(shape, dtype='float32', buffer=shm.buf)
```

**自动释放（淘汰个体）**:
```python
class ChromosomeMemoryManager:
    def cleanup_generation(self, old_population, new_population):
        # 释放淘汰个体的内存
        eliminated = [c for c in old_population if c not in new_population]
        del eliminated
        gc.collect()
```

---

## 四、回测标准核心规则 ⭐⭐⭐

### 4.1 强制约束

**CPU模式（禁止GPU）**:
```python
import os
os.environ['CUDA_VISIBLE_DEVICES'] = ''  # 禁用GPU

# 使用Numba CPU加速
from numba import njit

@njit(nogil=True)
def vectorized_backtest(signals, prices):
    ...
```

**反向信号出场（禁止止损止盈）**:
```python
# ✅ 正确：反向信号出场
if position > 0 and signal == -1:  # 持有多头 + 做空信号
    exit_position()

# ❌ 错误：固定止损止盈
if pnl > take_profit or pnl < stop_loss:  # 禁止！
    exit_position()
```

### 4.2 Numba加速标准

**强制使用nogil=True**:
```python
@njit(nogil=True, parallel=False)  # 禁止parallel=True
def backtest_core(signals, prices, params):
    # 完全向量化，无Python循环
    entry_bars = np.where(signals == 1)[0]
    exit_bars = np.where(signals == -1)[0]
    ...
```

### 4.3 多进程优化

**Pool重用 + SharedMemory**:
```python
from multiprocessing import Pool

# 重用进程池
with Pool(256) as pool:  # 256核
    results = pool.map(backtest_func, chromosome_list)
```

---

## 五、服务器环境核心规则 ⭐⭐⭐

### 5.1 SSH连接

**服务器信息**:
```bash
# SSH连接
ssh mingrui@ip1.e0123.cn -p 1122

# 资源配置
CPU: 256核
内存: 384GB
GPU: 禁止使用（策略回测）
```

### 5.2 数据库配置

**MySQL连接**:
```python
db_config = {
    'host': 'ip1.e0123.cn',
    'port': 3306,
    'user': 'mingrui',
    'password': 'open_pwd',  # 数据库密码
    'database': 'cta_quant'
}
```

### 5.3 本地禁止运行

**必须在服务器运行的任务**:
- ❌ 数据准备（大量数据库查询）
- ❌ 因子计算（需要256核多线程）
- ❌ 遗传算法训练（需要384GB内存）
- ❌ 大规模回测（需要256进程并行）

**可以本地运行的任务**:
- ✅ 代码开发和调试
- ✅ 小规模测试（<1000条数据）
- ✅ 文档编写

---

## 六、关键数据结构速查

### 6.1 染色体编码

```python
chromosome = {
    'factors': ['P10', 'P12', 'SMA_10', 'RSI_14', ...],  # 10/20/30个
    'thresholds': {'KDJ_K': 80, 'KDJ_D': 20, ...},
    'p0_count': 6,  # P0因子数量（60%）
    'fitness': 0.0,
    'train_metrics': {...},
    'val_metrics': {...}
}
```

### 6.2 回测输入

```python
backtest_input = {
    'signals': np.array([1, 0, -1, ...]),  # 交易信号
    'prices': {
        'open': np.array([...]),
        'close': np.array([...])
    },
    'params': {
        'multiplier': 20,      # 合约乘数
        'commission': 0.0002,  # 手续费
        'slippage': 2,         # 滑点
        'capital': 50000       # 初始资金
    }
}
```

### 6.3 回测输出

```python
backtest_output = {
    'total_pnl': 12730.5,        # 总盈亏
    'total_return': 1.273,        # 总收益率
    'sharpe_ratio': 2.34,         # 夏普比率
    'max_drawdown': 0.068,        # 最大回撤
    'win_rate': 0.625,            # 胜率
    'trade_count': 450,           # 交易次数
    'avg_profit': 28.3            # 平均盈利
}
```

---

## 七、常见错误和解决方案

### 7.1 因子计算错误

**错误**: 因子列数不是594
```python
# 解决：检查三层架构是否完整
assert len(factor_df.columns) == 594, f"因子数量错误: {len(factor_df.columns)}"
```

### 7.2 内存溢出

**错误**: 遗传算法训练OOM
```python
# 解决：使用共享内存 + 自动释放
manager = ChromosomeMemoryManager(factor_data)
manager.cleanup_generation(old_pop, new_pop)
```

### 7.3 回测速度慢

**错误**: 使用了Python循环
```python
# ❌ 错误：Python循环
for i in range(len(signals)):
    if signals[i] == 1:
        ...

# ✅ 正确：Numba向量化
@njit(nogil=True)
def backtest(signals, prices):
    entry_bars = np.where(signals == 1)[0]
    ...
```

---

## 八、文档导航（详细文档）

### 8.1 因子相关

- **详细规范**: `4-guides/factor-computation-optimization.md` (767行)
- **因子验证**: `2-core-rules/594_factors_verification.md`
- **多周期计算**: `4-guides/multi-timeframe/03-factor-computation.md`

### 8.2 机器学习相关

- **XGBoost标准**: `2-core-rules/xgboost_training_standards.md` (620行)
- **模型训练**: `4-guides/data-mining/03-model-training.md`
- **遗传算法**: `4-guides/genetic-algorithm-optimization.md` (800+行)
- **因子组合规则**: `2-core-rules/factor-combination-rules.md` (650行)
- **适应度评估**: `2-core-rules/fitness-evaluation-rules.md` (800+行)

### 8.3 回测相关

- **向量化回测**: `2-core-rules/vectorized_backtest_standard.md`
- **出场策略**: `2-core-rules/backtest_exit_strategy.md`
- **CPU256优化**: `SKILL_UPDATE_CPU256.md`

---

## 九、Memory MCP使用规则

### 9.1 AI必须遵守的规则

**会话开始时**:
```python
# AI必须自动执行
core_rules = memory.retrieve('cta_quant_core_rules')
load_to_context(core_rules)
```

**对话超过5轮时**:
```python
# AI应该主动刷新
if turn_count % 5 == 0:
    core_rules = memory.retrieve('cta_quant_core_rules')
    refresh_context(core_rules)
```

**用户提到特定主题时**:
```python
# 因子相关
if '因子' in user_message or 'factor' in user_message:
    factor_rules = memory.retrieve('factor_rules')

# XGBoost相关
if 'xgboost' in user_message.lower():
    xgboost_rules = memory.retrieve('xgboost_rules')

# 遗传算法相关
if '遗传算法' in user_message or '参数优化' in user_message:
    genetic_rules = memory.retrieve('genetic_rules')
```

### 9.2 Memory存储键名

```python
memory_keys = {
    'cta_quant_core_rules': '本文档（核心规则摘要）',
    'factor_rules': '因子计算规则摘要',
    'xgboost_rules': 'XGBoost训练规则摘要',
    'genetic_rules': '遗传算法优化规则摘要'
}
```

---

## 📊 快速决策表

| 用户问题 | 检索Memory键 | 加载详细文档 |
|---------|-------------|------------|
| 如何计算594因子？ | `factor_rules` | factor-computation-optimization.md |
| P0因子是什么？ | `factor_rules` | 594_factors_verification.md |
| XGBoost如何训练？ | `xgboost_rules` | xgboost_training_standards.md |
| 遗传算法如何配置？ | `genetic_rules` | genetic-algorithm-optimization.md |
| 共享内存怎么用？ | `genetic_rules` | fitness-evaluation-rules.md §3 |
| 回测为什么这么慢？ | `cta_quant_core_rules` | vectorized_backtest_standard.md |

---

## ✅ 核心规则检查清单

**因子计算**:
- [ ] 594列因子全部计算
- [ ] 三层架构顺序正确
- [ ] TA-Lib多线程已启用（OMP_NUM_THREADS=256）
- [ ] P0因子包含32个信号组合

**XGBoost训练**:
- [ ] 特征重要性已输出
- [ ] 回测验证已完成
- [ ] 训练报告已生成
- [ ] 因子验证通过（verify_594_factors）

**遗传算法**:
- [ ] 种群配置：20,000 × 10代
- [ ] 因子组合：P0占比60%
- [ ] 适应度评估：收益50% + 夏普50%
- [ ] 共享内存已启用
- [ ] 淘汰内存自动释放

**回测标准**:
- [ ] CPU模式（CUDA_VISIBLE_DEVICES=''）
- [ ] 反向信号出场（无止损止盈）
- [ ] Numba加速（@njit(nogil=True)）
- [ ] 多进程Pool重用

**服务器环境**:
- [ ] SSH连接正确（ip1.e0123.cn -p 1122）
- [ ] 数据库密码正确（open_pwd）
- [ ] 禁止本地运行大规模任务

---

**版本**: v1.0
**最后更新**: 2026-01-29
**维护者**: CTA量化团队

---

**📌 重要提醒**:
- 本文档是核心规则摘要，详细实现请查阅对应的详细文档
- 本文档应存储于Memory MCP，键名：`cta_quant_core_rules`
- AI应在会话开始和每5轮对话时主动检索此文档
- 如发现规则冲突，以最新的详细文档为准
