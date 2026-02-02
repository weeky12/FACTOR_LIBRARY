# VnPy量化策略开发规则

## 版本: v2.0
## 创建日期: 2026-01-06
## 更新日期: 2026-01-16

---

## ⚠️ 核心原则 (最高优先级)

### VnPy策略必须使用事件驱动的实时因子信号计算

```
✅ 向量化回测 → 提取因子逻辑 → 生成VnPy事件驱动策略
❌ 向量化回测 → 导出JSON信号 → VnPy加载信号文件

原因:
- 实盘交易需要实时计算信号
- JSON信号文件是静态的，无法适应实时数据
- 策略必须能够在on_bar中实时计算因子和信号
```

---

## ❌ 禁止方案清单

### 1. 禁止使用JSON信号文件方式（严格禁止）

**禁止内容：**
- ❌ 从向量化回测导出信号JSON文件 (如 `signals.json`)
- ❌ VnPy策略加载预先生成的信号时间点
- ❌ 任何形式的"信号文件 + 简化执行策略"组合
- ❌ 使用 `json.load()` 加载交易信号字典
- ❌ 策略中存在 `signal_file` 参数
- ❌ 策略中存在 `self.signals = {...}` 信号字典

**禁止代码示例：**
```python
# ❌ 错误! 禁止使用信号文件
class SignalFileStrategy(CtaTemplate):
    signal_file = ""  # 禁止!

    def on_init(self):
        with open(self.signal_file, 'r') as f:
            self.signals = json.load(f)  # 禁止!

    def on_bar(self, bar):
        signal = self.signals.get(bar.datetime, 0)  # 禁止!
```

**禁止原因：**
- 无法适应实盘实时数据
- 信号文件是静态的，不能用于实盘交易
- 违背量化策略的实时计算原则
- 无法应对市场突发变化

**用户明确要求：**
> 不要给直接买卖时间点的json，我需要的是能够在vnpy上面跑实盘策略的
> 向量化生成vnpy的策略，不可使用json记录交易信号的方式，仅使事件驱动因子信号触发验证和生成

---

## ✅ 正确的策略开发方式

### 1. 向量化生成VnPy策略的标准流程

**完整工作流程：**
```
Step 1: 向量化回测阶段
├── 计算因子（NumPy/Numba/GPU向量化）
├── 遗传算法优化因子权重
├── 回测验证最优参数
└── 输出: 最优因子权重、阈值、出场逻辑

Step 2: 提取因子逻辑
├── 识别使用的因子类型（RSI/MACD/BOLL等）
├── 提取因子计算参数
├── 提取信号合成逻辑（加权求和/阈值判断）
└── 输出: 因子计算公式、权重配置

Step 3: 生成VnPy事件驱动策略
├── 在on_bar中实时计算因子
├── 使用ArrayManager管理历史数据
├── 实时合成信号分数
├── 根据信号驱动出场规则执行交易
└── 输出: 完整的CtaTemplate策略代码

Step 4: VnPy回测验证
├── 运行VnPy回测引擎
├── 对比向量化回测结果
├── 验证一致性（收益/回撤/交易次数）
└── 通过验证 → 可部署实盘
```

**代码转换示例：**

**向量化回测 (研究阶段)**:
```python
# NumPy向量化计算因子
rsi = talib.RSI(close, period=14)
macd_diff = talib.MACD(close)[0]
boll_position = (close - boll_lower) / (boll_upper - boll_lower)

# 加权合成信号
signal_score = (
    0.4 * normalize(rsi) +
    0.3 * normalize(macd_diff) +
    0.3 * normalize(boll_position)
)

# 信号判断
long_signal = signal_score > 0.5
short_signal = signal_score < -0.5
```

