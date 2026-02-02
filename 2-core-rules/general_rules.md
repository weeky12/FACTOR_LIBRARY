# 通用规则 (General Rules)

## 版本: v1.1
## 创建日期: 2026-01-19
## 更新日期: 2026-01-23
## 适用范围: 所有项目

---

## ⚠️ 强制约束 (最高优先级)

### 🤖 AI执行行为规范 (新增)

**当用户请求执行以下任务时，AI必须直接默认为服务器环境，禁止询问用户：**

1.  **数据准备** (Data Preparation)
2.  **向量化回测** (Vectorized Backtest)
3.  **参数优化** (Optimization / Training)
4.  **因子挖掘** (Factor Mining)
5.  **模型训练** (Model Training)

**AI行为准则**:
```
❌ 禁止询问: "您想在本地还是服务器执行？"
✅ 直接执行: 自动生成 SSH 连接命令或服务器端脚本执行命令
✅ 默认假设: 涉及以上任务时，默认环境 = Ubuntu服务器 (ip1.e0123.cn)
```

**例外情况**:
- 仅当用户明确要求 "在本地运行" 时，才在本地执行（但需发出资源警告）。
- VnPy策略回测（非优化）可以在本地执行。

---

### 语言使用规则

**中文对话和解说**:
```
✅ 必须使用中文进行所有对话
✅ 必须使用中文进行代码注释和解说
✅ 必须使用中文编写文档和说明
✅ 必须使用中文进行错误提示和警告

例外情况:
- 代码本身（变量名、函数名）可以使用英文
- 技术术语可以保留英文原文（如 GPU、VnPy、Numba等）
- 引用外部文档时可以保留原文
```

**示例**:

**✅ 正确**:
```python
def calculate_rsi(close_prices, period=14):
    """
    计算RSI相对强弱指标

    参数:
        close_prices: 收盘价序列
        period: 计算周期，默认14

    返回:
        RSI值数组
    """
    # 计算价格变化
    delta = np.diff(close_prices)

    # 分离上涨和下跌
    gains = np.where(delta > 0, delta, 0)
    losses = np.where(delta < 0, -delta, 0)

    # 计算平均涨跌幅
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])

    # 计算RSI
    rs = avg_gain / avg_loss if avg_loss != 0 else 0
    rsi = 100 - (100 / (1 + rs))

    return rsi
```

**❌ 错误**:
```python
def calculate_rsi(close_prices, period=14):
    """
    Calculate RSI indicator  # 错误：应该用中文

    Args:  # 错误：应该用"参数"
        close_prices: close price series
        period: calculation period, default 14

    Returns:  # 错误：应该用"返回"
        RSI value array
    """
    # Calculate price change  # 错误：应该用中文
    delta = np.diff(close_prices)
    ...
```

---

## 📋 对话格式规范

### 回复结构

**标准格式**:
```
1. 简要总结任务完成情况
2. 详细说明执行步骤
3. 展示关键结果
4. 提供下一步建议（如适用）
```

**示例**:

```markdown
## ✅ 任务完成

已成功完成回测优化，执行详情如下：

**执行步骤**:
1. 加载1分钟K线数据（2023-01-01至2025-12-31）
2. 计算60个技术因子
3. 运行遗传算法优化（种群10万，100代，CPU模式）
4. 筛选最优参数组合

**优化结果**:
- 总收益: 127.3%
- 最大回撤: 6.8%
- 胜率: 62.5%
- Sharpe比率: 2.34

**下一步建议**:
1. 进行VnPy事件驱动回测验证
2. 生成实时策略代码
3. 部署实盘前进行模拟测试
```

---

## 🔧 代码注释规范

### Python代码注释

