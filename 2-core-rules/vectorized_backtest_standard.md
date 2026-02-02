# 向量化回测统一标准规则

## 版本: v3.1
## 更新日期: 2026-01-24
## 更新内容: 添加CPU并行优化（nogil=True）、Pool重用、SharedMemory优化说明

---

## 核心原则 (最高优先级)

### 1. 信号优先计算 + 向量化回测

**CPU模式标准流程:**
```
Step 1: 向量化计算所有交易信号 (NumPy/Numba)
        ↓
Step 2: 提取信号点: signal_indices = np.where(signal != 0)[0]
        ↓
Step 3: 仅循环信号点，计算入场价: entry_prices = opens[signal_indices + 1] + slippage
        ↓
Step 4: 使用Numba JIT加速回测核心逻辑
        ↓
Step 5: 过滤重叠交易 + 计算盈亏
```

**CPU模式代码模板:**
```python
from numba import njit

@njit(cache=True)
def backtest_cpu(signal_indices, open_price, close_price, ...):
    """CPU模式: 仅遍历信号点"""
    # ... 详见规则7A
```

---

## 规则1: 入场和出场时序 (强制)

**Pending Signal机制** (最新验证标准):

```
信号产生: bar[i] 的收盘时刻
信号执行: bar[i+1] 的开盘价 (open_price[i+1])
适用于: 入场和出场（所有交易操作）
```

### 价格计算规则

| 操作 | 价格 | 公式 |
|------|------|------|
| 开多 | 下一bar开盘价+滑点 | `next_open + slippage` |
| 开空 | 下一bar开盘价-滑点 | `next_open - slippage` |
| 平多 | 下一bar开盘价-滑点 | `next_open - slippage` |
| 平空 | 下一bar开盘价+滑点 | `next_open + slippage` |

**正确写法:**
```python
# 入场: 信号在 bar[i] 产生 → 执行在 bar[i+1] 的 open
if signal[i] == 1:
    entry_bar = i + 1
    entry_price = open_price[entry_bar] + slippage  # 开多: open + 滑点

# 出场: 反向信号在 bar[i] 产生 → 执行在 bar[i+1] 的 open
if position > 0 and signal[i] == -1:  # 多头持仓 + 做空信号
    exit_bar = i + 1
    exit_price = open_price[exit_bar] - slippage  # 平多: open - 滑点
```

**错误写法:**
```python
# ❌ 使用 close 价格 - 旧规则，已废弃
entry_price = close[i] + slippage
exit_price = close[i] - slippage

# ❌ 使用 close[i-1] - 旧规则，已废弃
entry_price = close[i-1] + slippage

# ❌ 使用当前bar的 open - 时序错误（前视偏差）
entry_price = open_price[i] + slippage
```

**验证标准:**
- ✅ 与VnPy事件驱动回测100%一致（已验证，差异0.00）
- ✅ 性能提升14.5倍（向量化 vs VnPy）
- ✅ 参考脚本: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`

---

## 规则2: 交易成本 (强制)

**所有交易必须包含滑点和手续费:**

```python
# 滑点: 入场/出场时加减
entry_price = open_price[entry_bar] + slippage  # 多头入场
entry_price = open_price[entry_bar] - slippage  # 空头入场
exit_price = close_price[exit_bar] - slippage   # 多头出场
exit_price = close_price[exit_bar] + slippage   # 空头出场

# 手续费: 按成交金额计算
commission = entry_price * multiplier * commission_rate  # 入场手续费
commission += exit_price * multiplier * commission_rate  # 出场手续费

