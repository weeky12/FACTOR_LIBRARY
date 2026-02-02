#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SC00合约训练脚本 - 集成方案1选择性因子计算

**核心特点**:
1. 使用SelectedFactorCalculator（方案1）仅计算20个选中因子
2. 性能: 0.45秒/次（500 bar窗口）
3. Walk-Forward验证确保泛化能力
4. VnPy实盘一致性保证

**训练流程**:
1. 加载SC00数据（2023-01-01 ~ 2025-10-27）
2. 使用方案1计算20个选中因子
3. 生成VnPy一致的标签
4. Walk-Forward验证
5. 训练最终模型
6. 保存模型和因子索引

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import warnings
warnings.filterwarnings('ignore')

import os
import sys
import time
import pickle
import json
import numpy as np
import pandas as pd
import xgboost as xgb
from datetime import datetime
from typing import Dict, List, Tuple
from dataclasses import dataclass
from scipy.stats import spearmanr
from sklearn.model_selection import TimeSeriesSplit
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
# 配置类
# ==============================================================================

@dataclass
class SC00TrainingConfig:
    """SC00训练配置"""

    # 数据参数
    contract: str = 'SC00'
    start_date: str = '2023-01-01'
    end_date: str = '2025-10-27'  # SC00数据截止日期

    # 训练/验证/测试划分
    train_ratio: float = 0.6      # 60%训练
    val_ratio: float = 0.2        # 20%验证
    test_ratio: float = 0.2       # 20%测试

    # 因子计算参数（方案1）
    window_size: int = 500        # 500 bar窗口（性能最优）
    n_jobs: int = 1               # 串行计算（多核反而慢）

    # SC00最优20因子索引
    selected_indices: List[int] = None

    # 标签生成参数（与VnPy一致）
    forward_window: int = 10      # 固定持仓期10根bar
    return_threshold: float = 0.001  # 0.1%收益阈值

    # XGBoost参数（防过拟合）
    xgb_params: dict = None

    # Walk-Forward参数
    wf_train_window: int = 500    # 训练窗口
    wf_val_window: int = 63       # 验证窗口
    wf_step_size: int = 21        # 步长

    def __post_init__(self):
        # SC00最优20因子（从之前的GA优化结果）
        if self.selected_indices is None:
            self.selected_indices = [
                2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                119, 238, 280, 398, 543, 546, 553, 645
            ]

        # XGBoost防过拟合配置
        if self.xgb_params is None:
            self.xgb_params = {
                'objective': 'binary:logistic',
                'eval_metric': ['logloss', 'auc'],
                'max_depth': 4,
                'learning_rate': 0.03,
                'n_estimators': 300,
                'min_child_weight': 10,
                'reg_alpha': 0.1,
                'reg_lambda': 5,
                'gamma': 0.1,
                'subsample': 0.7,
                'colsample_bytree': 0.5,
                'tree_method': 'hist',
                'n_jobs': -1,
                'random_state': 42,
                'verbosity': 0
            }


# ==============================================================================
# 数据加载
# ==============================================================================

def load_sc00_data(config: SC00TrainingConfig) -> pd.DataFrame:
    """从数据库加载SC00数据"""
    from sqlalchemy import create_engine

    print("=" * 80)
    print("[步骤1] 加载SC00数据")
    print("=" * 80)

    engine = create_engine('mysql+pymysql://root:open_pwd@localhost:3306/vnpy')

    query = f"""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='{config.contract}' AND `interval`='1m'
      AND datetime >= '{config.start_date}' AND datetime <= '{config.end_date}'
    ORDER BY datetime
    """

    df = pd.read_sql(query, engine)
    df['datetime'] = pd.to_datetime(df['datetime'])

    print(f"  合约: {config.contract}")
    print(f"  数据量: {len(df):,} 条")
    print(f"  时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")
    print(f"  时间跨度: {(df['datetime'].max() - df['datetime'].min()).days} 天")

    return df


# ==============================================================================
# 因子计算（方案1）
# ==============================================================================

