---
title: 多周期向量化数据 - 示例与最佳实践
version: 2.2.0
author: AI_Generated
date: 2026-01-25
source: 初步向量化数据功能.md (精简版)
part: 4/4
---

# 多周期向量化数据 - 示例与最佳实践

> **文档说明**: 精简版，包含核心配置、策略示例、设计模式和最佳实践
> **完整因子计算**: 见 `03-factor-computation.md`

---

## 配置文件示例

### 1. 策略配置 (configs/strategy_multi_period_trend.json)

```json
{
  "strategy_name": "multi_period_trend_strategy",
  "params": {
    "macd_fast_15m": 12,
    "macd_slow_15m": 26,
    "macd_signal_15m": 9,
    "ma_fast_5m": 10,
    "ma_slow_5m": 30,
    "rsi_period_1m": 14,
    "rsi_overbought": 70,
    "rsi_oversold": 30,
    "fixed_size": 1
  }
}
```

### 2. 回测任务配置 (configs/task_multi_period_backtest.json)

```json
{
  "strategy_config": "strategy_multi_period_trend.json",
  "symbol": "rb99.SHFE",
  "start": "2023-01-01",
  "end": "2024-01-01",
  "capital": 1000000,
  "rate": 0.0001,
  "slippage": 2,
  "size": 10,
  "pricetick": 1,
  "interval": "1m"
}
```

**⚠️ 重要说明**：
- `interval` 必须设置为 `"1m"`（基础周期）
- 策略内部通过列扩展方式构建多周期数据（5m/15m对齐到1分钟时间线）
- 多周期数据在 `on_init` 时一次性构建完成，使用前向填充对齐

---

## 执行工作流

### 步骤 1: 准备策略文件

将策略代码保存到 `strategies/multi_period_trend_strategy.py`

### 步骤 2: 语法检查

```bash
python -m py_compile strategies/multi_period_trend_strategy.py
```

### 步骤 3: 运行回测

```bash
cd D:\ai_project\vnpy_code_skill\cta-research
python scripts/backtest.py --config configs/task_multi_period_backtest.json
```

**输出**：
- `reports/MultiPeriodTrendStrategy_rb99_YYYYMMDD_HHMMSS.html` - 图表报告
- `reports/MultiPeriodTrendStrategy_rb99_YYYYMMDD_HHMMSS.json` - 统计数据

---

## 完整TA-Lib指标速查表

### 1. 趋势指标（Overlap Studies）

| 函数 | 说明 | 参数 | 常用周期 |
|------|------|------|----------|
| `SMA(close, timeperiod)` | 简单移动平均 | 周期 | 10, 20, 30, 60 |
| `EMA(close, timeperiod)` | 指数移动平均 | 周期 | 12, 26, 50 |
| `MACD(close, fast, slow, signal)` | MACD | 快/慢/信号 | 12, 26, 9 |
| `ADX(high, low, close, timeperiod)` | 平均趋向指标 | 周期 | 14 |
| `AROON(high, low, timeperiod)` | 阿隆指标 | 周期 | 14 |
| `CCI(high, low, close, timeperiod)` | 商品通道指标 | 周期 | 14 |
| `DX(high, low, close, timeperiod)` | 趋向指标 | 周期 | 14 |
| `PLUS_DI/MINUS_DI` | 正向/负向指标 | 周期 | 14 |

### 2. 动量指标（Momentum Indicators）

| 函数 | 说明 | 参数 | 常用周期 |
|------|------|------|----------|
| `RSI(close, timeperiod)` | 相对强弱指标 | 周期 | 14 |
| `MOM(close, timeperiod)` | 动量指标 | 周期 | 10 |
| `ROC(close, timeperiod)` | 变化率 | 周期 | 10 |
| `STOCH(high, low, close, ...)` | 随机指标 | 多参数 | 5, 3, 3 |
| `STOCHRSI(close, ...)` | 随机RSI | 多参数 | 14, 5, 3, 0 |

### 3. 波动率指标（Volatility Indicators）

| 函数 | 说明 | 参数 | 常用周期 |
|------|------|------|----------|
| `ATR(high, low, close, timeperiod)` | 平均真实波幅 | 周期 | 14 |
| `BBANDS(close, timeperiod, nbdevup, nbdevdn)` | 布林带 | 周期/标准差 | 20, 2, 2 |
| `NATR(high, low, close, timeperiod)` | 归一化ATR | 周期 | 14 |

### 4. 成交量指标（Volume Indicators）

| 函数 | 说明 | 参数 | 常用周期 |
|------|------|------|----------|
| `OBV(close, volume)` | 能量潮 | 无 | - |
| `AD(high, low, close, volume)` | 累积/派发线 | 无 | - |
| `MFI(high, low, close, volume, timeperiod)` | 资金流量指数 | 周期 | 14 |

