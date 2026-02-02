# 训练与VnPy回测一致性规范文档

**版本**: v1.0
**创建日期**: 2026-02-02
**适用范围**: 所有基于固定持仓周期的量化策略
**维护者**: CTA-Quant项目组

---

## ⚠️ 强制约束（训练前必读）

### 约束1: 出场逻辑必须完全一致

**问题**: 训练用固定N-bar，回测用反向信号 → 导致-408%灾难性亏损

**强制要求**:
```python
# ✅ 正确：训练和回测都用固定N-bar
HOLDING_PERIOD = 10  # 全局统一

# 训练时（train_sc00_fast.py）
def generate_labels(df):
    for i in range(n - HOLDING_PERIOD - 1):
        entry_price = open_price[i + 1]
        exit_price = close[i + 1 + HOLDING_PERIOD]  # 固定10-bar后
        ret = (exit_price - entry_price) / entry_price
        ...

# 回测时（run_vnpy_backtest_precomputed.py）
if current_pos > 0 and i - entry_bar >= HOLDING_PERIOD:
    # 固定10-bar后强制平仓
    exit_price = open_price[i] - slippage
    ...

# ❌ 错误：训练用固定10-bar，回测用反向信号
if signal == -1 and current_pos > 0:  # 反向信号出场
    exit_price = ...  # 不一致！
```

**验证方法**:
1. 在训练脚本中搜索 `exit_price = close[i + 1 + forward_window]`
2. 在回测脚本中搜索 `i - entry_bar >= holding_period`
3. 确认 `forward_window == holding_period`

---

### 约束2: 交易成本必须包含在标签中

**问题**: 训练阈值0.1%，实际成本0.84% → 学到的"盈利"交易实际亏损

**强制要求**:
```python
# ✅ 正确：计算真实交易成本
def generate_labels(df):
    # 计算实际交易成本
    commission_cost = 0.0002 * 2  # 开仓+平仓佣金 = 0.04%
    avg_price = np.mean(open_price)
    slippage_cost = (SLIPPAGE * 2) / avg_price  # 2点滑点 × 2 = 约0.8%
    total_cost = commission_cost + slippage_cost  # 总成本约0.84%

    # 阈值 = 成本 + 利润边际
    threshold = 0.010  # 1.0% = 0.84%(成本) + 0.16%(利润)

    print(f"  交易成本:")
    print(f"    佣金: {commission_cost*100:.4f}%")
    print(f"    滑点: {slippage_cost*100:.4f}%")
    print(f"    总成本: {total_cost*100:.4f}%")
    print(f"  盈利阈值: {threshold*100:.2f}%")

    # 只有扣除成本后仍盈利的才标记为1
    for i in range(n - forward_window - 1):
        entry_price = open_price[i + 1]
        exit_price = close[i + 1 + forward_window]
        ret = (exit_price - entry_price) / entry_price

        if ret > threshold:  # 必须超过成本+利润
            labels[i] = 1
        elif ret < -threshold:
            labels[i] = -1

# ❌ 错误：阈值过低，未考虑成本
threshold = 0.001  # 0.1% << 0.84%成本，学到错误模式！
```

**验证方法**:
1. 检查 `threshold >= (commission_rate*2 + slippage_cost)`
2. 确认阈值至少为0.008（0.8%成本）
3. 建议使用1.0%-1.2%以留出利润空间

---

### 约束3: 佣金计算必须基于交易额

**问题**: 基于价差计算佣金 → 数值错误

**强制要求**:
```python
# ✅ 正确：基于交易额
def vectorized_backtest(data, model):
    COMMISSION_RATE = 0.0002
    MULTIPLIER = 1000  # 期货乘数

    # 开仓时扣除佣金
    entry_price = open_price[i] + slippage
    commission_entry = entry_price * MULTIPLIER * volume * COMMISSION_RATE
    pnl[i] -= commission_entry

    # 平仓时扣除佣金
    exit_price = open_price[i] - slippage
    commission_exit = exit_price * MULTIPLIER * volume * COMMISSION_RATE
    pnl[i] -= commission_exit

# ❌ 错误：基于价差
commission = abs(exit_price - entry_price) * MULTIPLIER * volume * COMMISSION_RATE
# 这是错误的！佣金应该基于交易额，不是价差
```

