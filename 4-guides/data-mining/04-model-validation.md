# 模型验证与性能评估指南

## 文档信息

**来源**: 从 `数据挖掘工作流.md` 拆分
**版本**: v1.1
**拆分日期**: 2026-01-23
**适用范围**: 信号生成、向量化回测、性能指标计算和稳健性测试
**前置阶段**: 模型训练阶段（`03-model-training.md`）
**依赖文档**:
- `backtest_exit_strategy.md` - 信号驱动出场规则
- `vectorized_backtest_standard.md` - 向量化回测标准

---

## 阶段4: 信号生成与回测

### 4.1 信号转换

```python
# 将预测收益率转换为交易信号
def returns_to_signals(y_pred, threshold=0.002):
    """
    收益率预测 → 交易信号

    threshold: 入场阈值（0.2%）
    """
    signals = np.zeros(len(y_pred))
    signals[y_pred > threshold] = 1   # 做多
    signals[y_pred < -threshold] = -1  # 做空

    return signals

# 测试集信号
signals_test = returns_to_signals(y_pred_ensemble_test, threshold=0.002)

print(f"信号分布: 做多={np.sum(signals_test==1)}, 做空={np.sum(signals_test==-1)}, 空仓={np.sum(signals_test==0)}")
```

### 4.2 向量化回测

```python
from backtest_engine import vectorized_backtest  # 假设已实现

backtest_result = vectorized_backtest(
    signals=signals_test,
    prices=df_multi.loc[X_test.index, 'closex'].values,
    opens=df_multi.loc[X_test.index, 'openx'].values,
    multiplier=20,
    commission=3.5,
    slippage=2.0,
    capital=50000
)

print(f"✅ 回测结果（测试集）:")
print(f"   总收益: {backtest_result['total_return']:.2%}")
print(f"   最大回撤: {backtest_result['max_drawdown']:.2%}")
print(f"   Sharpe: {backtest_result['sharpe']:.2f}")
print(f"   胜率: {backtest_result['win_rate']:.2%}")
print(f"   交易次数: {backtest_result['trade_count']}")
```

---

## 10大高价值使用场景

### 场景1: 快速IC加权策略验证（1-2天完成）

**价值说明**:
- ✅ **极速上线**: 无需训练模型,直接使用因子IC加权
- ✅ **低计算成本**: 只需计算IC,单线程即可完成
- ✅ **基准性能**: 通常可达Sharpe 1.0-1.5,为后续优化提供基准
- ✅ **风险最低**: 线性加权逻辑简单透明,易于理解和调试

**适用条件**:
- 初次接触732因子库,需要快速验证有效性
- 本地Windows开发环境（无需服务器）
- 希望1-2天内看到初步结果

**实现步骤**:

```python
# Step 1: 加载数据（1小时）
df_multi = load_factor_data()  # 732列因子 + OHLCV
returns_1m = df_multi['closex'].pct_change()

# Step 2: 计算IC（30分钟）
ic_results = []
for col in df_multi.columns:
    if col.startswith('openx') or col.startswith('closex'):
        continue
    ic, p_val = calculate_factor_ic(df_multi[col], returns_1m)
    ic_results.append({'factor': col, 'ic': ic, 'p_value': p_val})

ic_df = pd.DataFrame(ic_results).sort_values('ic', ascending=False, key=abs)

# Step 3: 使用全部因子（默认不进行筛选）
# ⚠️ 注意：默认使用全部732列因子,不进行筛选
factor_cols = [col for col in df_multi.columns if not col.startswith(('openx', 'closex', 'highx', 'lowx', 'volumex'))]
X = df_multi[factor_cols].fillna(0)

# Step 4: IC加权预测（使用全部因子）
# 计算所有因子的IC作为权重
ic_weights = []
for col in factor_cols:
    ic, _ = calculate_factor_ic(df_multi[col], returns_1m)
    ic_weights.append(ic if not np.isnan(ic) else 0)
ic_weights = np.array(ic_weights)
ic_weights = ic_weights / (np.sum(np.abs(ic_weights)) + 1e-8)  # 归一化

y_pred = np.dot(X.values, ic_weights)

# Step 5: 信号生成 + 回测（30分钟）
signals = np.where(y_pred > 0.002, 1, np.where(y_pred < -0.002, -1, 0))
result = vectorized_backtest(signals, df_multi['openx'].values, ...)

print(f"✅ IC加权策略回测结果:")
print(f"   Sharpe: {result['sharpe']:.2f}  (预期 1.0-1.5)")
print(f"   年化收益: {result['annual_return']:.1%}  (预期 15-30%)")
print(f"   最大回撤: {result['max_drawdown']:.1%}  (预期 8-15%)")
```

