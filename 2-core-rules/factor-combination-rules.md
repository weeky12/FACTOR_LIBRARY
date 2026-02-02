# 因子组合规则 - 遗传算法优化

**版本**: v2.0.1 (2026-02-02)


## 📋 文档信息

**版本**: v1.0
**日期**: 2026-01-29
**适用范围**: 遗传算法因子组合优化
**依赖文档**:
- `2-core-rules/594_factors_verification.md` - P0因子定义（32个基础因子）
- `4-guides/factor-computation-optimization.md` - 多周期因子计算

---

## 🎯 核心规则

### ⚠️ 强制约束

```
✅ 必须: P0因子占比符合预设规则
✅ 必须: 因子不重复
✅ 必须: 阈值在预定义范围内
✅ 必须: 多周期因子可混合使用
❌ 禁止: 同一因子重复选择
❌ 禁止: P0占比低于最低要求
```

---

## 📊 因子组合配置

### 1. 组合数配置

| 组合数 | P0因子数 | 非P0因子数 | P0占比 | 适用场景 |
|--------|----------|-----------|--------|----------|
| **10** | 6 | 4 | 60% | 快速验证 |
| **20** | 12 | 8 | 60% | 标准配置 |
| **30** | 18 | 12 | 60% | 深度优化 |

**说明**:
- P0占比固定为60%（可根据实际情况调整）
- P0因子定义：详见 `2-core-rules/594_factors_verification.md`
- 非P0因子：594列中除P0外的其他因子

---

### 2. P0因子列表（32个）

**引用**: `2-core-rules/594_factors_verification.md` 中的 `calculate_p0_priority_factors()` 函数

**P0因子分类**（v2.0.1）:

```python
# P1-DMA类（4个）
p0_factors_p1 = [
    'p0_dma10',      # DMA(10)
    'p0_ama10',      # AMA(10)
    'p0_dma_diff',   # DMA - AMA
    'p0_dma_cross'   # DMA金叉AMA
]

# P2-MACD类（4个）
p0_factors_p2 = [
    'p0_dif',        # MACD DIF
    'p0_dea',        # MACD DEA
    'p0_macd',       # MACD柱
    'p0_macd_cross'  # DIF金叉DEA
]

# P3-DKX类（3个）
p0_factors_p3 = [
    'p0_dkx',        # DKX线
    'p0_madkx',      # DKX的10周期MA
    'p0_dkx_cross'   # DKX金叉MADKX
]

# P4-sKDJ类（4个）
p0_factors_p4 = [
    'p0_skdj_k',     # sKDJ K值
    'p0_skdj_d',     # sKDJ D值
    'p0_skdj_j',     # sKDJ J值
    'p0_skdj_cross'  # K金叉D
]

# P5-AROON类（2个）
p0_factors_p5 = [
    'p0_aroon_up',   # AROON上线
    'p0_aroon_down'  # AROON下线
]

# P6-CCI类（4个）
p0_factors_p6 = [
    'p0_cci',        # CCI值
    'p0_cci_ma',     # CCI的MA
    'p0_cci_overbought',  # CCI>100
    'p0_cci_oversold'     # CCI<-100
]

# P7-ATR类（3个）
p0_factors_p7 = [
    'p0_atr',        # ATR值
    'p0_atr_ma',     # ATR的MA
    'p0_atr_ratio'   # ATR/价格比率
]

# P8-RSI类（3个）
p0_factors_p8 = [
    'p0_rsi',        # RSI值
    'p0_rsi_overbought',  # RSI>70
    'p0_rsi_oversold'     # RSI<30
]

# P9-STD类（3个）
p0_factors_p9 = [
    'p0_std',        # 标准差
    'p0_std_ma',     # 标准差的MA
    'p0_volatility'  # 波动率
]

# P10-做多信号组合（1个）
p0_factors_p10 = [
    'p0_long_signal_combo'  # DKX金叉 AND KDJ>80
]

# P11-做空信号组合（1个）
p0_factors_p11 = [
    'p0_short_signal_combo'  # DKX死叉 AND KDJ<20
]

# 总计34个P0因子
P0_FACTORS_ALL = (
    p0_factors_p1 + p0_factors_p2 + p0_factors_p3 +
    p0_factors_p4 + p0_factors_p5 + p0_factors_p6 +
    p0_factors_p7 + p0_factors_p8 + p0_factors_p9 +
    p0_factors_p10 + p0_factors_p11
)
```