**验证方法**:
1. 搜索 `commission`相关代码
2. 确认使用 `price * multiplier * volume * rate`
3. 确认开仓和平仓分别扣除

---

### 约束4: 信号阈值必须匹配训练样本分布

**问题**: 训练正样本0.4%，信号生成2% → 5倍放大导致大量误报

**强制要求**:
```python
# ✅ 正确：匹配训练分布
def vectorized_backtest(data, model):
    signals_proba = model.predict_proba(X)[:, 1]

    # 计算训练时的正样本比例
    pos_ratio = 0.004  # 0.4%（从训练日志中获取）

    # 使用对应的percentile阈值
    percentile_threshold = (1 - pos_ratio) * 100  # 99.6%
    prob_threshold = np.percentile(signals_proba, percentile_threshold)
    signals = (signals_proba > prob_threshold).astype(int)

    print(f"  信号阈值策略: Percentile {percentile_threshold}%")
    print(f"  概率阈值: {prob_threshold:.6f}")
    print(f"  做多信号: {(signals == 1).sum()} ({(signals == 1).sum()/len(signals)*100:.2f}%)")

# ❌ 错误：使用0.5阈值或不匹配的percentile
signals = (signals_proba > 0.5).astype(int)  # 错误！样本不平衡时无效
# 或
percentile_threshold = 98  # 错误！2% >> 0.4%训练样本
```

**验证方法**:
1. 从训练日志中提取 `做多样本: X.X%`
2. 计算 `percentile = (1 - 正样本比例) * 100`
3. 确认回测中使用了相同的percentile

---

### 约束5: entry_price必须正确存储和使用

**问题**: 使用positions数组混淆存储 → PnL计算错误

**强制要求**:
```python
# ✅ 正确：使用独立变量
current_pos = 0
entry_price_stored = 0  # 专门存储开仓价格
entry_bar = -1

for i in range(1, len(data)):
    # 平仓逻辑
    if current_pos > 0 and i - entry_bar >= holding_period:
        exit_price = open_price[i] - slippage
        pnl_trade = (exit_price - entry_price_stored) * multiplier * current_pos
        # 使用 entry_price_stored，不是positions[i-1]

        current_pos = 0
        entry_price_stored = 0  # 清零

    # 开仓逻辑
    elif signals[i-1] == 1 and current_pos == 0:
        entry_price = open_price[i] + slippage
        entry_price_stored = entry_price  # 存储开仓价格
        current_pos = 1
        entry_bar = i

# ❌ 错误：使用positions数组
positions = np.zeros(len(data))
positions[i] = entry_price  # 存储
pnl_trade = (exit_price - positions[i-1]) * multiplier  # 使用时可能错误
```

**验证方法**:
1. 检查是否有独立的 `entry_price_stored` 变量
2. 确认平仓时使用 `entry_price_stored` 而非 `positions[i-1]`
3. 确认开仓时立即赋值 `entry_price_stored = entry_price`

---

### 约束6: 样本数量必须足够

**问题**: 0.2%正样本（741个）太少 → 模型学会"永不开仓"

**强制要求**:
```python
# ✅ 正确：确保足够样本
def generate_labels(df):
    # ... 计算labels

    pos_count = (labels == 1).sum()
    total_count = len(labels)
    pos_ratio = pos_count / total_count

    # 强制检查
    MIN_POS_RATIO = 0.003  # 最少0.3%
    MIN_POS_COUNT = 1000   # 最少1000个样本

    if pos_ratio < MIN_POS_RATIO:
        raise ValueError(
            f"正样本比例过低: {pos_ratio:.4f} < {MIN_POS_RATIO}\n"
            f"建议：\n"
            f"1. 降低阈值（当前: {threshold*100:.2f}%）\n"
            f"2. 延长训练周期\n"
            f"3. 缩短持仓周期（当前: {forward_window} bar）"
        )

    if pos_count < MIN_POS_COUNT:
        raise ValueError(
            f"正样本数量过少: {pos_count} < {MIN_POS_COUNT}\n"
            f"建议同上"
        )

    print(f"  做多样本: {pos_ratio*100:.1f}% ({pos_count}/{total_count})")
    return labels

# ❌ 错误：不检查样本数量，直接训练
```

