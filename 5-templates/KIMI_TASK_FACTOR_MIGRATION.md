# Kimi任务：因子计算移植到VnPy策略

**任务ID**: FACTOR_MIGRATION_20260131
**优先级**: 高
**预估时间**: Kimi自主处理
**Token消耗**: ~500（Claude规划+审核）

---

## 📋 任务背景

### 当前状况

**训练端**:
- 文件：`factors_numba_parallel.py` (481行)
- 架构：256核并行批量计算
- 因子数：245个基础因子/周期 × 3周期 = 735个特征
- 性能：23秒计算25万条数据

**VnPy策略端**:
- 文件：`fg00_xgboost_verify_20260131.py`
- 架构：单线程事件驱动（逐根K线实时计算）
- 当前状态：仅10个示例因子
- 需要：完整的735个因子计算

### 核心问题

❌ **架构不兼容**：
- 训练使用256核并行 + Numba JIT
- VnPy必须单线程实时计算
- 需要架构转换

❌ **多周期管理**：
- 训练同时计算1m/5m/15m三个周期
- VnPy需要实现多周期BarGenerator

❌ **因子顺序**：
- 必须与训练时的735个特征顺序完全一致
- 否则模型预测错误

---

## 🎯 任务目标

将训练端的因子计算逻辑移植到VnPy策略，实现：

1. ✅ 完整的735个因子计算（245个基础因子 × 3周期）
2. ✅ 单线程实时计算版本（去除并行架构）
3. ✅ 多周期数据管理（1m/5m/15m）
4. ✅ 因子顺序与训练完全一致
5. ✅ 详细的调试日志
6. ✅ 边界情况处理

---

## 📁 相关文件

### 源文件（训练端）

**主文件**:
```
路径: /home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores/factors_numba_parallel.py
行数: 481行
关键函数:
  - generate_all_indicator_tasks() (第203-201行) - 定义所有因子任务
  - calculate_all_factors_256cores() (第377行) - 主计算函数
```

**依赖文件**:
```
1. indicators_numba.py - 基础指标库
   包含: rsi_numba, ema_numba, sma_numba, macd_numba, atr_numba等

2. indicators_numba_extended.py - 扩展因子库
   包含:
   - compute_j_class_factors() - J类：因子交叉组合（50个）
   - compute_k_class_factors() - K类：市场状态识别（30个）
   - compute_l_class_custom_patterns() - L类自定义形态（20个）
   - compute_l_class_talib_patterns() - L类TA-Lib形态（60个）
```

### 目标文件（VnPy策略端）

```
路径: /home/mingrui/cta-skill/cta-quant/5-templates/fg00_xgboost_verify_20260131.py
当前状态: 仅10个示例因子
目标方法: calculate_factors() (约第150行)
需要修改:
  1. __init__() - 添加多周期BarGenerator
  2. on_bar() - 实现多周期K线处理
  3. calculate_factors() - 实现完整735个因子计算
```

---

## 🔧 技术要求

### 1. 因子结构分析

从 `generate_all_indicator_tasks()` 提取因子定义：

**基础指标任务** (~49个任务 → ~85列/周期):
```python
# RSI系列（5个周期）
for period in [6, 12, 14, 21, 28]:
    计算: rsi, rsi_overbought, rsi_oversold (3列)

# EMA系列（7个周期）
for period in [5, 10, 12, 20, 26, 30, 60]:
    计算: ema (1列)

# SMA系列（5个周期）
for period in [5, 10, 20, 30, 60]:
    计算: sma (1列)

# MACD系列（3种配置）
configs = [(12,26,9), (6,13,5), (19,39,9)]
    计算: macd_dif, macd_dea, macd_hist (3列)

# ATR系列（3个周期）
for period in [7, 14, 21]:
    计算: atr (1列)

# 布林带系列（9种配置：3周期×3标准差）
for period in [10, 20, 30]:
    for nbdev in [1.5, 2.0, 2.5]:
        计算: bb_upper, bb_middle, bb_lower, bb_width, bb_position (5列)

# STOCH系列（2种配置）
configs = [(5,3,3), (14,3,3)]
    计算: stoch_k, stoch_d, stoch_k_overbought等 (多列)

# ADX系列（2个周期）
for period in [14, 20]:
    计算: adx, plus_di, minus_di, adx_strong等 (多列)

# CCI系列（2个周期）
for period in [14, 20]:
    计算: cci, cci_overbought, cci_oversold (3列)

# WILLR系列（2个周期）
for period in [14, 28]:
    计算: willr (1列)

# MFI, ROC, MOM, OBV
...
```

**扩展因子任务** (4个任务 → 160列/周期):
```python
# J类：因子交叉组合（50个因子）
compute_j_class_factors() → 50列

# K类：市场状态识别（30个因子）
compute_k_class_factors() → 30列

# L类自定义：K线形态（20个因子）
compute_l_class_custom_patterns() → 20列

# L类TA-Lib：标准形态（60个因子）
compute_l_class_talib_patterns() → 60列
```