**多周期扩展**:
```python
# 如果使用3个周期（1m, 5m, 15m），则P0因子总数 = 32 × 3 = 96个
P0_FACTORS_1M = [f + '_1m' for f in P0_FACTORS_ALL]
P0_FACTORS_5M = [f + '_5m' for f in P0_FACTORS_ALL]
P0_FACTORS_15M = [f + '_15m' for f in P0_FACTORS_ALL]

P0_FACTORS_MULTI = P0_FACTORS_1M + P0_FACTORS_5M + P0_FACTORS_15M
```

---

### 3. 阈值组合规则

**适用因子**: 具有阈值的因子（如KDJ K值、RSI、CCI等）

| 因子名称 | 阈值组合 | 含义 |
|---------|---------|------|
| **KDJ K值** | 70/30 | K>70做多，K<30做空 |
| | 80/20 | K>80做多，K<20做空 |
| | 90/10 | K>90做多，K<10做空 |
| **RSI** | 60/40 | RSI>60做多，RSI<40做空 |
| | 70/30 | RSI>70做多，RSI<30做空 |
| | 80/20 | RSI>80做多，RSI<20做空 |
| **CCI** | 100/-100 | CCI>100做多，CCI<-100做空 |
| | 150/-150 | CCI>150做多，CCI<-150做空 |
| | 200/-200 | CCI>200做多，CCI<-200做空 |

**阈值编码示例**:
```python
threshold_config = {
    'p0_skdj_k_1m': {
        'type': 'range',
        'options': [(70, 30), (80, 20), (90, 10)],
        'selected': (80, 20)  # 遗传算法随机选择
    },
    'p0_rsi_1m': {
        'type': 'range',
        'options': [(60, 40), (70, 30), (80, 20)],
        'selected': (70, 30)
    },
    'p0_dkx_cross_1m': {
        'type': 'binary',
        'options': [True, False],  # 金叉做多或死叉做空
        'selected': True
    }
}
```

---

## 🧬 染色体编码方式

### 1. 染色体结构

```python
class Chromosome:
    """
    染色体编码

    包含因子组合和阈值配置
    """
    def __init__(self):
        self.factors = []          # 因子列表
        self.thresholds = {}       # 阈值配置
        self.combination_count = 0 # 组合数（10/20/30）
        self.p0_count = 0          # P0因子数量
        self.fitness = 0.0         # 适应度

    def to_dict(self):
        """转换为字典格式"""
        return {
            'factors': self.factors,
            'thresholds': self.thresholds,
            'combination_count': self.combination_count,
            'p0_count': self.p0_count,
            'fitness': self.fitness
        }
```

### 2. 因子编码示例

**示例1：10个因子组合（6个P0 + 4个非P0）**

```python
chromosome_example = {
    'factors': [
        # P0因子（6个）
        {'name': 'p0_dkx_cross_1m', 'is_p0': True, 'period': '1m'},
        {'name': 'p0_skdj_k_5m', 'is_p0': True, 'period': '5m'},
        {'name': 'p0_macd_cross_1m', 'is_p0': True, 'period': '1m'},
        {'name': 'p0_rsi_15m', 'is_p0': True, 'period': '15m'},
        {'name': 'p0_long_signal_combo_1m', 'is_p0': True, 'period': '1m'},
        {'name': 'p0_cci_overbought_5m', 'is_p0': True, 'period': '5m'},

        # 非P0因子（4个）
        {'name': 'sma_5_1m', 'is_p0': False, 'period': '1m'},
        {'name': 'volume_ratio_5m', 'is_p0': False, 'period': '5m'},
        {'name': 'price_momentum_15m', 'is_p0': False, 'period': '15m'},
        {'name': 'volatility_1m', 'is_p0': False, 'period': '1m'}
    ],
    'thresholds': {
        'p0_skdj_k_5m': (80, 20),  # KDJ K值阈值
        'p0_rsi_15m': (70, 30),    # RSI阈值
        'p0_cci_overbought_5m': (100, -100)  # CCI阈值
    },
    'combination_count': 10,
    'p0_count': 6,
    'p0_ratio': 0.6
}
```

**示例2：20个因子组合（12个P0 + 8个非P0）**

```python
chromosome_example_20 = {
    'combination_count': 20,
    'p0_count': 12,
    'p0_ratio': 0.6,
    # ... 20个因子，12个P0 + 8个非P0
}
```