**验证方法**:
1. 检查训练日志中的 `做多样本: X.X%`
2. 确认 >= 0.3%（建议0.5%-2%）
3. 确认绝对数量 >= 1000个

---

## ✅ 一致性检查清单

### 训练前检查

- [ ] **出场逻辑**: 确认使用固定N-bar（`forward_window`）
- [ ] **成本计算**: 阈值 >= 成本（0.84%）+ 利润（0.16%）
- [ ] **样本数量**: 正样本 >= 0.3%，绝对数量 >= 1000
- [ ] **数据周期**: 训练期 >= 6个月，测试期 >= 3个月
- [ ] **因子计算**: 使用 `method='full'` 批量计算

### 训练后检查

- [ ] **模型性能**: AUC >= 0.6（建议0.7+）
- [ ] **样本比例**: 记录做多样本比例（用于回测）
- [ ] **特征重要性**: 前5个特征占比 < 60%（避免过度依赖）
- [ ] **模型保存**: 确认保存了 `selected_indices`

### 回测前检查

- [ ] **持仓周期**: `holding_period == forward_window`
- [ ] **信号阈值**: percentile = (1 - 训练正样本比例) * 100
- [ ] **佣金计算**: 基于交易额，分开仓/平仓扣除
- [ ] **entry_price**: 使用独立变量存储
- [ ] **滑点方向**: 开仓+slippage，平仓-slippage

### 回测后验证

- [ ] **交易数量**: 接近训练正样本比例 × 总bar数
- [ ] **每笔成本**: 约4,000-5,000元（滑点+佣金）
- [ ] **收益合理**: 不应远超训练期预期
- [ ] **一致性**: 训练期和测试期表现趋势一致

---

## 🚫 常见错误和解决方案

### 错误1: 训练盈利，回测巨亏

**症状**:
- 训练AUC > 0.7
- 回测收益 < -100%

**原因**:
1. 出场逻辑不一致（固定 vs 反向信号）
2. 交易成本未包含在标签
3. 信号阈值不匹配

**解决**:
- 检查约束1、2、4
- 对比训练和回测代码中的出场逻辑

---

### 错误2: 回测0交易

**症状**:
- 模型AUC正常
- 回测产生0个交易信号

**原因**:
1. 阈值过高导致样本太少（< 0.3%）
2. 信号阈值使用0.5（样本不平衡时无效）

**解决**:
- 降低训练阈值（1.2% → 1.0%）
- 使用percentile阈值（约束4）

---

### 错误3: 每笔交易固定亏损

**症状**:
- 每笔平均亏损 ≈ 固定值（如4,000元）
- 总亏损 = 交易数 × 固定亏损

**原因**:
1. 策略本身无盈利能力
2. 滑点成本过高
3. 固定持仓周期无法适应市场

**解决**:
- 降低滑点（2点 → 1点）
- 使用动态出场策略
- 更换策略类型

---

### 错误4: 训练和测试期收益差异巨大

**症状**:
- 训练期：-1000%
- 测试期：+500%（或反之）

**原因**:
1. 过拟合（测试集AUC >> 训练集AUC）
2. 市场环境变化
3. 样本数量太少

**解决**:
- 增加L2正则化（`reg_lambda`）
- 延长训练周期
- 使用Walk-Forward验证

---

## 📝 代码模板

### 模板1: 标签生成（train_sc00_fast.py）

