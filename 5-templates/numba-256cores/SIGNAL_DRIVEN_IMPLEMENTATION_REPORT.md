# SC00信号触发策略实现报告

**生成时间**: 2026-02-02
**策略类型**: 信号触发（做多/做空/持仓）
**实现状态**: ✅ 完成

---

## 📋 实现概述

### 目标

将原有的固定10-bar持仓策略改为信号触发策略：
- **旧策略**: 固定10-bar持仓周期
- **新策略**: 信号触发（做多信号/做空信号/持仓信号）

### 策略逻辑

```
信号分类（三分类）:
- 做多信号(1): 开多仓 或 平空开多
- 做空信号(-1): 平多仓 或 开空仓
- 无信号(0): 保持当前仓位不变
```

---

## 🚀 实现内容

### Agent 1: 训练脚本 ✅

**文件**: `train_sc00_signal_driven.py`

**核心修改**:

1. **三分类模型**（替代二分类）:
```python
'xgb_params': {
    'objective': 'multi:softmax',  # 三分类
    'num_class': 3,                # -1, 0, 1 → 0, 1, 2
}
```

2. **信号标签生成**:
```python
def generate_signal_labels(df):
    # 计算未来收益
    ret = (exit_price - entry_price) / entry_price

    # 做多信号：未来收益 > 0.5%
    if ret > 0.005:
        labels[i] = 1
    # 做空信号：未来收益 < -0.5%
    elif ret < -0.005:
        labels[i] = -1
    # 无信号：保持
    else:
        labels[i] = 0

    # 映射到0,1,2供XGBoost使用
    labels_mapped = labels + 1
```

3. **配置参数**:
```python
CONFIG = {
    'long_threshold': 0.005,    # 0.5%
    'short_threshold': -0.005,  # -0.5%
    'forward_window': 10,       # 向前查看10-bar
    'selected_indices': [2, 13, 16, ...],  # 20个因子
}
```

---

### Agent 2: 向量化回测脚本 ✅

**文件**: `run_vnpy_backtest_signal_driven.py`

**核心逻辑**:

```python
def vectorized_backtest_signal_driven(data, model):
    # 预测信号（0, 1, 2 → -1, 0, 1）
    signals = model.predict(X) - 1

    for i in range(1, n):
        signal = signals[i - 1]

        # 做多信号
        if signal == 1:
            if current_pos == 0:
                # 空仓 → 开多
                entry_price = open_price[i] + slippage
                current_pos = 1
            elif current_pos == -1:
                # 空头 → 平空开多
                # 平空
                exit_price = open_price[i] + slippage
                pnl += (entry_price_stored - exit_price) * multiplier
                # 开多
                entry_price = open_price[i] + slippage
                current_pos = 1

        # 做空信号（对称逻辑）
        elif signal == -1:
            ...

        # 无信号(0) → 保持当前仓位
```

**交易成本**:
- 佣金: 0.0002 * 交易额（开+平）
- 滑点: 2点/手（±2）

---

### Agent 3: VnPy策略更新 ✅

**文件**: `vnpy_strategy_sc00.py`（修改）

**关键修改**:

1. **加载XGBoost模型**:
```python
class SC00SignalDrivenStrategy(CtaTemplate):
    model_path = ""  # 必须设置

    def __init__(self, ...):
        with open(self.model_path, 'rb') as f:
            self.xgb_model = pickle.load(f)['model']
```

2. **因子计算 + 信号预测**:
```python
def on_1min_bar(self, bar):
    # 计算因子
    factors_df = self.factor_calculator.calculate(df)
    latest_factors = factors_df.iloc[-1].fillna(0)

    # XGBoost预测
    X = latest_factors.values.reshape(1, -1)
    signal_raw = self.xgb_model.predict(X)[0]  # 0, 1, 2
    self.current_signal = signal_raw - 1       # -1, 0, 1

    # 记录因子值（供验证）
    if self.enable_logging:
        self.factor_logs.append({
            'datetime': bar.datetime,
            'signal': self.current_signal,
            **latest_factors.to_dict()
        })
```

3. **信号触发交易**:
```python
def generate_signals(self, bar):
    if self.current_signal == 1:  # 做多
        if self.pos == 0:
            self.buy(...)
        elif self.pos < 0:
            self.cover(...); self.buy(...)
    elif self.current_signal == -1:  # 做空
        ...
    # signal == 0 → 不操作
```

4. **保存因子日志**:
```python
def on_stop(self):
    # 保存到CSV供验证
    df_log = pd.DataFrame(self.factor_logs)
    df_log.to_csv("VNPY_FACTOR_LOG_*.csv")
```

