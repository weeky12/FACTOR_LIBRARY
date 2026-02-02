# 特征工程阶段指南

## 文档信息

**来源**: 从 `数据挖掘工作流.md` 拆分
**版本**: v1.1
**拆分日期**: 2026-01-23
**适用范围**: 特征派生、市场状态识别、特征交互和非线性变换
**前置阶段**: 数据准备阶段（`01-data-preparation.md`）
**依赖文档**:
- `初步向量化数据功能.md` - 多周期形态识别
- `规则模型到特征工程转换指南.md` - 理论基础

---

## 阶段2: 特征工程与交互

### ⚠️ 基础因子准备

**完整因子库**: 详见 `4-guides/multi-timeframe/03-factor-computation.md`（已自动加载）

**因子总览**: 244个因子/周期，732列总计（1m/5m/15m三周期）
- 默认使用全部732列因子
- 特征工程基于完整因子库进行派生和组合
- 不建议提前筛选因子，交给模型自动学习重要性

---

### 2.1 规则派生特征

将原始因子转换为规则强度特征,保留信号强弱信息：

```python
# 使用全部因子（df_factors_clean包含全部732列）
df_factors_final = df_factors_clean.copy()

def add_rule_strength_features(df_factors, df_multi):
    """添加规则强度特征"""
    features_enhanced = df_factors.copy()

    # RSI规则强度
    if 'RSI_5m' in df_factors.columns:
        rsi = df_factors['RSI_5m']
        features_enhanced['rsi_oversold_strength'] = np.maximum(0, 30 - rsi) / 30
        features_enhanced['rsi_overbought_strength'] = np.maximum(0, rsi - 70) / 30

    # MACD规则强度
    if 'DIFF' in df_factors.columns and 'closex' in df_multi.columns:
        macd_diff = df_factors['DIFF']
        close_5m = df_multi['closex']
        features_enhanced['macd_golden_strength'] = np.maximum(0, macd_diff) / close_5m

    # ADX趋势强度
    if 'ADX' in df_factors.columns:
        adx = df_factors['ADX']
        features_enhanced['trend_strength'] = (adx - 20) / 30  # 归一化到[-0.67, 1]

    return features_enhanced

df_factors_enhanced = add_rule_strength_features(df_factors_final, df_multi)
print(f"增强后: {df_factors_enhanced.shape[1]} 列")
```

### 2.2 市场Regime特征

添加市场形态识别特征（已在`初步向量化数据功能.md`中实现）：

```python
from docs.初步向量化数据功能 import MultiPeriodFormRecognition

# 添加regime特征
form_recognizer = MultiPeriodFormRecognition()
df_multi_with_regime = form_recognizer.analyze_market_state(df_multi)

# 提取regime相关特征
regime_features = df_multi_with_regime[[
    'market_regime',      # 6种状态
    'current_wave',       # 波浪位置
    'in_zhongshu',        # 是否在中枢
    'bb_squeeze',         # 布林带挤压
    'breakout_up',        # 向上突破
    'breakout_down'       # 向下突破
]]

# One-hot编码market_regime
regime_dummies = pd.get_dummies(df_multi_with_regime['market_regime'], prefix='regime')

# 合并所有特征
df_features_all = pd.concat([
    df_factors_enhanced,
    regime_dummies,
    regime_features[['in_zhongshu', 'bb_squeeze', 'breakout_up', 'breakout_down']]
], axis=1)

print(f"加入regime后: {df_features_all.shape[1]} 列")
```

### 2.3 关键交互特征（可选）

添加少量高价值交互特征：

```python
def add_interaction_features(df):
    """添加关键交互特征（避免组合爆炸）"""
    df_new = df.copy()

    # 趋势 × 成交量（趋势强度需成交量确认）
    if 'ADX' in df.columns and 'volume_ma_ratio_5m' in df.columns:
        df_new['trend_volume_interaction'] = df['ADX'] * df['volume_ma_ratio_5m']

    # RSI × 波动率（超买超卖在低波动时更可靠）
    if 'RSI_5m' in df.columns and 'ATR_pct_5m' in df.columns:
        df_new['rsi_volatility_interaction'] = df['RSI_5m'] * (1 / (df['ATR_pct_5m'] + 0.01))

    # MACD × DKX（双重动量确认）
    if 'MACD_hist' in df.columns and 'DKX' in df.columns:
        df_new['macd_dkx_interaction'] = df['MACD_hist'] * df['DKX']

    return df_new

df_features_all = add_interaction_features(df_features_all)
print(f"✅ 阶段2完成: {df_features_all.shape[1]} 列特征")
```

