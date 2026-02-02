# 模型部署与实盘监控指南

## 文档信息

**来源**: 从 `数据挖掘工作流.md` 拆分
**版本**: v1.1
**拆分日期**: 2026-01-23
**适用范围**: 模型序列化、VnPy集成、实盘监控和Alpha衰减管理
**前置阶段**: 模型验证阶段（`04-model-validation.md`）
**依赖文档**:
- VnPy官方文档
- `backtest_exit_strategy.md` - 出场策略规则

---

## 阶段5: 模型部署与监控

### 5.1 模型持久化与版本管理

```python
import joblib
from datetime import datetime

# 保存模型和元数据
model_version = datetime.now().strftime('%Y%m%d_%H%M%S')
model_dir = f'models/v{model_version}'
os.makedirs(model_dir, exist_ok=True)

# 保存模型
joblib.dump(ridge_final, f'{model_dir}/model.pkl')
joblib.dump(selected_cols, f'{model_dir}/feature_names.pkl')
joblib.dump(scaler, f'{model_dir}/scaler.pkl')

# 保存元数据
metadata = {
    'version': model_version,
    'model_type': 'Ridge',
    'n_features': len(selected_cols),
    'train_sharpe': result_train['sharpe'],
    'test_sharpe': result_test['sharpe'],
    'train_period': f"{X_train.index[0]} ~ {X_train.index[-1]}",
    'test_period': f"{X_test.index[0]} ~ {X_test.index[-1]}",
    'parameters': {'alpha': best_alpha, 'threshold': 0.002}
}

import json
with open(f'{model_dir}/metadata.json', 'w') as f:
    json.dump(metadata, f, indent=2, default=str)

print(f"✅ 模型已保存至: {model_dir}")
```

### 5.2 实盘监控指标

```python
# 监控脚本（每日运行）
def monitor_model_performance(live_trades_df, historical_baseline):
    """
    监控实盘模型性能,检测Alpha衰减

    告警条件:
    - 连续5天Sharpe < 1.0
    - 最大回撤 > 15%
    - 胜率 < 50%（相比训练集下降>10%）
    """
    # 计算最近30天滚动Sharpe
    rolling_sharpe = calculate_rolling_sharpe(live_trades_df, window=30)

    # 检测衰减
    if rolling_sharpe < 1.0:
        print("⚠️ 警告: Sharpe低于1.0,建议检查模型")

    # 检测回撤
    current_drawdown = calculate_drawdown(live_trades_df)
    if current_drawdown > 0.15:
        print("❌ 严重警告: 回撤超过15%,暂停交易")

    # 对比历史基线
    performance_degradation = (historical_baseline['sharpe'] - rolling_sharpe) / historical_baseline['sharpe']
    if performance_degradation > 0.3:
        print("⚠️ 警告: 性能下降超过30%,建议重训模型")

    return {
        'rolling_sharpe': rolling_sharpe,
        'current_drawdown': current_drawdown,
        'performance_degradation': performance_degradation
    }
```

### 5.3 模型重训触发条件

| 触发条件 | 阈值 | 优先级 | 处理方式 |
|---------|------|--------|---------|
| Alpha衰减 | 性能下降>30% | 高 | 2周内重训 |
| 连续亏损 | 连续10天Sharpe<0 | 极高 | 立即暂停+重训 |
| 市场结构变化 | ADX/ATR分布偏移>2σ | 中 | 1月内重训 |
| 定期更新 | 距上次训练>6个月 | 低 | 计划性重训 |

---

## VnPy策略集成

### VnPy策略模板

