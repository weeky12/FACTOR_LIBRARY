# Phase 2 关键BUG分析报告

**生成时间**: 2026-02-02 08:25

**问题**: 产生了交易信号，但收益为-11,618%

---

## 回测结果对比

### Phase 1 vs Phase 2

| 指标 | Phase 1 (阈值1.2%) | Phase 2 (阈值1.0% + Percentile) |
|------|-------------------|--------------------------------|
| **训练期收益** | 0.00% (0交易) | **-11,618%** (1421交易) |
| **测试期收益** | 0.00% (0交易) | **-1,621%** (195交易) |
| **做多信号数** | 0 | 6,546 (2%) |
| **样本平衡** | ❌ 0.2%正类 | ✅ 0.4%正类 |
| **信号生成** | ❌ 无交易 | ✅ 产生信号但巨亏 |

---

## BUG诊断

### 怀疑点1: positions数组使用混乱

**当前代码**:
```python
for i in range(1, len(data)):
    # 平仓逻辑
    if current_pos > 0 and i - entry_bar >= holding_period:
        exit_price = open_price[i] - slippage
        pnl_trade = (exit_price - positions[i-1]) * multiplier * current_pos

        # 佣金计算
        commission_entry = positions[i-1] * multiplier * current_pos * commission_rate
        commission_exit = exit_price * multiplier * current_pos * commission_rate
        total_commission = commission_entry + commission_exit

        pnl[i] += pnl_trade - total_commission

        current_pos = 0
        positions[i] = 0
        entry_bar = -1

    # 开仓逻辑
    elif signals[i-1] == 1 and current_pos == 0:
        entry_price = open_price[i] + slippage
        current_pos = 1
        positions[i] = entry_price
        entry_bar = i
        # 注意：开仓时没有扣除佣金！

    else:
        positions[i] = positions[i-1]
```

**问题分析**:
1. **positions数组用途不明确**：
   - 有时存储entry_price（开仓时）
   - 有时存储0（平仓时）
   - 有时继承上一个值（持仓时）

2. **`positions[i-1]`不一定是entry_price**：
   - 在持仓期间，positions[i-1]会一直是entry_price
   - 但在循环逻辑中可能被覆盖

3. **佣金计算问题**：
   - 开仓时没有扣除佣金
   - 平仓时计算了两次佣金（entry+exit）
   - 但实际应该在开仓时扣一次，平仓时扣一次

### 怀疑点2: 信号与执行的时间错位

**代码**:
```python
# 平仓逻辑先执行
if current_pos > 0 and i - entry_bar >= holding_period:
    # 平仓
    ...

# 开仓逻辑后执行
elif signals[i-1] == 1 and current_pos == 0:
    # 开仓
    entry_bar = i
    ...
```

**潜在问题**:
- 如果在bar i平仓，然后立即在bar i开仓
- entry_bar会被重置为i
- 下次检查`i - entry_bar >= 10`时，i已经前进
- 可能导致持仓周期计算错误

### 怀疑点3: 滑点方向错误

**代码**:
```python
# 开多
entry_price = open_price[i] + slippage  # 正确：买入时加滑点

# 平多
exit_price = open_price[i] - slippage  # 正确：卖出时减滑点
```

滑点方向看起来是对的。

### 怀疑点4: 每笔交易平均亏损

**统计**:
- 训练期：总PnL = -575万，交易1421次
- 平均每笔亏损：-575万 / 1421 ≈ **-4,050元**

**分析**:
- 初始资金：50,000元
- 单次交易规模：1手 × 1000(multiplier) × 价格(~500) = 50万
- 佣金：50万 × 0.0002 × 2 = 200元
- 滑点：2点 × 2 × 1000 = 4,000元
- **理论成本：约4,200元/笔**

**结论**：**每笔交易平均亏损-4,050元 ≈ 理论成本4,200元**

**这意味着**：
- 策略本身没有盈利能力（扣除成本后净亏）
- 或者佣金/滑点计算有误

---

## 关键发现

### ✅ 交易信号正常

- Percentile 98%阈值工作正常
- 产生了2%的做多信号（符合预期）
- 信号数量合理

### ❌ 交易执行有问题

**可能的原因**:

1. **positions数组逻辑错误** (可能性：60%)
   - entry_price没有正确保存
   - 导致PnL计算错误

2. **佣金扣除时机错误** (可能性：30%)
   - 开仓时未扣佣金
   - 平仓时扣了两次
   - 导致总成本翻倍

3. **滑点过大** (可能性：10%)
   - 2点滑点 = 4,000元成本
   - 可能过于保守

---

## 修复建议

### P0 - 立即修复（必须）

#### 方案：简化positions数组逻辑

**不使用positions数组存储entry_price**，改用独立变量：

```python
current_pos = 0
entry_price_stored = 0  # 专门存储开仓价格
entry_bar = -1
trades = []

for i in range(1, len(data)):
    # 平仓逻辑
    if current_pos > 0 and i - entry_bar >= holding_period:
        # 使用专门存储的entry_price
        exit_price = open_price[i] - slippage
        pnl_trade = (exit_price - entry_price_stored) * multiplier * current_pos

        # 佣金分开计算
        commission_exit = exit_price * multiplier * current_pos * commission_rate

        pnl[i] += pnl_trade - commission_exit

        trades.append({
            'datetime': data['datetime'].iloc[i],
            'direction': 'sell',
            'price': exit_price,
            'pnl_trade': pnl_trade,
            'commission': commission_exit,
            'holding_bars': i - entry_bar
        })

        current_pos = 0
        entry_price_stored = 0
        entry_bar = -1

    # 开仓逻辑
    elif signals[i-1] == 1 and current_pos == 0:
        entry_price = open_price[i] + slippage
        entry_price_stored = entry_price  # 存储开仓价格
        current_pos = 1
        entry_bar = i

        # 扣除开仓佣金
        commission_entry = entry_price * multiplier * commission_rate
        pnl[i] -= commission_entry

        trades.append({
            'datetime': data['datetime'].iloc[i],
            'direction': 'buy',
            'price': entry_price,
            'commission': commission_entry,
            'holding_bars': 0
        })
```

**关键改进**:
1. 使用`entry_price_stored`独立存储开仓价格
2. 开仓时立即扣除佣金
3. 平仓时只扣平仓佣金
4. 删除positions数组（不再使用）

---

## 下一步行动

1. **立即修复回测代码**（方案P0）
2. **重新运行回测**
3. **验证每笔交易PnL**
4. **生成最终一致性报告**

**预期结果**:
- 收益不再是-11,618%
- 每笔交易PnL合理（成本约4,200元）
- 如果策略本身无盈利能力，应该接近0收益（扣除成本后）

---

**报告生成**: 2026-02-02 08:25
**下一步**: 执行方案P0修复回测BUG
