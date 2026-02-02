# P0因子快速参考指南

**版本**: v2.0.1 (2026-02-02)


**版本**: v2.0
**更新**: 2026-01-31

---

## 🚀 5分钟快速开始

### 1. 基础使用（单周期228列）

```python
import sys
sys.path.insert(0, '/path/to/numba-256cores')

from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd

# 准备数据
df = pd.read_csv('your_data.csv')  # 必须包含: datetime, open, high, low, close, volume

# 计算因子
factors = calculate_all_factors_3layer(
    df,
    n_jobs=1,            # CPU核心数（本地用1，服务器用256）
    multiperiod=False,   # 单周期
    warmup_periods=100   # 预热期
)

print(f"输出: {len(factors)}行 × {len(factors.columns)}列")  # 输出: xxx行 × 230列
```

### 2. 多周期使用（690列）

```python
# 多周期计算（1m/5m/15m）
factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,          # 服务器256核
    multiperiod=True,    # 多周期
    warmup_periods=100
)

print(f"输出: {len(factors)}行 × {len(factors.columns)}列")  # 输出: xxx行 × 690列
```

### 3. 提取P0因子

```python
# 提取所有P0因子
p0_cols = [c for c in factors.columns if c.startswith('p')]
p0_factors = factors[p0_cols]

print(f"P0因子数: {len(p0_cols)}")  # 33（单周期）或 99（多周期）
```

### 4. 使用Top 10因子

```python
# Top 10高效因子
top10 = [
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

top10_df = factors[top10]
```

---

## 📊 Top 10 P0因子速查

| 排名 | 因子 | IC | 类别 | 周期 | 用法 |
|------|------|-----|------|------|------|
| 1 | p5_kdj_death_cross_high_1m | 0.0924 | P5 | 1m | 高位死叉，做空 |
| 2 | p5_kdj_death_cross_1m | 0.0735 | P5 | 1m | 死叉信号，做空 |
| 3 | p5_kdj_golden_cross_15m | 0.0436 | P5 | 15m | 金叉信号，做多 |
| 4 | p8_bullish_consensus_5m | 0.0402 | P8 | 5m | 多头共振，做多 |
| 5 | p8_signal_strength_5m | 0.0392 | P8 | 5m | 信号强度 |
| 6 | p2_macd_divergence_high_1m | 0.0390 | P2 | 1m | 高位背离，警惕反转 |
| 7 | p4_skdj_k_oversold_1m | 0.0386 | P4 | 1m | K超卖，反弹 |
| 8 | p8_bearish_consensus_1m | 0.0378 | P8 | 1m | 空头共振，做空 |
| 9 | p5_kdj_golden_cross_5m | 0.0370 | P5 | 5m | 金叉信号，做多 |
| 10 | p6_cci_extreme_high_5m | 0.0264 | P6 | 5m | CCI极高，回调 |

---

## 🎯 推荐策略

### 策略1: Top 2超强信号（IC>0.07）

```python
# 高位死叉做空
short_signal = (
    factors['p5_kdj_death_cross_high_1m'] * 0.0924 +
    factors['p5_kdj_death_cross_1m'] * 0.0735
) / (0.0924 + 0.0735)

position = -1 if short_signal > 0.5 else 0  # 做空
```

### 策略2: P5+P8组合（多周期）

```python
# 1m: P5死叉
p5_1m = factors['p5_kdj_death_cross_high_1m']

# 5m: P8共振
p8_5m = factors['p8_bullish_consensus_5m']

# 组合
signal = (p5_1m * 0.6 + p8_5m * 0.4)  # 加权
```

### 策略3: 三周期确认

```python
# 同一因子，三周期确认
confirm_1m = factors['p5_kdj_death_cross_high_1m']
confirm_5m = factors['p5_kdj_death_cross_high_5m']
confirm_15m = factors['p5_kdj_death_cross_high_15m']

# 三周期一致才开仓
strong_signal = (confirm_1m & confirm_5m & confirm_15m)
```

---

## ⚙️ 常用配置

### CPU核心数

```python
import os

n_jobs = 1              # 本地开发
n_jobs = 256            # 服务器256核
n_jobs = os.cpu_count() # 自动检测
```

### 预热期

```python
warmup_periods = 50   # 快速测试
warmup_periods = 100  # 标准（推荐）
warmup_periods = 200  # 充分预热
```

---

## 📂 路径速查

**本地**:
- 代码: `C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores`
- 输出: `C:/Users/Administrator/.claude/skills/cta-quant/swarm_output`

**服务器**:
- 代码: `/home/mingrui/research/cta-quant/5-templates/numba-256cores`
- 输出: `/home/mingrui/research/cta-quant/swarm_output`

---

## 🔍 常见问题