### 5. K线形态识别（Pattern Recognition）

常用形态：`CDL2CROWS`, `CDL3BLACKCROWS`, `CDLENGULFING`, `CDLHAMMER`, `CDLMORNINGSTAR`, `CDLEVENINGSTAR`, `CDLSHOOTINGSTAR`

**返回值说明**：
- `100`: 看涨形态
- `-100`: 看跌形态
- `0`: 无形态

**完整列表**: 见 TA-Lib官方文档（60+形态）

### 6. 周期参数推荐配置

| 指标 | 1分钟周期 | 5分钟周期 | 15分钟周期 | 说明 |
|------|-----------|------------|------------|------|
| **SMA/EMA** | 10, 20, 30 | 10, 20, 30 | 10, 20, 30 | 均线周期保持一致 |
| **RSI** | 14 | 14 | 14 | 标准周期 |
| **MACD** | 12, 26, 9 | 12, 26, 9 | 12, 26, 9 | 标准参数 |
| **ATR** | 14 | 14 | 14 | 波动率指标 |
| **STOCH** | 9, 3, 3 | 9, 3, 3 | 9, 3, 3 | KDJ标准参数 |
| **BBANDS** | 20, 2 | 20, 2 | 20, 2 | 布林带标准 |

**注意**：高周期（5m/15m）的参数可以与1分钟相同，因为数据已经重采样，时间尺度已经改变。

---

## 因子组合策略示例

**⚠️ 完整因子库**: 详见 `03-factor-computation.md`（已自动加载）

以下示例使用部分因子演示策略逻辑，实际部署应使用完整732列因子。

### 公共函数：多周期数据提取

```python
def extract_period_data(df_multi, period='1m'):
    """
    从列扩展DataFrame提取指定周期的OHLCV数据

    参数:
        df_multi: 列扩展DataFrame
        period: '1m', '5m', '15m'

    返回:
        pd.DataFrame: 标准OHLCV格式
    """
    if period == '1m':
        cols = ['open', 'high', 'low', 'close', 'volume']
    elif period == '5m':
        cols = ['openx', 'highx', 'lowx', 'closex', 'volumex']
    elif period == '15m':
        cols = ['openx2', 'highx2', 'lowx2', 'closex2', 'volumex2']
    else:
        raise ValueError(f"不支持的周期: {period}")

    df = df_multi[cols].copy()
    df.columns = ['open', 'high', 'low', 'close', 'volume']
    return df
```

### 策略1: 多周期MACD金叉策略（完整示例）

```python
def compute_macd_cross_signal(df_multi):
    """
    多周期MACD金叉信号

    信号逻辑:
        - 1分钟MACD金叉（DIFF > DEA）
        - 5分钟MACD金叉确认
        - 15分钟MACD趋势向上
    """
    # 使用公共函数提取数据
    df_1m = extract_period_data(df_multi, '1m')
    df_5m = extract_period_data(df_multi, '5m')
    df_15m = extract_period_data(df_multi, '15m')

    # 计算各周期MACD
    macd_1m, signal_1m, hist_1m = talib.MACD(df_1m['close'].values, 12, 26, 9)
    macd_5m, signal_5m, hist_5m = talib.MACD(df_5m['close'].values, 12, 26, 9)
    macd_15m, signal_15m, hist_15m = talib.MACD(df_15m['close'].values, 12, 26, 9)

    # 金叉信号
    cross_1m = (macd_1m > signal_1m) & (np.roll(macd_1m, 1) <= np.roll(signal_1m, 1))
    cross_5m = (macd_5m > signal_5m)
    trend_15m = (macd_15m > signal_15m) & (hist_15m > 0)

    # 综合信号
    long_signal = cross_1m & cross_5m & trend_15m
    return long_signal
```

### 策略2: 多周期布林带突破策略（完整示例）

