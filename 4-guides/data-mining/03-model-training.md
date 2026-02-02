# 模型训练与优化指南

## 文档信息

**来源**: 从 `数据挖掘工作流.md` 拆分
**版本**: v1.1
**拆分日期**: 2026-01-23
**适用范围**: 模型训练、超参数优化、模型集成和解释性分析
**前置阶段**: 特征工程阶段（`02-feature-engineering.md`）
**依赖文档**:
- `backtest_exit_strategy.md` - 信号驱动出场规则
- `vectorized_backtest_standard.md` - 向量化回测标准

---

## 阶段3: 模型训练与验证

### ⚠️ 标准配置引用

**完整参数配置规范**: `7-configs/standard_parameters.md`

**本文档使用的配置**（引用自标准配置）:
- **时间分割**: 训练83%（30个月）/ 验证17%（6个月）（详见第1.1节）
- **XGBoost参数**: 标准配置（详见第3.2节）
- **遗传算法**: 快速验证配置 - 1万个体×10代（详见第2.1节）
- **性能基准**: Sharpe 2.0-2.5（详见第7.2节）

---

### 3.1 数据分割（时间序列）

```python
from sklearn.model_selection import TimeSeriesSplit

# 计算目标变量（5bar未来收益率）
y = df_multi['closex'].pct_change(5).shift(-5)
y = y.fillna(0)

# Train/Val分割（严格时序）
# ⚠️ 引用标准配置: 7-configs/standard_parameters.md 第1.1节（当前配置）
train_end = '2025-06-30'  # 训练集: 2023-01-01 至 2025-06-30（30个月，83%）
val_end = '2025-12-31'    # 验证集: 2025-07-01 至 2025-12-31（6个月，17%）

X_train = df_features_all.loc[:train_end]
y_train = y.loc[:train_end]

X_val = df_features_all.loc[train_end:val_end]
y_val = y.loc[train_end:val_end]

# ⚠️ 无测试集，验证集作为最终评估
# X_test = df_features_all.loc[val_end:]  # 如需测试集可取消注释
# y_test = y.loc[val_end:]

print(f"训练集: {len(X_train)} bars")
print(f"验证集: {len(X_val)} bars")
print(f"测试集: {len(X_test)} bars")
```

### 3.2 方法1: IC加权（快速方案）

**适用场景**: 快速验证、基准性能、简单可解释

```python
from scipy.stats import spearmanr

def ic_weighting(X_train, y_train):
    """IC加权方法"""
    weights = []

    for col in X_train.columns:
        ic, _ = spearmanr(X_train[col], y_train)
        weights.append(ic if not np.isnan(ic) else 0)

    weights = np.array(weights)
    weights = weights / np.sum(np.abs(weights))  # 归一化

    return weights, X_train.columns.tolist()

# 训练IC权重
ic_weights, feature_names = ic_weighting(X_train, y_train)

# 生成信号
y_pred_ic_train = X_train @ ic_weights
y_pred_ic_val = X_val @ ic_weights
y_pred_ic_test = X_test @ ic_weights

print(f"✅ IC加权完成")
print(f"Top 10权重因子:")
top_indices = np.argsort(np.abs(ic_weights))[-10:][::-1]
for idx in top_indices:
    print(f"  {feature_names[idx]:30s}: {ic_weights[idx]:+.4f}")
```

**预期指标**:
- Sharpe比率: 1.0 - 1.5
- 年化收益: 15% - 30%
- 最大回撤: 8% - 15%
- 开发时间: 1-2天

### 3.3 方法2: Ridge回归

**适用场景**: 生产部署、稳定性要求高、每日重训练

```python
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

# 标准化
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled = scaler.transform(X_val)
X_test_scaled = scaler.transform(X_test)

# Ridge超参数搜索
param_grid = {'alpha': [0.1, 1.0, 10.0, 100.0, 1000.0]}
tscv = TimeSeriesSplit(n_splits=5)

ridge_cv = GridSearchCV(
    Ridge(),
    param_grid,
    cv=tscv,
    scoring='neg_mean_squared_error',
    n_jobs=32  # 本地环境可用
)

ridge_cv.fit(X_train_scaled, y_train)

print(f"✅ 最佳alpha: {ridge_cv.best_params_['alpha']}")

# 预测
ridge_model = ridge_cv.best_estimator_
y_pred_ridge_train = ridge_model.predict(X_train_scaled)
y_pred_ridge_val = ridge_model.predict(X_val_scaled)
y_pred_ridge_test = ridge_model.predict(X_test_scaled)

# 特征重要性
feature_importance = pd.DataFrame({
    'feature': X_train.columns,
    'weight': ridge_model.coef_
}).sort_values('weight', key=abs, ascending=False)

print("Top 10特征（Ridge）:")
print(feature_importance.head(10))
```