**预期指标**:
- Sharpe比率: 1.0 - 1.5
- 年化收益: 15% - 30%
- 最大回撤: 8% - 15%
- 开发时间: 1-2天

---

### 场景2: Ridge回归生产部署（1-2周完成）

**价值说明**:
- ✅ **稳定可靠**: L2正则化抑制过拟合,样本外表现稳定
- ✅ **可解释性强**: 线性模型系数直观,易于向管理层汇报
- ✅ **计算高效**: 训练速度快（秒级）,适合每日重训练
- ✅ **符合监管**: 金融机构常要求模型可解释,Ridge满足要求

**适用条件**:
- 追求稳定性,不需要极致Sharpe（1.5-2.0可接受）
- 需要向非技术人员解释策略逻辑
- 打算每日重训练模型（Ridge训练快）

**实现步骤**:

```python
# Step 1: 时序分割（避免数据泄露）
split_date_train = '2025-06-30'
split_date_val = '2025-09-30'

train_mask = df_multi.index < split_date_train
val_mask = (df_multi.index >= split_date_train) & (df_multi.index < split_date_val)
test_mask = df_multi.index >= split_date_val

X_train, y_train = X[train_mask], y[train_mask]
X_val, y_val = X[val_mask], y[val_mask]
X_test, y_test = X[test_mask], y[test_mask]

# Step 2: 网格搜索最优alpha（使用验证集）
from sklearn.linear_model import Ridge

alphas = [0.1, 1.0, 10.0, 100.0, 1000.0]
best_sharpe = -np.inf
best_alpha = None

for alpha in alphas:
    ridge = Ridge(alpha=alpha)
    ridge.fit(X_train, y_train)
    y_pred_val = ridge.predict(X_val)

    # 回测验证集
    signals_val = returns_to_signals(y_pred_val, threshold=0.002)
    result = vectorized_backtest(signals_val, prices_val, ...)

    if result['sharpe'] > best_sharpe:
        best_sharpe = result['sharpe']
        best_alpha = alpha
        print(f"✅ 更新最佳alpha: {alpha} (Sharpe={best_sharpe:.2f})")

# Step 3: 用最优alpha在train+val上重训练
ridge_final = Ridge(alpha=best_alpha)
ridge_final.fit(
    pd.concat([X_train, X_val]),
    pd.concat([y_train, y_val])
)

# Step 4: 测试集评估
y_pred_test = ridge_final.predict(X_test)
signals_test = returns_to_signals(y_pred_test, threshold=0.002)
result_test = vectorized_backtest(signals_test, prices_test, ...)

print(f"✅ Ridge回归最终结果（测试集）:")
print(f"   最优alpha: {best_alpha}")
print(f"   Sharpe: {result_test['sharpe']:.2f}  (预期 1.5-2.0)")
print(f"   年化收益: {result_test['annual_return']:.1%}  (预期 25-40%)")

# Step 5: 模型持久化
import joblib
joblib.dump(ridge_final, 'ridge_model_v1.pkl')
joblib.dump(selected_cols, 'feature_names_v1.pkl')
```

**预期指标**:
- Sharpe比率: 1.5 - 2.0
- 年化收益: 25% - 40%
- 最大回撤: 6% - 12%
- 开发时间: 1-2周

---

### 场景3: XGBoost+SHAP监管合规方案（2-3周）

**价值说明**:
- ✅ **性能最优**: XGBoost通常可达Sharpe 2.0-2.5,显著优于线性模型
- ✅ **捕获非线性**: 自动发现因子间复杂交互关系
- ✅ **SHAP解释性**: 满足金融监管对模型可解释性的要求（如MiFID II）
- ✅ **特征重要性**: 识别最关键的20-30个因子,简化策略维护