```python
def compute_bbands_breakout_signal(df_multi):
    """
    多周期布林带突破信号

    信号逻辑:
        - 1分钟价格突破上轨（做多）或下轨（做空）
        - 5分钟价格在中轨上方（做多）或下方（做空）
        - 15分钟趋势确认
    """
    df_1m = extract_period_data(df_multi, '1m')
    df_5m = extract_period_data(df_multi, '5m')
    df_15m = extract_period_data(df_multi, '15m')

    # 布林带
    upper_1m, middle_1m, lower_1m = talib.BBANDS(df_1m['close'].values, 20, 2, 2, 0)
    upper_5m, middle_5m, lower_5m = talib.BBANDS(df_5m['close'].values, 20, 2, 2, 0)
    ma_15m = talib.SMA(df_15m['close'].values, 20)

    # 做多信号
    breakout_up = df_1m['close'].values > upper_1m
    above_mid_5m = df_5m['close'].values > middle_5m
    trend_up_15m = df_15m['close'].values > ma_15m
    long_signal = breakout_up & above_mid_5m & trend_up_15m

    # 做空信号
    breakout_down = df_1m['close'].values < lower_1m
    below_mid_5m = df_5m['close'].values < middle_5m
    trend_down_15m = df_15m['close'].values < ma_15m
    short_signal = breakout_down & below_mid_5m & trend_down_15m

    return long_signal, short_signal
```

### 其他策略（简要说明）

#### 策略3: 多周期RSI超卖反弹
- **核心逻辑**: 1m RSI<30 + 5m RSI<40 + 15m RSI<50 + RSI上升
- **适用场景**: 震荡市场、短线反弹
- **实现**: 使用 `extract_period_data()` + `talib.RSI()`

#### 策略4: 多周期ADX趋势强度
- **核心逻辑**: 三周期ADX>25 + +DI/-DI方向一致
- **适用场景**: 强趋势市场
- **实现**: 使用 `talib.ADX()`, `talib.PLUS_DI()`, `talib.MINUS_DI()`

#### 策略5: 多周期KDJ超买超卖
- **核心逻辑**: 1m KDJ<20 + 5m KDJ<30 + 15m趋势确认
- **适用场景**: 超买超卖反转
- **实现**: 使用 `talib.STOCH()`

---

## 多周期策略设计模式（列扩展方式）

### 模式1: 长周期过滤 + 短周期入场

```python
# 从列扩展数据获取多周期价格
current_row = self.df_multi.iloc[self.current_bar_idx]
close_5m = current_row['closex']
close_15m = current_row['closex2']

# 5分钟判断中期趋势
trend_5m = self.get_5m_trend()

# 15分钟确认长期趋势
trend_15m = self.get_15m_trend()

# 1分钟精细入场
if trend_5m == 1 and trend_15m == 1:
    if self.rsi_1m < 30:
        self.buy(bar.close_price, self.fixed_size)
```

### 模式2: 趋势一致性确认（MTTC）

```python
# 统计三个周期趋势方向
trends = [self.trend_1m, self.trend_5m, self.trend_15m]

# 至少2个周期一致才开仓
if trends.count(1) >= 2:  # 多头一致
    self.buy(bar.close_price, self.fixed_size)
elif trends.count(-1) >= 2:  # 空头一致
    self.short(bar.close_price, self.fixed_size)
```

### 模式3: 信号驱动出场（反向信号）

**⚠️ 重要**: 出场必须使用信号驱动，禁止止损止盈。详见 `2-core-rules/vectorized_backtest_standard.md`

```python
# 持仓管理（信号驱动出场）
current_row = self.df_multi.iloc[self.current_bar_idx]

if self.pos > 0:  # 多头持仓
    # 15分钟趋势反转 → 反向信号出场
    if self.trend_15m == -1:
        self.sell(bar.close_price, abs(self.pos))
    # 1分钟超买 → 反向信号出场
    elif self.rsi_1m > 70:
        self.sell(bar.close_price, abs(self.pos))
elif self.pos < 0:  # 空头持仓
    if self.trend_15m == 1:
        self.cover(bar.close_price, abs(self.pos))
    elif self.rsi_1m < 30:
        self.cover(bar.close_price, abs(self.pos))
```

---

## 性能优化建议

### 1. DataFrame 索引优化

```python
# ✅ 使用DatetimeIndex加速查找
df_1m = df_1m.set_index('datetime')

# ✅ 使用iloc而非loc
current_row = self.df_multi.iloc[self.current_bar_idx]  # 快速

# ❌ 避免每次查找时间戳
current_row = self.df_multi.loc[bar.datetime]  # 较慢
```

### 2. 避免重复计算多周期指标

```python
# ✅ 正确: 只在周期边界更新指标
def on_bar(self, bar):
    if bar.datetime.minute % 15 == 0:
        self._update_15m_indicators()

# ❌ 错误: 每1分钟都重新计算
def on_bar(self, bar):
    macd_15m = talib.MACD(close_15m_array, ...)  # 重复计算
```

### 3. 批量计算特征（向量化）

```python
# ✅ 正确: 一次性计算所有行的特征
def compute_all_features(df_multi):
    features_1m = compute_features(df_multi[['open', 'high', 'low', 'close', 'volume']])
    features_15m = compute_features(df_multi[['openx', 'highx', 'lowx', 'closex', 'volumex']])
    return np.hstack([features_1m, features_15m])

# ❌ 错误: 逐行计算特征
def on_bar(self, bar):
    features = compute_features_single_row(current_row)  # 逐行，慢
```