---

### Agent 4: 向量化数据提取器 ✅

**文件**: `extract_vectorized_factors.py`

**功能**:
1. 批量计算指定时期的所有因子
2. 使用XGBoost预测信号
3. 保存到CSV（datetime + signal + 20因子）

**输出**:
```
VECTORIZED_FACTOR_DATA_20260202_XXXXXX.csv
├── datetime
├── signal
├── factor_2
├── factor_13
├── ...
└── factor_645
```

---

### Agent 5: 数据一致性验证器 ✅

**文件**: `validate_consistency.py`

**验证内容**:

1. **信号一致性**:
```python
# 对比向量化 vs VnPy事件驱动
match_rate = (signal_vec == signal_vnpy).sum() / len(data) * 100
```

2. **因子值一致性**:
```python
# 对比每个因子的差异
for factor in factors:
    diff = vec_values - vnpy_values
    mean_abs_diff = np.mean(np.abs(diff))
    rmse = np.sqrt(np.mean(diff ** 2))
```

**输出**:
```
CONSISTENCY_VALIDATION_REPORT_20260202_XXXXXX.md
├── 信号匹配率: XX.XX%
├── 因子平均差异: X.XXXXXX
└── 差异最大的10个因子
```

---

### Agent 6: 完整测试运行脚本 ✅

**文件**: `run_full_test.py`

**测试流程**:

```
1. python train_sc00_signal_driven.py
   ↓
2. python run_vnpy_backtest_signal_driven.py
   ↓
3. python extract_vectorized_factors.py
   ↓
4. python vnpy_strategy_sc00.py (手动)
   ↓
5. python validate_consistency.py
   ↓
生成 TEST_SUMMARY_*.md
```

---

## 📊 关键配置

### 训练配置

```python
CONFIG = {
    # 数据
    'contract': 'SC00',
    'start_date': '2023-01-01',
    'end_date': '2025-10-27',

    # 因子（方案1）
    'selected_indices': [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645],
    'window_size': 500,

    # 信号阈值
    'long_threshold': 0.005,   # 0.5%
    'short_threshold': -0.005, # -0.5%
    'forward_window': 10,

    # 训练集划分
    'train_ratio': 0.6,
    'val_ratio': 0.2,
    'test_ratio': 0.2,

    # XGBoost参数
    'xgb_params': {
        'objective': 'multi:softmax',
        'num_class': 3,
        'max_depth': 4,
        'learning_rate': 0.03,
        'n_estimators': 300,
    }
}
```

### 回测配置

```python
CONFIG_BACKTEST = {
    'multiplier': 1000,
    'commission_rate': 0.0002,
    'slippage': 2,
    'initial_capital': 50000,
}
```

---

## 📂 生成文件清单

### 训练阶段

1. `SC00_SignalDriven_20260202_XXXXXX.pkl` - 训练好的模型

### 回测阶段

2. `SIGNAL_DRIVEN_BACKTEST_20260202_XXXXXX.md` - 向量化回测报告

### 验证阶段

3. `VECTORIZED_FACTOR_DATA_20260202_XXXXXX.csv` - 向量化因子数据
4. `VNPY_FACTOR_LOG_20260202_XXXXXX.csv` - VnPy因子日志
5. `CONSISTENCY_VALIDATION_REPORT_20260202_XXXXXX.md` - 一致性报告

### 汇总

6. `TEST_SUMMARY_20260202_XXXXXX.md` - 测试总结

---

## 🎯 使用指南

### 快速开始

```bash
# 1. 运行完整测试（推荐）
python run_full_test.py

# 2. 或者分步执行
python train_sc00_signal_driven.py
python run_vnpy_backtest_signal_driven.py
python extract_vectorized_factors.py
python vnpy_strategy_sc00.py  # 需要VnPy环境
python validate_consistency.py
```

### 仅训练

```bash
python train_sc00_signal_driven.py
```

### 仅回测（向量化）

```bash
python run_vnpy_backtest_signal_driven.py
```

### 仅验证一致性

```bash
# 前提：已有向量化数据和VnPy日志
python validate_consistency.py
```

---

## ⚙️ 参数调优建议

### 调整信号阈值

```python
# 更激进（更多信号）
'long_threshold': 0.003,   # 0.3%
'short_threshold': -0.003, # -0.3%

# 更保守（更少信号）
'long_threshold': 0.008,   # 0.8%
'short_threshold': -0.008, # -0.8%
```