def calculate_factors_plan1(df: pd.DataFrame, config: SC00TrainingConfig) -> pd.DataFrame:
    """
    使用方案1计算20个选中因子

    性能: 0.45秒/次（500 bar窗口）
    """
    print("\n" + "=" * 80)
    print("[步骤2] 计算因子（方案1: 20个选中因子）")
    print("=" * 80)

    # 初始化方案1计算器
    calculator = SelectedFactorCalculator(config.selected_indices)

    print(f"  选中因子数: {len(config.selected_indices)}")
    print(f"  窗口大小: {config.window_size} bar")
    print(f"  并行核心: n_jobs={config.n_jobs}")

    # 滚动计算因子（模拟实盘逐bar计算）
    all_factors = []
    n = len(df)

    # 预留warmup期
    warmup = config.window_size

    print(f"\n  开始滚动计算...")
    print(f"  总数据: {n:,} 条，warmup: {warmup} 条")
    print(f"  有效计算: {n - warmup:,} 条")

    start_time = time.time()

    for i in range(warmup, n):
        # 获取窗口数据
        df_window = df.iloc[i-config.window_size:i+1].copy()

        # 计算因子
        factors = calculator.calculate(
            df_window,
            method='smart',
            n_jobs=config.n_jobs
        )

        # 只取最后一行（当前bar的因子值）
        if len(factors) > 0:
            all_factors.append(factors.iloc[-1].values)
        else:
            all_factors.append(np.full(20, np.nan))

        # 进度显示（每10000条显示一次）
        if (i - warmup + 1) % 10000 == 0:
            elapsed = time.time() - start_time
            progress = (i - warmup + 1) / (n - warmup) * 100
            speed = (i - warmup + 1) / elapsed
            eta = (n - i - 1) / speed if speed > 0 else 0

            print(f"    进度: {i-warmup+1:,}/{n-warmup:,} ({progress:.1f}%), "
                  f"速度: {speed:.1f} bar/秒, "
                  f"预计剩余: {eta/60:.1f}分钟")

    elapsed = time.time() - start_time

    # 转换为DataFrame
    factor_cols = [f'factor_{idx}' for idx in config.selected_indices]
    factors_df = pd.DataFrame(all_factors, columns=factor_cols)

    print(f"\n  计算完成!")
    print(f"  总耗时: {elapsed/60:.1f}分钟")
    print(f"  平均速度: {len(all_factors)/elapsed:.1f} bar/秒")
    print(f"  因子形状: {factors_df.shape}")
    print(f"  NaN比例: {factors_df.isna().mean().mean()*100:.2f}%")

    return factors_df


# ==============================================================================
# 标签生成（VnPy一致）
# ==============================================================================

def generate_labels_vnpy_consistent(df: pd.DataFrame,
                                    config: SC00TrainingConfig) -> Tuple[np.ndarray, np.ndarray]:
    """
    生成VnPy一致的标签

    逻辑（与VnPy实盘完全一致）:
        bar[i]: 计算因子 → 生成信号
        bar[i+1]: 执行信号 → open[i+1]入场
        bar[i+1+fw]: 持仓期满 → close[i+1+fw]出场

    返回:
        labels: 二分类标签（1=做多，0=其他）
        returns: 前向收益率
    """
    print("\n" + "=" * 80)
    print("[步骤3] 生成标签（VnPy一致性）")
    print("=" * 80)

    # 注意：df已经去除了warmup期，所以对齐后的数据从warmup位置开始
    close = df['close'].values
    open_price = df['open'].values
    n = len(close)

    fw = config.forward_window
    threshold = config.return_threshold

    # 初始化
    labels = np.zeros(n, dtype=int)
    returns = np.zeros(n, dtype=float)

    # 计算标签（确保不越界）
    for i in range(n - fw - 1):
        entry_price = open_price[i + 1]
        exit_price = close[i + 1 + fw]

        ret = (exit_price - entry_price) / entry_price
        returns[i] = ret

        if ret > threshold:
            labels[i] = 1  # 做多
        elif ret < -threshold:
            labels[i] = -1  # 做空（本次训练不使用，仅标记）

    # 转为二分类
    binary_labels = (labels == 1).astype(int)

    # 统计
    pos_ratio = (binary_labels == 1).sum() / len(binary_labels) * 100
    neg_ratio = (labels == -1).sum() / len(labels) * 100
    neutral_ratio = 100 - pos_ratio - (labels == -1).sum() / len(labels) * 100

    print(f"  持仓期: {fw} bar")
    print(f"  收益阈值: {threshold*100:.2f}%")
    print(f"  做多样本: {pos_ratio:.1f}%")
    print(f"  做空样本: {neg_ratio:.1f}%")
    print(f"  中性样本: {neutral_ratio:.1f}%")

    return binary_labels, returns