---

## 高级特征工程技巧

### 多项式特征生成（适用场景8）

**价值说明**:
- ✅ **挖掘隐藏Alpha**: 发现单因子无法捕捉的非线性关系
- ✅ **提升Sharpe 15-25%**: 通过Polynomial Features和Interaction Terms
- ✅ **自动化发现**: 无需手工设计特征,XGBoost自动识别重要交互
- ✅ **可解释性**: SHAP Interaction Values可视化因子协同效应

**适用条件**:
- 线性模型（IC加权、Ridge）性能遇到瓶颈
- 怀疑存在因子间的协同效应（如"趋势 × 成交量"）
- 有足够计算资源处理高维特征（100因子 → 5000+交互项）

**实现步骤**:

```python
from sklearn.preprocessing import PolynomialFeatures
from sklearn.feature_selection import SelectKBest, f_regression

# Step 1: 生成二阶交互特征
poly = PolynomialFeatures(
    degree=2,
    interaction_only=True,  # 只生成交互项,不生成平方项
    include_bias=False
)

X_train_poly = poly.fit_transform(X_train)
X_val_poly = poly.transform(X_val)
X_test_poly = poly.transform(X_test)

print(f"✅ 原始特征: {X_train.shape[1]}列")
print(f"✅ 交互特征: {X_train_poly.shape[1]}列 (包含原始特征 + 交互项)")

# Step 2: 特征选择（保留Top 500交互项）
# 使用F统计量筛选与收益率相关性最强的交互项
selector = SelectKBest(score_func=f_regression, k=500)
X_train_poly_selected = selector.fit_transform(X_train_poly, y_train)
X_val_poly_selected = selector.transform(X_val_poly)
X_test_poly_selected = selector.transform(X_test_poly)

# 获取选中的特征名称
selected_feature_idx = selector.get_support(indices=True)
feature_names_poly = poly.get_feature_names_out(X_train.columns)
selected_feature_names = [feature_names_poly[i] for i in selected_feature_idx]

print(f"✅ 选择后特征: {X_train_poly_selected.shape[1]}列")
print(f"✅ Top 10交互项:")
for name in selected_feature_names[:10]:
    print(f"   - {name}")

# Step 3: 用XGBoost训练（捕捉高阶非线性）
xgb_poly = xgb.XGBRegressor(
    max_depth=6,  # 比基础版深一层
    learning_rate=0.05,
    n_estimators=500,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_lambda=10.0,
    random_state=42,
    n_jobs=256
)

xgb_poly.fit(
    X_train_poly_selected, y_train,
    eval_set=[(X_val_poly_selected, y_val)],
    early_stopping_rounds=20,
    verbose=10
)

# Step 4: SHAP交互分析
explainer_poly = shap.TreeExplainer(xgb_poly)
shap_values_poly = explainer_poly.shap_values(X_train_poly_selected[:1000])

# 计算SHAP交互值（识别协同效应）
shap_interaction_values = explainer_poly.shap_interaction_values(X_train_poly_selected[:100])

# 找出最强交互对
interaction_strength = np.abs(shap_interaction_values).sum(axis=0)
top_interactions_idx = np.argsort(interaction_strength.flatten())[::-1][:20]

print(f"\n✅ Top 10最强特征交互:")
for idx in top_interactions_idx[:10]:
    i, j = np.unravel_index(idx, interaction_strength.shape)
    if i < j:  # 避免重复
        print(f"   {selected_feature_names[i]} × {selected_feature_names[j]}: {interaction_strength[i, j]:.4f}")

# Step 5: 测试集回测
y_pred_poly_test = xgb_poly.predict(X_test_poly_selected)
signals_poly = returns_to_signals(y_pred_poly_test, threshold=0.002)
result_poly = vectorized_backtest(signals_poly, prices_test, ...)

# 对比基础XGBoost
y_pred_base_test = xgb_model.predict(X_test)  # 之前训练的基础XGBoost
signals_base = returns_to_signals(y_pred_base_test, threshold=0.002)
result_base = vectorized_backtest(signals_base, prices_test, ...)

print(f"\n✅ 特征交互增强效果:")
print(f"   基础XGBoost Sharpe: {result_base['sharpe']:.2f}")
print(f"   交互增强XGBoost Sharpe: {result_poly['sharpe']:.2f}")
print(f"   提升: {(result_poly['sharpe'] / result_base['sharpe'] - 1) * 100:.1f}%")
```

**预期效果**:
- Sharpe提升: 15% - 25%（从2.0提升到2.3-2.5）
- 发现关键交互: 如"MACD_diff × volume_ratio"、"RSI × ATR"
- 年化收益提升: 10% - 15%
- 计算成本增加: 训练时间增加2-3倍（但值得）