**预期指标**:
- Sharpe比率: 1.5 - 2.0
- 年化收益: 25% - 40%
- 最大回撤: 6% - 12%
- 开发时间: 1-2周

### 3.4 方法3: XGBoost（最佳性能）

**适用场景**: 追求高Sharpe、非线性关系捕捉、SHAP可解释性

```python
import xgboost as xgb

# XGBoost参数（标准配置）
# ⚠️ 引用: 7-configs/standard_parameters.md 第3.2节
xgb_params = {
    'objective': 'reg:squarederror',
    'max_depth': 5,              # 标准深度
    'learning_rate': 0.05,       # 标准学习率
    'n_estimators': 200,         # 标准树数量
    'subsample': 0.8,            # 行采样比例
    'colsample_bytree': 0.8,     # 列采样比例如果 
    'reg_alpha': 1.0,            # L1正则化
    'reg_lambda': 10.0,          # L2正则化
    'random_state': 42,
    'n_jobs': 256                # 服务器256核
}
# 预期: Sharpe 2.0-2.5, 训练时间10-20分钟

xgb_model = xgb.XGBRegressor(**xgb_params)
xgb_model.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    early_stopping_rounds=20,
    verbose=10
)

# 预测
y_pred_xgb_train = xgb_model.predict(X_train)
y_pred_xgb_val = xgb_model.predict(X_val)
y_pred_xgb_test = xgb_model.predict(X_test)

# SHAP解释
import shap

explainer = shap.TreeExplainer(xgb_model)
shap_values = explainer.shap_values(X_train.iloc[:1000])  # 样本1000条

# 特征重要性（基于SHAP）
feature_importance_shap = pd.DataFrame({
    'feature': X_train.columns,
    'shap_importance': np.abs(shap_values).mean(axis=0)
}).sort_values('shap_importance', ascending=False)

print("Top 10特征（SHAP）:")
print(feature_importance_shap.head(10))

# 保存模型
import joblib
joblib.dump(xgb_model, 'output/xgb_model.pkl')
joblib.dump(scaler, 'output/scaler.pkl')
```

**预期指标**:
- Sharpe比率: 2.0 - 2.5
- 年化收益: 40% - 60%
- 最大回撤: 5% - 10%
- 开发时间: 2-3周

**监管合规要点**:
- SHAP值可解释每个预测的贡献因子
- 满足MiFID II/GDPR对算法透明性的要求
- 特征重要性排序便于向监管机构解释策略逻辑

### 3.5 模型集成（Stacking）

**适用场景**: 追求极致Sharpe、降低单模型风险、提升稳定性

```python
# 集成IC加权 + Ridge + XGBoost
# 使用验证集学习最优权重

from sklearn.linear_model import LinearRegression

# 构建元特征（验证集上的预测）
meta_features_val = np.column_stack([
    y_pred_ic_val,
    y_pred_ridge_val,
    y_pred_xgb_val
])

# 训练元模型（简单线性回归）
meta_model = LinearRegression()
meta_model.fit(meta_features_val, y_val)

print(f"Stacking权重: IC={meta_model.coef_[0]:.3f}, Ridge={meta_model.coef_[1]:.3f}, XGB={meta_model.coef_[2]:.3f}")

# 测试集集成预测
meta_features_test = np.column_stack([
    y_pred_ic_test,
    y_pred_ridge_test,
    y_pred_xgb_test
])

y_pred_ensemble_test = meta_model.predict(meta_features_test)

print("✅ 阶段3完成: 模型训练")
```

**预期指标**:
- Sharpe比率: 2.5 - 3.0（提升15-20%）
- 年化收益: 50% - 70%
- 最大回撤: 4% - 8%
- 胜率: 65% - 70%
- 开发时间: 3-4周

---

### 3.6 方法5: 规则触发型无权重因子（B方案）

**适用场景**: 需要强可解释性、规则驱动、无需学习权重

**要点**:
- 因子先做规则筛选（稳定性/对称性/冗余过滤）
- 不做权重学习，使用规则触发计票
- 输出具体因子列表与回测指标（收益/夏普/回撤/胜率/交易次数）