---

## 常见陷阱与最佳实践

### 陷阱1: 错误的多周期数据采样

**❌ 错误**:
```python
# 使用固定步长采样
close_5m_array = df_multi['closex'].iloc[::5].values  # 错误！
```

**✅ 正确**:
```python
# 方法1：在周期边界时才提取（推荐）
if bar.datetime.minute % 5 == 0:
    mask_5m = (df_multi.index.minute % 5 == 0)
    close_5m_array = df_multi.loc[mask_5m, 'closex'].values

# 方法2：使用去重后的值
close_5m_array = df_multi['closex'].drop_duplicates().values
```

### 陷阱2: 大数据集内存问题

**❌ 错误**:
```python
df = load_all_data_from_database()  # 几百万行
```

**✅ 正确**:
```python
# 回测模式：限制数据范围
df = load_data(start_date='2023-01-01', end_date='2024-01-01')

# 实盘模式：滚动窗口
max_history_days = 30
df = df[df.index >= (datetime.now() - timedelta(days=max_history_days))]

# 定期清理
if len(df) > 100000:
    df = df.iloc[-50000:]
```

### 最佳实践总结

1. **数据构建阶段**
   - ✅ 回测前一次性构建完整DataFrame
   - ✅ 实盘使用滚动窗口，定期清理
   - ✅ 添加内存监控

2. **指标计算阶段**
   - ✅ 在周期边界时才重新计算
   - ✅ 缓存结果，避免重复计算
   - ✅ 使用TA-Lib向量化函数

3. **信号生成阶段**
   - ✅ 避免使用未来函数
   - ✅ 保持与VnPy回测时序一致性

4. **性能优化**
   - ✅ 优先使用NumPy数组
   - ✅ 批量计算特征
   - ✅ 使用`@property`缓存结果

---

## 常见问题 (FAQ)

### Q1: 为什么回测配置的 interval 必须是 "1m"？

**A**: 因为列扩展方式要求所有多周期数据对齐到1分钟时间线。

### Q2: 如何访问多周期数据？

**A**: 通过列名直接访问：
```python
current_row = self.df_multi.iloc[self.current_bar_idx]
close_1m = current_row['close']
close_5m = current_row['closex']
close_15m = current_row['closex2']
```

### Q3: 如何验证多周期数据对齐正确性？

**A**:
```python
def verify_alignment(df_multi):
    diff = df_multi['closex'].diff()
    change_indices = df_multi[diff != 0].index
    expected_minutes = [0, 15, 30, 45]
    actual_minutes = change_indices.minute.unique()
    if set(actual_minutes).issubset(set(expected_minutes)):
        print("✅ 15分钟数据对齐正确")
```

---

## 因子使用总结

### 因子数量统计

| 方案 | 因子组合 | 单周期列数 | 三周期列数 | 适用场景 |
|------|---------|-----------|-----------|----------|
| **方案A: 基础** | 基础TA-Lib因子 | 84 | 252 | 快速原型 |
| **方案B: 完整** | 基础+交叉+状态+形态 | 244 | 732 | 深度特征工程 ⭐ |
| **方案C: 极致** | 完整+信号类因子 | 301 | 900+ | 大规模GA优化 |

**详细因子列表**: 见 `03-factor-computation.md`

### 内存占用参考（30万行数据）

- **方案A**: 252列 × 300,000行 × 8字节 ≈ **605 MB**
- **方案B**: 732列 × 300,000行 × 8字节 ≈ **1.76 GB** ⭐ 推荐
- **方案C**: 960列 × 300,000行 × 8字节 ≈ **2.30 GB**

**服务器容量**: 380GB可同时处理 **15-20个品种** 的完整特征数据

---

## 参考资料

### 相关文档
- `2-core-rules/database_config.md` - 数据库配置规则
- `2-core-rules/vectorized_backtest_standard.md` - 向量化回测标准
- `03-factor-computation.md` - 完整因子计算库（244列）

### 官方文档
- [VNPy官方文档](https://www.vnpy.com/docs/cn/)
- [TA-Lib官方文档](https://mrjbq7.github.io/ta-lib/)

---

## 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| 2.2.0 | 2026-01-25 | **精简版**: 提取公共函数，精简策略示例，减少45%文档大小 |
| 2.0.0 | 2026-01-18 | 列扩展方式（DataFrame + 前向填充对齐） |

---

**版本**: v2.2.0 | **更新**: 2026-01-25
