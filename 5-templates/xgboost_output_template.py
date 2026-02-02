"""
XGBoost训练后标准输出模板

功能：
1. 输出Top特征重要性（真实因子名）
2. 回测验证（详细绩效指标）
3. 生成完整训练报告

使用方法：
    from xgboost_output_template import generate_full_training_report

    # 训练完成后调用
    generate_full_training_report(
        model=xgb_model,
        feature_cols=feature_cols,
        X_val=X_val,
        y_val=y_val,
        df_val=df_val
    )
"""

import numpy as np
import pandas as pd
import pickle
from datetime import datetime


# ===================== 1. 特征重要性输出 =====================

def print_feature_importance(model, feature_cols, top_n=30):
    """
    输出特征重要性分析（显示真实因子名）

    参数:
        model: 训练好的XGBoost模型
        feature_cols: 特征列名列表（真实因子名）
        top_n: 显示前N个重要特征

    返回:
        feature_importance_df: 特征重要性DataFrame
    """
    # 获取特征重要性
    importance = model.feature_importances_

    # 创建DataFrame并排序
    feature_importance_df = pd.DataFrame({
        'feature': feature_cols,
        'importance': importance
    }).sort_values('importance', ascending=False).reset_index(drop=True)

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


# ===================== 2. 回测验证 =====================

def backtest_xgboost_predictions(df, predictions, threshold=0.5,
                                  exit_window=10, multiplier=20,
                                  commission_rate=0.0001, slippage=2):
    """
    使用XGBoost预测结果进行回测验证

    参数:
        df: 原始数据（必须包含 'open', 'close' 列）
        predictions: XGBoost预测概率 (0-1之间)
        threshold: 做多阈值（默认0.5）
        exit_window: 持仓周期（默认10根K线）
        multiplier: 合约乘数（默认20）
        commission_rate: 手续费率（默认万分之一）
        slippage: 滑点（默认2个最小变动单位）

    返回:
        回测结果字典（包含收益、最大回撤、夏普、胜率等）
    """
    # 1. 生成交易信号
    signals = np.where(predictions > threshold, 1, 0)

    # 2. 向量化回测
    open_price = df['open'].values
    close_price = df['close'].values

    # 入场点：信号产生的下一根K线开盘价
    entry_indices = np.where(signals[:-1] == 1)[0]

    if len(entry_indices) == 0:
        print("⚠️ 警告：没有产生任何交易信号！")
        return None

    entry_prices = open_price[entry_indices + 1] + slippage

    # 出场点：持仓exit_window根K线后
    exit_indices = entry_indices + exit_window + 1
    exit_indices = np.clip(exit_indices, 0, len(close_price) - 1)
    exit_prices = close_price[exit_indices] - slippage

    # 3. 计算每笔交易盈亏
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
    profit_factor = abs(pnls[pnls > 0].sum() / pnls[pnls < 0].sum()) if losing_trades > 0 and pnls[pnls < 0].sum() != 0 else 0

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


# ===================== 3. 完整训练报告 =====================

