#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
稳健XGBoost训练脚本 v2.0

基于6个Agent并行研究设计的新训练流程：
1. Walk-Forward验证替代简单划分
2. 5阶段因子筛选 (684→80-100列)
3. 防过拟合参数配置
4. VnPy实盘一致性保证
5. 多维度稳健性验证

目标: 确保训练结果在VnPy实盘中不会亏损

作者: Claude Opus 4.5 + Claude-Codex Swarm
日期: 2026-02-01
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
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from scipy.stats import spearmanr, kendalltau
from sklearn.model_selection import TimeSeriesSplit

# 切换到模块目录
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(MODULE_DIR)
sys.path.insert(0, MODULE_DIR)

# 启用实时日志输出（禁用缓冲）
import functools
print = functools.partial(print, flush=True)


# ==============================================================================
# 配置类
# ==============================================================================

@dataclass
class RobustTrainingConfig:
    """稳健训练配置"""

    # 数据参数
    contract: str = 'FG00'
    start_date: str = '2022-01-01'
    end_date: str = '2025-12-31'

    # Walk-Forward参数
    train_window: int = 500       # 训练窗口 (约2年交易日)
    val_window: int = 63          # 验证窗口 (约3个月)
    test_window: int = 63         # 测试窗口 (约3个月)
    step_size: int = 21           # 步长 (约1个月)
    purge_window: int = 11        # 净化窗口 (持仓期+1)

    # 标签生成参数 (必须与VnPy实盘一致)
    forward_window: int = 10      # 固定持仓期
    return_threshold: float = 0.001  # 收益阈值

    # 因子筛选参数
    ic_threshold: float = 0.02    # IC绝对值阈值
    icir_threshold: float = 0.3   # ICIR阈值
    corr_threshold: float = 0.7   # 相关性阈值
    target_factors: int = 100     # 目标因子数

    # XGBoost防过拟合参数
    xgb_params: dict = None

    # 验证参数
    monte_carlo_runs: int = 500   # Monte Carlo模拟次数

    def __post_init__(self):
        if self.xgb_params is None:
            self.xgb_params = {
                'objective': 'binary:logistic',
                'eval_metric': ['logloss', 'auc'],
                'max_depth': 4,              # 限制深度防过拟合
                'learning_rate': 0.03,       # 低学习率+多树
                'n_estimators': 500,
                'min_child_weight': 10,
                'reg_alpha': 0.1,            # L1正则化
                'reg_lambda': 5,             # L2正则化
                'gamma': 0.1,                # 最小分裂损失
                'subsample': 0.7,            # 行采样
                'colsample_bytree': 0.5,     # 列采样
                'tree_method': 'hist',
                'n_jobs': -1,
                'random_state': 42,
                'verbosity': 0
            }


# ==============================================================================
# 数据加载
# ==============================================================================

def load_data(config: RobustTrainingConfig) -> pd.DataFrame:
    """从数据库加载数据"""
    from sqlalchemy import create_engine

    print("=" * 60)
    print("[步骤1] 加载数据")
    print("=" * 60)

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

    print(f"  数据量: {len(df):,} 条")
    print(f"  时间范围: {df['datetime'].min()} ~ {df['datetime'].max()}")

    return df


# ==============================================================================
# 因子计算
# ==============================================================================

def calculate_factors(df: pd.DataFrame, config: RobustTrainingConfig) -> pd.DataFrame:
    """计算因子 (使用三层架构)"""
    print("\n" + "=" * 60)
    print("[步骤2] 计算因子 (684列)")
    print("=" * 60)

    from factors_3layer_main import calculate_all_factors_3layer

    start_time = time.time()
    # 使用服务器256核或当前系统核心数
    n_cores = os.cpu_count() or 256
    factors = calculate_all_factors_3layer(
        df, n_jobs=n_cores, multiperiod=True, warmup_periods=100
    )
    elapsed = time.time() - start_time

    print(f"  因子列数: {len(factors.columns)}")
    print(f"  计算耗时: {elapsed:.1f}秒")

    return factors


# ==============================================================================
# 5阶段因子筛选
# ==============================================================================

