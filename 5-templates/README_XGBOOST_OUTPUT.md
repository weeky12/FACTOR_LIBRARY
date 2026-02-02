# XGBoost训练后标准输出模板使用指南

## 📋 问题背景

**用户痛点**：
- ❌ 训练完成后，特征重要性显示 "F1, F2, F3..." - 不知道具体是什么因子
- ❌ 只有准确率/AUC - 不知道实际交易效果如何
- ❌ 缺少回测指标 - 收益、最大回撤、夏普、胜率等关键指标

**解决方案**：
- ✅ 输出Top 30特征重要性（显示**真实因子名**）
- ✅ 回测验证（输出**详细绩效指标**）
- ✅ 保存完整信息（模型 + 特征名 + 回测结果）

---

## 🚀 快速开始

### 1. 导入模板

```python
from xgboost_output_template import generate_full_training_report
```

### 2. 训练XGBoost（保留DataFrame格式）

```python
import xgboost as xgb

# ✅ 重要：准备数据时保留DataFrame格式（不要转numpy数组）
feature_cols = [col for col in df.columns
                if col not in ['datetime', 'future_return', 'open', 'close']]

X_train = df_train[feature_cols]  # ← DataFrame格式，保留列名
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

# 训练模型（256核并行）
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
```

### 3. 生成完整报告

```python
# 调用完整报告函数（包含特征重要性 + 回测验证）
report = generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,  # ← 真实因子名列表
    X_val=X_val,
    y_val=y_val,
    df_val=df_val,  # ← 必须包含 'open', 'close' 列
    threshold=0.5,  # 交易信号阈值
    top_n=30  # 显示Top 30特征
)
```

---

## 📊 输出内容

### 1. Top 30特征重要性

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

### 2. 回测验证结果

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

### 3. 关键指标总结

```
================================================================================
📌 关键指标总结
================================================================================
  Top 10 因子累计贡献: 42.35%
  回测交易次数: 1,234 笔
  回测胜率: 58.59%
  回测收益率: 127.35%
  夏普比率: 2.34
  最大回撤: -10.23%
  盈利因子: 1.82
================================================================================
```

---

## 🔧 分步使用（高级）

如果只需要部分功能，可以单独调用：

### 方法1：只输出特征重要性

```python
from xgboost_output_template import print_feature_importance

feature_importance_df = print_feature_importance(
    model=xgb_model,
    feature_cols=feature_cols,
    top_n=30
)
```

### 方法2：只进行回测验证

```python
from xgboost_output_template import backtest_xgboost_predictions

# 获取预测概率
y_pred_proba = xgb_model.predict_proba(X_val)[:, 1]  # 分类模型
# 或
y_pred_proba = xgb_model.predict(X_val)  # 回归模型

# 回测验证
backtest_results = backtest_xgboost_predictions(
    df=df_val,
    predictions=y_pred_proba,
    threshold=0.5,
    exit_window=10,  # 持仓10根K线
    multiplier=20,  # 合约乘数
    commission_rate=0.0001,  # 万分之一手续费
    slippage=2  # 2个最小变动单位滑点
)
```

---

## 📁 保存的文件内容

模型会保存为 `xgb_model_YYYYMMDD_HHMMSS.pkl`，包含：

```python
{
    'model': xgb_model,  # 训练好的模型
    'feature_cols': feature_cols,  # 特征名列表（720-727列）
    'feature_importance': feature_importance_df,  # 特征重要性DataFrame
    'backtest_results': backtest_results,  # 回测结果字典
    'timestamp': '20260126_123456'  # 时间戳
}
```

### 加载已保存的模型

```python
import pickle

# 加载模型
with open('xgb_model_20260126_123456.pkl', 'rb') as f:
    saved_data = pickle.load(f)

model = saved_data['model']
feature_cols = saved_data['feature_cols']
feature_importance = saved_data['feature_importance']
backtest_results = saved_data['backtest_results']

# 查看特征名
print("特征名列表:", feature_cols)

# 查看回测结果
print(f"胜率: {backtest_results['win_rate']:.2%}")
print(f"收益率: {backtest_results['total_return']:.2%}")
```