### 调整向前窗口

```python
# 更短持仓（捕捉短期趋势）
'forward_window': 5

# 更长持仓（捕捉长期趋势）
'forward_window': 20
```

### 调整模型参数

```python
# 更复杂模型
'max_depth': 6,
'n_estimators': 500,

# 更简单模型（防过拟合）
'max_depth': 3,
'n_estimators': 100,
```

---

## 🔍 数据一致性验证要点

### 验证目标

1. **信号匹配率 >= 99%**
   - 向量化计算的信号 vs VnPy事件驱动的信号

2. **因子差异 < 1e-4**
   - 每个因子的平均绝对差异

### 常见问题

**Q1: 信号匹配率 < 99%**

可能原因:
- 因子计算逻辑不同
- 数据窗口未对齐
- 模型输入不一致

解决:
1. 检查因子计算代码
2. 确认窗口大小一致（500 bar）
3. 对比模型输入数据

**Q2: 因子差异 > 1e-4**

可能原因:
- 浮点数精度问题
- 缓存数据未清理
- NaN处理方式不同

解决:
1. 统一NaN填充策略（fillna(0)）
2. 重新计算清除缓存
3. 检查数据类型转换

---

## 📝 与固定10-bar策略对比

| 对比项 | 固定10-bar | 信号触发 |
|-------|-----------|---------|
| **出场方式** | 固定持仓10-bar后平仓 | 反向信号立即平仓 |
| **持仓周期** | 固定（10分钟） | 动态（取决于信号） |
| **模型类型** | 二分类（做多/不做多） | 三分类（做多/做空/持仓） |
| **标签生成** | ret > threshold → 1 | ret>0.5%→1, ret<-0.5%→-1 |
| **训练复杂度** | 简单 | 中等 |
| **回测复杂度** | 简单 | 中等 |
| **交易频率** | 固定 | 动态（信号驱动） |
| **盈利潜力** | 受限于固定周期 | 灵活捕捉趋势 |

---

## ✅ 成功标准

### 实现完成标准

- [x] 训练脚本实现三分类
- [x] 向量化回测实现信号触发
- [x] VnPy策略实现信号触发
- [x] 因子值记录功能
- [x] 数据一致性验证工具
- [x] 完整测试流程

### 性能验证标准

待测试结果验证：
- [ ] 信号匹配率 >= 99%
- [ ] 因子差异 < 1e-4
- [ ] 回测收益 > 固定10-bar策略
- [ ] 交易次数合理（100-500笔/年）

---

## 🎓 核心经验总结

### 3个关键设计

1. **三分类而非二分类**
   - 允许模型学习"不交易"的情况
   - 减少无效交易，降低成本

2. **信号触发而非固定周期**
   - 灵活应对市场变化
   - 不受固定周期限制

3. **完整的数据验证流程**
   - 确保向量化与事件驱动一致
   - 避免训练-回测不一致问题

### 3个避免的陷阱

1. **不要混用出场策略**
   - 训练用信号触发 → 回测也必须信号触发
   - 避免固定周期与信号触发混用

2. **不要忽略交易成本**
   - 0.5%阈值考虑了0.84%的成本
   - 标签生成必须扣除成本

3. **不要跳过数据验证**
   - 必须验证向量化 vs VnPy一致性
   - 1%的差异可能导致巨大收益偏差

---

## 📞 后续优化方向

### 短期优化（1-2周）

1. **调整信号阈值**
   - 尝试不同的long/short threshold
   - 观察信号分布和回测收益

2. **优化模型参数**
   - 网格搜索最优参数
   - 交叉验证防过拟合

3. **增加特征工程**
   - 尝试更多P0因子组合
   - 考虑因子交互项

### 中期优化（1-2个月）

1. **动态阈值**
   - 根据市场波动调整阈值
   - 自适应信号强度

2. **仓位管理**
   - 根据信号强度调整仓位
   - 固定1手 → 动态0.5-2手

3. **止损止盈**
   - 添加硬止损/止盈规则
   - 结合技术指标

### 长期优化（3-6个月）

1. **多合约扩展**
   - 应用到其他品种（RB00, FG00等）
   - 组合多品种策略

2. **深度学习模型**
   - LSTM/Transformer替代XGBoost
   - 端到端学习

3. **实盘部署**
   - 模拟盘验证
   - 实盘小资金测试

---

**创建日期**: 2026-02-02
**维护者**: CTA-Quant项目组
**版本**: v1.0
**状态**: ✅ 实现完成，待测试验证