**典型高价值交互项**:
1. **趋势 × 成交量**: `MACD_diff × volume_ratio` → 突破有效性
2. **RSI × 波动率**: `RSI × ATR_pct` → 震荡市超买超卖可靠性
3. **均线 × 价格位置**: `MA_cross × (close/MA50)` → 趋势强度确认
4. **布林带 × 成交量**: `(close - boll_lower) × volume_surge` → 反弹信号

---

## VIF去共线性+因子宇宙精简（适用场景9）

**价值说明**:
- ✅ **提升模型稳定性**: 移除冗余因子,降低多重共线性
- ✅ **降低过拟合风险**: 从100+因子降至30-50核心因子
- ✅ **加速训练**: 特征减少50-70%,训练速度提升2-5倍
- ✅ **便于维护**: 使用全部因子,模型自动学习重要性

**适用条件**:
- 因子库规模大（100+因子）,怀疑存在高度相关因子
- Ridge回归系数不稳定（每次训练波动大）
- 需要向非技术人员解释策略（因子太多难以说明）

**实现步骤**:

```python
from statsmodels.stats.outliers_influence import variance_inflation_factor
from sklearn.preprocessing import StandardScaler

# Step 1: 标准化因子（VIF计算要求）
scaler = StandardScaler()
X_scaled = pd.DataFrame(
    scaler.fit_transform(X),
    columns=X.columns,
    index=X.index
)

# Step 2: 计算初始VIF
def calculate_all_vif(df):
    """计算所有因子的VIF"""
    vif_data = []
    for i, col in enumerate(df.columns):
        try:
            vif = variance_inflation_factor(df.values, i)
            vif_data.append({'feature': col, 'vif': vif})
        except:
            vif_data.append({'feature': col, 'vif': np.nan})
    return pd.DataFrame(vif_data).sort_values('vif', ascending=False)

vif_initial = calculate_all_vif(X_scaled)
print(f"✅ 初始VIF统计:")
print(f"   平均VIF: {vif_initial['vif'].mean():.2f}")
print(f"   最大VIF: {vif_initial['vif'].max():.2f}")
print(f"   VIF>10的因子数: {(vif_initial['vif'] > 10).sum()}")

# Step 3: 迭代移除高VIF因子
selected_columns = list(X_scaled.columns)
vif_threshold = 5.0  # VIF阈值（常用5或10）
max_iterations = 50

for iteration in range(max_iterations):
    # 计算当前VIF
    vif_current = calculate_all_vif(X_scaled[selected_columns])

    # 找出最大VIF
    max_vif_row = vif_current.loc[vif_current['vif'].idxmax()]

    if max_vif_row['vif'] < vif_threshold or np.isnan(max_vif_row['vif']):
        print(f"✅ 收敛! 所有因子VIF < {vif_threshold}")
        break

    # 移除最大VIF因子
    selected_columns.remove(max_vif_row['feature'])
    print(f"   迭代 {iteration+1}: 移除 {max_vif_row['feature']} (VIF={max_vif_row['vif']:.2f}), 剩余{len(selected_columns)}列")

# Step 4: 最终因子列表
X_vif_filtered = X[selected_columns]

print(f"\n✅ VIF过滤结果:")
print(f"   原始因子数: {X.shape[1]}")
print(f"   过滤后因子数: {X_vif_filtered.shape[1]}")
print(f"   移除因子数: {X.shape[1] - X_vif_filtered.shape[1]}")

vif_final = calculate_all_vif(X_vif_filtered)
print(f"   最终平均VIF: {vif_final['vif'].mean():.2f}")
print(f"   最终最大VIF: {vif_final['vif'].max():.2f}")

# Step 5: 用VIF过滤后的因子重新训练
X_train_vif = X_vif_filtered.loc[X_train.index]
X_val_vif = X_vif_filtered.loc[X_val.index]
X_test_vif = X_vif_filtered.loc[X_test.index]

ridge_vif = Ridge(alpha=100.0)
ridge_vif.fit(X_train_vif, y_train)

y_pred_test_vif = ridge_vif.predict(X_test_vif)
signals_test_vif = returns_to_signals(y_pred_test_vif, threshold=0.002)
result_vif = vectorized_backtest(signals_test_vif, prices_test, ...)

# 对比VIF过滤前后
y_pred_test_full = ridge.predict(X_test)  # 全因子版本
signals_test_full = returns_to_signals(y_pred_test_full, threshold=0.002)
result_full = vectorized_backtest(signals_test_full, prices_test, ...)

print(f"\n✅ VIF过滤效果对比:")
print(f"   全因子({X.shape[1]}列) Sharpe: {result_full['sharpe']:.2f}")
print(f"   VIF过滤({X_vif_filtered.shape[1]}列) Sharpe: {result_vif['sharpe']:.2f}")
print(f"   性能变化: {(result_vif['sharpe'] / result_full['sharpe'] - 1) * 100:+.1f}%")

# Step 6: 保存核心因子列表
with open('core_factors_vif_filtered.txt', 'w') as f:
    f.write(f"# VIF过滤后的核心因子列表 (VIF < {vif_threshold})\n")
    f.write(f"# 总计: {len(selected_columns)} 个因子\n\n")
    for col in selected_columns:
        f.write(f"{col}\n")
```