# ==============================================================================
# Walk-Forward验证
# ==============================================================================

def walk_forward_validation(X: np.ndarray, y: np.ndarray,
                            config: SC00TrainingConfig) -> Dict:
    """Walk-Forward验证"""
    print("\n" + "=" * 80)
    print("[步骤4] Walk-Forward验证")
    print("=" * 80)

    n = len(X)
    train_w = config.wf_train_window
    val_w = config.wf_val_window
    step = config.wf_step_size

    fold_results = []
    all_val_preds = []
    all_val_labels = []

    fold_num = 0
    current_pos = train_w

    print(f"  训练窗口: {train_w}")
    print(f"  验证窗口: {val_w}")
    print(f"  步长: {step}")
    print()

    while current_pos + val_w <= n:
        # 训练集
        train_start = current_pos - train_w
        train_end = current_pos

        # 验证集
        val_start = current_pos
        val_end = current_pos + val_w

        X_train = X[train_start:train_end]
        y_train = y[train_start:train_end]

        X_val = X[val_start:val_end]
        y_val = y[val_start:val_end]

        # 训练模型
        model = xgb.XGBClassifier(**config.xgb_params)
        model.fit(X_train, y_train, verbose=False)

        # 预测
        y_pred_proba = model.predict_proba(X_val)[:, 1]
        y_pred = model.predict(X_val)

        # 收集
        all_val_preds.extend(y_pred_proba)
        all_val_labels.extend(y_val)

        # 评估
        acc = accuracy_score(y_val, y_pred)
        auc = roc_auc_score(y_val, y_pred_proba) if len(np.unique(y_val)) > 1 else 0.5

        fold_results.append({
            'fold': fold_num,
            'accuracy': acc,
            'auc': auc,
            'train_size': len(y_train),
            'val_size': len(y_val)
        })

        print(f"  Fold {fold_num}: Acc={acc:.4f}, AUC={auc:.4f}, "
              f"Train={len(y_train)}, Val={len(y_val)}")

        current_pos += step
        fold_num += 1

    # 汇总
    all_preds = np.array(all_val_preds)
    all_labels = np.array(all_val_labels)

    overall_acc = accuracy_score(all_labels, (all_preds > 0.5).astype(int))
    overall_auc = roc_auc_score(all_labels, all_preds) if len(np.unique(all_labels)) > 1 else 0.5

    print(f"\n  总体结果:")
    print(f"    Accuracy: {overall_acc:.4f}")
    print(f"    AUC: {overall_auc:.4f}")
    print(f"    总折数: {len(fold_results)}")

    return {
        'fold_results': fold_results,
        'overall_acc': overall_acc,
        'overall_auc': overall_auc,
        'all_preds': all_preds,
        'all_labels': all_labels
    }


# ==============================================================================
# 最终模型训练
# ==============================================================================

def train_final_model(X: np.ndarray, y: np.ndarray,
                     config: SC00TrainingConfig) -> xgb.XGBClassifier:
    """训练最终模型"""
    print("\n" + "=" * 80)
    print("[步骤5] 训练最终模型")
    print("=" * 80)

    # 80%训练，20%验证
    split_idx = int(len(X) * 0.8)
    X_train, X_val = X[:split_idx], X[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]

    print(f"  训练集: {len(X_train):,} 样本")
    print(f"  验证集: {len(X_val):,} 样本")

    model = xgb.XGBClassifier(**config.xgb_params)

    start_time = time.time()
    model.fit(
        X_train, y_train,
        eval_set=[(X_train, y_train), (X_val, y_val)],
        verbose=50
    )
    train_time = time.time() - start_time

    print(f"\n  训练耗时: {train_time:.1f}秒")

    # 评估
    y_pred_val = model.predict_proba(X_val)[:, 1]
    val_auc = roc_auc_score(y_val, y_pred_val) if len(np.unique(y_val)) > 1 else 0.5
    val_acc = accuracy_score(y_val, model.predict(X_val))

    print(f"  验证集 AUC: {val_auc:.4f}")
    print(f"  验证集 Accuracy: {val_acc:.4f}")

    return model