```python
from vnpy_ctastrategy import CtaTemplate
from vnpy.trader.utility import ArrayManager

class MLFactorStrategy(CtaTemplate):
    """机器学习多因子策略（实时计算）"""

    author = "ML Team"

    # 策略参数
    entry_threshold = 0.002
    fixed_size = 1

    # 因子参数（从优化结果加载）
    rsi_period = 14
    macd_fast = 12
    macd_slow = 26
    boll_window = 20

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        self.am = ArrayManager(size=100)

        # 加载模型和参数
        self.load_model()

    def load_model(self):
        """加载训练好的模型"""
        import joblib
        self.model = joblib.load('models/latest/model.pkl')
        self.feature_names = joblib.load('models/latest/feature_names.pkl')
        self.scaler = joblib.load('models/latest/scaler.pkl')

    def on_bar(self, bar: BarData):
        """实时计算因子和信号"""
        # 更新数据窗口
        self.am.update_bar(bar)
        if not self.am.inited:
            return

        # 计算因子
        features = self.calculate_features()

        # 标准化
        features_scaled = self.scaler.transform([features])

        # 模型预测
        y_pred = self.model.predict(features_scaled)[0]

        # 交易逻辑（反向信号出场）
        if self.pos == 0:
            if y_pred > self.entry_threshold:
                self.buy(bar.close_price, self.fixed_size)
            elif y_pred < -self.entry_threshold:
                self.short(bar.close_price, self.fixed_size)

        elif self.pos > 0:
            if y_pred < -self.entry_threshold:
                self.sell(bar.close_price, abs(self.pos))

        elif self.pos < 0:
            if y_pred > self.entry_threshold:
                self.cover(bar.close_price, abs(self.pos))

    def calculate_features(self):
        """实时计算因子"""
        features = {}

        # RSI
        features['rsi'] = self.am.rsi(self.rsi_period)

        # MACD
        macd_diff = self.am.macd(self.macd_fast, self.macd_slow)[0]
        features['macd_diff'] = macd_diff

        # Bollinger
        boll_mid = self.am.sma(self.boll_window)
        boll_std = self.am.std(self.boll_window)
        features['boll_position'] = (self.am.close[-1] - (boll_mid - 2*boll_std)) / (4*boll_std)

        # ... 更多因子 ...

        # 按feature_names顺序返回
        return [features[name] for name in self.feature_names]
```

---

## 实盘监控系统

### 1. 性能监控仪表盘

```python
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

def create_monitoring_dashboard(trades_df, save_path='dashboard.html'):
    """
    生成实盘监控仪表盘

    参数:
        trades_df: 实盘交易记录DataFrame
        save_path: 仪表盘保存路径
    """
    # 计算关键指标
    metrics = calculate_performance_metrics(trades_df)

    # 创建图表
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))

    # 1. 权益曲线
    equity_curve = (trades_df['pnl'].cumsum() + 50000)
    axes[0, 0].plot(equity_curve.index, equity_curve.values)
    axes[0, 0].set_title('权益曲线')
    axes[0, 0].set_xlabel('时间')
    axes[0, 0].set_ylabel('权益（元）')
    axes[0, 0].grid(True)

    # 2. 回撤曲线
    peak = equity_curve.expanding(min_periods=1).max()
    drawdown = (equity_curve - peak) / peak
    axes[0, 1].fill_between(drawdown.index, 0, drawdown.values, color='red', alpha=0.3)
    axes[0, 1].set_title(f'回撤曲线 (最大回撤: {metrics["max_drawdown"]:.2%})')
    axes[0, 1].set_xlabel('时间')
    axes[0, 1].set_ylabel('回撤（%）')
    axes[0, 1].grid(True)

    # 3. 每日盈亏分布
    daily_pnl = trades_df['pnl'].resample('D').sum()
    axes[1, 0].bar(daily_pnl.index, daily_pnl.values, color=['g' if x > 0 else 'r' for x in daily_pnl.values])
    axes[1, 0].set_title('每日盈亏')
    axes[1, 0].set_xlabel('日期')
    axes[1, 0].set_ylabel('盈亏（元）')
    axes[1, 0].grid(True)

    # 4. 滚动Sharpe
    rolling_sharpe = calculate_rolling_sharpe(trades_df, window=30)
    axes[1, 1].plot(rolling_sharpe.index, rolling_sharpe.values)
    axes[1, 1].axhline(1.0, color='orange', linestyle='--', label='Sharpe=1.0')
    axes[1, 1].axhline(2.0, color='green', linestyle='--', label='Sharpe=2.0')
    axes[1, 1].set_title('30日滚动Sharpe')
    axes[1, 1].set_xlabel('时间')
    axes[1, 1].set_ylabel('Sharpe比率')
    axes[1, 1].legend()
    axes[1, 1].grid(True)

    plt.tight_layout()
    plt.savefig(save_path.replace('.html', '.png'), dpi=300)

    # 生成HTML报告
    html_content = f"""
    <html>
    <head><title>实盘监控仪表盘</title></head>
    <body>
        <h1>实盘监控仪表盘</h1>
        <h2>关键指标</h2>
        <table border="1">
            <tr><td>总收益</td><td>{metrics['total_return']:.2%}</td></tr>
            <tr><td>年化收益</td><td>{metrics['annual_return']:.2%}</td></tr>
            <tr><td>Sharpe比率</td><td>{metrics['sharpe']:.2f}</td></tr>
            <tr><td>最大回撤</td><td>{metrics['max_drawdown']:.2%}</td></tr>
            <tr><td>胜率</td><td>{metrics['win_rate']:.2%}</td></tr>
            <tr><td>总交易次数</td><td>{metrics['total_trades']}</td></tr>
        </table>
        <h2>图表</h2>
        <img src="{save_path.replace('.html', '.png')}" width="100%">
        <h2>最近20笔交易</h2>
        {trades_df.tail(20).to_html()}
        <p>更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </body>
    </html>
    """

    with open(save_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"✅ 监控仪表盘已保存至: {save_path}")
```