---

## 🔀 信号组合逻辑

### 1. 组合方式

遗传算法优化时，可以选择不同的信号组合方式：

**方式1：全部AND（保守）**
```python
def combine_all_and(factor_signals):
    """
    所有因子都满足才开仓

    优点：信号可靠性高
    缺点：开仓机会少
    """
    long_signal = np.ones(len(factor_signals[0]), dtype=bool)
    short_signal = np.ones(len(factor_signals[0]), dtype=bool)

    for factor_name, (long_sig, short_sig) in factor_signals.items():
        long_signal &= long_sig
        short_signal &= short_sig

    return long_signal, short_signal
```

**方式2：P0全部AND + 非P0任意OR（平衡）**
```python
def combine_p0_and_nonp0_or(p0_signals, nonp0_signals):
    """
    P0因子必须都满足，非P0因子至少满足一个

    优点：平衡可靠性和机会
    缺点：需要区分P0和非P0
    """
    # P0因子全部AND
    p0_long = np.ones(len(p0_signals[0][0]), dtype=bool)
    p0_short = np.ones(len(p0_signals[0][0]), dtype=bool)
    for long_sig, short_sig in p0_signals:
        p0_long &= long_sig
        p0_short &= short_sig

    # 非P0因子任意OR
    nonp0_long = np.zeros(len(nonp0_signals[0][0]), dtype=bool)
    nonp0_short = np.zeros(len(nonp0_signals[0][0]), dtype=bool)
    for long_sig, short_sig in nonp0_signals:
        nonp0_long |= long_sig
        nonp0_short |= short_sig

    # 最终信号
    long_signal = p0_long & nonp0_long
    short_signal = p0_short & nonp0_short

    return long_signal, short_signal
```

**方式3：投票机制（灵活）**
```python
def combine_voting(factor_signals, threshold=0.6):
    """
    投票机制：超过阈值比例的因子同意才开仓

    优点：灵活可调
    缺点：需要调参

    参数:
        threshold: 投票阈值（0.6表示60%的因子同意）
    """
    n_factors = len(factor_signals)
    vote_threshold = int(n_factors * threshold)

    # 统计每个时间点的投票数
    long_votes = np.zeros(len(factor_signals[0][0]), dtype=int)
    short_votes = np.zeros(len(factor_signals[0][0]), dtype=int)

    for long_sig, short_sig in factor_signals:
        long_votes += long_sig.astype(int)
        short_votes += short_sig.astype(int)

    # 超过阈值才开仓
    long_signal = long_votes >= vote_threshold
    short_signal = short_votes >= vote_threshold

    return long_signal, short_signal
```

**方式4：加权投票（高级）**
```python
def combine_weighted_voting(factor_signals, weights, threshold=0.6):
    """
    加权投票：P0因子权重更高

    参数:
        weights: 因子权重字典（P0因子权重1.5，非P0因子权重1.0）
    """
    total_weight = sum(weights.values())
    vote_threshold = total_weight * threshold

    long_weighted_votes = np.zeros(len(factor_signals[0][0]))
    short_weighted_votes = np.zeros(len(factor_signals[0][0]))

    for factor_name, (long_sig, short_sig) in factor_signals.items():
        weight = weights.get(factor_name, 1.0)
        long_weighted_votes += long_sig.astype(float) * weight
        short_weighted_votes += short_sig.astype(float) * weight

    long_signal = long_weighted_votes >= vote_threshold
    short_signal = short_weighted_votes >= vote_threshold

    return long_signal, short_signal
```

---

## ✅ 约束验证函数

### 1. P0占比验证

```python
def validate_p0_ratio(chromosome, required_ratio=0.6):
    """
    验证P0因子占比是否符合要求

    参数:
        chromosome: 染色体对象
        required_ratio: 要求的P0占比（默认60%）

    返回:
        bool: True表示符合要求
    """
    total_factors = len(chromosome['factors'])
    p0_factors = sum(1 for f in chromosome['factors'] if f['is_p0'])

    actual_ratio = p0_factors / total_factors

    # 允许±5%的误差
    tolerance = 0.05
    is_valid = abs(actual_ratio - required_ratio) <= tolerance

    if not is_valid:
        print(f"⚠️ P0占比不符合要求: {actual_ratio:.1%} (要求 {required_ratio:.1%})")

    return is_valid
```