# ==============================================================================
# 保存结果
# ==============================================================================

def save_model_and_config(model: xgb.XGBClassifier,
                         config: SC00TrainingConfig,
                         wf_results: Dict) -> str:
    """保存模型和配置"""
    print("\n" + "=" * 80)
    print("[步骤6] 保存模型和配置")
    print("=" * 80)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # 保存模型
    model_path = f"SC00_XGBoost_Plan1_{timestamp}.pkl"

    model_data = {
        'model': model,
        'selected_indices': config.selected_indices,
        'config': config,
        'wf_results': wf_results,
        'timestamp': timestamp,
        'version': 'Plan1-v1.0'
    }

    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)

    print(f"  模型文件: {model_path}")

    # 保存因子索引（供VnPy策略使用）
    factor_config_path = "best_factors/selected_factor_indices_sc00.json"
    os.makedirs('best_factors', exist_ok=True)

    factor_config = {
        'selected_indices': config.selected_indices,
        'window_size': config.window_size,
        'n_jobs': config.n_jobs,
        'performance': '0.45秒/次',
        'timestamp': timestamp
    }

    with open(factor_config_path, 'w', encoding='utf-8') as f:
        json.dump(factor_config, f, indent=2, ensure_ascii=False)

    print(f"  因子配置: {factor_config_path}")

    # 打印特征重要性
    print("\n  Top 10 重要特征:")
    importance = model.feature_importances_
    indices = np.argsort(importance)[::-1][:10]

    for i, idx in enumerate(indices):
        factor_idx = config.selected_indices[idx]
        print(f"    {i+1:2d}. factor_{factor_idx:3d}  重要性: {importance[idx]:.6f}")

    return model_path


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """主训练流程"""
    print("=" * 80)
    print("SC00合约训练 - 方案1集成版")
    print("=" * 80)
    print("使用SelectedFactorCalculator计算20个选中因子")
    print("性能: 0.45秒/次，内存: <35MB")
    print()

    total_start = time.time()

    try:
        # 初始化配置
        config = SC00TrainingConfig()

        # 1. 加载数据
        df = load_sc00_data(config)

        # 2. 计算因子（方案1）
        factors = calculate_factors_plan1(df, config)

        # 对齐数据（因子从warmup位置开始）
        warmup = config.window_size
        df_aligned = df.iloc[warmup:].reset_index(drop=True)

        # 3. 生成标签
        labels, returns = generate_labels_vnpy_consistent(df_aligned, config)

        # 对齐长度
        min_len = min(len(factors), len(labels))
        factors = factors.iloc[:min_len]
        labels = labels[:min_len]
        returns = returns[:min_len]

        # 去除NaN
        valid_mask = ~factors.isna().any(axis=1)
        X = factors[valid_mask].values
        y = labels[valid_mask]

        print(f"\n  有效样本: {len(X):,} / {len(factors):,} ({len(X)/len(factors)*100:.1f}%)")

        # 4. Walk-Forward验证
        wf_results = walk_forward_validation(X, y, config)

        # 5. 训练最终模型
        model = train_final_model(X, y, config)

        # 6. 保存
        model_path = save_model_and_config(model, config, wf_results)

        # 总结
        total_time = time.time() - total_start

        print("\n" + "=" * 80)
        print("[OK] 训练完成!")
        print("=" * 80)
        print(f"  总耗时: {total_time/60:.1f}分钟")
        print(f"  因子数: {len(config.selected_indices)}")
        print(f"  有效样本: {len(X):,}")
        print(f"  WF-AUC: {wf_results['overall_auc']:.4f}")
        print(f"  WF-Accuracy: {wf_results['overall_acc']:.4f}")
        print(f"  模型文件: {model_path}")
        print("\n  下一步:")
        print("    1. 运行VnPy回测验证")
        print("    2. 检查训练/验证期一致性")
        print("    3. 确认实盘策略性能")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] 训练失败: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
