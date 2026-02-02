# 低优先级脚本说明

**版本**: v2.0.1 (2026-02-02)


此目录包含需要优化的脚本，暂时不推荐使用。

---

## vnpy_batch_backtest.py

**状态**: 需要优化

**原设计意图**:
- 批量回测多个候选策略（10个）
- 生成对比表格
- 选出VnPy表现最优的策略

**当前问题**:

### 问题1: 性能瓶颈
```python
class DynamicFactorStrategy(CtaTemplate):
    def on_1min_bar(self, bar: BarData):
        # 每5根bar重新计算因子
        if self.bar_count % self.recalc_interval == 0:
            # 问题：每次都计算全部684列因子！
            self.factor_score = self.calculate_factor_score()
```

**性能数据**:
- 单次因子计算: 约3-5秒（690列）
- 1个月数据: 约30000根bar
- 总计算次数: 30000 / 5 = 6000次
- 总耗时: 6000 × 4秒 = 24000秒 ≈ 6.7小时

### 问题2: 未使用预计算因子
- 设计时未考虑预计算因子的方案
- 导致性能极差

**优化方案**:

### 方案A: 使用预计算因子（推荐）
参考 `run_vnpy_backtest_precomputed.py`:
```python
# 1. 预先计算所有因子（2分钟）
factors = precompute_factors(start_date, end_date)

# 2. 回测时直接查表（5分钟）
class PrecomputedFactorStrategy(CtaTemplate):
    def on_1min_bar(self, bar: BarData):
        # 直接查表，不重新计算
        factor_values = self.factor_lookup[bar.datetime]
        self.factor_score = self.model.predict([factor_values])
```

### 方案B: 使用signal-driven方案（更推荐）
参考 `run_vnpy_backtest_signal_driven.py`:
```python
# 1. 预先生成信号CSV
generate_signals(model_path, start_date, end_date, 'signals.csv')

# 2. 回测时只需读取信号
class SignalDrivenStrategy(CtaTemplate):
    def on_1min_bar(self, bar: BarData):
        # 查表获取信号
        signal = self.signal_lookup[bar.datetime]
        # 执行交易
```

**推荐使用**:
- `run_vnpy_backtest_signal_driven.py`（信号驱动）
- `run_vnpy_backtest_precomputed.py`（预计算因子）

---

## vnpy_batch_backtest_optimized.py

**状态**: 性能优化版，但仍有问题

**改进之处**:
```python
# 改进1: 增加recalc_interval
recalc_interval = 100  # 从5增加到100（减少95%计算）

# 改进2: 添加因子缓存
self.factor_cache = None
self.factor_cache_bar = 0

# 改进3: 避免重复计算
if self.bar_count - self.factor_cache_bar < self.recalc_interval:
    # 使用缓存
    self.factor_score = self.last_factor_score
```

**性能提升**:
| 版本 | 计算次数 | 耗时 | 提升 |
|------|----------|------|------|
| 原版 | 6000次 | 6.7小时 | - |
| 优化版 | 300次 | 20分钟 | **20倍** |
| Signal-driven | 1次 | < 1分钟 | **400倍** |

**仍存在的问题**:
- 仍然实时计算因子
- 比原版好，但不如预计算方案（7分钟）
- 不如signal-driven方案（< 1分钟）

**推荐使用**: `run_vnpy_backtest_signal_driven.py`

---

## 性能对比

| 方法 | 1个月数据 | 优点 | 缺点 |
|------|----------|------|------|
| Batch（原版）❌ | 6.7小时 | - | 太慢 |
| Batch（优化）⚠️ | 20分钟 | 比原版好 | 仍不够快 |
| **Signal-driven✅** | < 1分钟 | 极快 | 需要预生成信号 |
| **Precomputed✅** | 7分钟 | 快速，灵活 | 需要预计算因子 |

---

## 使用建议

### 如果需要批量回测

**不推荐**:
```bash
# 不要使用这些脚本（太慢）
python vnpy_batch_backtest.py  # 6.7小时
python vnpy_batch_backtest_optimized.py  # 20分钟
```

**推荐**:
```bash
# 方案1: 使用signal-driven（最快）
python run_vnpy_backtest_signal_driven.py  # < 1分钟

# 方案2: 使用precomputed（适合大规模）
python run_vnpy_backtest_precomputed.py  # 7分钟
```

### 如果需要改造这些脚本

可以参考推荐脚本的实现，主要改进点：
1. 使用预计算因子
2. 使用信号驱动机制
3. 避免实时计算684列因子

---

## 未来计划

### 短期（本月）
- 改造 `vnpy_batch_backtest.py` 使用预计算因子
- 或创建新的 `vnpy_batch_backtest_v3.py` 使用signal-driven

### 中期（本季度）
- 创建统一的批量回测接口
- 支持多种优化方案
- 自动选择最优方案

### 长期
- 分布式批量回测
- GPU加速因子计算
- 实时回测监控

---

## 注意事项

1. **暂时不要使用这些脚本**
   - 性能问题严重
   - 有更好的替代方案

2. **如需批量回测**
   - 使用推荐的signal-driven方案
   - 或使用precomputed方案

3. **如需改造**
   - 参考推荐脚本的实现
   - 联系维护者讨论方案

---

**维护者**: Claude Code
**最后更新**: 2026-02-02