### 2. 因子重复验证

```python
def validate_no_duplicate(chromosome):
    """
    验证因子是否重复

    返回:
        bool: True表示无重复
    """
    factor_names = [f['name'] for f in chromosome['factors']]
    unique_names = set(factor_names)

    if len(factor_names) != len(unique_names):
        duplicates = [name for name in factor_names if factor_names.count(name) > 1]
        print(f"⚠️ 发现重复因子: {set(duplicates)}")
        return False

    return True
```

### 3. 阈值范围验证

```python
def validate_threshold_range(chromosome, threshold_config):
    """
    验证阈值是否在预定义范围内

    参数:
        threshold_config: 阈值配置字典

    返回:
        bool: True表示所有阈值合法
    """
    for factor_name, threshold in chromosome['thresholds'].items():
        if factor_name not in threshold_config:
            print(f"⚠️ 未定义的因子阈值: {factor_name}")
            return False

        valid_options = threshold_config[factor_name]['options']
        if threshold not in valid_options:
            print(f"⚠️ 阈值不在预定义范围: {factor_name} = {threshold}")
            return False

    return True
```

### 4. 完整验证

```python
def validate_chromosome(chromosome, config):
    """
    完整验证染色体是否合法

    参数:
        chromosome: 染色体对象
        config: 配置字典（包含P0列表、阈值配置等）

    返回:
        bool: True表示染色体合法
        list: 错误信息列表
    """
    errors = []

    # 验证P0占比
    if not validate_p0_ratio(chromosome, config['p0_ratio']):
        errors.append("P0占比不符合要求")

    # 验证因子不重复
    if not validate_no_duplicate(chromosome):
        errors.append("存在重复因子")

    # 验证阈值范围
    if not validate_threshold_range(chromosome, config['threshold_config']):
        errors.append("阈值超出预定义范围")

    # 验证因子存在性
    for factor in chromosome['factors']:
        if factor['is_p0'] and factor['name'] not in config['p0_factors']:
            errors.append(f"P0因子不存在: {factor['name']}")
        elif not factor['is_p0'] and factor['name'] not in config['all_factors']:
            errors.append(f"非P0因子不存在: {factor['name']}")

    is_valid = len(errors) == 0

    if not is_valid:
        print("❌ 染色体验证失败:")
        for error in errors:
            print(f"  - {error}")

    return is_valid, errors
```

---

## 🔧 随机组合算法

### 1. 初始化种群

```python
import random
import numpy as np

def initialize_population(config, population_size=20000):
    """
    初始化种群

    参数:
        config: 配置字典
            - p0_factors: P0因子列表
            - nonp0_factors: 非P0因子列表
            - combination_count: 组合数（10/20/30）
            - p0_count: P0因子数量
            - threshold_config: 阈值配置
        population_size: 种群大小（默认2万）

    返回:
        list: 种群列表
    """
    population = []

    for _ in range(population_size):
        # 随机选择P0因子
        p0_selected = random.sample(
            config['p0_factors'],
            config['p0_count']
        )

        # 随机选择非P0因子
        nonp0_count = config['combination_count'] - config['p0_count']
        nonp0_selected = random.sample(
            config['nonp0_factors'],
            nonp0_count
        )

        # 构建染色体
        chromosome = {
            'factors': [],
            'thresholds': {},
            'combination_count': config['combination_count'],
            'p0_count': config['p0_count']
        }

        # 添加P0因子
        for factor_name in p0_selected:
            chromosome['factors'].append({
                'name': factor_name,
                'is_p0': True,
                'period': extract_period(factor_name)
            })

            # 随机选择阈值（如果有）
            if factor_name in config['threshold_config']:
                options = config['threshold_config'][factor_name]['options']
                chromosome['thresholds'][factor_name] = random.choice(options)

        # 添加非P0因子
        for factor_name in nonp0_selected:
            chromosome['factors'].append({
                'name': factor_name,
                'is_p0': False,
                'period': extract_period(factor_name)
            })

        # 验证染色体
        is_valid, _ = validate_chromosome(chromosome, config)
        if is_valid:
            population.append(chromosome)
        else:
            # 如果验证失败，重新生成
            population.append(initialize_population(config, 1)[0])

    return population

def extract_period(factor_name):
    """从因子名称提取周期"""
    if '_1m' in factor_name:
        return '1m'
    elif '_5m' in factor_name:
        return '5m'
    elif '_15m' in factor_name:
        return '15m'
    elif '_30m' in factor_name:
        return '30m'
    elif '_1h' in factor_name:
        return '1h'
    else:
        return '1m'  # 默认
```

