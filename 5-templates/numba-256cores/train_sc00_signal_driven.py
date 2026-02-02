#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SC00信号触发训练脚本

**策略逻辑**:
- 做多信号(1): 开多仓或平空开多
- 做空信号(-1): 平多仓或开空仓
- 无信号(0): 保持当前仓位

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import warnings
warnings.filterwarnings('ignore')

import os
import sys
import time
import pickle
import numpy as np
import pandas as pd
import xgboost as xgb
from datetime import datetime
from typing import Tuple
from sklearn.metrics import accuracy_score, roc_auc_score

# 切换到模块目录
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(MODULE_DIR)
sys.path.insert(0, MODULE_DIR)

# 导入方案1计算器
from calculate_selected_factors import SelectedFactorCalculator

# 启用实时日志输出
import functools
print = functools.partial(print, flush=True)


# ==============================================================================
# 配置
# ==============================================================================

CONFIG = {
    # 数据
    'contract': 'SC00',
    'start_date': '2023-01-01',
    'end_date': '2025-10-27',

    # 因子计算（方案1）
    'selected_indices': [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645],
    'window_size': 500,
    'n_jobs': 1,

    # 信号触发标签生成
    'signal_type': 'reversal',  # 'reversal' 或 'crossover'
    'long_threshold': 0.004,    # 做多信号：未来收益>0.4%（优化后）
    'short_threshold': -0.004,  # 做空信号：未来收益<-0.4%（优化后）
    'forward_window': 10,       # 向前查看10-bar的收益

    # 训练
    'train_ratio': 0.6,
    'val_ratio': 0.2,
    'test_ratio': 0.2,

    # XGBoost（三分类）
    'xgb_params': {
        'objective': 'multi:softprob',  # 使用softprob输出概率
        'num_class': 3,
        'max_depth': 4,
        'learning_rate': 0.03,
        'n_estimators': 300,
        'min_child_weight': 5,
        'reg_alpha': 0.05,
        'reg_lambda': 2,
        'subsample': 0.8,
        'colsample_bytree': 0.6,
        'n_jobs': -1,
        'random_state': 42,
    },

    # 预测阈值（用于softprob）
    'prediction_threshold': 0.4,  # 概率>0.4才预测为该类
}


# ==============================================================================
# 加载数据
# ==============================================================================

def load_data():
    """加载SC00数据"""
    from sqlalchemy import create_engine

    print("=" * 80)
    print("[步骤1] 加载数据")
    print("=" * 80)

    engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

    query = f"""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='{CONFIG['contract']}' AND `interval`='1m'
      AND datetime >= '{CONFIG['start_date']}' AND datetime <= '{CONFIG['end_date']}'
    ORDER BY datetime
    """

    df = pd.read_sql(query, engine)
    df['datetime'] = pd.to_datetime(df['datetime'])

    print(f"  数据量: {len(df):,} 条")
    print(f"  时间: {df['datetime'].min()} ~ {df['datetime'].max()}")

    return df


# ==============================================================================
# 批量计算因子
# ==============================================================================

def calculate_factors_batch(df: pd.DataFrame) -> pd.DataFrame:
    """批量计算因子（一次性计算）"""
    print("\n" + "=" * 80)
    print("[步骤2] 批量计算因子（方案1）")
    print("=" * 80)

    calculator = SelectedFactorCalculator(CONFIG['selected_indices'])

    print(f"  因子数: 20")
    print(f"  窗口: {CONFIG['window_size']} bar")

    start_time = time.time()

    factors = calculator.calculate(
        df,
        method='full',
        n_jobs=CONFIG['n_jobs']
    )

    elapsed = time.time() - start_time

    print(f"\n  计算完成!")
    print(f"  耗时: {elapsed:.1f}秒")
    print(f"  形状: {factors.shape}")
    print(f"  NaN比例: {factors.isna().mean().mean()*100:.2f}%")

    return factors


# ==============================================================================
# 信号触发标签生成
# ==============================================================================