**适用条件**:
- 追求高Sharpe（>2.0）,愿意接受一定复杂度
- 受金融监管约束,需要提供模型解释报告
- 有服务器资源（256核 + 384GB内存）

**预期指标**:
- Sharpe比率: 2.0 - 2.5
- 年化收益: 40% - 60%
- 最大回撤: 5% - 10%
- 开发时间: 2-3周

**监管合规要点**:
- SHAP值可解释每个预测的贡献因子
- 满足MiFID II/GDPR对算法透明性的要求
- 特征重要性排序便于向监管机构解释策略逻辑

---

### 场景4: 多模型Stacking集成（3-4周）

**价值说明**:
- ✅ **极致Sharpe**: 集成IC+Ridge+XGBoost可达Sharpe 2.5-3.0
- ✅ **稳定性最强**: 多模型互补,降低单模型失效风险
- ✅ **适应性强**: 不同市场状态下至少有一个模型表现良好
- ✅ **降低回撤**: 模型多样化减少极端亏损

**适用条件**:
- 追求最高Sharpe（>2.5）,愿意投入3-4周开发
- 有足够计算资源（服务器256核）
- 策略规模较大（管理资金>100万）,值得投入精力优化

**预期指标**:
- Sharpe比率: 2.5 - 3.0（提升15-20%）
- 年化收益: 50% - 70%
- 最大回撤: 4% - 8%
- 胜率: 65% - 70%
- 开发时间: 3-4周

---

## 性能指标详解

### 关键指标定义

```python
def calculate_performance_metrics(equity_curve, trades_df, risk_free_rate=0.03):
    """
    计算完整的性能指标

    参数:
        equity_curve: 权益曲线（时间序列）
        trades_df: 交易记录DataFrame
        risk_free_rate: 无风险利率（年化）

    返回:
        metrics: 性能指标字典
    """
    # 总收益
    total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0]

    # 年化收益
    days = len(equity_curve) / 240  # 假设240根1分钟bar = 1天
    annual_return = (1 + total_return) ** (1 / days) - 1 if days > 0 else 0

    # 最大回撤
    peak = equity_curve[0]
    max_drawdown = 0
    for value in equity_curve:
        if value > peak:
            peak = value
        drawdown = (peak - value) / peak
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    # Sharpe比率
    daily_returns = np.diff(equity_curve) / equity_curve[:-1]
    excess_return = daily_returns.mean() - risk_free_rate / 250
    sharpe = excess_return / (daily_returns.std() + 1e-8) * np.sqrt(250)

    # Calmar比率
    calmar = annual_return / (max_drawdown + 1e-8)

    # 胜率和盈亏比
    winning_trades = trades_df[trades_df['pnl'] > 0]
    losing_trades = trades_df[trades_df['pnl'] < 0]

    win_rate = len(winning_trades) / len(trades_df) if len(trades_df) > 0 else 0

    avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
    avg_loss = abs(losing_trades['pnl'].mean()) if len(losing_trades) > 0 else 0
    profit_factor = avg_win / avg_loss if avg_loss > 0 else 0

    return {
        'total_return': total_return,
        'annual_return': annual_return,
        'sharpe': sharpe,
        'max_drawdown': max_drawdown,
        'calmar': calmar,
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'total_trades': len(trades_df),
        'avg_win': avg_win,
        'avg_loss': avg_loss
    }
```

### 性能基准

**优秀策略标准**:
- Sharpe > 2.0
- 年化收益 > 40%
- 最大回撤 < 10%
- 胜率 > 60%
- Calmar > 3.0

**合格策略标准**:
- Sharpe > 1.5
- 年化收益 > 25%
- 最大回撤 < 15%
- 胜率 > 55%
- Calmar > 2.0

**需要优化**:
- Sharpe < 1.0
- 最大回撤 > 20%
- 胜率 < 50%
- Calmar < 1.0

---

## 稳健性测试清单

### 1. 样本外测试

```python
# 测试集必须严格时序分割,禁止数据泄露
test_start = '2025-10-01'
X_test = X[X.index >= test_start]
y_test = y[y.index >= test_start]

# 确保测试集数据未用于训练
assert X_test.index.min() > X_train.index.max()
```

### 2. 参数敏感性测试