### Q: 配置文件未找到？
```python
# 切换到代码目录
import os
os.chdir('/path/to/numba-256cores')
```

### Q: 列数不对？
```python
# 检查配置
import json
with open('factor_config.json') as f:
    print(json.load(f)['metadata']['total_factors'])
```

### Q: NaN太多？
```python
# 增加预热期
factors = calculate_all_factors_3layer(df, warmup_periods=200)
```

### Q: 计算太慢？
```python
# 增加并行度
import os
factors = calculate_all_factors_3layer(df, n_jobs=os.cpu_count())
```

---

## 📊 性能基准

| 环境 | 核心 | 数据量 | 单周期(230列) | 多周期(690列) |
|------|------|--------|--------------|--------------|
| 本地 | 4 | 500 | ~48秒 | ~48秒 |
| 服务器 | 256 | 15,000 | **8.5秒** | **12.1秒** |
| 服务器 | 256 | 50,000 | ~23秒 | ~35秒 |

---

## 📊 回测验证

### 推荐脚本

**run_backtest_vectorized_detailed_v2.py** ✅推荐
- 功能: 向量化回测（完全符合VnPy逻辑）
- 性能: 0.02秒完成6,560个bar
- 速度: 比VnPy事件驱动快**14.5倍**
- 验证: ✅ 100%一致性通过

**run_backtest_vnpy_eventdriven_detailed.py**
- 功能: VnPy风格事件驱动回测
- 性能: 0.29秒完成6,560个bar
- 用途: VnPy实盘策略开发参考

### 快速开始

```bash
cd C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores

# 1. 生成信号（示例）
python generate_backtest_signals.py

# 2. 运行回测（推荐向量化）
python run_backtest_vectorized_detailed_v2.py

# 3. 验证一致性（可选）
python compare_vnpy_vs_vectorized.py
```

### 一致性验证结果

| 指标 | VnPy事件驱动 | 向量化回测 | 差异 |
|------|-------------|----------|------|
| 最终净值 | 47,679.25元 | 47,679.25元 | **0.00** |
| 总盈亏 | -2,207.10元 | -2,207.10元 | **0.00** |
| 交易次数 | 31笔 | 31笔 | **0** |
| 胜率 | 16.13% | 16.13% | **0.00%** |
| 执行时间 | 0.29秒 | 0.02秒 | **14.5x** |

**验证报告**: [BACKTEST_CONSISTENCY_REPORT.md](5-templates/numba-256cores/BACKTEST_CONSISTENCY_REPORT.md)

### Pending Signal机制

**核心逻辑**:
```python
# Bar N: 出现信号
if signal != 0:
    pending_signal = signal  # 记录信号，不执行

# Bar N+1: 执行pending信号
if pending_signal != 0:
    entry_price = df['open'].iloc[i] + slippage  # 使用下一bar开盘价
    position = pending_signal
    pending_signal = 0  # 清空
```

**为什么需要**:
- 避免未来函数（look-ahead bias）
- 符合实际交易执行逻辑
- 信号在当前bar，执行在下一bar

**价格计算**:
- 开多: `next_open + slippage`
- 平多: `next_open - slippage`
- 开空: `next_open - slippage`
- 平空: `next_open + slippage`

---

## 🎯 回测最佳实践

### 完整回测流程

```python
import sys
sys.path.insert(0, 'C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')

from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd

# 1. 加载数据
df = pd.read_csv('your_data.csv')  # datetime, open, high, low, close, volume

# 2. 计算因子（多周期684列）
factors = calculate_all_factors_3layer(df, n_jobs=1, multiperiod=True, warmup_periods=100)

# 3. 提取P0因子
p0 = factors[[c for c in factors.columns if c.startswith('p')]]

# 4. 生成信号（示例：使用Top 1因子做空）
signal = (p0['p5_kdj_death_cross_high_1m'] > 0.5).astype(int) * (-1)  # 做空信号

# 5. 保存信号和价格到CSV
backtest_df = pd.DataFrame({
    'datetime': df['datetime'],
    'open': df['open'],
    'high': df['high'],
    'low': df['low'],
    'close': df['close'],
    'volume': df['volume'],
    'signal': signal
})
backtest_df.to_csv('BACKTEST_SIGNALS.csv', index=False)

# 6. 运行回测（推荐向量化）
# 执行: python run_backtest_vectorized_detailed_v2.py
```

### 关键参数

| 参数 | 值 | 说明 |
|------|-----|------|
| 初始资金 | 50,000元 | capital参数 |
| 合约乘数 | 20 | multiplier参数 |
| 手续费率 | 0.0002 | commission参数 |
| 滑点 | 2元 | slippage参数 |

---

**更新**: 2026-02-02 | **版本**: v2.2 | **状态**: ✅ 生产就绪 (回测框架已验证)
