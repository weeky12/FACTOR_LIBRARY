# GA Optimizer 项目概览

**版本**: v2.0.1 (2026-02-02)


**版本**: v1.0
**创建日期**: 2026-02-01
**项目**: CTA量化交易因子优化系统
**状态**: 生产就绪

---

## 📋 目录

- [项目背景](#项目背景)
- [核心设计](#核心设计)
- [关键决策速查](#关键决策速查)
- [文档索引](#文档索引)
- [快速开始](#快速开始)
- [FAQ](#faq)

---

## 项目背景

### 1.1 系统定位

CTA-Quant是一个基于遗传算法的量化交易因子优化系统，旨在通过智能搜索找到最优的因子组合策略。

**核心目标**:
- 自动搜索最优因子组合(10/20/30个因子)
- 最大化策略收益和夏普比率
- 支持多周期因子(1m/5m/15m)
- 实现CPU高性能并行计算

**执行环境**:
- 服务器: 256核CPU + 384GB内存
- 本地: 开发和测试
- 数据库: MySQL (vnpy)

### 1.2 技术栈

| 组件 | 技术 | 用途 |
|------|------|------|
| 核心语言 | Python 3.x | 主要开发语言 |
| 加速库 | Numba JIT | CPU向量化加速 |
| 并行计算 | multiprocessing | 256核并行 |
| 数据处理 | Pandas, NumPy | 数据分析 |
| 配置管理 | JSON | 因子配置 |
| 回测引擎 | CPU向量化 | 策略回测 |

---

## 核心设计

### 2.1 系统架构

```
遗传算法优化系统
├─ 数据层
│  ├─ 多周期因子数据(1782列)
│  │  ├─ 1分钟周期(594列)
│  │  ├─ 5分钟周期(594列)
│  │  └─ 15分钟周期(594列)
│  └─ P0优先因子(96列)
│     ├─ P1-DMA类(4个×3周期)
│     ├─ P2-MACD类(4个×3周期)
│     ├─ P3-DKX类(3个×3周期)
│     ├─ P4-sKDJ类(4个×3周期)
│     └─ 其他P5-P11(13个×3周期)
│
├─ 优化层
│  ├─ 初始化种群(20,000个体)
│  ├─ 适应度评估
│  │  ├─ 训练期评估(收益50% + 夏普50%)
│  │  └─ 验证期筛选(每代选5个)
│  ├─ 遗传算子
│  │  ├─ 选择(锦标赛选择)
│  │  ├─ 交叉(保持P0占比)
│  │  └─ 变异(因子替换/阈值修改)
│  └─ 迭代优化(10代)
│
└─ 回测层
   ├─ 信号生成
   ├─ 反向信号出场
   └─ CPU向量化回测
```

### 2.2 三层因子架构

系统基于三层因子架构计算因子:

**Layer1: 基础因子(77列)**
- 趋势类: SMA, EMA, MACD, ADX
- 动量类: RSI, KDJ, CCI
- 波动类: ATR, Bollinger
- 成交量类: OBV, MFI

**Layer2: 复合因子(37列)**
- DMA复合指标
- 价格形态识别
- 趋势强度组合
- 动量共振指标

**Layer3: 组合因子(116列)**
- CCI快速穿越组合(2列)
- J类因子交叉组合(50列)
- K类市场状态识别(30列)
- P0优先因子(32列)

**总计**: 228列单周期 → 684列多周期(×3)

### 2.3 P0优先因子系统

**P0因子**: 32个高优先级技术指标，经IC/IR验证的有效因子

| 类别 | 数量 | 核心指标 | Top因子(IC值) |
|------|------|----------|--------------|
| P1-DMA | 4 | DMA均线系统 | - |
| P2-MACD | 4 | MACD背离 | p2_macd_divergence_high_1m (0.0390) |
| P3-DKX | 3 | 多空线系统 | - |
| P4-sKDJ | 4 | 慢速KDJ | p4_skdj_k_oversold_1m (0.0386) |
| **P5-KDJ** | **4** | **KDJ交叉** | **p5_kdj_death_cross_high_1m (0.0924)** ⭐ |
| P6-CCI | 4 | CCI极值 | p6_cci_extreme_high_5m (0.0264) |
| P7-SAR | 4 | 抛物线指标 | - |
| **P8-信号** | **5** | **多指标组合** | **p8_bullish_consensus_5m (0.0402)** ⭐ |

**性能验证**:
- 最佳周期: 10分钟(IR=0.122)
- Top 1因子: IC=0.0924 (p5_kdj_death_cross_high_1m)
- 最优类别: P5(4席) + P8(3席) 占据Top 10

---

## 关键决策速查

### 3.1 强制约束

```
✅ 必须: P0因子占比60% (如10个中6个P0)
✅ 必须: 训练期适应度 = 收益50% + 夏普50%
✅ 必须: 验证期每代选5个盈利最优
✅ 必须: 反向信号出场(禁止止损止盈)
✅ 必须: CPU向量化回测(禁止GPU)
✅ 必须: 只记录第一个信号(避免重复开仓)
❌ 禁止: 因子重复
❌ 禁止: 固定持仓周期
❌ 禁止: 未来函数
```

### 3.2 遗传算法参数

| 参数 | 值 | 说明 |
|------|-----|------|
| 种群大小 | 20,000 | 每代个体数量 |
| 迭代代数 | 10 | 总迭代次数 |
| 因子组合数 | 10/20/30 | 可选配置 |
| P0占比 | 60% | P0因子占比 |
| 交叉率 | 0.8 | 80%概率交叉 |
| 变异率 | 0.1 | 10%概率变异 |
| 精英保留 | 5 | 保留最优5个 |
| 并行进程 | 256 | 服务器256核 |

### 3.3 阈值组合规则

| 因子 | 阈值选项 | 含义 |
|------|---------|------|
| KDJ K值 | 70/30, 80/20, 90/10 | K>上限做多, K<下限做空 |
| RSI | 60/40, 70/30, 80/20 | 同上 |
| CCI | ±100, ±150, ±200 | 同上 |

### 3.4 信号组合方式

**方式1: P0全部AND + 非P0任意OR** (推荐)
- P0因子必须都满足
- 非P0因子至少满足一个
- 平衡可靠性和机会

**方式2: 全部AND** (保守)
- 所有因子都满足才开仓
- 信号可靠性高，机会少

**方式3: 投票机制** (灵活)
- 超过阈值比例(如60%)同意才开仓
- 可调节灵活性

**方式4: 加权投票** (高级)
- P0因子权重更高(如1.5)
- 非P0因子权重正常(1.0)

### 3.5 内存管理策略

**问题**: 256进程×5GB数据 = 1.28TB内存爆炸

**解决方案**:
1. **共享内存**: 因子数据使用SharedMemory，降至5GB
2. **float32**: 使用float32代替float64，节省50%
3. **及时释放**: 每代结束清理淘汰个体
4. **内存监控**: 设置300GB警戒线

**性能提升**:
- 内存占用: 从1.28TB → 5GB (降低99%)
- 启动速度: 提速10倍(避免序列化)

---

## 文档索引

### 4.1 核心文档(必读)

#### 遗传算法主控文档
- **路径**: `4-guides/genetic-algorithm-optimization.md`
- **内容**: 遗传算法整体流程、参数配置、遗传算子实现
- **重要性**: ⭐⭐⭐⭐⭐
- **适合**: 了解遗传算法实现细节

#### 因子组合规则
- **路径**: `2-core-rules/factor-combination-rules.md`
- **内容**: P0/非P0占比规则、阈值组合、染色体编码、信号组合
- **重要性**: ⭐⭐⭐⭐⭐
- **适合**: 理解因子组合约束

#### 适应度评估规则
- **路径**: `2-core-rules/fitness-evaluation-rules.md`
- **内容**: 训练期评估、验证期筛选、VnPy信号转换、回测接口
- **重要性**: ⭐⭐⭐⭐⭐
- **适合**: 理解适应度计算逻辑

### 4.2 引用文档(辅助)

#### P0因子定义
- **路径**: `2-core-rules/594_factors_verification.md`
- **内容**: P0因子列表(32个)、因子验证函数
- **重要性**: ⭐⭐⭐⭐

#### 向量化回测标准
- **路径**: `2-core-rules/vectorized_backtest_standard.md`
- **内容**: CPU向量化回测引擎、Numba优化
- **重要性**: ⭐⭐⭐⭐

#### 出场策略规则
- **路径**: `2-core-rules/backtest_exit_strategy.md`
- **内容**: 反向信号出场、信号驱动约束
- **重要性**: ⭐⭐⭐⭐

#### 因子计算优化
- **路径**: `4-guides/factor-computation-optimization.md`
- **内容**: 多周期因子计算、三层因子架构
- **重要性**: ⭐⭐⭐

### 4.3 P0因子验证文档

#### P0因子总结
- **路径**: `P0_FACTOR_SUMMARY.md`
- **内容**: P0因子完整总结、性能指标、使用指南
- **重要性**: ⭐⭐⭐⭐⭐
- **行数**: ~1500行

#### P0验证报告
- **路径**: `swarm_output/P0_VALIDATION_COMPLETE.md`
- **内容**: IC/IR分析、Top 10因子、最佳周期识别
- **重要性**: ⭐⭐⭐⭐⭐
- **日期**: 2026-01-31

### 4.4 快速参考

#### 快速参考指南
- **路径**: `QUICK_REFERENCE.md`
- **内容**: 5分钟快速开始、Top 10因子速查、常见问题
- **重要性**: ⭐⭐⭐⭐
- **适合**: 日常开发查询

#### 文档索引
- **路径**: `DOCUMENTATION_INDEX.md`
- **内容**: 完整文档导航、按需求查找、按角色推荐
- **重要性**: ⭐⭐⭐⭐

### 4.5 Sequential-Thinking分析概要

**Sequential-Thinking应用场景**:
- 复杂问题分解和规划
- 多步骤任务设计
- 不确定性探索和迭代
- 假设验证和修正

**主要用途**:
1. GA算法设计阶段: 思考染色体编码、遗传算子设计
2. 约束规则制定: 分析P0占比约束的合理性
3. 性能优化: 思考共享内存优化方案
4. 问题诊断: 分析内存泄漏原因

**典型流程**:
```
问题识别 → 多角度分析 → 生成假设 → 验证假设 → 迭代修正 → 最终方案
```

---

## 快速开始

### 5.1 环境准备

**本地环境**:
```bash
# 安装依赖
pip install numpy pandas numba scikit-learn

# 克隆项目
cd C:\Users\Administrator\.claude\skills\cta-quant

# 验证环境
python -c "import numba; print(numba.__version__)"
```

**服务器环境**:
```bash
# SSH连接
ssh mingrui@ip1.e0123.cn -p 1122

# 进入工作目录
cd /root/workspace/mingrui/strategy_v2_data

# 设置CPU线程数
export OMP_NUM_THREADS=256
```

### 5.2 数据准备

```python
import pandas as pd
from sqlalchemy import create_engine

# 连接数据库
engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

# 加载数据
query = """
SELECT datetime, open_price, high_price, low_price, close_price, volume
FROM dbbardata
WHERE symbol = 'FG00' AND `interval` = '1m'
  AND datetime >= '2025-01-01'
ORDER BY datetime
"""
df = pd.read_sql(query, engine, index_col='datetime')

# 计算因子(引用factor-computation-optimization.md)
from factors_3layer_main import calculate_all_factors_3layer

factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,          # 服务器256核
    multiperiod=True,    # 多周期1m/5m/15m
    warmup_periods=100
)

print(f"因子数据: {factors.shape}")  # (N, 684)
```

### 5.3 配置遗传算法

```python
# genetic_config.py
GENETIC_CONFIG = {
    'population_size': 20000,
    'generations': 10,
    'combination_count': 20,  # 10/20/30可选
    'p0_count': 12,           # 60%占比
    'p0_ratio': 0.6,
    'crossover_rate': 0.8,
    'mutation_rate': 0.1,
    'elitism_count': 5,
    'n_processes': 256,
    'backtest_params': {
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    }
}
```

### 5.4 运行优化

```python
from genetic_algorithm_optimization import genetic_algorithm_optimization

# 分割训练期/验证期
train_data = factors.loc[:'2025-06-30']
val_data = factors.loc['2025-06-30':'2025-12-31']

# 运行遗传算法
results = genetic_algorithm_optimization(
    train_data=train_data,
    val_data=val_data,
    config=GENETIC_CONFIG
)

# 保存结果
import joblib
joblib.dump(results, 'ga_results.pkl')
```

### 5.5 服务器执行

```bash
# 后台运行
nohup python genetic_optimization_main.py > ga_output.log 2>&1 &

# 实时监控
tail -f ga_output.log

# 内存监控
watch -n 5 'free -h'
```

### 5.6 使用Top 10因子

```python
# Top 10高效因子(根据P0验证报告)
top10_factors = [
    'p5_kdj_death_cross_high_1m',     # IC=0.0924
    'p5_kdj_death_cross_1m',          # IC=0.0735
    'p5_kdj_golden_cross_15m',        # IC=0.0436
    'p8_bullish_consensus_5m',        # IC=0.0402
    'p8_signal_strength_5m',          # IC=0.0392
    'p2_macd_divergence_high_1m',     # IC=0.0390
    'p4_skdj_k_oversold_1m',          # IC=0.0386
    'p8_bearish_consensus_1m',        # IC=0.0378
    'p5_kdj_golden_cross_5m',         # IC=0.0370
    'p6_cci_extreme_high_5m'          # IC=0.0264
]

# 提取Top 10因子数据
top10_df = factors[top10_factors]

# 构建简单策略
signal_score = top10_df.sum(axis=1)
signals = (signal_score > threshold).astype(int)
```

---

## FAQ

### 6.1 遗传算法相关

**Q: 为什么P0占比固定60%?**

A: 根据P0因子IC/IR验证结果，P0因子整体有效性显著高于非P0因子。60%占比在可靠性和多样性之间取得平衡。可根据实际情况调整(建议范围50%-70%)。

---

**Q: 种群大小20,000会不会太大?**

A: 服务器256核+384GB内存可支持。实测数据:
- 单代评估时间: ~10-15分钟
- 内存占用: ~100GB (使用共享内存后)
- 如内存不足，可降至10,000

---

**Q: 10代迭代够吗?**

A: 实测10代已可找到较优解，适应度收敛稳定。如需更优解，可增至20-50代，但需权衡时间成本(10代约2-3小时)。

---

**Q: 如何选择因子组合数(10/20/30)?**

A:
- **10个**: 快速验证，计算快(~1小时)
- **20个**: 标准配置，平衡性能和复杂度(~2-3小时)
- **30个**: 深度优化，但可能过拟合(~4-5小时)

推荐从20个开始。

---

### 6.2 因子组合相关

**Q: 可以手动指定某些因子吗?**

A: 可以。修改初始化种群函数，将指定因子强制加入:

```python
def initialize_population_with_seeds(config, seed_factors, population_size):
    """带种子因子的初始化"""
    population = []

    for _ in range(population_size):
        chromosome = {
            'factors': seed_factors.copy(),  # 强制包含
            'thresholds': {},
            'combination_count': config['combination_count'],
            'p0_count': config['p0_count']
        }

        # 随机补充剩余因子
        # ...

        population.append(chromosome)

    return population
```

---

**Q: 如何处理因子相关性?**

A: 当前版本未处理因子相关性。建议:
1. 预先计算因子相关性矩阵
2. 在变异算子中避免选择高相关因子(|相关系数|>0.8)
3. 或在适应度函数中增加相关性惩罚项

---

**Q: 多周期因子如何混合使用?**

A: 完全允许混合使用。例如10个因子组合:
- 3个1分钟因子
- 4个5分钟因子
- 3个15分钟因子

遗传算法会自动搜索最优周期组合。

---

### 6.3 性能优化相关

**Q: 共享内存为什么能节省这么多内存?**

A: 传统方式每个进程都复制一份数据:
```
256进程 × 5GB = 1.28TB
```

共享内存方式所有进程共享同一块内存:
```
1份数据 = 5GB
```

节省: 1.28TB - 5GB ≈ 99%

---

**Q: 为什么禁止GPU加速?**

A: 策略回测必须使用CPU(反向信号出场规则):
1. GPU无法处理复杂的条件逻辑(持仓状态管理)
2. CPU向量化(Numba)已足够快
3. 服务器256核CPU性能优于单GPU

因子计算可用GPU，但回测必须CPU。

---

**Q: 如何避免内存泄漏?**

A: 三个关键点:
1. **每代结束**: `del old_population; gc.collect()`
2. **共享内存**: 使用SharedMemory，避免重复占用
3. **内存监控**: 设置300GB警戒线，超过时强制gc

---

### 6.4 回测相关

**Q: 反向信号出场是什么意思?**

A: 持有多头时，出现做空信号才平多；持有空头时，出现做多信号才平空。禁止:
- 止损止盈
- 固定持仓周期
- 时间出场

详见: `2-core-rules/backtest_exit_strategy.md`

---

**Q: 只记录第一个信号是什么意思?**

A: 避免在已有持仓时重复开仓:

```python
# 错误: 重复开仓
信号: [1, 1, 1, -1]  # 持有多头时又连续3次做多信号
持仓: [多, 多, 多, 空]  # 错误！多头重复开仓

# 正确: 只记录第一个
信号: [1, 1, 1, -1]
持仓: [多, -, -, 空]  # 正确！忽略重复信号
```

---

**Q: 训练期和验证期如何划分?**

A: 推荐比例:
- 训练期: 60-70% (如2025-01-01 ~ 2025-06-30)
- 验证期: 30-40% (如2025-06-30 ~ 2025-12-31)

避免训练期过短(过拟合风险)或过长(验证不足)。

---

### 6.5 实盘部署相关

**Q: GA优化的策略如何部署到实盘?**

A: 标准流程:
1. 选出验证期夏普最高的个体
2. 生成VnPy策略代码(引用`vnpy_strategy_generator`)
3. 模拟盘测试(至少1个月)
4. 风险控制设置(止损、仓位控制)
5. 小仓位实盘验证
6. 逐步加仓

**重要**: 实盘前必须经过充分的模拟测试！

---

**Q: 如何防止过拟合?**

A: 三个层次:
1. **训练期评估**: 收益+夏普双重指标
2. **验证期筛选**: 每代选5个，防止单一最优过拟合
3. **Out-of-Sample测试**: 部署前在全新数据上测试

建议: 验证期夏普>1.5，最大回撤<10%

---

**Q: 策略失效怎么办?**

A: 策略失效是正常现象(市场环境变化)。应对措施:
1. 定期重新优化(建议每季度)
2. 多策略组合(降低单策略风险)
3. 动态调整因子权重(根据最近表现)
4. 设置止损线(如连续3天亏损>5%停止)

---

### 6.6 调试相关

**Q: 如何调试遗传算法?**

A: 三个层次:
1. **小规模测试**: 种群100，代数3，因子5个
2. **单个体测试**: 手动构造染色体，测试适应度计算
3. **日志输出**: 打印每代Top 10个体，观察收敛情况

```python
# 小规模测试
config_debug = {
    'population_size': 100,  # 降低种群
    'generations': 3,        # 减少代数
    'combination_count': 5,  # 减少因子
    'p0_count': 3
}
```

---

**Q: 遗传算法不收敛怎么办?**

A: 可能原因:
1. **变异率过高**: 降低mutation_rate (0.1 → 0.05)
2. **选择压力不足**: 增加tournament_size (3 → 5)
3. **精英保留太少**: 增加elitism_count (5 → 10)
4. **适应度函数设计不合理**: 检查收益和夏普权重

---

**Q: 如何查看中间结果?**

A: 设置`save_every_gen=True`:

```python
config['save_every_gen'] = True
config['output_dir'] = './ga_results'

# 每代保存
# ga_results/
#   ├─ generation_1.pkl
#   ├─ generation_2.pkl
#   └─ ...
```

---

### 6.7 文档相关

**Q: 文档太多，从哪里开始?**

A: 推荐阅读顺序:
1. **本文档** (GA_Optimizer_Overview.md) - 10分钟
2. **快速参考** (QUICK_REFERENCE.md) - 5分钟
3. **遗传算法主控** (genetic-algorithm-optimization.md) - 30分钟
4. **P0因子总结** (P0_FACTOR_SUMMARY.md) - 20分钟
5. **其他文档** 按需查阅

---

**Q: 如何查找特定信息?**

A: 三种方式:
1. **关键词搜索**: Ctrl+F在文档中搜索
2. **文档索引**: 参考`DOCUMENTATION_INDEX.md`
3. **按角色查找**:
   - 新用户 → README_P0.md + QUICK_REFERENCE.md
   - 开发者 → genetic-algorithm-optimization.md
   - 研究员 → P0_VALIDATION_COMPLETE.md

---

**Q: 文档版本如何管理?**

A: 文档版本在每个文档头部标注:
```markdown
**版本**: v1.0
**日期**: 2026-01-29
**状态**: ✅ 完整
```

重大更新时递增版本号(v1.0 → v1.1 → v2.0)。

---

## 附录

### A. 性能基准

| 环境 | CPU核心 | 数据量 | 种群大小 | 单代耗时 | 10代总耗时 |
|------|---------|--------|---------|---------|-----------|
| 本地 | 4 | 10,000 | 1,000 | ~10分钟 | ~2小时 |
| 服务器 | 256 | 50,000 | 20,000 | ~15分钟 | **~2.5小时** |

### B. 目录结构

```
C:\Users\Administrator\.claude\skills\cta-quant\
├─ docs/                              # 文档目录
│  └─ GA_Optimizer_Overview.md        # 本文档
├─ 2-core-rules/                      # 核心规则
│  ├─ factor-combination-rules.md     # 因子组合规则
│  ├─ fitness-evaluation-rules.md     # 适应度评估规则
│  ├─ vectorized_backtest_standard.md # 回测标准
│  └─ backtest_exit_strategy.md       # 出场策略
├─ 4-guides/                          # 操作指南
│  └─ genetic-algorithm-optimization.md  # GA主控文档
├─ swarm_output/                      # 输出结果
│  ├─ P0_VALIDATION_COMPLETE.md       # P0验证报告
│  └─ ga_results_*.pkl                # GA结果
├─ P0_FACTOR_SUMMARY.md               # P0因子总结
├─ QUICK_REFERENCE.md                 # 快速参考
└─ DOCUMENTATION_INDEX.md             # 文档索引
```

### C. 联系方式

**项目路径**:
- 本地: `C:\Users\Administrator\.claude\skills\cta-quant`
- 服务器: `/root/workspace/mingrui/strategy_v2_data`

**服务器信息**:
- 地址: fg00-server (ip1.e0123.cn:1122)
- 用户: mingrui
- CPU: 256核
- 内存: 384GB

---

**文档版本**: v1.0
**最后更新**: 2026-02-01
**维护者**: Claude Code + User
**状态**: ✅ 完整

---

**相关文档链接**:
- [遗传算法主控](../4-guides/genetic-algorithm-optimization.md)
- [因子组合规则](../2-core-rules/factor-combination-rules.md)
- [适应度评估规则](../2-core-rules/fitness-evaluation-rules.md)
- [P0因子总结](../P0_FACTOR_SUMMARY.md)
- [快速参考](../QUICK_REFERENCE.md)
- [文档索引](../DOCUMENTATION_INDEX.md)