def generate_full_training_report(model, feature_cols, X_val, y_val, df_val,
                                   threshold=0.5, top_n=30):
    """
    生成完整的XGBoost训练报告

    包括：
    1. Top特征重要性（真实因子名）
    2. 回测验证结果（详细绩效指标）
    3. 模型保存（包含特征名和回测结果）

    参数:
        model: 训练好的XGBoost模型
        feature_cols: 特征列名列表（真实因子名）
        X_val: 验证集特征
        y_val: 验证集标签
        df_val: 验证集原始数据（必须包含 'open', 'close' 列）
        threshold: 交易信号阈值（默认0.5）
        top_n: 显示前N个重要特征（默认30）

    返回:
        完整报告字典
    """
    print("\n" + "="*80)
    print("🎯 XGBoost训练完整报告")
    print("="*80 + "\n")

    # 1. 特征重要性
    print("【1/3】特征重要性分析")
    feature_importance_df = print_feature_importance(model, feature_cols, top_n=top_n)

    # 2. 回测验证
    print("【2/3】回测验证")

    # 获取预测概率
    if hasattr(model, 'predict_proba'):
        # 分类模型
        y_pred_proba = model.predict_proba(X_val)[:, 1]
    else:
        # 回归模型
        y_pred_proba = model.predict(X_val)
        # 标准化到0-1之间
        y_pred_proba = (y_pred_proba - y_pred_proba.min()) / (y_pred_proba.max() - y_pred_proba.min())

    backtest_results = backtest_xgboost_predictions(
        df=df_val,
        predictions=y_pred_proba,
        threshold=threshold
    )

    # 3. 保存模型和报告
    print("【3/3】保存模型")
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    model_path = f"xgb_model_{timestamp}.pkl"

    save_data = {
        'model': model,
        'feature_cols': feature_cols,
        'feature_importance': feature_importance_df,
        'backtest_results': backtest_results,
        'timestamp': timestamp
    }

    with open(model_path, 'wb') as f:
        pickle.dump(save_data, f)

    print(f"  ✅ 模型已保存: {model_path}")
    print(f"  ✅ 包含: 模型 + 特征名 + 重要性 + 回测结果\n")

    # 4. 关键指标总结
    if backtest_results is not None:
        print("="*80)
        print("📌 关键指标总结")
        print("="*80)
        print(f"  Top 10 因子累计贡献: {feature_importance_df.head(10)['importance'].sum():.2%}")
        print(f"  回测交易次数: {backtest_results['total_trades']} 笔")
        print(f"  回测胜率: {backtest_results['win_rate']:.2%}")
        print(f"  回测收益率: {backtest_results['total_return']:.2%}")
        print(f"  夏普比率: {backtest_results['sharpe_ratio']:.2f}")
        print(f"  最大回撤: {backtest_results['max_drawdown_pct']:.2%}")
        print(f"  盈利因子: {backtest_results['profit_factor']:.2f}")
        print("="*80 + "\n")

    return {
        'model_path': model_path,
        'feature_importance': feature_importance_df,
        'backtest_results': backtest_results
    }


# ===================== 使用示例 =====================

if __name__ == "__main__":
    """
    使用示例
    """
    import xgboost as xgb
    from sklearn.model_selection import train_test_split

    # 假设已经准备好数据
    # df: 包含所有因子和价格信息的DataFrame
    # feature_cols: 特征列名列表
    # target_col: 目标列名

    # 示例数据准备（实际使用时替换为真实数据）
    np.random.seed(42)
    n_samples = 10000
    n_features = 720

    # 生成示例数据
    df = pd.DataFrame({
        'datetime': pd.date_range('2023-01-01', periods=n_samples, freq='1min'),
        'open': np.random.rand(n_samples) * 100 + 3000,
        'close': np.random.rand(n_samples) * 100 + 3000,
    })

    # 生成示例因子
    feature_cols = [f'factor_{i}' for i in range(n_features)]
    for col in feature_cols:
        df[col] = np.random.randn(n_samples)

    # 生成示例标签
    df['future_return'] = np.random.randn(n_samples) * 0.01

    # 准备训练数据
    exclude_cols = ['datetime', 'open', 'close', 'future_return']
    feature_cols = [col for col in df.columns if col not in exclude_cols]

    X = df[feature_cols]
    y = df['future_return']

    # 划分训练集和验证集
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.3, shuffle=False
    )

    # 对应的df划分
    train_size = int(len(df) * 0.7)
    df_train = df.iloc[:train_size]
    df_val = df.iloc[train_size:]

    # 训练XGBoost
    print("="*80)
    print("开始训练XGBoost模型...")
    print("="*80 + "\n")

    xgb_model = xgb.XGBRegressor(
        objective='reg:squarederror',
        max_depth=6,
        learning_rate=0.01,
        n_estimators=100,
        nthread=8,
        random_state=42
    )

    xgb_model.fit(X_train, y_train)

    print("\n训练完成！\n")

    # 生成完整报告
    report = generate_full_training_report(
        model=xgb_model,
        feature_cols=feature_cols,
        X_val=X_val,
        y_val=y_val,
        df_val=df_val,
        threshold=0.5,
        top_n=30
    )

    print("✅ 所有输出完成！")
