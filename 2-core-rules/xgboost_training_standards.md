---
title: XGBoost训练标准规范 - 特征处理、输出要求和回测验证
version: 2.0.1
date: 2026-01-29
parent_doc: 732_factors_mandatory.md
priority: P0 (最高优先级)
enforcement: MANDATORY (强制执行)
keywords: XGBoost, 机器学习, 模型训练, 特征重要性, 因子筛选, 回测验证
auto_load: true
triggers: xgboost, XGBoost, 机器学习, 模型训练
---

# XGBoost训练标准规范

## 📋 文档说明

本文档是 `732_factors_mandatory.md` 的配套文档，规定XGBoost训练过程中的强制要求，包括数据准备、输出规范和回测验证。

**主规则文档**: `2-core-rules/732_factors_mandatory.md` - 594列因子强制规则

**相关文档**:
- **因子验证**: `2-core-rules/594_factors_verification.md` - 因子验证规范
- **P0因子设计**: `temp/P0优先级因子设计.md` - P0因子详细设计

---

## 📑 目录

1. [常见错误及规避](#常见错误及规避)
2. [XGBoost训练后标准输出](#xgboost训练后标准输出)
3. [完整示例代码](#完整示例代码)

---

## ⚠️ 常见错误及规避（XGBoost训练阶段）

### 🚨 错误1：DataFrame包含非数值列（datetime）- **重复高发错误**

**问题描述**：
在准备XGBoost训练数据时，直接将包含`datetime`列的DataFrame传入模型，导致训练失败。

**错误信息**：
```python
ValueError: DataFrame.dtypes for data must be int, float, bool or category.
When categorical type is supplied, DMatrix parameter `enable_categorical` must be set to `True`.
# 或
ValueError: could not convert string to float: '2023-01-01 09:30:00'
```

**根本原因**：
- XGBoost只接受数值类型（int/float）或类别类型（category）
- `datetime`列是时间戳类型，不能直接用于训练
- 即使转为字符串，XGBoost也无法处理

---

### ✅ 正确解决方案（3种方法）

#### 方法1：排除非数值列（推荐）

```python
# ✅ 正确：明确排除datetime和future_return
feature_cols = [col for col in df_features.columns
                if col not in ['datetime', 'future_return']]

X_train = df_train[feature_cols]
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

# 验证：确保没有非数值列
print(f"特征列数: {len(feature_cols)}")
print(f"数据类型: {X_train.dtypes.unique()}")  # 应该只有 float64/int64
assert all(dtype in ['float64', 'int64', 'float32', 'int32']
           for dtype in X_train.dtypes), "存在非数值列！"
```

---

#### 方法2：显式选择数值列

```python
# ✅ 正确：只选择数值类型的列
X_train = df_train.select_dtypes(include=[np.number])
y_train = df_train['future_return']

# 移除target列（如果还在X中）
if 'future_return' in X_train.columns:
    X_train = X_train.drop('future_return', axis=1)

X_val = df_val.select_dtypes(include=[np.number])
if 'future_return' in X_val.columns:
    X_val = X_val.drop('future_return', axis=1)

print(f"特征列: {X_train.columns.tolist()}")
print(f"特征维度: {X_train.shape}")
```

---

#### 方法3：转换为numpy数组

```python
# ✅ 正确：转换为numpy数组（自动排除非数值列）
feature_cols = [col for col in df_features.columns
                if col not in ['datetime', 'future_return']]

X_train = df_train[feature_cols].values  # 转numpy数组
y_train = df_train['future_return'].values
X_val = df_val[feature_cols].values
y_val = df_val['future_return'].values

print(f"X_train类型: {type(X_train)}")  # <class 'numpy.ndarray'>
print(f"X_train形状: {X_train.shape}")  # (50000, 594)
```

---

### ❌ 错误示例（禁止）

```python
# ❌ 错误：直接使用所有列（包含datetime）
feature_cols = [col for col in df_features.columns]  # 包含datetime！
X_train = df_train[feature_cols]  # 会报错
y_train = df_train['future_return']

# ❌ 错误：假设datetime已经被移除（但实际没有）
X_train = df_train  # 如果df_train包含datetime，会报错

# ❌ 错误：试图将datetime转为数值
df_train['datetime'] = pd.to_datetime(df_train['datetime']).astype(int)
# 这会把datetime转为纳秒级整数，导致数值范围过大，影响模型训练
```

---

### 🔍 强制检查清单（训练前必查）

在执行XGBoost训练前，AI必须：

- [ ] **1. 明确排除datetime列**
  ```python
  # 在特征选择时，显式排除datetime
  feature_cols = [col for col in df_features.columns
                  if col not in ['datetime', 'future_return']]
  ```

- [ ] **2. 验证特征数量**
  ```python
  # 特征数量应为586-606（不含datetime和future_return）
  assert 586 <= len(feature_cols) <= 606, \
      f"特征数量错误: {len(feature_cols)}列"
  ```

- [ ] **3. 验证数据类型**
  ```python
  # 所有特征必须是数值类型
  if isinstance(X_train, pd.DataFrame):
      assert X_train.select_dtypes(include=[np.number]).shape[1] == X_train.shape[1], \
          "存在非数值列！"
  ```

- [ ] **4. 输出特征列表前10列（供检查）**
  ```python
  print(f"特征列前10: {feature_cols[:10]}")
  print(f"特征总数: {len(feature_cols)}")
  print(f"X_train形状: {X_train.shape}")  # 应为 (N, 586-606)
  ```

---

### 💡 最佳实践建议

#### 1. 在数据准备阶段就分离datetime

```python
# ✅ 推荐：在开始就分离时间列和特征列
datetime_col = df['datetime']
feature_cols = [col for col in df.columns
                if col not in ['datetime', 'future_return']]
df_features = df[feature_cols]
```

---

#### 2. 使用统一的特征提取函数

```python
def prepare_xgboost_data(df_train, df_val):
    """统一的XGBoost数据准备函数"""
    # 排除非特征列
    exclude_cols = ['datetime', 'future_return']
    feature_cols = [col for col in df_train.columns
                    if col not in exclude_cols]

    # 提取特征和目标
    X_train = df_train[feature_cols]
    y_train = df_train['future_return']
    X_val = df_val[feature_cols]
    y_val = df_val['future_return']

    # 验证
    assert 586 <= len(feature_cols) <= 606, "特征数量错误"
    assert X_train.select_dtypes(include=[np.number]).shape[1] == len(feature_cols)

    return X_train, y_train, X_val, y_val, feature_cols
```

---

#### 3. 在日志中明确记录排除的列

```python
print(f"\n{'='*60}")
print(f"📊 XGBoost训练数据准备")
print(f"{'='*60}")
print(f"原始列数: {len(df_train.columns)}")
print(f"排除列: datetime, future_return")
print(f"特征列数: {len(feature_cols)} (应为586-606)")
print(f"训练集: X_train {X_train.shape}, y_train {y_train.shape}")
print(f"验证集: X_val {X_val.shape}, y_val {y_val.shape}")
print(f"{'='*60}\n")
```

---

### 🚨 AI执行强制要求

在生成任何XGBoost训练代码时，AI **必须**：

1. ✅ **明确排除datetime列**（不得假设用户已排除）
2. ✅ **使用上述3种方法之一**（禁止直接传入所有列）
3. ✅ **添加数据类型验证**（assert语句）
4. ✅ **输出特征数量和前10列**（供人工检查）

**禁止行为**：
- ❌ 不得假设DataFrame已经处理好（必须显式排除）
- ❌ 不得跳过数据类型验证
- ❌ 不得在注释中说"理论上应该没有datetime"，但不验证

---

## 📊 XGBoost训练后标准输出（强制要求）

### 🚨 问题：默认输出F1/F2抽象特征名，无法理解具体因子和效果

**用户痛点**：
- ❌ 特征重要性显示 "F1, F2, F3..." - 不知道具体是什么因子
- ❌ 只有准确率/AUC - 不知道实际交易效果
- ❌ 缺少回测指标 - 收益、最大回撤、夏普、胜率等关键指标

**解决方案**：训练后必须输出以下内容 ✅

---

### ✅ 必须输出1：Top特征重要性（显示真实因子名）

```python
def print_feature_importance(model, feature_cols, top_n=30):
    """
    输出特征重要性分析（显示真实因子名）

    参数:
        model: 训练好的XGBoost模型
        feature_cols: 特征列名列表（真实因子名）
        top_n: 显示前N个重要特征

    返回:
        DataFrame: 特征重要性排序结果
    """
    # 获取特征重要性
    importance = model.feature_importances_

    # 创建DataFrame并排序
    feature_importance_df = pd.DataFrame({
        'feature': feature_cols,
        'importance': importance
    }).sort_values('importance', ascending=False)

    # 输出Top特征
    print("\n" + "="*80)
    print(f"📊 Top {top_n} 重要特征")
    print("="*80)
    print(f"{'排名':<6} {'因子名称':<40} {'重要性':>12} {'累计占比':>12}")
    print("-"*80)

    cumsum = 0
    for i, row in feature_importance_df.head(top_n).iterrows():
        cumsum += row['importance']
        print(f"{i+1:<6} {row['feature']:<40} {row['importance']:>12.6f} {cumsum:>11.2%}")

    print("="*80)
    print(f"Top {top_n} 累计贡献: {cumsum:.2%}")
    print("="*80 + "\n")

    return feature_importance_df


# ✅ 使用示例（训练后立即调用）
feature_importance_df = print_feature_importance(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 真实因子名列表
    top_n=30
)
```

**输出示例**：
```
================================================================================
📊 Top 30 重要特征
================================================================================
排名     因子名称                                      重要性       累计占比
--------------------------------------------------------------------------------
1      rsi_14_1m                                     0.034567       3.46%
2      macd_fast_5m                                  0.028934       6.35%
3      ema_20_15m                                    0.024512       8.80%
4      atr_pct_1m                                    0.021845      11.00%
5      volume_ma_ratio_5m                            0.019234      12.92%
...
30     bollinger_width_15m                           0.005234      67.82%
================================================================================
Top 30 累计贡献: 67.82%
================================================================================
```

---

### ✅ 必须输出2：回测验证（详细绩效指标）

```python
def backtest_xgboost_predictions(df, predictions, threshold=0.5):
    """
    使用XGBoost预测结果进行回测验证

    参数:
        df: 原始数据（包含价格信息）
        predictions: XGBoost预测概率 (0-1之间)
        threshold: 做多阈值（默认0.5）

    返回:
        dict: 回测结果字典（包含收益、最大回撤、夏普、胜率等）
    """
    # 1. 生成交易信号
    signals = np.where(predictions > threshold, 1, 0)

    # 2. 向量化回测
    open_price = df['open'].values
    close_price = df['close'].values

    # 入场点：信号产生的下一根K线开盘价
    entry_indices = np.where(signals[:-1] == 1)[0]
    entry_prices = open_price[entry_indices + 1] + 2  # +2滑点

    # 出场点：持仓10根K线后（可调整）
    exit_window = 10
    exit_indices = entry_indices + exit_window + 1
    exit_indices = np.clip(exit_indices, 0, len(close_price) - 1)
    exit_prices = close_price[exit_indices] - 2  # -2滑点

    # 3. 计算每笔交易盈亏
    multiplier = 20  # 合约乘数
    commission_rate = 0.0001  # 万分之一手续费

    pnls = []
    for entry_price, exit_price in zip(entry_prices, exit_prices):
        # 毛利润
        gross_pnl = (exit_price - entry_price) * multiplier
        # 手续费
        commission = (entry_price + exit_price) * multiplier * commission_rate
        # 净利润
        net_pnl = gross_pnl - commission
        pnls.append(net_pnl)

    pnls = np.array(pnls)

    # 4. 计算绩效指标
    total_trades = len(pnls)
    winning_trades = (pnls > 0).sum()
    losing_trades = (pnls < 0).sum()

    total_pnl = pnls.sum()
    win_rate = winning_trades / total_trades if total_trades > 0 else 0

    avg_win = pnls[pnls > 0].mean() if winning_trades > 0 else 0
    avg_loss = pnls[pnls < 0].mean() if losing_trades > 0 else 0
    profit_factor = abs(pnls[pnls > 0].sum() / pnls[pnls < 0].sum()) if losing_trades > 0 else 0

    # 计算累计收益曲线
    cumulative_pnl = np.cumsum(pnls)

    # 最大回撤
    running_max = np.maximum.accumulate(cumulative_pnl)
    drawdown = cumulative_pnl - running_max
    max_drawdown = drawdown.min()
    max_drawdown_pct = (max_drawdown / running_max[np.argmin(drawdown)]) if running_max[np.argmin(drawdown)] > 0 else 0

    # 夏普比率（简化版，假设无风险利率=0）
    if pnls.std() > 0:
        sharpe_ratio = (pnls.mean() / pnls.std()) * np.sqrt(252)  # 年化
    else:
        sharpe_ratio = 0

    # 5. 输出详细报告
    print("\n" + "="*80)
    print("📈 XGBoost策略回测结果")
    print("="*80)

    print(f"\n【交易统计】")
    print(f"  总交易次数: {total_trades} 笔")
    print(f"  盈利次数: {winning_trades} 笔")
    print(f"  亏损次数: {losing_trades} 笔")
    print(f"  胜率: {win_rate:.2%}")

    print(f"\n【盈亏统计】")
    print(f"  总盈亏: {total_pnl:,.2f} 元")
    print(f"  平均盈利: {avg_win:,.2f} 元/笔")
    print(f"  平均亏损: {avg_loss:,.2f} 元/笔")
    print(f"  盈亏比: {abs(avg_win/avg_loss):.2f}" if avg_loss != 0 else "  盈亏比: N/A")
    print(f"  盈利因子: {profit_factor:.2f}")

    print(f"\n【风险指标】")
    print(f"  最大回撤: {max_drawdown:,.2f} 元 ({max_drawdown_pct:.2%})")
    print(f"  夏普比率: {sharpe_ratio:.2f}")

    print(f"\n【收益指标】")
    initial_capital = 100000  # 假设初始资金10万
    total_return = total_pnl / initial_capital
    print(f"  收益率: {total_return:.2%} (假设初始资金10万)")
    print(f"  最终资金: {initial_capital + total_pnl:,.2f} 元")

    print("="*80 + "\n")

    return {
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'max_drawdown': max_drawdown,
        'max_drawdown_pct': max_drawdown_pct,
        'sharpe_ratio': sharpe_ratio,
        'total_return': total_return,
        'cumulative_pnl': cumulative_pnl
    }


# ✅ 使用示例（训练后立即调用）
# 1. 获取预测概率
y_pred_proba = xgb_model.predict_proba(X_val)[:, 1]

# 2. 回测验证
backtest_results = backtest_xgboost_predictions(
    df=df_val,  # 验证集数据
    predictions=y_pred_proba,
    threshold=0.5
)
```

**输出示例**：
```
================================================================================
📈 XGBoost策略回测结果
================================================================================

【交易统计】
  总交易次数: 1,234 笔
  盈利次数: 723 笔
  亏损次数: 511 笔
  胜率: 58.59%

【盈亏统计】
  总盈亏: 127,345.60 元
  平均盈利: 456.78 元/笔
  平均亏损: -312.45 元/笔
  盈亏比: 1.46
  盈利因子: 1.82

【风险指标】
  最大回撤: -12,345.67 元 (-10.23%)
  夏普比率: 2.34

【收益指标】
  收益率: 127.35% (假设初始资金10万)
  最终资金: 227,345.60 元
================================================================================
```

---

### ✅ 必须输出3：完整训练报告

```python
def generate_full_training_report(model, feature_cols, X_val, y_val, df_val):
    """
    生成完整的XGBoost训练报告

    包括：
    1. Top特征重要性（真实因子名）
    2. 回测验证结果（详细绩效指标）
    3. 模型保存路径

    参数:
        model: 训练好的XGBoost模型
        feature_cols: 特征列名列表
        X_val: 验证集特征
        y_val: 验证集标签
        df_val: 验证集完整数据（包含价格）
    """
    from datetime import datetime
    import pickle

    print("\n" + "="*80)
    print("🎯 XGBoost训练完整报告")
    print("="*80 + "\n")

    # 1. 特征重要性
    feature_importance_df = print_feature_importance(model, feature_cols, top_n=30)

    # 2. 回测验证
    y_pred_proba = model.predict_proba(X_val)[:, 1]
    backtest_results = backtest_xgboost_predictions(df_val, y_pred_proba, threshold=0.5)

    # 3. 保存模型和报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    model_path = f"xgb_model_{timestamp}.pkl"

    with open(model_path, 'wb') as f:
        pickle.dump({
            'model': model,
            'feature_cols': feature_cols,
            'feature_importance': feature_importance_df,
            'backtest_results': backtest_results
        }, f)

    print(f"✅ 模型已保存: {model_path}")
    print(f"✅ 包含特征名、重要性、回测结果等完整信息\n")

    # 4. 总结
    print("="*80)
    print("📌 关键指标总结")
    print("="*80)
    print(f"  Top 10 因子累计贡献: {feature_importance_df.head(10)['importance'].sum():.2%}")
    print(f"  回测胜率: {backtest_results['win_rate']:.2%}")
    print(f"  回测收益率: {backtest_results['total_return']:.2%}")
    print(f"  夏普比率: {backtest_results['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {backtest_results['max_drawdown_pct']:.2%}")
    print("="*80 + "\n")


# ✅ 使用示例（训练完成后）
generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 必须是真实因子名列表
    X_val=X_val,
    y_val=y_val,
    df_val=df_val  # ← 必须包含价格信息（open, close）
)
```

---

### 🚨 AI执行强制要求

在完成XGBoost训练后，AI **必须**：

1. ✅ **保留特征名**
   ```python
   # ❌ 错误：转为numpy数组丢失列名
   X_train = df_train[feature_cols].values  # 丢失列名！

   # ✅ 正确：保持DataFrame格式
   X_train = df_train[feature_cols]  # 保留列名
   ```

2. ✅ **输出Top 30特征重要性**（显示真实因子名）
   ```python
   feature_importance_df = print_feature_importance(model, feature_cols, top_n=30)
   ```

3. ✅ **回测验证**（输出详细绩效指标）
   ```python
   y_pred_proba = model.predict_proba(X_val)[:, 1]
   backtest_results = backtest_xgboost_predictions(df_val, y_pred_proba)
   ```

4. ✅ **生成完整报告**（包含特征名、重要性、回测指标）
   ```python
   generate_full_training_report(model, feature_cols, X_val, y_val, df_val)
   ```

---

### ❌ 禁止的做法

1. ❌ **只输出准确率/AUC**（不足以评估交易效果）
   ```python
   # ❌ 不够
   print(f"准确率: {accuracy:.4f}")
   print(f"AUC: {auc:.4f}")
   ```

2. ❌ **特征重要性显示F1/F2**（无法理解具体因子）
   ```python
   # ❌ 错误：使用默认特征名
   importance = model.feature_importances_
   for i, imp in enumerate(importance):
       print(f"F{i}: {imp}")  # F0, F1, F2... 无意义
   ```

3. ❌ **不进行回测验证**（只看模型指标，不看实际交易效果）

4. ❌ **保存模型时不包含特征名**（导致部署时无法对应）
   ```python
   # ❌ 错误：只保存模型
   pickle.dump(model, f)  # 丢失特征名信息

   # ✅ 正确：保存完整信息
   pickle.dump({
       'model': model,
       'feature_cols': feature_cols,  # ← 必须保存特征名
       'feature_importance': feature_importance_df,
       'backtest_results': backtest_results
   }, f)
   ```

---

## 📝 完整示例代码

```python
# ==================== 完整的XGBoost训练流程 ====================

import xgboost as xgb
import numpy as np
import pandas as pd

# 1. 准备数据（保留DataFrame格式和列名）
feature_cols = [col for col in df.columns if col not in ['datetime', 'future_return']]
X_train = df_train[feature_cols]  # ← DataFrame格式，保留列名
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

# 验证特征数量
assert 586 <= len(feature_cols) <= 606, f"特征数量错误: {len(feature_cols)}列"

# 2. 训练XGBoost（256核并行）
xgb_model = xgb.XGBRegressor(
    objective='reg:squarederror',
    max_depth=6,
    learning_rate=0.01,
    n_estimators=1000,
    nthread=256,  # ← 256核并行
    random_state=42
)

xgb_model.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    early_stopping_rounds=50,
    verbose=100
)

# 3. 输出完整报告（特征重要性 + 回测验证）
generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 真实因子名
    X_val=X_val,
    y_val=y_val,
    df_val=df_val  # ← 必须包含价格信息
)
```

---

## 📌 最后强调

🚨 **XGBoost训练后必须输出：特征名 + 重要性 + 回测指标，缺一不可！** 🚨

---

## 📚 相关文档

**主规则文档**: `2-core-rules/732_factors_mandatory.md` - 594列因子强制规则

**因子验证**: `2-core-rules/594_factors_verification.md` - 因子验证规范

**P0因子设计**: `temp/P0优先级因子设计.md` - P0因子详细设计

---

**创建日期**: 2026-01-29
**版本**: 2.0.1
**维护者**: CTA量化交易工具包