```python
import numpy as np

# 1) 明确使用的因子（规则筛选后的列表）
selected_factors = [
    # 示例：请替换为你实际保留的因子名
    'rsi_1m', 'rsi_5m', 'adx_15m', 'atr_pct_1m', 'mom_5m'
]
print("✅ 使用因子列表:")
for name in selected_factors:
    print(f" - {name}")

# 2) 规则触发（无权重，计票）
# 以多空对称规则为例，构造多/空触发条件（True/False）
long_rules = [
    df_features_all['rsi_1m'] < 30,
    df_features_all['rsi_5m'] < 40,
    df_features_all['adx_15m'] > 25
]
short_rules = [
    df_features_all['rsi_1m'] > 70,
    df_features_all['rsi_5m'] > 60,
    df_features_all['adx_15m'] > 25
]

long_votes = np.column_stack(long_rules).sum(axis=1)
short_votes = np.column_stack(short_rules).sum(axis=1)
min_votes = 2  # 触发门槛

signal = np.where(
    long_votes >= min_votes, 1,
    np.where(short_votes >= min_votes, -1, 0)
)

# 3) 回测验证（信号驱动出场）
backtest_results = vectorized_backtest(
    signal,
    prices=df_multi['close'].values,
    # 其他参数按项目标准填充
)

# 4) 输出关键指标
print(f"收益: {backtest_results['annual_return']:.2%}")
print(f"夏普: {backtest_results['sharpe']:.2f}")
print(f"最大回撤: {backtest_results['max_drawdown']:.2%}")
print(f"胜率: {backtest_results['win_rate']:.2%}")
print(f"交易次数: {backtest_results['trade_count']}")
```

**说明**:
- 规则触发型不学习权重，适合快速验证和强解释性场景
- 必须严格使用信号驱动出场，避免固定止损止盈

---

## Walk-Forward稳健性测试

**价值说明**:
- ✅ **防止过拟合**: 模拟真实滚动训练场景,检验样本外性能
- ✅ **评估Alpha衰减**: 量化模型性能随时间下降的速度
- ✅ **确定重训周期**: 找到最优的模型更新频率（每日/每周/每月）
- ✅ **投资者信心**: WFE（Walk-Forward Efficiency）>50%可向LP汇报

**适用条件**:
- 策略已通过初步回测,需要验证稳健性
- 准备上实盘前的最后验证环节
- 需要向投资者证明策略不是过拟合

**实现步骤**:

```python
from sklearn.model_selection import TimeSeriesSplit

# Step 1: 设置Walk-Forward参数
n_splits = 5  # 5折时序交叉验证
tscv = TimeSeriesSplit(n_splits=n_splits)

wf_results = []

for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
    print(f"\n=== Fold {fold+1}/{n_splits} ===")

    # 训练集和验证集
    X_train_fold, y_train_fold = X.iloc[train_idx], y.iloc[train_idx]
    X_val_fold, y_val_fold = X.iloc[val_idx], y.iloc[val_idx]

    # 训练模型（以Ridge为例）
    ridge_fold = Ridge(alpha=100.0)
    ridge_fold.fit(X_train_fold, y_train_fold)

    # 验证集预测
    y_pred_val_fold = ridge_fold.predict(X_val_fold)

    # 回测验证集
    signals_val_fold = returns_to_signals(y_pred_val_fold, threshold=0.002)
    result_val_fold = vectorized_backtest(
        signals_val_fold,
        prices.iloc[val_idx].values,
        ...
    )

    wf_results.append({
        'fold': fold + 1,
        'train_start': X.index[train_idx[0]],
        'train_end': X.index[train_idx[-1]],
        'val_start': X.index[val_idx[0]],
        'val_end': X.index[val_idx[-1]],
        'val_sharpe': result_val_fold['sharpe'],
        'val_return': result_val_fold['annual_return'],
        'val_drawdown': result_val_fold['max_drawdown']
    })

    print(f"验证集Sharpe: {result_val_fold['sharpe']:.2f}")

# Step 2: 计算WFE（Walk-Forward Efficiency）
wf_df = pd.DataFrame(wf_results)
avg_val_sharpe = wf_df['val_sharpe'].mean()
std_val_sharpe = wf_df['val_sharpe'].std()

# 对比全样本回测的Sharpe
full_sample_sharpe = 2.1  # 假设全样本回测Sharpe=2.1
wfe = avg_val_sharpe / full_sample_sharpe

print(f"\n✅ Walk-Forward稳健性评估:")
print(f"   全样本Sharpe: {full_sample_sharpe:.2f}")
print(f"   WF平均Sharpe: {avg_val_sharpe:.2f} ± {std_val_sharpe:.2f}")
print(f"   WFE: {wfe:.1%}  (>50%为合格, >70%为优秀)")
print(f"\n   结论: {'✅ 策略稳健,可上实盘' if wfe > 0.5 else '❌ 策略过拟合,需重新优化'}")

# Step 3: 可视化各Fold性能
import matplotlib.pyplot as plt

plt.figure(figsize=(10, 5))
plt.bar(wf_df['fold'], wf_df['val_sharpe'])
plt.axhline(avg_val_sharpe, color='r', linestyle='--', label=f'平均Sharpe={avg_val_sharpe:.2f}')
plt.xlabel('Fold')
plt.ylabel('Sharpe Ratio')
plt.title('Walk-Forward各折Sharpe分布')
plt.legend()
plt.savefig('walk_forward_performance.png', dpi=300)
```