**VnPy事件驱动策略 (生产阶段)**:
```python
from vnpy_ctastrategy import CtaTemplate
from vnpy.trader.utility import ArrayManager

class RealTimeFactorStrategy(CtaTemplate):
    """事件驱动的因子策略（实时计算）"""

    # 因子参数（来自向量化优化结果）
    rsi_period = 14
    rsi_weight = 0.4
    macd_weight = 0.3
    boll_weight = 0.3
    entry_threshold = 0.5

    # 因子窗口大小
    boll_window = 20

    def __init__(self, ...):
        super().__init__(...)
        self.am = ArrayManager(size=100)

    def on_bar(self, bar: BarData):
        """实时计算因子和信号"""
        # 1. 更新数据窗口
        self.am.update_bar(bar)
        if not self.am.inited:
            return

        # 2. 实时计算因子（与向量化回测逻辑完全一致）
        rsi = self.am.rsi(self.rsi_period)
        macd_diff = self.am.macd()[0]  # diff值

        # 布林带位置
        boll_mid = self.am.sma(self.boll_window)
        boll_std = self.am.std(self.boll_window)
        boll_upper = boll_mid + 2 * boll_std
        boll_lower = boll_mid - 2 * boll_std
        boll_position = (bar.close_price - boll_lower) / (boll_upper - boll_lower)

        # 3. 归一化因子（滚动标准化）
        rsi_norm = (rsi - 50) / 50  # 简化归一化
        macd_norm = np.tanh(macd_diff / bar.close_price)
        boll_norm = (boll_position - 0.5) * 2

        # 4. 加权合成信号分数
        signal_score = (
            self.rsi_weight * rsi_norm +
            self.macd_weight * macd_norm +
            self.boll_weight * boll_norm
        )

        # 5. 信号判断和交易执行（事件驱动）
        if self.pos == 0:
            # 空仓时检查入场信号
            if signal_score > self.entry_threshold:
                self.buy(bar.close_price, 1)
            elif signal_score < -self.entry_threshold:
                self.short(bar.close_price, 1)

        else:
            # 持仓时检查出场信号（信号驱动，非止盈止损）
            if self.pos > 0 and signal_score < -self.entry_threshold:
                # 多头持仓 + 反向信号 → 平仓
                self.sell(bar.close_price, abs(self.pos))
            elif self.pos < 0 and signal_score > self.entry_threshold:
                # 空头持仓 + 反向信号 → 平仓
                self.cover(bar.close_price, abs(self.pos))
```

### 2. 实时信号计算策略的核心要求

**强制要求：**
- ✅ 策略必须能够实时计算因子和信号
- ✅ 使用VnPy的on_bar事件驱动机制
- ✅ 因子计算逻辑完全嵌入策略代码中
- ✅ 使用ArrayManager管理历史数据窗口
- ✅ 能够适应实盘的实时K线数据
- ✅ 与向量化回测的因子逻辑完全一致

**禁止内容：**
- ❌ 预先计算所有信号并存储
- ❌ 从外部文件加载信号
- ❌ 使用静态数据驱动交易决策

### 3. 时序一致性要求

**必须遵守：**
- bar[i]: 计算信号 → 设置pending_signal
- bar[i+1]: 执行pending_signal → 在open价入场
- 持仓期间: 使用信号驱动出场（反向信号/信号消失） → 在close价出场

**⚠️ 出场规则参考**: `backtest_exit_strategy.md`
- ✅ 使用反向信号出场（推荐）
- ✅ 使用信号消失出场
- ✅ 使用组合条件出场
- ❌ 禁止止损止盈 (stop_loss/take_profit)
- ❌ 禁止固定持仓周期 (holding_period)

**代码实现（pending_signal机制）：**
```python
# 使用pending机制避免前视偏差
self.prev_signal = 0

def on_bar(self, bar):
    """事件驱动的信号计算和交易执行"""

    # Step 1: 执行上一根bar的信号 (在open价)
    if self.prev_signal != 0 and self.pos == 0:
        if self.prev_signal > 0:
            self.buy(bar.open_price, 1)
        elif self.prev_signal < 0:
            self.short(bar.open_price, 1)

    # Step 2: 实时计算当前bar的因子和信号
    signal_score = self.calculate_signal_score(bar)

    # 判断信号方向
    if signal_score > self.entry_threshold:
        current_signal = 1  # 做多信号
    elif signal_score < -self.entry_threshold:
        current_signal = -1  # 做空信号
    else:
        current_signal = 0  # 无信号

    # Step 3: 检查出场条件（信号驱动，在close价）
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

    # Step 4: 保存信号供下一根bar使用
    self.prev_signal = current_signal
```