class RobustFactorSelector:
    """稳健因子筛选器 (5阶段)"""

    def __init__(self, config: RobustTrainingConfig):
        self.config = config
        self.selection_report = {}

    def select(self, factors: pd.DataFrame, returns: pd.Series) -> List[str]:
        """执行5阶段筛选"""
        print("\n" + "=" * 60)
        print("[步骤3] 5阶段因子筛选")
        print("=" * 60)

        all_cols = list(factors.columns)
        print(f"  初始: {len(all_cols)} 列")

        # 阶段1: 数据质量
        cols = self._stage1_data_quality(factors, all_cols)
        print(f"  阶段1 (数据质量): {len(cols)} 列")

        # 阶段2: IC初筛
        cols, ic_results = self._stage2_ic_screening(factors, returns, cols)
        print(f"  阶段2 (IC初筛): {len(cols)} 列")

        # 阶段3: 相关性去冗余
        cols = self._stage3_remove_redundancy(factors, cols, ic_results)
        print(f"  阶段3 (去冗余): {len(cols)} 列")

        # 阶段4: 稳定性验证
        cols = self._stage4_stability_check(factors, returns, cols)
        print(f"  阶段4 (稳定性): {len(cols)} 列")

        # 阶段5: 最终调整 (确保不超过目标数量)
        if len(cols) > self.config.target_factors:
            # 按IC排序取前N个
            sorted_cols = sorted(cols, key=lambda x: abs(ic_results.get(x, {}).get('mean_ic', 0)), reverse=True)
            cols = sorted_cols[:self.config.target_factors]

        print(f"  最终: {len(cols)} 列")

        return cols

    def _stage1_data_quality(self, factors: pd.DataFrame, cols: List[str]) -> List[str]:
        """阶段1: 数据质量筛选"""
        valid = []
        for col in cols:
            s = factors[col]
            missing_ratio = s.isna().mean()
            inf_ratio = np.isinf(s).mean()
            variance = s.var()

            if missing_ratio < 0.3 and inf_ratio < 0.01 and variance > 1e-10:
                valid.append(col)

        return valid

    def _stage2_ic_screening(self, factors: pd.DataFrame, returns: pd.Series,
                              cols: List[str]) -> Tuple[List[str], Dict]:
        """阶段2: IC初筛"""
        ic_results = {}
        selected = []

        # 对齐数据
        min_len = min(len(factors), len(returns))
        factors_aligned = factors.iloc[:min_len]
        returns_aligned = returns.iloc[:min_len]

        total_cols = len(cols)
        for i, col in enumerate(cols):
            if i % 50 == 0:  # 每50列输出一次进度
                print(f"    IC筛选进度: {i}/{total_cols} ({i*100/total_cols:.1f}%)")

            try:
                # 计算滚动IC
                ic_series = self._rolling_ic(factors_aligned[col], returns_aligned, window=20)

                if len(ic_series) > 0:
                    mean_ic = np.nanmean(ic_series)
                    std_ic = np.nanstd(ic_series)
                    icir = mean_ic / (std_ic + 1e-10)
                    ic_win_rate = np.nanmean(ic_series > 0)

                    ic_results[col] = {
                        'mean_ic': mean_ic,
                        'std_ic': std_ic,
                        'icir': icir,
                        'ic_win_rate': ic_win_rate
                    }

                    # 筛选条件
                    if (abs(mean_ic) > self.config.ic_threshold and
                        icir > self.config.icir_threshold and
                        ic_win_rate > 0.5):
                        selected.append(col)
            except Exception:
                continue

        print(f"    IC筛选完成: {total_cols}/{total_cols} (100%)")
        return selected, ic_results

    def _stage3_remove_redundancy(self, factors: pd.DataFrame, cols: List[str],
                                   ic_results: Dict) -> List[str]:
        """阶段3: 相关性去冗余"""
        if len(cols) < 2:
            return cols

        # 计算相关矩阵
        corr_matrix = factors[cols].corr().abs()

        # 标记要删除的列
        to_remove = set()

        for i, col1 in enumerate(cols):
            if col1 in to_remove:
                continue
            for j, col2 in enumerate(cols[i+1:], i+1):
                if col2 in to_remove:
                    continue
                if corr_matrix.loc[col1, col2] > self.config.corr_threshold:
                    # 保留IC更高的
                    ic1 = abs(ic_results.get(col1, {}).get('mean_ic', 0))
                    ic2 = abs(ic_results.get(col2, {}).get('mean_ic', 0))
                    if ic1 >= ic2:
                        to_remove.add(col2)
                    else:
                        to_remove.add(col1)

        return [c for c in cols if c not in to_remove]

    def _stage4_stability_check(self, factors: pd.DataFrame, returns: pd.Series,
                                 cols: List[str]) -> List[str]:
        """阶段4: 稳定性验证"""
        stable = []

        min_len = min(len(factors), len(returns))
        factors_aligned = factors.iloc[:min_len]
        returns_aligned = returns.iloc[:min_len]

        # 将数据分成5段
        n_periods = 5
        period_len = len(factors_aligned) // n_periods

        total_cols = len(cols)
        for i, col in enumerate(cols):
            if i % 20 == 0:  # 每20列输出一次进度
                print(f"    稳定性检查进度: {i}/{total_cols}")

            try:
                period_ics = []
                for p in range(n_periods):
                    start = p * period_len
                    end = (p + 1) * period_len

                    f_period = factors_aligned[col].iloc[start:end]
                    r_period = returns_aligned.iloc[start:end]

                    ic = spearmanr(f_period.values, r_period.values)[0]
                    if not np.isnan(ic):
                        period_ics.append(ic)

                if len(period_ics) >= 3:
                    mean_ic = np.mean(period_ics)
                    std_ic = np.std(period_ics)
                    icir = abs(mean_ic) / (std_ic + 1e-10)

                    # 稳定性条件: ICIR > 0.5 且 方向一致
                    if icir > 0.5 and np.sum(np.array(period_ics) > 0) >= 3:
                        stable.append(col)
            except Exception:
                continue

        print(f"    稳定性检查完成: {total_cols}/{total_cols}")
        return stable

    def _rolling_ic(self, factor: pd.Series, returns: pd.Series, window: int) -> np.ndarray:
        """
        计算滚动IC（优化版本）
        使用采样加速：每隔step_size个bar计算一次，避免全量计算
        """
        ic_list = []
        n = len(factor)

        # 采样步长：对于长数据使用更大步长
        if n > 100000:
            step_size = 1000  # 每1000个bar采样一次
        elif n > 50000:
            step_size = 500
        elif n > 10000:
            step_size = 100
        else:
            step_size = 20

        for i in range(window, n, step_size):
            f = factor.iloc[i-window:i]
            r = returns.iloc[i-window:i]
            try:
                ic, _ = spearmanr(f.values, r.values)
                if not np.isnan(ic):
                    ic_list.append(ic)
            except Exception:
                continue
        return np.array(ic_list)