**预期指标**:
- WFE（Walk-Forward Efficiency）: > 50%（合格）,> 70%（优秀）
- 各Fold Sharpe标准差: < 0.5（稳定性好）
- 最差Fold Sharpe: > 1.0（最差情况可接受）

**决策规则**:
- WFE > 70%: ✅ 策略极度稳健,立即上实盘
- WFE 50-70%: ✅ 策略合格,可上实盘但需密切监控
- WFE 30-50%: ⚠️ 策略存在过拟合风险,建议增加正则化（默认使用全部因子）
- WFE < 30%: ❌ 策略严重过拟合,必须重新优化

---

## 市场状态自适应因子加权

**价值说明**:
- ✅ **提升Sharpe 20-30%**: 不同市场状态使用不同因子组合
- ✅ **降低回撤**: 震荡市自动减少趋势因子权重,避免频繁止损
- ✅ **适应性强**: 自动识别6种市场状态（趋势/震荡/挤压/扩张/反转/中枢）
- ✅ **无需人工干预**: 实时根据ADX/ATR等指标切换因子权重

**适用条件**:
- 策略在某些市场环境下表现差（如震荡市回撤大）
- 愿意增加一定复杂度以提升整体表现
- 有历史数据验证不同市场状态的因子表现

**实现步骤**:

```python
# Step 1: 计算市场状态特征
from talib import ADX, ATR

df_multi['adx'] = ADX(df_multi['highx'], df_multi['lowx'], df_multi['closex'], timeperiod=14)
df_multi['atr'] = ATR(df_multi['highx'], df_multi['lowx'], df_multi['closex'], timeperiod=14)
df_multi['atr_pct'] = df_multi['atr'] / df_multi['closex']

# 定义市场状态
def classify_market_state(adx, atr_pct):
    """
    6种市场状态:
    1. 强趋势 (ADX > 25, ATR > 1.5%)
    2. 震荡 (ADX < 20, ATR < 1.0%)
    3. 挤压 (ADX < 20, ATR < 0.5%)
    4. 扩张 (ADX > 25, ATR > 2.0%)
    5. 趋势反转 (ADX 20-25)
    6. 中枢盘整 (其他)
    """
    if adx > 25 and atr_pct > 0.020:
        return 'expansion'  # 扩张
    elif adx > 25 and atr_pct > 0.015:
        return 'strong_trend'  # 强趋势
    elif adx < 20 and atr_pct < 0.005:
        return 'squeeze'  # 挤压
    elif adx < 20 and atr_pct < 0.010:
        return 'oscillation'  # 震荡
    elif 20 <= adx <= 25:
        return 'reversal'  # 趋势反转
    else:
        return 'consolidation'  # 中枢盘整

df_multi['market_state'] = df_multi.apply(
    lambda row: classify_market_state(row['adx'], row['atr_pct']),
    axis=1
)

# Step 2: 分状态训练模型（以Ridge为例）
state_models = {}
state_performance = {}

for state in df_multi['market_state'].unique():
    state_mask = df_multi['market_state'] == state
    X_state = X[state_mask]
    y_state = y[state_mask]

    if len(X_state) < 100:  # 样本不足
        continue

    # 时序分割（80%训练,20%验证）
    split_idx = int(len(X_state) * 0.8)
    X_train_state = X_state.iloc[:split_idx]
    y_train_state = y_state.iloc[:split_idx]
    X_val_state = X_state.iloc[split_idx:]
    y_val_state = y_state.iloc[split_idx:]

    # 训练该状态专用模型
    ridge_state = Ridge(alpha=100.0)
    ridge_state.fit(X_train_state, y_train_state)

    # 验证集评估
    y_pred_val_state = ridge_state.predict(X_val_state)
    signals_val_state = returns_to_signals(y_pred_val_state, threshold=0.002)
    result_state = vectorized_backtest(signals_val_state, prices_val_state, ...)

    state_models[state] = ridge_state
    state_performance[state] = result_state

    print(f"✅ {state}状态: Sharpe={result_state['sharpe']:.2f}, 样本数={len(X_state)}")

# Step 3: 测试集自适应预测
y_pred_adaptive_test = []

for i in range(len(X_test)):
    current_state = df_multi.loc[X_test.index[i], 'market_state']

    if current_state in state_models:
        # 使用该状态专用模型
        model = state_models[current_state]
    else:
        # 降级到全市场模型
        model = ridge_final  # 之前训练的全样本Ridge

    y_pred_i = model.predict(X_test.iloc[[i]])[0]
    y_pred_adaptive_test.append(y_pred_i)

y_pred_adaptive_test = np.array(y_pred_adaptive_test)

# Step 4: 对比自适应 vs 非自适应
signals_adaptive = returns_to_signals(y_pred_adaptive_test, threshold=0.002)
result_adaptive = vectorized_backtest(signals_adaptive, prices_test, ...)

signals_baseline = returns_to_signals(y_pred_ridge_test, threshold=0.002)
result_baseline = vectorized_backtest(signals_baseline, prices_test, ...)

print(f"\n✅ 市场状态自适应效果对比:")
print(f"   基准Ridge Sharpe: {result_baseline['sharpe']:.2f}")
print(f"   自适应Sharpe: {result_adaptive['sharpe']:.2f}")
print(f"   提升: {(result_adaptive['sharpe'] / result_baseline['sharpe'] - 1) * 100:.1f}%")
```

**预期效果**:
- Sharpe提升: 20% - 30%（从2.0提升到2.4-2.6）
- 最大回撤降低: 15% - 25%（从10%降至7.5-8.5%）
- 震荡市表现改善: Sharpe从0.8提升到1.5+
- 扩张市表现维持: Sharpe仍保持2.5+

**关键因子权重调整**:
- 趋势市: 提高momentum、MACD权重
- 震荡市: 提高RSI、Bollinger、mean_reversion权重
- 挤压市: 降低所有因子权重,减少交易频率
- 扩张市: 提高ATR、volatility、breakout因子权重

---

## 在线学习与Alpha衰减缓解

**价值说明**:
- ✅ **延长策略寿命**: 将Alpha半衰期从6个月延长到12-18个月
- ✅ **自动适应**: 无需手动重训,模型持续学习新数据
- ✅ **降低维护成本**: 减少人工干预频率
- ✅ **平滑性能曲线**: 避免重训时的性能突变

**适用条件**:
- 策略已上实盘,需要长期稳定运行
- 观察到明显的Alpha衰减（Sharpe从2.0降至1.5）
- 有实时数据流和计算资源支持增量学习

**实现步骤**:

```python
from sklearn.linear_model import SGDRegressor  # 支持增量学习
import numpy as np

# Step 1: 初始化在线学习模型
online_model = SGDRegressor(
    loss='squared_error',
    penalty='l2',
    alpha=0.001,
    learning_rate='constant',
    eta0=0.01,
    random_state=42
)

# 用历史数据初始化
online_model.fit(X_train, y_train)

# Step 2: 模拟在线学习（每日/每周更新）
# 假设测试集按时间顺序,每100个样本触发一次增量学习
update_frequency = 100  # 每100根bar（约1天）更新一次
alpha_decay_history = []

for i in range(0, len(X_test), update_frequency):
    # 2.1 当前窗口数据
    X_window = X_test.iloc[i:i+update_frequency]
    y_window = y_test.iloc[i:i+update_frequency]

    if len(X_window) == 0:
        break

    # 2.2 预测（用当前模型）
    y_pred_window = online_model.predict(X_window)

    # 2.3 回测性能
    signals_window = returns_to_signals(y_pred_window, threshold=0.002)
    result_window = vectorized_backtest(signals_window, prices_window, ...)

    alpha_decay_history.append({
        'window_start': X_window.index[0],
        'window_end': X_window.index[-1],
        'sharpe': result_window['sharpe'],
        'return': result_window['annual_return']
    })

    # 2.4 增量学习（用真实收益率更新模型）
    online_model.partial_fit(X_window, y_window)

    print(f"✅ 窗口 {i//update_frequency + 1}: Sharpe={result_window['sharpe']:.2f}, 模型已更新")

# Step 3: 对比在线学习 vs 静态模型
# 静态模型（不更新）
ridge_static = Ridge(alpha=100.0)
ridge_static.fit(X_train, y_train)

static_sharpe_history = []
for i in range(0, len(X_test), update_frequency):
    X_window = X_test.iloc[i:i+update_frequency]

    if len(X_window) == 0:
        break

    y_pred_static = ridge_static.predict(X_window)
    signals_static = returns_to_signals(y_pred_static, threshold=0.002)
    result_static = vectorized_backtest(signals_static, prices_window, ...)

    static_sharpe_history.append(result_static['sharpe'])

# 可视化Alpha衰减对比
import matplotlib.pyplot as plt

plt.figure(figsize=(12, 6))
plt.plot([r['sharpe'] for r in alpha_decay_history], label='在线学习', marker='o')
plt.plot(static_sharpe_history, label='静态模型（不更新）', marker='x')
plt.axhline(np.mean([r['sharpe'] for r in alpha_decay_history]), color='g', linestyle='--', label='在线平均')
plt.axhline(np.mean(static_sharpe_history), color='r', linestyle='--', label='静态平均')
plt.xlabel('时间窗口（每窗口约1天）')
plt.ylabel('Sharpe Ratio')
plt.title('在线学习 vs 静态模型：Alpha衰减对比')
plt.legend()
plt.grid(True)
plt.savefig('online_learning_vs_static.png', dpi=300)

print(f"\n✅ Alpha衰减缓解效果:")
print(f"   静态模型平均Sharpe: {np.mean(static_sharpe_history):.2f}")
print(f"   在线学习平均Sharpe: {np.mean([r['sharpe'] for r in alpha_decay_history]):.2f}")
print(f"   性能提升: {(np.mean([r['sharpe'] for r in alpha_decay_history]) / np.mean(static_sharpe_history) - 1) * 100:.1f}%")
```

**预期效果**:
- Alpha衰减速度降低: 从每月-0.1 Sharpe降至每月-0.05 Sharpe
- 平均Sharpe提升: 10% - 15%
- 策略寿命延长: 从6个月延长到12-18个月
- 性能曲线更平滑: 避免重训时的剧烈波动

**实盘部署建议**:
- 更新频率: 每日（240根1分钟bar后）
- 学习率: 0.01（保守）或 0.05（激进）
- 窗口大小: 100-500根bar（平衡稳定性和适应性）
- 监控指标: 如果连续3天Sharpe < 1.0,暂停在线学习并人工检查

---

## 常见问题

### Q1: 应该选择哪个模型？

**A**: 取决于你的目标：
- **快速验证**: IC加权（1-2天）
- **稳定运营**: Ridge回归（1-2周）
- **极致性能**: XGBoost+Stacking（3-4周）
- **监管合规**: XGBoost+SHAP（2-3周）

建议从IC加权开始建立基准,然后逐步升级到Ridge或XGBoost。

### Q2: 如何防止过拟合？

**A**: 多层防护：
1. **时序分割**: 严格Train/Val/Test时序分割
2. **正则化**: Ridge L2正则,XGBoost reg_lambda
3. **Early Stopping**: 验证集20轮不提升则停止
4. **Walk-Forward**: 5折时序交叉验证,WFE>50%
5. **特征选择**: VIF去共线性,SHAP特征重要性

### Q3: 模型需要多久重训一次？

**A**: 取决于Alpha衰减速度：
- **在线学习**: 每日自动更新（推荐）
- **定期重训**: 每月完全重训一次
- **触发式重训**: Sharpe下降>30%时触发
- **季度审查**: 每季度评估是否需要重构模型

建议结合在线学习+季度审查。

---

## 下一步

完成模型训练后,请继续：
- **模型验证阶段**: 参考 `04-model-validation.md`
- **模型部署阶段**: 参考 `05-deployment.md`

---

**文档结束**