---

## 策略验证标准

### 1. 向量化回测 vs VnPy回测差异容忍度

| 指标 | 允许差异 | 超过则需要调查 |
|------|----------|----------------|
| 总收益率 | < 5% | >= 5% |
| 交易次数 | <= 5笔 | > 5笔 |
| 最大回撤 | < 2% | >= 2% |
| 胜率 | < 5% | >= 5% |

### 2. 代码审查检查清单

**VnPy策略代码审查（必须全部通过）：**

#### 禁止项检查
- [ ] **不存在** `signal_file` 参数
- [ ] **不存在** `json.load()` 调用
- [ ] **不存在** `self.signals = {...}` 信号字典
- [ ] **不存在** `stop_loss_pct` 或 `take_profit_pct` 参数
- [ ] **不存在** `holding_period` 参数
- [ ] **不存在** 从外部文件读取信号的代码

#### 必须项检查
- [ ] **存在** `ArrayManager` 用于管理历史数据
- [ ] **存在** `on_bar` 方法中实时计算因子
- [ ] **存在** 信号分数加权合成逻辑
- [ ] **存在** pending_signal机制（避免前视偏差）
- [ ] **存在** 信号驱动的出场逻辑（反向信号/信号消失）
- [ ] **存在** 与向量化回测一致的因子计算公式

#### 逻辑一致性检查
- [ ] 因子计算参数与向量化优化结果一致
- [ ] 因子权重与向量化优化结果一致
- [ ] 入场阈值与向量化优化结果一致
- [ ] 归一化方法与向量化回测一致
- [ ] 出场逻辑与向量化回测一致

### 3. 验证流程

```python
# Step 1: 向量化回测
vectorized_result = run_vectorized_backtest(data, params)

# Step 2: 生成VnPy策略（提取因子逻辑，不使用信号文件）
vnpy_strategy = generate_vnpy_strategy_from_factors(params)

# Step 3: VnPy回测验证
vnpy_result = run_vnpy_backtest(vnpy_strategy, data)

# Step 4: 对比结果
diff_return = abs(vectorized_result['return'] - vnpy_result['return'])
diff_trades = abs(vectorized_result['trades'] - vnpy_result['trades'])

# Step 5: 验证通过条件
assert diff_return < 0.05, f"收益差异过大: {diff_return:.2%}"
assert diff_trades <= 5, f"交易次数差异过大: {diff_trades}"

print("✅ VnPy策略验证通过，可部署实盘")
```

---

## 常见问题与解决方案

### 问题1: VnPy策略过于复杂，难以修复

**症状：**
- 原策略有600+行代码
- 30+个信号定义
- 复杂的状态变量维护

**解决方案：**
1. **简化策略** - 只保留启用的信号（B8+B4+B5）
2. **移除无用代码** - 删除所有注释掉的信号
3. **重写而非修复** - 基于向量化回测逻辑重新实现

### 问题2: 价格追踪变量逻辑不一致

**症状：**
- bssellhigh/bsselllow在原策略中的含义不清晰
- 与向量化回测的逻辑不同

**解决方案：**
1. **仔细阅读原策略** - 理解变量的真实含义
2. **参考向量化回测** - 确保逻辑一致
3. **添加注释** - 明确每个变量的作用

### 问题3: 时序差异导致前视偏差

**症状：**
- 信号在bar[i]产生，立即在bar[i]的close入场
- 实盘无法实现

**解决方案：**
- 使用pending_signal机制（见上文模板）

---

## 参考资料

- VnPy官方文档: https://www.vnpy.com
- 策略模板示例: file:///C:/veighna_studio/Lib/site-packages/tqsdk/demo/example/dualthrust.py
- 出场策略规则: `backtest_exit_strategy.md`
- 向量化回测标准: `vectorized_backtest_standard.md`
- 时序规则: `ag00_optimization.md` 规则1

---

---