# ==============================================================================
# 标签生成 (与VnPy一致)
# ==============================================================================

def generate_labels(df: pd.DataFrame, config: RobustTrainingConfig) -> np.ndarray:
    """
    生成标签 (严格与VnPy实盘逻辑一致)

    信号逻辑:
        bar[i]: 因子计算 → 产生信号 → pending_signal
        bar[i+1]: 执行pending_signal → 入场于open[i+1]
        bar[i+1+forward_window]: 持仓期满 → 出场于close[i+1+N]

    收益计算:
        entry_price = open[i+1]
        exit_price = close[i+1+forward_window]
        return = (exit_price - entry_price) / entry_price
    """
    print("\n" + "=" * 60)
    print("[步骤4] 生成标签 (VnPy一致性)")
    print("=" * 60)

    close = df['close'].values
    open_price = df['open'].values
    n = len(close)

    labels = np.zeros(n, dtype=int)
    forward_returns = np.zeros(n, dtype=float)

    fw = config.forward_window
    threshold = config.return_threshold

    # 确保不越界: i+1+fw < n
    for i in range(n - fw - 1):
        entry_price = open_price[i + 1]       # 下一bar开盘价入场
        exit_price = close[i + 1 + fw]        # 持仓N根bar后收盘价出场

        ret = (exit_price - entry_price) / entry_price
        forward_returns[i] = ret

        if ret > threshold:
            labels[i] = 1   # 做多
        elif ret < -threshold:
            labels[i] = -1  # 做空

    # 转为二分类 (做多=1, 其他=0)
    binary_labels = (labels == 1).astype(int)

    pos_ratio = (binary_labels == 1).sum() / len(binary_labels) * 100
    neg_ratio = (labels == -1).sum() / len(labels) * 100

    print(f"  持仓期: {fw} bars")
    print(f"  阈值: {threshold*100:.2f}%")
    print(f"  做多样本: {pos_ratio:.1f}%")
    print(f"  做空样本: {neg_ratio:.1f}%")

    return binary_labels, forward_returns


# ==============================================================================
# Walk-Forward验证
# ==============================================================================