### 2. 告警系统

```python
def check_alerts(trades_df, baseline_metrics, alert_config):
    """
    检查告警条件

    参数:
        trades_df: 实盘交易记录
        baseline_metrics: 历史基准指标
        alert_config: 告警配置

    返回:
        alerts: 告警列表
    """
    alerts = []
    current_metrics = calculate_performance_metrics(trades_df)

    # 1. Sharpe下降告警
    sharpe_degradation = (baseline_metrics['sharpe'] - current_metrics['sharpe']) / baseline_metrics['sharpe']
    if sharpe_degradation > alert_config['sharpe_threshold']:
        alerts.append({
            'level': 'WARNING',
            'type': 'Sharpe衰减',
            'message': f"Sharpe下降 {sharpe_degradation:.1%} (基准={baseline_metrics['sharpe']:.2f}, 当前={current_metrics['sharpe']:.2f})",
            'action': '考虑重训模型'
        })

    # 2. 回撤告警
    if current_metrics['max_drawdown'] > alert_config['drawdown_threshold']:
        alerts.append({
            'level': 'CRITICAL',
            'type': '最大回撤过大',
            'message': f"回撤 {current_metrics['max_drawdown']:.2%} 超过阈值 {alert_config['drawdown_threshold']:.2%}",
            'action': '立即暂停交易'
        })

    # 3. 连续亏损告警
    recent_trades = trades_df.tail(alert_config['consecutive_loss_window'])
    if (recent_trades['pnl'] < 0).all():
        alerts.append({
            'level': 'WARNING',
            'type': '连续亏损',
            'message': f"最近{alert_config['consecutive_loss_window']}笔交易全部亏损",
            'action': '检查市场环境变化'
        })

    # 4. 胜率下降告警
    win_rate_degradation = baseline_metrics['win_rate'] - current_metrics['win_rate']
    if win_rate_degradation > alert_config['win_rate_threshold']:
        alerts.append({
            'level': 'WARNING',
            'type': '胜率下降',
            'message': f"胜率下降 {win_rate_degradation:.1%} (基准={baseline_metrics['win_rate']:.2%}, 当前={current_metrics['win_rate']:.2%})",
            'action': '检查交易逻辑'
        })

    return alerts

# 使用示例
alert_config = {
    'sharpe_threshold': 0.3,  # 30%下降触发告警
    'drawdown_threshold': 0.15,  # 15%回撤触发告警
    'consecutive_loss_window': 10,  # 连续10笔亏损
    'win_rate_threshold': 0.1  # 胜率下降10%
}

alerts = check_alerts(live_trades_df, baseline_metrics, alert_config)

# 发送告警
for alert in alerts:
    print(f"[{alert['level']}] {alert['type']}: {alert['message']}")
    print(f"   建议操作: {alert['action']}")
    # 可以集成邮件、短信、企业微信等告警渠道
```

### 3. 自动化报告生成