# 净盈亏
net_pnl = gross_pnl - total_commission
```

**默认参数:**
```python
SLIPPAGE = 2        # 2个最小变动单位
COMMISSION_RATE = 0.0001  # 万分之一
MULTIPLIER = 20     # 合约乘数 (根据品种调整)
```

---

## 规则3: 数据周期 (强制1分钟)

```
✅ 必须使用 interval='1m' 或 Interval.MINUTE
✅ 必须使用 1分钟K线数据
❌ 禁止使用 5m/15m/30m/1h 等周期
❌ 禁止使用 BarGenerator 合成更高周期
```

---

## 规则4: 数据库配置

**⚠️ 重要**: 数据库配置请直接参考 `database_config.md`，该文件包含完整的配置参数、环境检测方法和代码模板。

**快速参考**:
- 本地数据库密码: `123456` (Windows环境)
- 服务器数据库密码: `open_pwd` (Ubuntu Docker环境)
- 使用 `get_db_password()` 或 `get_db_config()` 函数自动检测环境

**数据库查询示例**:
```sql
-- 查询1分钟K线数据
SELECT datetime, open_price, high_price, low_price, close_price, volume
FROM dbbardata
WHERE symbol = %s AND `interval` = '1m'
  AND datetime >= %s AND datetime <= %s
ORDER BY datetime
```

**数据库查询示例**:
```sql
-- 查询1分钟K线数据
SELECT datetime, open_price, high_price, low_price, close_price, volume
FROM dbbardata
WHERE symbol = %s AND `interval` = '1m'
  AND datetime >= %s AND datetime <= %s
ORDER BY datetime

---

## 规则5: 向量化计算方案

### 方案A: NumPy 向量化 (CPU首选)
```python
# 信号计算 - 纯向量化
ma_fast = ta.SMA(close, 10)
ma_slow = ta.SMA(close, 50)
signal = np.where(ma_fast > ma_slow, 1,
         np.where(ma_fast < ma_slow, -1, 0))
```

### 方案B: Numba JIT (CPU需状态追踪时)
```python
from numba import njit

@njit(nogil=True, cache=True)  # ⚠️ nogil=True是CPU并行的关键！
def compute_signals_with_state(close, params):
    """
    带状态的信号计算 - CPU模式

    ⚠️ CPU并行优化完整方案: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）
    """
    n = len(close)
    signal = np.zeros(n, dtype=np.int8)
    # ... 状态机逻辑
    return signal
```

**⚠️ CPU并行优化要求**: 详见 `SKILL_UPDATE_CPU256.md`
- **必须使用 `@njit(nogil=True)`** - 释放GIL，调动全部256核
- **性能提升**: CPU利用率 30%→100%，速度提升10-30倍
- **详细说明和代码模板**: 参考权威文档第3章

---

## 规则6: 回测循环优化 (CPU模式)

### CPU模式 (Numba JIT)

**禁止逐bar循环，使用Numba JIT加速信号点循环:**

```python
# ❌ 错误! Python循环所有bar（慢，且阻塞并行）
for i in range(n):  # 50万次Python循环
    if signal[i] == 1:
        # 入场

# ✅ 正确! Numba JIT编译后循环信号点（快，且支持并行）
from numba import njit

# Step 1: 向量化提取信号点
signal_indices = np.where(signal != 0)[0]  # 50万bar → 5000信号点

# Step 2: Numba JIT加速循环
@njit(nogil=True, cache=True)  # ⚠️ nogil=True允许多进程并行
def backtest_core(signal_indices, open_prices, close_prices, ...):
    """Numba编译后的机器码循环，极快且不阻塞多进程"""
    for idx in signal_indices:  # 只循环5000次（Numba编译）
        entry_bar = idx + 1
        entry_price = open_prices[entry_bar] + slippage
        # 入场逻辑...
    return results

# Step 3: 多进程并行（256核）
results = backtest_core(signal_indices, ...)  # 单个回测
```

**⚠️ CPU并行优化完整方案**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）
- Pool重用机制（在`__init__`创建）
- SharedMemory零拷贝传递
- 性能监控和检查清单
```

---

## 规则7: 完整回测模板

### CPU模式模板 (Numba JIT, pending_signal机制)

**适用场景:** VnPy一致性验证、小规模回测、需要精确模拟订单流

```python
import numpy as np
from numba import jit
import pymysql