```python
def generate_labels(df: pd.DataFrame, config: dict) -> Tuple[np.ndarray, np.ndarray]:
    """
    生成VnPy一致的标签（包含交易成本）

    参数:
        df: OHLCV数据
        config: 配置字典，必须包含：
            - forward_window: 持仓周期
            - commission_rate: 佣金率
            - slippage: 滑点（点数）
            - profit_margin: 利润边际（额外要求的收益）

    返回:
        binary_labels: 二分类标签（0/1）
        returns: 原始收益率
    """
    close = df['close'].values
    open_price = df['open'].values
    n = len(close)

    fw = config['forward_window']

    # 计算实际交易成本
    commission_cost = config['commission_rate'] * 2
    avg_price = np.mean(open_price)
    slippage_cost = (config['slippage'] * 2) / avg_price
    total_cost = commission_cost + slippage_cost

    # 阈值 = 成本 + 利润边际
    threshold = total_cost + config['profit_margin']

    print(f"\n[标签生成配置]")
    print(f"  持仓周期: {fw} bar")
    print(f"  交易成本:")
    print(f"    佣金: {commission_cost*100:.4f}%")
    print(f"    滑点: {slippage_cost*100:.4f}%")
    print(f"    总成本: {total_cost*100:.4f}%")
    print(f"  利润边际: {config['profit_margin']*100:.4f}%")
    print(f"  最终阈值: {threshold*100:.4f}%")

    labels = np.zeros(n, dtype=int)
    returns = np.zeros(n, dtype=float)

    for i in range(n - fw - 1):
        entry_price = open_price[i + 1]
        exit_price = close[i + 1 + fw]  # 固定fw-bar后

        ret = (exit_price - entry_price) / entry_price
        returns[i] = ret

        # 只有扣除成本后仍盈利的才标记为1
        if ret > threshold:
            labels[i] = 1
        elif ret < -threshold:
            labels[i] = -1

    binary_labels = (labels == 1).astype(int)

    # 强制检查样本数量
    pos_count = (binary_labels == 1).sum()
    pos_ratio = pos_count / len(binary_labels)

    MIN_POS_RATIO = 0.003
    MIN_POS_COUNT = 1000

    if pos_ratio < MIN_POS_RATIO or pos_count < MIN_POS_COUNT:
        raise ValueError(
            f"正样本不足！\n"
            f"  当前比例: {pos_ratio*100:.4f}% ({pos_count}/{len(binary_labels)})\n"
            f"  最低要求: {MIN_POS_RATIO*100:.2f}% ({MIN_POS_COUNT}个)\n\n"
            f"建议：\n"
            f"  1. 降低阈值（当前: {threshold*100:.2f}%）\n"
            f"  2. 延长训练周期\n"
            f"  3. 缩短持仓周期（当前: {fw} bar）"
        )

    print(f"  做多样本: {pos_ratio*100:.2f}% ({pos_count}/{len(binary_labels)})")

    return binary_labels, returns
```

### 模板2: 回测执行（run_vnpy_backtest_precomputed.py）