class WalkForwardValidator:
    """Walk-Forward验证器"""

    def __init__(self, config: RobustTrainingConfig):
        self.config = config
        self.fold_results = []

    def validate(self, X: np.ndarray, y: np.ndarray,
                 feature_cols: List[str]) -> Dict:
        """执行Walk-Forward验证"""
        print("\n" + "=" * 60)
        print("[步骤5] Walk-Forward验证")
        print("=" * 60)

        n = len(X)
        cfg = self.config

        all_test_preds = []
        all_test_labels = []
        fold_metrics = []

        fold_num = 0
        current_pos = cfg.train_window

        while current_pos + cfg.val_window + cfg.test_window <= n:
            # 划分数据
            train_end = current_pos
            train_start = current_pos - cfg.train_window

            val_start = current_pos + cfg.purge_window  # Purge
            val_end = val_start + cfg.val_window

            test_start = val_end + cfg.purge_window    # Purge
            test_end = test_start + cfg.test_window

            if test_end > n:
                break

            # 训练集
            X_train = X[train_start:train_end]
            y_train = y[train_start:train_end]

            # 验证集
            X_val = X[val_start:val_end]
            y_val = y[val_start:val_end]

            # 测试集
            X_test = X[test_start:test_end]
            y_test = y[test_start:test_end]

            # 训练模型
            model = xgb.XGBClassifier(**cfg.xgb_params)
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                verbose=False
            )

            # 测试集预测
            y_pred_proba = model.predict_proba(X_test)[:, 1]
            y_pred = model.predict(X_test)

            # 收集结果
            all_test_preds.extend(y_pred_proba)
            all_test_labels.extend(y_test)

            # 计算指标
            from sklearn.metrics import accuracy_score, roc_auc_score
            acc = accuracy_score(y_test, y_pred)
            auc = roc_auc_score(y_test, y_pred_proba) if len(np.unique(y_test)) > 1 else 0.5

            fold_metrics.append({
                'fold': fold_num,
                'accuracy': acc,
                'auc': auc,
                'train_size': len(y_train),
                'test_size': len(y_test)
            })

            print(f"  Fold {fold_num}: Acc={acc:.4f}, AUC={auc:.4f}")

            # 前进
            current_pos += cfg.step_size
            fold_num += 1

        # 汇总结果
        all_preds = np.array(all_test_preds)
        all_labels = np.array(all_test_labels)

        overall_auc = roc_auc_score(all_labels, all_preds) if len(np.unique(all_labels)) > 1 else 0.5
        overall_acc = accuracy_score(all_labels, (all_preds > 0.5).astype(int))

        print(f"\n  总体: Acc={overall_acc:.4f}, AUC={overall_auc:.4f}")
        print(f"  总折数: {len(fold_metrics)}")

        return {
            'fold_metrics': fold_metrics,
            'overall_auc': overall_auc,
            'overall_acc': overall_acc,
            'all_preds': all_preds,
            'all_labels': all_labels
        }


# ==============================================================================
# Monte Carlo验证
# ==============================================================================

def monte_carlo_validation(preds: np.ndarray, labels: np.ndarray,
                           returns: np.ndarray, n_runs: int = 500) -> Dict:
    """Monte Carlo压力测试"""
    print("\n" + "=" * 60)
    print(f"[步骤6] Monte Carlo验证 ({n_runs}次)")
    print("=" * 60)

    # 生成交易信号
    signals = (preds > 0.5).astype(int)

    # 计算原始收益
    trade_returns = signals * returns[:len(signals)]
    original_sharpe = np.mean(trade_returns) / (np.std(trade_returns) + 1e-10) * np.sqrt(252)

    # Monte Carlo模拟
    simulated_sharpes = []
    for _ in range(n_runs):
        # 随机打乱交易顺序
        shuffled = np.random.permutation(trade_returns)
        sim_sharpe = np.mean(shuffled) / (np.std(shuffled) + 1e-10) * np.sqrt(252)
        simulated_sharpes.append(sim_sharpe)

    simulated_sharpes = np.array(simulated_sharpes)

    # 计算百分位
    p5 = np.percentile(simulated_sharpes, 5)
    p50 = np.percentile(simulated_sharpes, 50)
    p95 = np.percentile(simulated_sharpes, 95)

    # p-value
    p_value = np.mean(simulated_sharpes >= original_sharpe)

    print(f"  原始夏普: {original_sharpe:.4f}")
    print(f"  模拟分布: 5%={p5:.4f}, 50%={p50:.4f}, 95%={p95:.4f}")
    print(f"  p-value: {p_value:.4f}")
    print(f"  统计显著: {'是' if p_value < 0.05 else '否'}")

    return {
        'original_sharpe': original_sharpe,
        'simulated_sharpes': simulated_sharpes,
        'p5': p5,
        'p50': p50,
        'p95': p95,
        'p_value': p_value,
        'is_significant': p_value < 0.05
    }


# ==============================================================================
# 最终模型训练
# ==============================================================================