**合计**: 245列/周期 × 3周期(1m/5m/15m) = 735列

---

### 2. 多周期数据管理

VnPy策略需要实现：

```python
def __init__(self, ...):
    # 1分钟数据（主周期）
    self.bg_1m = BarGenerator(self.on_bar)
    self.am_1m = ArrayManager(size=500)

    # 5分钟数据
    self.bg_5m = BarGenerator(self.on_bar, window=5, on_window_bar=self.on_bar_5m)
    self.am_5m = ArrayManager(size=500)

    # 15分钟数据
    self.bg_15m = BarGenerator(self.on_bar, window=15, on_window_bar=self.on_bar_15m)
    self.am_15m = ArrayManager(size=500)

def on_bar(self, bar: BarData):
    # 更新1分钟
    self.am_1m.update_bar(bar)

    # 触发5分钟和15分钟
    self.bg_5m.update_bar(bar)
    self.bg_15m.update_bar(bar)

def on_bar_5m(self, bar: BarData):
    self.am_5m.update_bar(bar)

def on_bar_15m(self, bar: BarData):
    self.am_15m.update_bar(bar)
```

---

### 3. 因子计算实现

```python
def calculate_factors(self) -> list:
    """计算735个因子"""

    # 检查数据是否充足
    if not all([self.am_1m.inited, self.am_5m.inited, self.am_15m.inited]):
        return None

    factors = []

    # ========== 1m周期因子（245个）==========
    factors_1m = self._calculate_period_factors(self.am_1m, '1m')
    factors.extend(factors_1m)

    # ========== 5m周期因子（245个）==========
    factors_5m = self._calculate_period_factors(self.am_5m, '5m')
    factors.extend(factors_5m)

    # ========== 15m周期因子（245个）==========
    factors_15m = self._calculate_period_factors(self.am_15m, '15m')
    factors.extend(factors_15m)

    # 验证
    if len(factors) != 735:
        self.write_log(f"⚠️ 因子数量错误: {len(factors)}/735")
        return None

    return factors

def _calculate_period_factors(self, am: ArrayManager, period: str) -> list:
    """计算单个周期的245个因子"""

    factors = []

    # 获取价格数据
    close = am.close_array
    high = am.high_array
    low = am.low_array
    open_arr = am.open_array
    volume = am.volume_array

    # ===== 基础指标（~85个）=====

    # RSI系列（15个：5周期×3列）
    for period_val in [6, 12, 14, 21, 28]:
        rsi = talib.RSI(close, period_val)[-1]
        rsi_overbought = 1.0 if rsi > 70 else 0.0
        rsi_oversold = 1.0 if rsi < 30 else 0.0
        factors.extend([rsi, rsi_overbought, rsi_oversold])

    # EMA系列（7个）
    for period_val in [5, 10, 12, 20, 26, 30, 60]:
        ema = talib.EMA(close, period_val)[-1]
        factors.append(ema)

    # ... 继续实现所有基础指标 ...

    # ===== 扩展因子（160个）=====

    # J类：需要从indicators_numba_extended.py移植
    j_factors = self._compute_j_class(open_arr, high, low, close, volume)
    factors.extend(j_factors)  # 50个

    # K类：需要从indicators_numba_extended.py移植
    k_factors = self._compute_k_class(open_arr, high, low, close, volume)
    factors.extend(k_factors)  # 30个

    # L类自定义：需要从indicators_numba_extended.py移植
    l_custom = self._compute_l_custom(open_arr, high, low, close, volume)
    factors.extend(l_custom)  # 20个

    # L类TA-Lib：需要从indicators_numba_extended.py移植
    l_talib = self._compute_l_talib(open_arr, high, low, close)
    factors.extend(l_talib)  # 60个

    return factors  # 应该返回245个
```

---

### 4. 因子顺序验证

移植完成后，必须验证因子顺序：

```python
# 在策略启动时验证
def on_start(self):
    # 获取模型期望的特征列
    expected_features = self.feature_cols  # 从模型加载的735个特征名

    # 计算一次因子，获取实际特征名
    # （需要在calculate_factors中返回特征名）
    actual_features = self._get_factor_names()

    # 对比
    if actual_features != expected_features:
        self.write_log("❌ 因子顺序不一致！")
        for i, (exp, act) in enumerate(zip(expected_features[:20], actual_features[:20])):
            if exp != act:
                self.write_log(f"  位置{i}: 期望={exp}, 实际={act}")
    else:
        self.write_log("✅ 因子顺序验证通过")
```

---

### 5. 边界情况处理

```python
# NaN值处理
factor_value = np.nan_to_num(factor_value, nan=0.0)

# 无穷值处理
factor_value = np.clip(factor_value, -1e10, 1e10)

# 数据不足处理
if len(close) < max_period:
    self.write_log(f"数据不足: {len(close)} < {max_period}")
    return None
```

