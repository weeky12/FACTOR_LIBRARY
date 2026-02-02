# 因子计算数据一致性验证 - 使用指南

**版本**: v1.0
**创建**: 2026-02-02
**状态**: ✅ 验证完成

---

## 📚 快速索引

| 文档 | 用途 |
|------|------|
| [DATA_CONSISTENCY_VERIFICATION.md](./DATA_CONSISTENCY_VERIFICATION.md) | 完整验证过程和调整记录 |
| [FINAL_VERIFICATION_SUMMARY.md](./FINAL_VERIFICATION_SUMMARY.md) | Signal-Driven策略验证总结（另一个项目） |
| 本文档 | 快速使用指南 |

---

## 🚀 快速开始

### 1. 运行向量化批量计算

```bash
python factor_vectorized_batch.py
```

**输出**: `FACTOR_VECTORIZED_BATCH_<timestamp>.csv`

**配置**:
- 合约: SC00
- 时间: 2025-07-01 ~ 2025-10-27
- 因子数: 20个P0因子
- 窗口: 500 bar

### 2. 运行VnPy事件驱动计算（验证用）

```bash
python factor_vnpy_eventdriven_v2.py
```

**输出**: `FACTOR_VNPY_EVENTDRIVEN_<timestamp>.csv`

**注意**: 使用v2版本（修复后）

### 3. 验证一致性

```bash
python factor_consistency_validator.py
```

或指定文件：

```bash
python factor_consistency_validator.py \
    FACTOR_VECTORIZED_BATCH_<timestamp>.csv \
    FACTOR_VNPY_EVENTDRIVEN_<timestamp>.csv
```

**输出**: `FACTOR_CONSISTENCY_REPORT_<timestamp>.md`

---

## 📁 文件说明

### ✅ 正式文件（使用）

| 文件 | 功能 | 状态 |
|------|------|------|
| `factor_vectorized_batch.py` | 向量化批量计算 | ✅ 生产可用 |
| `factor_vnpy_eventdriven_v2.py` | VnPy等效计算 | ✅ 验证可用 |
| `factor_consistency_validator.py` | 一致性验证工具 | ✅ 工具 |
| `calculate_selected_factors.py` | 因子计算器（方案1） | ✅ 核心库 |

### ⚠️ 废弃文件（仅参考）

| 文件 | 问题 | 状态 |
|------|------|------|
| `factor_vnpy_eventdriven.py` (原始版) | 逐bar太慢或窗口对齐bug | ❌ 已废弃 |

**建议**: 删除或重命名为 `_deprecated/factor_vnpy_eventdriven_old.py`

---

## 🔧 核心API

### SelectedFactorCalculator

```python
from calculate_selected_factors import SelectedFactorCalculator

# 初始化
selected_indices = [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                   119, 238, 280, 398, 543, 546, 553, 645]
calculator = SelectedFactorCalculator(selected_indices)

# 批量计算（推荐）
factors = calculator.calculate(df, method='full', n_jobs=1)

# 智能增量计算（VnPy on_bar）
factors = calculator.calculate(df_window, method='smart', n_jobs=1)
```

### 方法说明

| method | 用途 | 性能 |
|--------|------|------|
| `'full'` | 完整批量计算 | 快，推荐 |
| `'smart'` | 智能增量计算 | 中，VnPy适用 |

---

## 📊 验证结果参考

### 最新验证（2026-02-02）

**数据**:
- 记录数: 43,010条
- 因子数: 20个
- 时间范围: 2025-07-01 ~ 2025-10-27

**结果**:
- 完美一致: 20/20 (100%)
- 平均差异: 0.0000
- 最大差异: 0.0000
- NaN匹配: 100%

**验证报告**: `FACTOR_CONSISTENCY_REPORT_20260202_113934.md`

---

## 🎯 典型使用场景

### 场景1: 回测数据准备

```python
# 1. 加载历史数据
df = load_historical_data('SC00', '2025-01-01', '2025-12-31')

# 2. 批量计算因子
calculator = SelectedFactorCalculator(selected_indices)
factors = calculator.calculate(df, method='full', n_jobs=1)

# 3. 对齐并保存
min_len = min(len(df), len(factors))
df_aligned = df.iloc[-min_len:].reset_index(drop=True)
factors_aligned = factors.iloc[-min_len:].reset_index(drop=True)

result = pd.concat([df_aligned[['datetime']], factors_aligned], axis=1)
result.to_csv('backtest_factors.csv', index=False)
```

### 场景2: VnPy实盘策略

```python
from collections import deque

class MyStrategy(CtaTemplate):
    def __init__(self):
        self.bar_deque = deque(maxlen=500)
        self.calculator = SelectedFactorCalculator(selected_indices)

    def on_1min_bar(self, bar):
        # 添加到滚动窗口
        self.bar_deque.append({
            'datetime': bar.datetime,
            'open': bar.open_price,
            'high': bar.high_price,
            'low': bar.low_price,
            'close': bar.close_price,
            'volume': bar.volume
        })

        # 计算因子
        if len(self.bar_deque) >= 500:
            df_window = pd.DataFrame(list(self.bar_deque))
            factors = self.calculator.calculate(df_window, method='smart', n_jobs=1)

            # 使用最新因子值
            latest_factors = factors.iloc[-1]
            self.generate_signal(latest_factors)
```

### 场景3: 定期验证

```bash
# 每月验证一次数据一致性
python factor_vectorized_batch.py
python factor_vnpy_eventdriven_v2.py
python factor_consistency_validator.py

# 检查报告
cat FACTOR_CONSISTENCY_REPORT_*.md
```

---

## ⚙️ 配置参数

### 因子计算器配置

```python
CONFIG = {
    # 数据
    'contract': 'SC00',
    'start_date': '2025-07-01',
    'end_date': '2025-10-27',

    # 因子
    'selected_indices': [2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,
                        119, 238, 280, 398, 543, 546, 553, 645],
    'window_size': 500,

    # 性能
    'n_jobs': 1  # 单核（避免并发问题）
}
```

### 验证器配置

```python
# factor_consistency_validator.py
threshold = 1e-6  # 差异阈值（默认）
```

---

## 🐛 故障排查

### 问题1: NaN比例过高

**症状**: 验证报告显示event_nan_count很高

**原因**: 使用了废弃的factor_vnpy_eventdriven.py（v1/v2/v3）

**解决**: 使用factor_vnpy_eventdriven_v2.py

### 问题2: 列名不匹配

**症状**: KeyError: 'factor_name'

**原因**: CSV文件BOM编码问题

**解决**: 已在validator中修复（encoding='utf-8-sig'）

### 问题3: 速度太慢

**症状**: 计算耗时超过10分钟

**原因**: 可能使用了逐bar循环

**解决**: 使用向量化批量计算（method='full'）

---

## 📖 相关文档

1. [数据一致性验证总结](./DATA_CONSISTENCY_VERIFICATION.md) - 完整过程
2. [选择性因子计算指南](./SELECTIVE_CALCULATION_GUIDE.md) - 方案1详细说明
3. [因子依赖分析](./FACTOR_DEPENDENCY_ANALYSIS.md) - 依赖关系图

---

## 🔄 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v1.0 | 2026-02-02 | 初始版本，验证通过 |

---

**维护者**: Claude Sonnet 4.5
**最后更新**: 2026-02-02