```python
def vectorized_backtest(data: pd.DataFrame, model, config: dict) -> dict:
    """
    向量化回测（与训练完全一致）

    参数:
        data: 包含OHLCV和因子的数据
        model: 训练好的模型
        config: 配置字典，必须包含：
            - holding_period: 持仓周期（必须==训练时的forward_window）
            - commission_rate: 佣金率
            - slippage: 滑点
            - capital: 初始资金
            - multiplier: 合约乘数
            - pos_ratio_train: 训练时的正样本比例

    返回:
        回测结果字典
    """
    close = data['close'].values
    open_price = data['open'].values

    # 提取因子
    exclude_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
    factor_cols = [col for col in data.columns if col not in exclude_cols]
    X = data[factor_cols].values

    # 生成信号（使用percentile匹配训练分布）
    signals_proba = model.predict_proba(X)[:, 1]

    pos_ratio = config['pos_ratio_train']  # 从训练日志中获取
    percentile_threshold = (1 - pos_ratio) * 100
    prob_threshold = np.percentile(signals_proba, percentile_threshold)
    signals = (signals_proba > prob_threshold).astype(int)

    print(f"\n[信号生成]")
    print(f"  训练正样本比例: {pos_ratio*100:.2f}%")
    print(f"  Percentile阈值: {percentile_threshold:.2f}%")
    print(f"  概率阈值: {prob_threshold:.6f}")
    print(f"  做多信号: {(signals == 1).sum()} ({(signals == 1).sum()/len(signals)*100:.2f}%)")

    # 回测执行
    pnl = np.zeros(len(data))
    current_pos = 0
    entry_price_stored = 0  # 独立存储entry_price
    entry_bar = -1
    trades = []

    for i in range(1, len(data)):
        # 平仓逻辑：固定N-bar后强制平仓
        if current_pos > 0 and i - entry_bar >= config['holding_period']:
            exit_price = open_price[i] - config['slippage']
            pnl_trade = (exit_price - entry_price_stored) * config['multiplier'] * current_pos

            # 扣除平仓佣金
            commission_exit = exit_price * config['multiplier'] * current_pos * config['commission_rate']
            pnl[i] += pnl_trade - commission_exit

            trades.append({
                'datetime': data['datetime'].iloc[i],
                'direction': 'sell',
                'entry_price': entry_price_stored,
                'exit_price': exit_price,
                'pnl_before_cost': pnl_trade,
                'commission': commission_exit,
                'holding_bars': i - entry_bar
            })

            current_pos = 0
            entry_price_stored = 0
            entry_bar = -1

        # 开仓逻辑
        elif signals[i-1] == 1 and current_pos == 0:
            entry_price = open_price[i] + config['slippage']
            entry_price_stored = entry_price  # 存储开仓价格
            current_pos = 1
            entry_bar = i

            # 扣除开仓佣金
            commission_entry = entry_price * config['multiplier'] * config['commission_rate']
            pnl[i] -= commission_entry

            trades.append({
                'datetime': data['datetime'].iloc[i],
                'direction': 'buy',
                'price': entry_price,
                'commission': commission_entry
            })

    # 计算指标
    cumulative_pnl = np.cumsum(pnl)
    equity_curve = config['capital'] + cumulative_pnl

    total_return = (equity_curve[-1] - config['capital']) / config['capital'] * 100
    max_dd = np.min(equity_curve - np.maximum.accumulate(equity_curve))
    max_dd_pct = max_dd / config['capital'] * 100

    total_trades = len([t for t in trades if t['direction'] == 'buy'])

    print(f"\n[回测结果]")
    print(f"  总收益: {total_return:.2f}%")
    print(f"  最大回撤: {max_dd_pct:.2f}%")
    print(f"  总交易: {total_trades}")
    print(f"  持仓周期: 固定{config['holding_period']}-bar")

    return {
        'equity_curve': equity_curve,
        'cumulative_pnl': cumulative_pnl,
        'total_return': total_return,
        'max_drawdown_pct': max_dd_pct,
        'total_trades': total_trades,
        'trades': trades
    }
```

### 模板3: 配置字典