**函数文档字符串**:
```python
def backtest_reverse_signal_exit(signals, prices, params):
    """
    CPU向量化回测函数（反向信号出场）

    使用Numba JIT加速，完全避免Python循环

    参数:
        signals (np.ndarray): 交易信号数组，形状 (T,)
            T: 时间步数
            值: 1=做多, -1=做空, 0=空仓

        prices (dict): 价格数据字典
            'open': 开盘价数组 (T,)
            'close': 收盘价数组 (T,)

        params (dict): 回测参数
            'multiplier': 合约乘数
            'commission': 手续费
            'slippage': 滑点
            'capital': 初始资金

    返回:
        dict: 回测结果
            'total_pnl': 总盈亏
            'trade_count': 交易次数
            'win_rate': 胜率
            'max_drawdown': 最大回撤

    示例:
        >>> signals = np.random.randint(-1, 2, 50000)
        >>> prices = {'open': np.random.rand(50000), 'close': np.random.rand(50000)}
        >>> params = {'multiplier': 20, 'commission': 0.0002, 'slippage': 2, 'capital': 50000}
        >>> result = backtest_reverse_signal_exit(signals, prices, params)
        >>> print(f"总收益: {result['total_pnl']}")
    """
    # 实现代码...
```

**行内注释**:
```python
# 向量化识别做多信号
long_signals = signals == 1

# 识别做空信号
short_signals = signals == -1

# 反向信号出场：持有多头时出现做空信号则平多
if pos > 0 and short_signals[i]:
    exit_price = prices['open'][i] - slippage
    pnl = (exit_price - entry_price) * multiplier - commission

# 计算入场价（信号bar的下一根bar开盘价）
entry_bars = np.where(long_signals)[0] + 1
entry_prices = prices['open'][entry_bars] + slippage
```

---

## 📝 文档编写规范

### Markdown文档标题

**✅ 使用中文标题**:
```markdown
# 量化回测出场策略规则

## 强制约束

### 出场方式约束

#### 方式1: 反向信号出场
```

**❌ 避免纯英文标题**:
```markdown
# Quantitative Backtesting Exit Strategy Rules  # 错误

## Mandatory Constraints  # 错误
```

### 混合使用规范

**技术术语保留英文**:
```markdown
## CPU向量化回测规则

使用Numba JIT进行CPU加速回测时，必须遵守以下规则...

**禁止使用**:
- Python for循环（在回测核心逻辑中）
- GPU计算（策略回测禁止使用GPU）
- 固定持仓周期（必须使用信号驱动出场）

**必须使用**:
- Numba @njit装饰器加速
- 反向信号出场逻辑
- 向量化数组操作
```

---

## ⚠️ 错误提示规范

### 错误消息格式

**✅ 中文错误提示**:
```python
if entry_bar >= len(prices):
    raise ValueError(
        f"入场bar索引越界: entry_bar={entry_bar}, "
        f"数据长度={len(prices)}\n"
        f"请检查信号生成逻辑是否正确"
    )

if len(signals) == 0:
    raise RuntimeError(
        "未找到有效交易信号！\n"
        "可能原因:\n"
        "1. 入场阈值设置过高\n"
        "2. 数据周期不足\n"
        "3. 因子计算错误"
    )
```

**❌ 英文错误提示**:
```python
if entry_bar >= len(prices):
    raise ValueError(f"Entry bar out of bounds")  # 错误
```

### 警告消息格式

**✅ 中文警告**:
```python
import warnings

if win_rate < 0.4:
    warnings.warn(
        f"胜率过低 ({win_rate:.1%})，策略可能存在问题！\n"
        f"建议检查:\n"
        f"1. 因子组合是否合理\n"
        f"2. 参数是否过拟合\n"
        f"3. 出场逻辑是否正确",
        UserWarning
    )
```

---

## 📊 日志输出规范

### 日志消息格式

**✅ 中文日志**:
```python
import logging

logger = logging.getLogger(__name__)

logger.info("开始加载数据...")
logger.info(f"数据周期: {start_date} 至 {end_date}")
logger.info(f"数据点数: {len(data)} 条")

logger.warning("检测到异常波动，可能影响回测结果")

logger.error("数据库连接失败，请检查配置")

logger.debug(f"当前信号分数: {signal_score:.4f}")
```

---

## 🎯 适用范围

此规则适用于：
- ✅ 所有用户对话
- ✅ 所有代码注释
- ✅ 所有文档编写
- ✅ 所有错误提示
- ✅ 所有日志输出
- ✅ 所有Markdown文档

不适用于：
- ❌ 变量名、函数名、类名（可以使用英文）
- ❌ 第三方库API调用
- ❌ 外部文档引用