**预期效果**:
- 使用全部因子: 默认使用全部732列因子,不进行筛选
- 平均VIF: 从15-20降至< 5
- Sharpe变化: 通常持平或轻微提升（+5%以内）
- 训练速度: 提升2-5倍
- 模型稳定性: Ridge系数标准差降低30-50%

**被移除的典型冗余因子**:
- 高度相关的均线: MA5/MA10/MA20中移除MA5和MA10,保留MA20
- RSI不同周期: RSI6/RSI14/RSI21中移除RSI6,保留RSI14和RSI21
- 布林带冗余项: boll_upper/boll_lower/boll_width中移除width（可用upper-lower计算）

---

## 特征工程最佳实践

### 1. 特征标准化

```python
from sklearn.preprocessing import StandardScaler, RobustScaler

# 标准StandardScaler（对异常值敏感）
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_train)

# 或使用RobustScaler（对异常值鲁棒）
robust_scaler = RobustScaler()
X_robust_scaled = robust_scaler.fit_transform(X_train)
```

### 2. 特征重要性分析

```python
# 使用XGBoost内置特征重要性
feature_importance = pd.DataFrame({
    'feature': X_train.columns,
    'importance': xgb_model.feature_importances_
}).sort_values('importance', ascending=False)

print("Top 20特征:")
print(feature_importance.head(20))

# 可视化
import matplotlib.pyplot as plt
plt.figure(figsize=(10, 8))
feature_importance.head(20).plot(x='feature', y='importance', kind='barh')
plt.title('Top 20 Feature Importance')
plt.tight_layout()
plt.savefig('feature_importance.png', dpi=300)
```

### 3. 特征相关性分析

```python
# 计算特征相关矩阵
corr_matrix = X_train.corr()

# 找出高度相关的特征对（|相关系数| > 0.9）
high_corr_pairs = []
for i in range(len(corr_matrix.columns)):
    for j in range(i+1, len(corr_matrix.columns)):
        if abs(corr_matrix.iloc[i, j]) > 0.9:
            high_corr_pairs.append({
                'feature1': corr_matrix.columns[i],
                'feature2': corr_matrix.columns[j],
                'correlation': corr_matrix.iloc[i, j]
            })

high_corr_df = pd.DataFrame(high_corr_pairs)
print(f"发现 {len(high_corr_df)} 对高度相关特征")
print(high_corr_df)
```

---

## 常见问题

### Q1: 应该生成多少个交互特征？

**A**: 取决于计算资源和模型复杂度：
- **保守方案**: 手工设计10-20个关键交互项
- **平衡方案**: 使用`PolynomialFeatures`生成全部二阶项,然后用`SelectKBest`筛选Top 200-500
- **激进方案**: 保留全部交互项（可能上万个）,让XGBoost自动选择

建议从平衡方案开始,根据性能提升决定是否扩展。

### Q2: VIF过滤会损失重要信息吗？

**A**: 不会,因为：
1. 高VIF因子是高度相关的,移除其中之一不会丢失信息
2. VIF过滤保留的是"代表性"因子,而非"最优"因子
3. 实践中VIF过滤后性能通常持平或略有提升

如担心信息丢失,可设置较高的VIF阈值（如10）而非5。

### Q3: 市场Regime特征是否必需？

**A**: 不是必需,但强烈推荐：
- **提升Sharpe**: 通常可提升10-20%
- **降低回撤**: 在不利市场状态下自动减仓
- **适应性强**: 不同市场环境使用不同因子组合

如果策略已在震荡市和趋势市都表现良好,可以跳过此步骤。

---

## 下一步

完成特征工程后,请继续：
- **模型训练阶段**: 参考 `03-model-training.md`
- **信号生成与回测**: 参考 `04-model-validation.md`

---

**文档结束**