---

## 📝 实施步骤

### 阶段1：分析和设计（Kimi自主）

1. 读取 `factors_numba_parallel.py`
2. 分析 `generate_all_indicator_tasks()` 中的所有因子定义
3. 列出245个基础因子的清单（名称、计算方法、参数）
4. 设计VnPy单线程实现方案

### 阶段2：基础指标移植（Kimi自主）

1. 实现RSI/EMA/SMA/MACD等基础指标计算
2. 确保每个指标的参数和返回值与训练一致
3. 测试基础指标输出

### 阶段3：扩展因子移植（Kimi自主）

1. 读取 `indicators_numba_extended.py`
2. 理解J/K/L类因子的计算逻辑
3. 移植到VnPy策略（去除Numba装饰器，改用TA-Lib或NumPy）
4. 测试扩展因子输出

### 阶段4：多周期集成（Kimi自主）

1. 实现1m/5m/15m三个周期的BarGenerator
2. 实现 `_calculate_period_factors()` 方法
3. 在 `calculate_factors()` 中组合三个周期的因子
4. 验证总因子数为735

### 阶段5：验证和测试（Kimi自主）

1. 加载模型，获取feature_cols（735个特征名）
2. 对比策略计算的因子顺序
3. 运行测试预测，确保模型可以正常工作
4. 生成详细的移植报告

---

## ✅ 验证标准

移植完成后，必须通过以下验证：

### 1. 因子数量验证
```python
factors = calculate_factors()
assert len(factors) == 735, f"因子数量错误: {len(factors)}"
```

### 2. 因子顺序验证
```python
# 前20个特征应该是：
expected_top20 = [
    'rsi_6_1m', 'rsi_6_overbought_1m', 'rsi_6_oversold_1m',
    'rsi_12_1m', 'rsi_12_overbought_1m', 'rsi_12_oversold_1m',
    'rsi_14_1m', 'rsi_14_overbought_1m', 'rsi_14_oversold_1m',
    'rsi_21_1m', 'rsi_21_overbought_1m', 'rsi_21_oversold_1m',
    'rsi_28_1m', 'rsi_28_overbought_1m', 'rsi_28_oversold_1m',
    'ema_5_1m', 'ema_10_1m', 'ema_12_1m', 'ema_20_1m', 'ema_26_1m'
]
```

### 3. 模型预测验证
```python
X = np.array([factors]).reshape(1, -1)
proba = model.predict_proba(X)[0][1]
assert 0 <= proba <= 1, f"预测概率异常: {proba}"
```

### 4. 周期分布验证
```python
# 应该有3个周期，每周期245个因子
assert factors[0:245] # 1m周期
assert factors[245:490] # 5m周期
assert factors[490:735] # 15m周期
```

---

## 📊 预期交付物

Kimi完成后，应提供：

1. **修改后的策略文件**: `fg00_xgboost_verify_20260131.py`
   - 完整的735个因子计算
   - 多周期数据管理
   - 详细注释

2. **移植报告**: `FACTOR_MIGRATION_REPORT.md`
   - 245个基础因子清单
   - 移植过程记录
   - 验证测试结果
   - 已知问题和注意事项

3. **测试脚本**: `test_factor_consistency.py`
   - 因子顺序验证
   - 模型预测测试
   - 边界情况测试

---

## ⚠️ 重要注意事项

### 关键约束

1. **绝对不能改变因子顺序**
   - 必须与训练时的feature_cols完全一致
   - 顺序错误会导致模型预测完全错误

2. **计算公式必须一致**
   - 参数值必须相同（如RSI周期、MACD参数等）
   - 数据类型必须相同（float64）
   - 缺失值处理方式必须相同

3. **性能考虑**
   - 去除Numba JIT（VnPy不支持）
   - 单线程计算（逐根K线）
   - 避免重复计算（使用ArrayManager缓存）

4. **多周期数据同步**
   - 确保5m和15m数据正确聚合
   - 避免未来数据泄露
   - 处理数据不足的情况

---

## 🎯 成功标准

移植成功的标志：

✅ 代码可以运行，无语法错误
✅ 因子数量正确（735个）
✅ 因子顺序与模型一致
✅ 模型可以正常预测（概率在0-1之间）
✅ 多周期数据管理正常工作
✅ 详细的日志输出
✅ 边界情况处理完善

---

## 📞 后续支持

移植完成后，Claude将：

1. 审核代码质量
2. 验证因子一致性
3. 测试模型预测
4. 提供优化建议
5. 协助回测验证

---

**任务创建时间**: 2026-01-31 14:10
**优先级**: 高
**预估Token**: 500（Claude规划+审核）
**预估效率**: 比直接处理节省97% token

---

## 🚀 开始执行

请将此任务描述提交给Kimi，Kimi将自主完成所有实施步骤。

完成后，Kimi会生成移植报告，Claude将审核结果并进行最终验证。