def train_final_model(X: np.ndarray, y: np.ndarray,
                      feature_cols: List[str],
                      config: RobustTrainingConfig) -> xgb.XGBClassifier:
    """训练最终模型"""
    print("\n" + "=" * 60)
    print("[步骤7] 训练最终模型")
    print("=" * 60)

    # 使用80%训练，20%验证
    split_idx = int(len(X) * 0.8)
    X_train, X_val = X[:split_idx], X[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]

    model = xgb.XGBClassifier(**config.xgb_params)

    start_time = time.time()
    model.fit(
        X_train, y_train,
        eval_set=[(X_train, y_train), (X_val, y_val)],
        verbose=50
    )
    train_time = time.time() - start_time

    print(f"\n  训练耗时: {train_time:.1f}秒")
    print(f"  特征数: {len(feature_cols)}")

    return model


# ==============================================================================
# 保存结果
# ==============================================================================

def save_results(model: xgb.XGBClassifier, feature_cols: List[str],
                 validation_results: Dict, config: RobustTrainingConfig,
                 save_dir: str = './'):
    """保存模型和验证结果"""
    print("\n" + "=" * 60)
    print("[步骤8] 保存结果")
    print("=" * 60)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # 模型文件
    model_path = f"{save_dir}/FG00_XGBoost_Robust_v2_{timestamp}.pkl"

    model_data = {
        'model': model,
        'feature_cols': feature_cols,
        'config': config,
        'validation_results': validation_results,
        'timestamp': timestamp,
        'version': '2.0'
    }

    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)

    print(f"  模型已保存: {model_path}")
    print(f"  特征数: {len(feature_cols)}")
    print(f"  验证通过: {'是' if validation_results.get('passed', False) else '否'}")

    # 打印特征重要性Top 20
    print("\n  Top 20 重要特征:")
    importance = model.feature_importances_
    indices = np.argsort(importance)[::-1][:20]
    for i, idx in enumerate(indices):
        print(f"    {i+1:2d}. {feature_cols[idx]:40s} {importance[idx]:.6f}")

    return model_path


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """主函数"""
    print("=" * 80)
    print("稳健XGBoost训练 v2.0")
    print("=" * 80)
    print("目标: 确保训练结果在VnPy实盘中不会亏损")
    print()

    total_start = time.time()

    # 初始化配置
    config = RobustTrainingConfig()

    try:
        # 1. 加载数据
        df = load_data(config)

        # 2. 计算因子
        factors = calculate_factors(df, config)

        # 3. 生成标签
        labels, forward_returns = generate_labels(df, config)

        # 对齐数据
        min_len = min(len(factors), len(labels))
        factors = factors.iloc[:min_len]
        labels = labels[:min_len]
        forward_returns = forward_returns[:min_len]

        # 4. 因子筛选
        selector = RobustFactorSelector(config)
        selected_cols = selector.select(factors, pd.Series(forward_returns))

        if len(selected_cols) < 10:
            print("警告: 筛选后因子过少，降低阈值重试...")
            config.ic_threshold = 0.01
            config.icir_threshold = 0.2
            selected_cols = selector.select(factors, pd.Series(forward_returns))

        # 准备数据
        X = factors[selected_cols].values
        y = labels

        # 5. Walk-Forward验证
        wf_validator = WalkForwardValidator(config)
        wf_results = wf_validator.validate(X, y, selected_cols)

        # 6. Monte Carlo验证
        mc_results = monte_carlo_validation(
            wf_results['all_preds'],
            wf_results['all_labels'],
            forward_returns[config.train_window:],
            n_runs=config.monte_carlo_runs
        )

        # 7. 验证是否通过
        passed = (
            wf_results['overall_auc'] > 0.52 and
            mc_results['is_significant'] and
            mc_results['original_sharpe'] > 0.3
        )

        validation_results = {
            'walk_forward': wf_results,
            'monte_carlo': mc_results,
            'passed': passed
        }

        # 8. 训练最终模型
        model = train_final_model(X, y, selected_cols, config)

        # 9. 保存结果
        model_path = save_results(model, selected_cols, validation_results, config)

        # 总结
        total_time = time.time() - total_start

        print("\n" + "=" * 80)
        if passed:
            print("✅ 验证通过！模型可用于VnPy实盘")
        else:
            print("⚠️ 验证未通过，建议检查因子或调整参数")
        print("=" * 80)
        print(f"  总耗时: {total_time/60:.1f}分钟")
        print(f"  因子数: {len(selected_cols)}")
        print(f"  WF-AUC: {wf_results['overall_auc']:.4f}")
        print(f"  夏普比率: {mc_results['original_sharpe']:.4f}")
        print(f"  统计显著: {'是' if mc_results['is_significant'] else '否'}")
        print(f"  模型路径: {model_path}")
        print("=" * 80)

    except Exception as e:
        print(f"\n❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