def generate_signal_labels(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """
    生成信号触发标签

    标签定义:
        1: 做多信号（未来收益 > long_threshold）
       -1: 做空信号（未来收益 < short_threshold）
        0: 无信号（保持当前仓位）
    """
    print("\n" + "=" * 80)
    print("[步骤3] 生成信号触发标签")
    print("=" * 80)

    close = df['close'].values
    open_price = df['open'].values
    n = len(close)

    fw = CONFIG['forward_window']
    long_threshold = CONFIG['long_threshold']
    short_threshold = CONFIG['short_threshold']

    print(f"  向前窗口: {fw} bar")
    print(f"  做多阈值: {long_threshold*100:.2f}%")
    print(f"  做空阈值: {short_threshold*100:.2f}%")

    labels = np.zeros(n, dtype=int)  # 0: 无信号
    returns = np.zeros(n, dtype=float)

    for i in range(n - fw - 1):
        entry_price = open_price[i + 1]
        exit_price = close[i + 1 + fw]

        ret = (exit_price - entry_price) / entry_price
        returns[i] = ret

        # 做多信号：未来收益大于阈值
        if ret > long_threshold:
            labels[i] = 1
        # 做空信号：未来收益小于负阈值
        elif ret < short_threshold:
            labels[i] = -1
        # 否则：无信号（保持）
        else:
            labels[i] = 0

    # 映射到0,1,2（XGBoost三分类）
    labels_mapped = labels + 1  # -1→0, 0→1, 1→2

    # 统计
    long_count = (labels == 1).sum()
    short_count = (labels == -1).sum()
    hold_count = (labels == 0).sum()
    total = len(labels)

    print(f"\n  信号分布:")
    print(f"    做多信号(1): {long_count:,} ({long_count/total*100:.2f}%)")
    print(f"    做空信号(-1): {short_count:,} ({short_count/total*100:.2f}%)")
    print(f"    无信号(0): {hold_count:,} ({hold_count/total*100:.2f}%)")

    # 强制检查
    if long_count < 1000 or short_count < 1000:
        raise ValueError(
            f"信号数量不足！\n"
            f"  做多: {long_count}\n"
            f"  做空: {short_count}\n"
            f"  建议降低阈值（当前: {long_threshold*100:.2f}%）"
        )

    return labels_mapped, returns


# ==============================================================================
# 训练模型
# ==============================================================================

def train_model(X: np.ndarray, y: np.ndarray):
    """训练XGBoost三分类模型"""
    print("\n" + "=" * 80)
    print("[步骤4] 训练模型（三分类）")
    print("=" * 80)

    # 划分数据
    n = len(X)
    train_end = int(n * CONFIG['train_ratio'])
    val_end = int(n * (CONFIG['train_ratio'] + CONFIG['val_ratio']))

    X_train = X[:train_end]
    y_train = y[:train_end]

    X_val = X[train_end:val_end]
    y_val = y[train_end:val_end]

    X_test = X[val_end:]
    y_test = y[val_end:]

    print(f"  训练集: {len(X_train):,}")
    print(f"  验证集: {len(X_val):,}")
    print(f"  测试集: {len(X_test):,}")

    # 计算类别权重
    from sklearn.utils.class_weight import compute_sample_weight
    sample_weights = compute_sample_weight('balanced', y_train)

    print(f"\n  样本权重统计:")
    for cls in [0, 1, 2]:
        cls_mask = (y_train == cls)
        if cls_mask.sum() > 0:
            print(f"    类别{cls}: 平均权重={sample_weights[cls_mask].mean():.4f}")

    # 训练
    model = xgb.XGBClassifier(**CONFIG['xgb_params'])

    start_time = time.time()
    model.fit(
        X_train, y_train,
        sample_weight=sample_weights,  # 添加样本权重
        eval_set=[(X_train, y_train), (X_val, y_val)],
        verbose=50
    )
    train_time = time.time() - start_time

    print(f"\n  训练耗时: {train_time:.1f}秒")

    # 评估（使用概率预测）
    y_proba_val = model.predict_proba(X_val)
    y_proba_test = model.predict_proba(X_test)

    # 自定义预测逻辑：选择概率最大的类别
    y_pred_val = np.argmax(y_proba_val, axis=1)
    y_pred_test = np.argmax(y_proba_test, axis=1)

    val_acc = accuracy_score(y_val, y_pred_val)
    test_acc = accuracy_score(y_test, y_pred_test)

    print(f"\n  验证集 Acc: {val_acc:.4f}")
    print(f"  测试集 Acc: {test_acc:.4f}")

    # 信号分布
    print(f"\n  测试集预测分布:")
    for signal in [0, 1, 2]:
        count = (y_pred_test == signal).sum()
        print(f"    信号{signal}: {count:,} ({count/len(y_pred_test)*100:.2f}%)")

    # 概率分布分析
    print(f"\n  测试集概率统计:")
    for signal in [0, 1, 2]:
        signal_name = {0: '做空', 1: '持仓', 2: '做多'}[signal]
        mean_prob = y_proba_test[:, signal].mean()
        max_prob = y_proba_test[:, signal].max()
        print(f"    {signal_name}概率: 均值={mean_prob:.4f}, 最大={max_prob:.4f}")

    return model, {
        'val_acc': val_acc,
        'test_acc': test_acc
    }


# ==============================================================================
# 保存
# ==============================================================================

def save_model(model, metrics):
    """保存模型"""
    print("\n" + "=" * 80)
    print("[步骤5] 保存模型")
    print("=" * 80)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    model_path = f"SC00_SignalDriven_{timestamp}.pkl"

    model_data = {
        'model': model,
        'selected_indices': CONFIG['selected_indices'],
        'config': CONFIG,
        'metrics': metrics,
        'timestamp': timestamp,
        'version': 'SignalDriven-v1.0',
        'strategy_type': 'signal_triggered'
    }

    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)

    print(f"  模型文件: {model_path}")

    # 特征重要性
    print("\n  Top 10 重要特征:")
    importance = model.feature_importances_
    indices = np.argsort(importance)[::-1][:10]

    for i, idx in enumerate(indices):
        factor_idx = CONFIG['selected_indices'][idx]
        print(f"    {i+1:2d}. factor_{factor_idx:3d}  {importance[idx]:.6f}")

    return model_path


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """主训练流程"""
    print("=" * 80)
    print("SC00信号触发训练")
    print("=" * 80)
    print("策略类型: 信号触发（做多/做空/持仓）")
    print()

    total_start = time.time()

    try:
        # 1. 加载数据
        df = load_data()

        # 2. 批量计算因子
        factors = calculate_factors_batch(df)

        # 3. 生成信号标签
        labels, returns = generate_signal_labels(df)

        # 对齐
        min_len = min(len(factors), len(labels))
        factors = factors.iloc[:min_len]
        labels = labels[:min_len]

        # 处理NaN
        factors_filled = factors.fillna(0)
        X = factors_filled.values
        y = labels

        print(f"\n  总样本: {len(X):,}")

        # 4. 训练模型
        model, metrics = train_model(X, y)

        # 5. 保存
        model_path = save_model(model, metrics)

        # 总结
        total_time = time.time() - total_start

        print("\n" + "=" * 80)
        print("[OK] 训练完成!")
        print("=" * 80)
        print(f"  总耗时: {total_time/60:.1f}分钟")
        print(f"  策略类型: 信号触发")
        print(f"  模型: {model_path}")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