---

## 📚 配置示例

### 完整配置文件

```python
# genetic_config.py

# 因子池配置（引用自594_factors_verification.md）
from factor_verification import P0_FACTORS_ALL, get_all_factors_594

# P0因子（多周期）
P0_FACTORS_1M = [f + '_1m' for f in P0_FACTORS_ALL]
P0_FACTORS_5M = [f + '_5m' for f in P0_FACTORS_ALL]
P0_FACTORS_15M = [f + '_15m' for f in P0_FACTORS_ALL]
P0_FACTORS = P0_FACTORS_1M + P0_FACTORS_5M + P0_FACTORS_15M  # 96个

# 所有因子（多周期）
ALL_FACTORS_594 = get_all_factors_594()  # 594列因子
ALL_FACTORS_1M = [f + '_1m' for f in ALL_FACTORS_594]
ALL_FACTORS_5M = [f + '_5m' for f in ALL_FACTORS_594]
ALL_FACTORS_15M = [f + '_15m' for f in ALL_FACTORS_594]
ALL_FACTORS = ALL_FACTORS_1M + ALL_FACTORS_5M + ALL_FACTORS_15M  # 1782列

# 非P0因子
NONP0_FACTORS = [f for f in ALL_FACTORS if f not in P0_FACTORS]

# 阈值配置
THRESHOLD_CONFIG = {
    'p0_skdj_k_1m': {
        'type': 'range',
        'options': [(70, 30), (80, 20), (90, 10)]
    },
    'p0_skdj_k_5m': {
        'type': 'range',
        'options': [(70, 30), (80, 20), (90, 10)]
    },
    'p0_skdj_k_15m': {
        'type': 'range',
        'options': [(70, 30), (80, 20), (90, 10)]
    },
    'p0_rsi_1m': {
        'type': 'range',
        'options': [(60, 40), (70, 30), (80, 20)]
    },
    'p0_rsi_5m': {
        'type': 'range',
        'options': [(60, 40), (70, 30), (80, 20)]
    },
    'p0_rsi_15m': {
        'type': 'range',
        'options': [(60, 40), (70, 30), (80, 20)]
    },
    'p0_cci_1m': {
        'type': 'range',
        'options': [(100, -100), (150, -150), (200, -200)]
    },
    'p0_cci_5m': {
        'type': 'range',
        'options': [(100, -100), (150, -150), (200, -200)]
    },
    'p0_cci_15m': {
        'type': 'range',
        'options': [(100, -100), (150, -150), (200, -200)]
    }
}

# 组合数配置
COMBINATION_CONFIGS = {
    'quick': {
        'combination_count': 10,
        'p0_count': 6,
        'p0_ratio': 0.6
    },
    'standard': {
        'combination_count': 20,
        'p0_count': 12,
        'p0_ratio': 0.6
    },
    'deep': {
        'combination_count': 30,
        'p0_count': 18,
        'p0_ratio': 0.6
    }
}

# 遗传算法配置
GENETIC_CONFIG = {
    'population_size': 20000,  # 种群大小
    'generations': 10,         # 迭代代数
    'mutation_rate': 0.1,      # 变异率
    'crossover_rate': 0.8,     # 交叉率
    'elitism_count': 5,        # 精英保留数量
    'selection_method': 'tournament',  # 选择方法
    'tournament_size': 3       # 锦标赛大小
}

# 完整配置
CONFIG = {
    'p0_factors': P0_FACTORS,
    'nonp0_factors': NONP0_FACTORS,
    'all_factors': ALL_FACTORS,
    'threshold_config': THRESHOLD_CONFIG,
    **COMBINATION_CONFIGS['standard'],  # 默认使用标准配置
    **GENETIC_CONFIG
}
```

---

## 🔗 相关文档

1. **2-core-rules/594_factors_verification.md** ⭐
   - P0因子定义和验证
   - `calculate_p0_priority_factors()` 函数

2. **4-guides/factor-computation-optimization.md** ⭐
   - 多周期因子计算
   - 三层因子架构

3. **2-core-rules/fitness-evaluation-rules.md**
   - 适应度评估规则
   - 训练期和验证期评估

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