```python
def generate_daily_report(trades_df, model_version, save_dir='reports'):
    """
    生成每日运营报告

    参数:
        trades_df: 当日交易记录
        model_version: 模型版本
        save_dir: 报告保存目录
    """
    today = datetime.now().strftime('%Y%m%d')
    report_path = f"{save_dir}/daily_report_{today}.txt"

    # 计算当日指标
    today_trades = trades_df[trades_df.index.date == datetime.now().date()]
    today_pnl = today_trades['pnl'].sum()
    today_trade_count = len(today_trades)
    today_win_rate = (today_trades['pnl'] > 0).mean() if len(today_trades) > 0 else 0

    # 生成报告
    report = f"""
========================================
    实盘策略每日运营报告
========================================

报告日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
模型版本: {model_version}

一、当日交易概况
--------------------
交易次数: {today_trade_count}
总盈亏: {today_pnl:.2f} 元
平均盈亏: {today_pnl / today_trade_count:.2f} 元 (如果有交易)
胜率: {today_win_rate:.2%}

二、累计统计（最近30天）
--------------------
总交易次数: {len(trades_df.tail(30*240))}
累计盈亏: {trades_df.tail(30*240)['pnl'].sum():.2f} 元
30日Sharpe: {calculate_rolling_sharpe(trades_df, window=30).iloc[-1]:.2f}
最大回撤: {calculate_max_drawdown(trades_df.tail(30*240)):.2%}

三、今日交易明细
--------------------
{today_trades.to_string() if len(today_trades) > 0 else '今日无交易'}

四、风险提示
--------------------
"""

    # 添加风险提示
    alerts = check_alerts(trades_df, baseline_metrics, alert_config)
    if alerts:
        for alert in alerts:
            report += f"⚠️ [{alert['level']}] {alert['type']}: {alert['message']}\n"
    else:
        report += "✅ 无风险告警\n"

    report += "\n========================================\n"

    # 保存报告
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"✅ 每日报告已生成: {report_path}")

    return report_path
```

---

## Alpha衰减管理

### 1. 衰减检测

```python
def detect_alpha_decay(trades_df, window=30, threshold=0.3):
    """
    检测Alpha衰减

    参数:
        trades_df: 交易记录
        window: 滚动窗口（天数）
        threshold: 衰减阈值（30%下降）

    返回:
        is_decaying: 是否正在衰减
        decay_rate: 衰减速度（每月Sharpe下降）
    """
    # 计算滚动Sharpe
    rolling_sharpe = calculate_rolling_sharpe(trades_df, window=window)

    # 线性回归拟合趋势
    from scipy.stats import linregress
    x = np.arange(len(rolling_sharpe))
    y = rolling_sharpe.values
    slope, intercept, r_value, p_value, std_err = linregress(x, y)

    # 衰减速度（每月）
    decay_rate = slope * 30  # 每月Sharpe变化

    # 判断是否显著衰减
    recent_sharpe = rolling_sharpe.iloc[-1]
    peak_sharpe = rolling_sharpe.max()
    degradation = (peak_sharpe - recent_sharpe) / peak_sharpe

    is_decaying = degradation > threshold and p_value < 0.05

    return is_decaying, decay_rate, degradation

# 使用示例
is_decaying, decay_rate, degradation = detect_alpha_decay(live_trades_df)

if is_decaying:
    print(f"⚠️ 检测到Alpha衰减!")
    print(f"   衰减幅度: {degradation:.1%}")
    print(f"   衰减速度: 每月Sharpe下降 {abs(decay_rate):.2f}")
    print(f"   建议: 启动模型重训流程")
else:
    print(f"✅ 模型性能稳定")
```

### 2. 自动重训触发

```python
def auto_retrain_trigger(trades_df, baseline_metrics, retrain_config):
    """
    自动重训触发逻辑

    参数:
        trades_df: 实盘交易记录
        baseline_metrics: 基准指标
        retrain_config: 重训配置

    返回:
        should_retrain: 是否需要重训
        trigger_reason: 触发原因
    """
    current_metrics = calculate_performance_metrics(trades_df)

    # 检查各种触发条件
    triggers = []

    # 1. Alpha衰减触发
    is_decaying, decay_rate, degradation = detect_alpha_decay(trades_df)
    if is_decaying:
        triggers.append(f"Alpha衰减 {degradation:.1%}")

    # 2. 连续亏损触发
    recent_sharpe = calculate_rolling_sharpe(trades_df, window=10).iloc[-1]
    if recent_sharpe < 0:
        triggers.append(f"连续亏损 (10日Sharpe={recent_sharpe:.2f})")

    # 3. 定期重训触发
    last_train_date = retrain_config.get('last_train_date')
    if last_train_date:
        days_since_train = (datetime.now() - last_train_date).days
        if days_since_train > retrain_config['retrain_interval_days']:
            triggers.append(f"定期重训 (距上次训练{days_since_train}天)")

    # 4. 市场环境变化触发
    # 计算市场波动率变化
    recent_volatility = trades_df['pnl'].tail(30*240).std()
    baseline_volatility = trades_df['pnl'].std()
    volatility_change = abs(recent_volatility - baseline_volatility) / baseline_volatility

    if volatility_change > retrain_config['volatility_threshold']:
        triggers.append(f"市场波动率变化 {volatility_change:.1%}")

    should_retrain = len(triggers) > 0
    trigger_reason = '; '.join(triggers)

    return should_retrain, trigger_reason

# 使用示例
retrain_config = {
    'last_train_date': datetime(2025, 1, 1),
    'retrain_interval_days': 180,  # 6个月
    'volatility_threshold': 0.5  # 波动率变化50%
}

should_retrain, trigger_reason = auto_retrain_trigger(
    live_trades_df,
    baseline_metrics,
    retrain_config
)

if should_retrain:
    print(f"🔄 触发自动重训")
    print(f"   原因: {trigger_reason}")
    print(f"   操作: 启动重训流程...")
    # 调用重训脚本
    # subprocess.run(['python', 'retrain_model.py'])
else:
    print(f"✅ 无需重训")
```