```python
# config.py
CONFIG = {
    # 数据配置
    'contract': 'SC00',
    'start_date': '2023-01-01',
    'end_date': '2025-10-27',
    'train_ratio': 0.6,
    'val_ratio': 0.2,
    'test_ratio': 0.2,

    # 因子配置
    'selected_indices': [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645],
    'window_size': 500,
    'n_jobs': 1,

    # 标签生成配置（训练）
    'forward_window': 10,           # 持仓周期
    'commission_rate': 0.0002,      # 佣金率
    'slippage': 2,                  # 滑点（点数）
    'profit_margin': 0.0016,        # 利润边际（0.16%）
    # 计算得到：threshold = 0.84% + 0.16% = 1.0%

    # 回测配置（必须与训练一致）
    'holding_period': 10,           # 必须 == forward_window
    'capital': 50000,
    'multiplier': 1000,
    # pos_ratio_train: 从训练日志中手动填写
    'pos_ratio_train': 0.004,       # 0.4%（示例值，实际从日志获取）

    # XGBoost配置
    'xgb_params': {
        'objective': 'binary:logistic',
        'max_depth': 4,
        'learning_rate': 0.03,
        'n_estimators': 300,
        'min_child_weight': 10,
        'reg_alpha': 0.1,
        'reg_lambda': 5,
        'subsample': 0.7,
        'colsample_bytree': 0.5,
        'n_jobs': -1,
        'random_state': 42,
    }
}

# 验证配置一致性
def validate_config(config):
    """训练前强制验证"""
    errors = []

    # 检查1: 持仓周期一致
    if config['holding_period'] != config['forward_window']:
        errors.append(
            f"持仓周期不一致！\n"
            f"  训练: forward_window={config['forward_window']}\n"
            f"  回测: holding_period={config['holding_period']}"
        )

    # 检查2: 阈值合理性
    total_cost = config['commission_rate'] * 2 + \
                 (config['slippage'] * 2) / 500  # 假设平均价500
    threshold = total_cost + config['profit_margin']

    if threshold < total_cost * 1.1:  # 利润边际至少10%
        errors.append(
            f"利润边际过低！\n"
            f"  总成本: {total_cost*100:.2f}%\n"
            f"  阈值: {threshold*100:.2f}%\n"
            f"  利润边际: {config['profit_margin']*100:.2f}%\n"
            f"  建议利润边际 >= {total_cost*0.2*100:.2f}%"
        )

    # 检查3: pos_ratio_train是否已填写
    if config['pos_ratio_train'] == 0:
        errors.append(
            "未填写训练正样本比例！\n"
            "  请先运行训练，从日志中获取 '做多样本: X.X%'\n"
            "  然后填写到 config['pos_ratio_train']"
        )

    if errors:
        raise ValueError("\n配置验证失败：\n" + "\n".join(errors))

    print("[配置验证] ✅ 通过")
```

---

## 📊 经验数据参考

### SC00合约特性

| 指标 | 数值 | 说明 |
|------|------|------|
| **平均价格** | 450-550元 | 原油期货 |
| **合约乘数** | 1000桶 | 单手价值约50万 |
| **最小变动** | 1元/桶 | 即1000元/手 |
| **10-bar波动** | 0.5% | 约2,500元/手 |
| **日内波动** | 2-3% | 约10,000-15,000元/手 |

### 成本参考

| 项目 | 计算方式 | SC00典型值 |
|------|---------|-----------|
| **佣金（单边）** | price × multiplier × rate | 500 × 1000 × 0.0002 = **100元** |
| **佣金（往返）** | 单边 × 2 | **200元** |
| **滑点（单边）** | slippage × multiplier | 2 × 1000 = **2,000元** |
| **滑点（往返）** | 单边 × 2 | **4,000元** |
| **总成本** | 佣金 + 滑点 | **4,200元/笔** |
| **成本比例** | 总成本 / 持仓价值 | 4,200 / 500,000 = **0.84%** |

### 阈值建议

| 持仓周期 | 平均波动 | 建议阈值 | 说明 |
|---------|---------|---------|------|
| **5-bar** | 0.3% | 1.2% | 成本0.84% + 利润0.36% |
| **10-bar** | 0.5% | 1.0% | 成本0.84% + 利润0.16% |
| **20-bar** | 1.0% | 1.2% | 成本0.84% + 利润0.36% |
| **30-bar** | 1.5% | 1.5% | 成本0.84% + 利润0.66% |

### 样本比例参考

| 阈值 | 预期正样本比例 | 绝对数量（37万bar） | 评估 |
|------|--------------|-------------------|------|
| **0.5%** | 5-10% | 18,500-37,000 | ✅ 样本充足 |
| **0.8%** | 2-5% | 7,400-18,500 | ✅ 样本充足 |
| **1.0%** | 0.5-2% | 1,850-7,400 | ✅ 可接受 |
| **1.2%** | 0.2-0.5% | 740-1,850 | ⚠️ 样本较少 |
| **1.5%** | 0.1-0.2% | 370-740 | ❌ 样本太少 |

---

## 🎯 最佳实践流程