def load_data_from_mysql(symbol: str, start, end):
    """
    从MySQL加载1分钟数据（自动检测环境）
    
    ⚠️ 数据库配置请参考 database_config.md 中的 get_db_password() 或 get_db_config()
    """
    # 使用 database_config.md 中的函数
    from database_config import get_db_config
    import pandas as pd
    
    db_config = get_db_config()
    conn = pymysql.connect(**db_config)
    
    query = """
    SELECT datetime, open_price, high_price, low_price, close_price, volume
    FROM dbbardata
    WHERE symbol = %s AND `interval` = '1m'
      AND datetime >= %s AND datetime <= %s
    ORDER BY datetime
    """
    
    df = pd.read_sql(query, conn, params=(symbol, start, end), 
                     index_col='datetime', parse_dates=True)
    conn.close()
    
    return {
        'open': df['open_price'].values.astype(np.float64),
        'high': df['high_price'].values.astype(np.float64),
        'low': df['low_price'].values.astype(np.float64),
        'close': df['close_price'].values.astype(np.float64),
        'volume': df['volume'].values.astype(np.float64),
    }


@jit(nopython=True, nogil=True, cache=True)  # ⚠️ nogil=True是CPU并行的关键！
def backtest_numba_core(signal_scores, open_prices, close_prices,
                        entry_threshold,
                        multiplier, commission, slippage, capital):
    """
    Numba JIT回测核心 (pending_signal机制, 与VnPy完全一致)

    ⚠️ 出场方式: 信号驱动出场（反向信号/信号消失），禁止止损止盈

    时序逻辑（最新验证标准）:
    1. bar[i]: 信号产生 (signal_scores[i] > threshold) → 设置pending_signal
    2. bar[i+1]: 执行pending_signal，在open_prices[i+1]入场或出场
    3. 入场和出场都使用下一bar的开盘价（与VnPy 100%一致）

    价格计算（已验证，差异0.00）:
    - 开多: open_prices[i+1] + slippage
    - 开空: open_prices[i+1] - slippage
    - 平多: open_prices[i+1] - slippage
    - 平空: open_prices[i+1] + slippage

    验证参考:
    - 脚本: 5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py
    - 报告: 5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md
    """
    n = len(signal_scores)

    pos = 0
    entry_price = 0.0
    equity = capital
    peak_equity = capital
    max_drawdown = 0.0
    trade_count = 0
    win_count = 0
    pending_signal = 0  # 待执行的信号 (下一根bar执行)

    # Sharpe计算
    daily_returns_sum = 0.0
    daily_returns_sq_sum = 0.0
    daily_count = 0
    bar_per_day = 240
    day_start_equity = capital

    for i in range(1, n):
        current_open = open_prices[i]
        current_close = close_prices[i]

        # === 1. 执行待成交订单 (上一根bar产生的信号) ===
        if pending_signal != 0:
            if pos == 0:
                # 开仓
                if pending_signal == 1:
                    pos = 1
                    entry_price = current_open + slippage  # 开多: open + 滑点
                    equity -= commission
                elif pending_signal == -1:
                    pos = -1
                    entry_price = current_open - slippage  # 开空: open - 滑点
                    equity -= commission
                pending_signal = 0  # 清除待执行信号

            elif pos != 0:
                # 平仓（反向信号）
                pnl = 0.0
                if pos > 0:
                    # 平多
                    exit_price = current_open - slippage  # 平多: open - 滑点
                    pnl = (exit_price - entry_price) * multiplier - commission
                elif pos < 0:
                    # 平空
                    exit_price = current_open + slippage  # 平空: open + 滑点
                    pnl = (entry_price - exit_price) * multiplier - commission

                equity += pnl
                trade_count += 1
                if pnl > 0:
                    win_count += 1

                # 检查是否需要立即开反向仓
                if pending_signal == 1:
                    # 平空后开多
                    pos = 1
                    entry_price = current_open + slippage
                    equity -= commission
                elif pending_signal == -1:
                    # 平多后开空
                    pos = -1
                    entry_price = current_open - slippage
                    equity -= commission
                else:
                    # 仅平仓
                    pos = 0
                    entry_price = 0.0

                pending_signal = 0

        # === 2. 检查当前bar的信号 (用于设置pending_signal) ===
        current_signal = 0
        if signal_scores[i] > entry_threshold:
            current_signal = 1  # 做多信号
        elif signal_scores[i] < -entry_threshold:
            current_signal = -1  # 做空信号

        # === 3. 设置下一根bar的待执行信号 ===
        if current_signal != 0:
            if pos == 0:
                # 空仓 -> 设置开仓信号
                pending_signal = current_signal
            elif (pos > 0 and current_signal < 0) or (pos < 0 and current_signal > 0):
                # 持仓 + 反向信号 -> 设置平仓+开反向仓信号
                pending_signal = current_signal

        # 更新回撤
        if equity > peak_equity:
            peak_equity = equity
        drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0.0
        if drawdown > max_drawdown:
            max_drawdown = drawdown

        # 每日收益 (每240根bar)
        if i % bar_per_day == 0:
            daily_ret = (equity - day_start_equity) / day_start_equity if day_start_equity > 0 else 0.0
            daily_returns_sum += daily_ret
            daily_returns_sq_sum += daily_ret * daily_ret
            daily_count += 1
            day_start_equity = equity

    total_return = (equity - capital) / capital
    winrate = win_count / trade_count if trade_count > 0 else 0.0

    # 计算年化Sharpe
    sharpe = 0.0
    if daily_count > 1:
        mean_daily = daily_returns_sum / daily_count
        var_daily = (daily_returns_sq_sum / daily_count) - (mean_daily * mean_daily)
        if var_daily > 0:
            std_daily = var_daily ** 0.5
            sharpe = (mean_daily / std_daily) * (252 ** 0.5)

    return total_return, max_drawdown, trade_count, winrate, sharpe