---

## 部署检查清单

### 上线前检查

- [ ] 模型文件完整（model.pkl, feature_names.pkl, scaler.pkl）
- [ ] 元数据文件正确（metadata.json）
- [ ] VnPy策略代码已测试
- [ ] 实时因子计算与回测一致
- [ ] 滑点和手续费设置合理
- [ ] 监控仪表盘已部署
- [ ] 告警系统已配置
- [ ] 每日报告自动化已设置
- [ ] 模型版本管理机制已建立
- [ ] 自动重训流程已测试

### 运行中监控

- [ ] 每日查看监控仪表盘
- [ ] 每周评估滚动Sharpe
- [ ] 每月检测Alpha衰减
- [ ] 季度审查模型性能
- [ ] 实时响应告警
- [ ] 定期备份交易记录
- [ ] 跟踪市场环境变化
- [ ] 记录异常事件日志

---

## 常见问题

### Q1: 回测表现好,实盘表现差？

**A**: 可能原因：
1. **滑点和手续费**: 实盘成本高于回测设置
2. **信号延迟**: 实时计算因子慢于回测
3. **流动性问题**: 回测假设无限流动性
4. **数据质量**: 实盘数据与历史数据不一致
5. **心理因素**: 人工干预导致偏离策略

**解决方案**:
- 回测使用保守的滑点设置（3-5跳）
- 优化因子计算性能,确保及时性
- 避免在流动性差的时段交易
- 实盘严格执行策略,避免人工干预

### Q2: 如何选择重训频率？

**A**: 取决于策略特点：
- **高频策略**: 每周重训
- **中频策略**: 每月重训
- **低频策略**: 每季度重训

建议结合：
1. 定期重训（如每月1号）
2. 触发式重训（Sharpe下降>30%）
3. 在线学习（每日增量更新）

### Q3: 实盘如何处理异常行情？

**A**: 建立熔断机制：
1. **单日亏损熔断**: 亏损超过账户5%停止交易
2. **回撤熔断**: 回撤超过15%停止交易
3. **波动率熔断**: 市场波动率超过历史3倍暂停
4. **人工介入**: 重大事件（如黑天鹅）人工决策

---

## 总结：部署成功的关键因素

### 技术层面

1. **稳健的模型**: Walk-Forward验证WFE>50%
2. **可靠的监控**: 实时仪表盘+自动告警
3. **完善的日志**: 记录所有交易决策和异常
4. **版本管理**: 模型版本可追溯可回滚

### 运营层面

1. **纪律执行**: 严格按策略信号执行,避免人工干预
2. **风险控制**: 设置合理的仓位和止损机制
3. **持续迭代**: 定期评估和优化模型
4. **心态管理**: 接受短期波动,关注长期收益

### 组织层面

1. **职责分工**: 开发、运营、风控职责明确
2. **流程规范**: 上线审批、变更管理、应急预案
3. **知识沉淀**: 文档化经验教训和最佳实践
4. **持续学习**: 跟踪行业动态和新技术

---

## 参考资料

### 模型部署

1. **MLOps for Trading Systems** (2024)
   https://towardsdatascience.com/mlops-for-trading

2. **Production ML Best Practices**
   https://cloud.google.com/architecture/mlops-continuous-delivery

### VnPy开发

3. **VnPy官方文档**
   https://www.vnpy.com/docs/cn/

4. **VnPy CTA策略开发指南**
   https://github.com/vnpy/vnpy

### 风险管理

5. **Quantitative Risk Management in Python**
   https://www.quantstart.com/risk-management

6. **Alpha Decay Monitoring**
   https://www.aqr.com/insights/research/alpha-decay

---

**文档结束**

**下一步**: 实施部署并启动实盘监控