### 第1步: 训练前准备

```bash
# 1. 验证配置
python -c "from config import CONFIG, validate_config; validate_config(CONFIG)"

# 2. 检查数据
python check_data.py  # 确认数据完整性

# 3. 备份旧模型
cp *.pkl backup/
```

### 第2步: 训练

```bash
# 运行训练
python train_sc00_fast.py | tee train.log

# 提取关键信息
echo "训练完成，请记录以下信息："
grep "做多样本:" train.log
grep "测试集 AUC:" train.log
grep "模型文件:" train.log
```

### 第3步: 更新配置

```python
# 手动更新config.py
CONFIG['pos_ratio_train'] = 0.004  # 从train.log中获取
```

### 第4步: 回测验证

```bash
# 运行回测
python run_vnpy_backtest_precomputed.py | tee backtest.log

# 检查一致性
echo "请验证以下指标："
grep "做多信号:" backtest.log  # 应接近 pos_ratio_train
grep "总交易:" backtest.log
grep "总收益:" backtest.log
```

### 第5步: 结果分析

```bash
# 生成对比报告
python generate_consistency_report.py

# 检查关键指标
# 1. 信号比例是否匹配
# 2. 每笔成本是否在4,000-5,000元
# 3. 训练期和测试期表现是否一致
```

---

## 📚 附录

### A. 快速诊断清单

**症状：回测巨亏（< -100%）**

1. [ ] 检查出场逻辑是否一致（约束1）
2. [ ] 检查交易成本是否包含在标签（约束2）
3. [ ] 检查佣金计算方式（约束3）
4. [ ] 检查滑点是否过大（建议≤2点）

**症状：回测0交易**

1. [ ] 检查信号阈值（约束4）
2. [ ] 检查训练样本比例（约束6）
3. [ ] 检查模型是否正确加载

**症状：训练/测试期差异巨大**

1. [ ] 检查是否过拟合（AUC差异）
2. [ ] 检查正则化参数
3. [ ] 延长训练周期

### B. 相关文件清单

**本次一致性修复产生的文档**:
1. `CONSISTENCY_FIX_REPORT.md` - Phase 1修复报告
2. `PHASE2_CRITICAL_BUG_ANALYSIS.md` - Phase 2-3诊断
3. `FINAL_ROOT_CAUSE_ANALYSIS.md` - 根本原因分析
4. `FINAL_CONSISTENCY_REPORT.md` - 最终总结
5. `TRAINING_BACKTEST_CONSISTENCY_SPECIFICATION.md` - 本规范文档

**代码文件**:
1. `train_sc00_fast.py` - 训练脚本（最终版）
2. `run_vnpy_backtest_precomputed.py` - 回测脚本（最终版）
3. `config.py` - 配置文件（需创建）

### C. 参考资料

**VnPy文档**: https://www.vnpy.com/docs/
**XGBoost文档**: https://xgboost.readthedocs.io/
**期货交易规则**: 参考各交易所官方文档

---

## 🔄 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|---------|
| v1.0 | 2026-02-02 | 初始版本，总结4轮修复经验 |

---

**文档维护者**: CTA-Quant项目组
**最后更新**: 2026-02-02 08:35
**联系方式**: 参考项目README

---

## ⚡ 快速参考卡

### 训练前3必查

1. ✅ **forward_window == holding_period**
2. ✅ **threshold >= 成本(0.84%) + 利润(0.16%)**
3. ✅ **正样本 >= 0.3% 且 >= 1000个**

### 回测前3必查

1. ✅ **percentile == (1 - pos_ratio_train) × 100**
2. ✅ **佣金 = price × multiplier × rate**
3. ✅ **使用 entry_price_stored 独立变量**

### 发现问题3步走

1. **对比日志**: 训练样本比例 vs 回测信号比例
2. **检查成本**: 每笔亏损 ≈ 4,200元 = 正常
3. **验证逻辑**: 训练和回测的出场逻辑是否完全相同

---

**请在每次训练前阅读本文档的"强制约束"部分！**