def run_backtest(symbol, start, end, params):
    """完整回测流程"""
    # 1. 加载数据
    data = load_data_from_mysql(symbol, start, end)

    # 2. 计算信号分数 (示例: 因子加权)
    # signal_scores = np.dot(factors_array, weights)
    signal_scores = np.zeros(len(data['close']), dtype=np.float64)  # 替换为实际信号

    # 3. Numba回测（信号驱动出场，禁止止损止盈）
    result = backtest_numba_core(
        signal_scores, data['open'], data['close'],
        entry_threshold=params.get('entry_threshold', 0.5),
        multiplier=params.get('multiplier', 20.0),
        commission=params.get('commission', 3.5),
        slippage=params.get('slippage', 1.0),
        capital=params.get('capital', 50000.0),
    )

    return {
        'total_return': result[0],
        'max_drawdown': result[1],
        'trade_count': result[2],
        'win_rate': result[3],
        'sharpe': result[4],
    }
```

### 规则7验证报告

**最新验证结果** (2026-02-02):
- ✅ 向量化回测 vs VnPy事件驱动: 100%一致（差异0.00）
- ✅ 性能提升: 14.5倍（0.02秒 vs 0.29秒）
- ✅ 推荐脚本: `5-templates/numba-256cores/run_backtest_vectorized_detailed_v2.py`
- ✅ 完整报告: `5-templates/numba-256cores/BACKTEST_VERIFICATION_PROGRESS.md`

**验证数据**:
- 数据量: 6,560个bar
- 交易次数: 31笔
- 最终净值: 47,679.25元（完全一致）
- 所有6,560个bar的状态: 100%相同

---

## 规则8: 服务器资源配置

**⚠️ 重要**: 服务器资源配置请直接参考 `server_config.md`，该文件包含完整的服务器配置、连接信息和并行处理配置。

**快速参考**:
- 服务器: ip1.e0123.cn:1122, user: mingrui
- 计算资源: 256核心CPU, 384GB内存
- 并行配置: joblib_n_jobs=256, multiprocessing_processes=256
- GPU: RTX 4090 (48GB显存) - ⚠️ 仅用于数据预处理和因子计算，策略回测禁止使用GPU

---

## 代码审查检查清单

### 基础要求
- [ ] 信号计算使用向量化 (NumPy/Numba)
- [ ] 入场价使用 `open_price[signal_bar + 1]`
- [ ] 包含滑点计算
- [ ] 包含手续费计算
- [ ] 使用1分钟数据
- [ ] 数据库连接使用 127.0.0.1:3306
- [ ] 数据库密码根据环境自动选择（本地123456，服务器open_pwd）
- [ ] 回测仅循环信号点，不逐bar循环

### CPU优化要求（256核服务器）

**⚠️ CPU并行优化完整方案**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）

**核心检查项**:
- [ ] **Numba使用 `@njit(nogil=True)`** - 释放GIL（最重要！）
- [ ] **Pool在`__init__`创建并重用** - 避免重复创建进程
- [ ] **大数据使用SharedMemory** - 数据>100MB时必须使用
- [ ] **CPU使用率达标** - htop应显示80-100%

**性能基准**: 8,000-12,000个体/秒（256核服务器）

**完整检查清单**: 参考 `SKILL_UPDATE_CPU256.md` 第3.3节

---

---

## 规则9: VnPy策略生成

**⚠️ 重要**: VnPy策略必须使用事件驱动的实时因子信号计算，禁止使用JSON信号文件方式。

**详细规则请参考**:
- `vnpy_strategy_rules.md` - VnPy策略开发规则（事件驱动、实时因子计算）
- `backtest_exit_strategy.md` - 出场策略规则（信号驱动出场，禁止止损止盈）

**核心要求**:
- ✅ 向量化回测 → 提取因子逻辑 → 生成VnPy事件驱动策略
- ❌ 向量化回测 → 导出JSON信号 → VnPy加载信号文件（禁止）

**VnPy策略关键代码（信号驱动出场）**:

```python
from vnpy_ctastrategy import CtaTemplate
from vnpy.trader.utility import ArrayManager