---

## ⚠️ 注意事项

### 1. 数据准备（必须保留DataFrame格式）

```python
# ❌ 错误：转为numpy数组会丢失列名
X_train = df_train[feature_cols].values  # 丢失列名！

# ✅ 正确：保持DataFrame格式
X_train = df_train[feature_cols]  # 保留列名
```

### 2. df_val必须包含价格列

```python
# df_val必须包含以下列：
# - 'open': 开盘价
# - 'close': 收盘价
# - 所有特征列（feature_cols）

# 验证
assert 'open' in df_val.columns, "df_val缺少'open'列"
assert 'close' in df_val.columns, "df_val缺少'close'列"
```

### 3. 分类模型 vs 回归模型

```python
# 分类模型（predict_proba）
if hasattr(model, 'predict_proba'):
    y_pred_proba = model.predict_proba(X_val)[:, 1]

# 回归模型（predict）
else:
    y_pred_proba = model.predict(X_val)
    # 标准化到0-1之间
    y_pred_proba = (y_pred_proba - y_pred_proba.min()) / (y_pred_proba.max() - y_pred_proba.min())
```

---

## 🎯 完整代码示例

```python
import pandas as pd
import numpy as np
import xgboost as xgb
from xgboost_output_template import generate_full_training_report

# ==================== 1. 数据准备 ====================

# 加载数据（假设已有df）
# df包含：datetime, open, close, 720个因子列, future_return

# 排除非特征列
exclude_cols = ['datetime', 'open', 'close', 'future_return']
feature_cols = [col for col in df.columns if col not in exclude_cols]

# 验证特征数量
assert 720 <= len(feature_cols) <= 727, f"特征数量错误: {len(feature_cols)}列"

# 划分训练集和验证集（按时间序列，不打乱）
train_size = int(len(df) * 0.7)
df_train = df.iloc[:train_size]
df_val = df.iloc[train_size:]

# 准备训练数据（保留DataFrame格式）
X_train = df_train[feature_cols]  # ← 保留列名
y_train = df_train['future_return']
X_val = df_val[feature_cols]
y_val = df_val['future_return']

print(f"训练集: {X_train.shape}")
print(f"验证集: {X_val.shape}")
print(f"特征数量: {len(feature_cols)}")

# ==================== 2. 训练XGBoost ====================

xgb_model = xgb.XGBRegressor(
    objective='reg:squarederror',
    max_depth=6,
    learning_rate=0.01,
    n_estimators=1000,
    nthread=256,  # 256核并行
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42
)

print("\n开始训练...")
xgb_model.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    early_stopping_rounds=50,
    verbose=100
)

print("\n训练完成！")

# ==================== 3. 生成完整报告 ====================

report = generate_full_training_report(
    model=xgb_model,
    feature_cols=feature_cols,
    X_val=X_val,
    y_val=y_val,
    df_val=df_val,
    threshold=0.5,
    top_n=30
)

print(f"\n✅ 模型已保存: {report['model_path']}")
print(f"✅ 特征重要性、回测结果已输出")
```

---

## 📚 相关文档

- **详细说明**: `2-core-rules/732_factors_mandatory.md` § XGBoost训练后的标准输出
- **向量化回测标准**: `2-core-rules/vectorized_backtest_standard.md`
- **主技能文档**: `SKILL.md` § XGBoost模型训练规则 - 规则6

---

## 🚨 强制要求（AI执行）

AI在生成XGBoost训练代码时，**必须**：

1. ✅ 保留DataFrame格式（不要转numpy数组）
2. ✅ 调用 `generate_full_training_report()` 输出完整报告
3. ✅ 显示Top 30特征重要性（真实因子名）
4. ✅ 回测验证（输出详细绩效指标）
5. ✅ 保存模型时包含 `feature_cols`

**禁止行为**：
- ❌ 只输出准确率/AUC（不够）
- ❌ 特征重要性显示F1/F2（无意义）
- ❌ 不进行回测验证
- ❌ 保存模型不包含特征名

---

**最后更新**: 2026-01-26
**版本**: v1.0