```python
# 测试入场阈值敏感性
thresholds = [0.001, 0.0015, 0.002, 0.0025, 0.003]
sensitivity_results = []

for threshold in thresholds:
    signals = returns_to_signals(y_pred_test, threshold=threshold)
    result = vectorized_backtest(signals, prices_test, ...)
    sensitivity_results.append({
        'threshold': threshold,
        'sharpe': result['sharpe'],
        'return': result['total_return'],
        'drawdown': result['max_drawdown']
    })

# 可视化
import matplotlib.pyplot as plt
df_sens = pd.DataFrame(sensitivity_results)
plt.plot(df_sens['threshold'], df_sens['sharpe'], marker='o')
plt.xlabel('Entry Threshold')
plt.ylabel('Sharpe Ratio')
plt.title('Sharpe vs Entry Threshold')
plt.savefig('sensitivity_threshold.png', dpi=300)
```

### 3. 滑点和手续费压力测试

```python
# 测试不同滑点/手续费下的表现
cost_scenarios = [
    {'slippage': 1, 'commission': 3.0},  # 乐观
    {'slippage': 2, 'commission': 3.5},  # 基准
    {'slippage': 3, 'commission': 4.0},  # 悲观
    {'slippage': 5, 'commission': 5.0},  # 极端
]

stress_results = []
for scenario in cost_scenarios:
    result = vectorized_backtest(
        signals_test,
        prices_test,
        multiplier=20,
        commission=scenario['commission'],
        slippage=scenario['slippage'],
        capital=50000
    )
    stress_results.append({
        'scenario': f"滑点{scenario['slippage']}/手续费{scenario['commission']}",
        'sharpe': result['sharpe'],
        'return': result['total_return']
    })

print("成本压力测试:")
print(pd.DataFrame(stress_results))
```

### 4. 市场环境多样性测试

```python
# 在不同市场环境下测试
periods = {
    '牛市': ('2023-01-01', '2023-06-30'),
    '震荡市': ('2023-07-01', '2023-12-31'),
    '熊市': ('2024-01-01', '2024-06-30'),
    '高波动': ('2024-07-01', '2024-12-31')
}

period_results = []
for period_name, (start, end) in periods.items():
    mask = (X_test.index >= start) & (X_test.index <= end)
    signals_period = signals_test[mask]
    prices_period = prices_test[mask]

    result = vectorized_backtest(signals_period, prices_period, ...)
    period_results.append({
        'period': period_name,
        'sharpe': result['sharpe'],
        'return': result['total_return'],
        'drawdown': result['max_drawdown']
    })

print("不同市场环境表现:")
print(pd.DataFrame(period_results))
```

---

## 常见问题

### Q1: 回测结果过于乐观怎么办？

**A**: 检查以下潜在问题：
1. **未来信息泄露**: 确保信号在bar[i]生成,bar[i+1]执行
2. **滑点设置过低**: 实盘滑点通常2-3跳,回测也应如此
3. **过拟合**: 使用Walk-Forward验证,WFE应>50%
4. **数据质量**: 检查是否存在异常数据点
5. **手续费遗漏**: 确保每笔交易都扣除手续费

### Q2: 测试集Sharpe明显低于训练集？

**A**: 这是正常的性能衰减,但如果下降>50%:
1. **过拟合严重**: 增加正则化,减少特征数量
2. **市场环境变化**: 考虑市场状态自适应模型
3. **Alpha衰减**: 实施在线学习机制
4. **样本选择偏差**: 检查训练集和测试集的市场状态分布

### Q3: 如何确定最优入场阈值？

**A**: 使用验证集网格搜索：
1. 测试阈值范围: 0.0005 ~ 0.005（0.05% ~ 0.5%）
2. 绘制Sharpe vs 阈值曲线
3. 选择验证集Sharpe最高的阈值
4. 在测试集验证该阈值的稳健性
5. 如果测试集Sharpe下降>20%,适当调整阈值

一般经验:
- 阈值过低: 交易频繁,手续费侵蚀利润
- 阈值过高: 信号稀少,错过机会
- 最优范围: 通常在0.001 ~ 0.003之间

---

## 下一步

完成模型验证后,请继续：
- **模型部署阶段**: 参考 `05-deployment.md`
- **实盘监控**: 参考 VnPy实盘策略模板

---

**文档结束**