class RealTimeFactorStrategy(CtaTemplate):
    """事件驱动的因子策略（实时计算，信号驱动出场）"""

    def __init__(self, ...):
        super().__init__(...)
        self.am = ArrayManager(size=100)
        self.prev_signal = 0  # 上一根bar的信号

    def on_bar(self, bar: BarData):
        """实时计算因子和信号"""
        # 1. 更新数据窗口
        self.am.update_bar(bar)
        if not self.am.inited:
            return

        # 2. 实时计算因子（与向量化回测逻辑完全一致）
        signal_score = self.calculate_signal_score(bar)

        # 3. 判断当前信号方向
        if signal_score > self.entry_threshold:
            current_signal = 1  # 做多信号
        elif signal_score < -self.entry_threshold:
            current_signal = -1  # 做空信号
        else:
            current_signal = 0  # 无信号

        # 4. 执行上一根bar的信号（在open价入场）
        if self.prev_signal != 0 and self.pos == 0:
            if self.prev_signal > 0:
                self.buy(bar.open_price, self.fixed_size)
            elif self.prev_signal < 0:
                self.short(bar.open_price, self.fixed_size)

        # 5. 信号驱动出场（在close价出场）
        if self.pos != 0:
            # 方式1: 反向信号出场（推荐）
            if self.pos > 0 and current_signal < 0:
                # 多头持仓 + 做空信号 → 平仓
                self.sell(bar.close_price, abs(self.pos))
            elif self.pos < 0 and current_signal > 0:
                # 空头持仓 + 做多信号 → 平仓
                self.cover(bar.close_price, abs(self.pos))

            # 方式2: 信号消失出场（可选）
            # elif self.pos > 0 and current_signal == 0:
            #     self.sell(bar.close_price, abs(self.pos))
            # elif self.pos < 0 and current_signal == 0:
            #     self.cover(bar.close_price, abs(self.pos))

        # 6. 保存信号供下一根bar使用
        self.prev_signal = current_signal
```

---