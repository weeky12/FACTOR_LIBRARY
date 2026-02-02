# 使用指南

## 快速开始（3分钟上手）

### 1. 最简单的方式：运行示例

```bash
# 运行快速开始示例（包含4个完整示例）
python quick_start.py
```

这个脚本会自动演示：
- 基本使用（NumPy版本）
- Numba并行版本
- 查看特定因子
- 导出数据

### 2. 命令行方式

```bash
# 查看帮助
python main.py --help

# 使用NumPy版本计算1000个数据点
python main.py --mode numpy --n 1000

# 使用Numba并行版本并验证结果
python main.py --mode numba --n 1000 --verify

# 运行性能基准测试
python main.py --benchmark

# 计算并导出到CSV
python main.py --mode numba --export my_factors.csv
```

### 3. Jupyter Notebook方式（最推荐）

```bash
# 启动Jupyter Notebook
jupyter notebook factor_calculator.ipynb
```

然后在浏览器中：
1. 依次执行每个单元格
2. 可以修改参数进行实验
3. 可视化因子分布
4. 自定义分析

---

## 在自己的代码中使用

### 基础用法

```python
import numpy as np
import pandas as pd
from numpy_baseline import FactorCalculatorNumPy

# 1. 准备数据（必须包含这些列）
df_1m = pd.DataFrame({
    'datetime': pd.date_range('2024-01-01', periods=1000, freq='1min'),
    'open': np.random.randn(1000).cumsum() + 100,
    'high': np.random.randn(1000).cumsum() + 102,
    'low': np.random.randn(1000).cumsum() + 98,
    'close': np.random.randn(1000).cumsum() + 100,
    'volume': np.random.randint(1000, 10000, 1000).astype(float)
})

# 复制为5分钟和15分钟数据（示例）
# 实际使用时应该是真实的不同周期数据
df_5m = df_1m.copy()
df_15m = df_1m.copy()

# 2. 创建计算器
calculator = FactorCalculatorNumPy()

# 3. 计算所有因子
result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

# 4. 查看结果
print(f"计算了 {len(result.columns)-1} 个因子")
print(result.head())
```

### 使用Numba并行版本（更快）

```python
from numba_parallel_64 import FactorCalculatorNumbaParallel

# 准备数据（同上）...

# 使用Numba并行版本
calculator = FactorCalculatorNumbaParallel()
result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)
```

### 查看特定因子

```python
# 查看J类核心因子
j_factors = [col for col in result.columns if col.startswith('ma5_ma20_cross')]
print(result[j_factors].head())

# 查看特定因子的统计信息
factor_name = 'rsi_trend_consistency_1m'
values = result[factor_name].values
print(f"范围: [{np.nanmin(values):.4f}, {np.nanmax(values):.4f}]")
print(f"均值: {np.nanmean(values):.4f}")
```

### 导出数据

```python
# 导出所有因子
result.to_csv('all_factors.csv', index=False)

# 只导出J类因子
j_cols = ['datetime'] + [col for col in result.columns if 'cross' in col]
result[j_cols].to_csv('j_class_factors.csv', index=False)
```

---

## 常见问题

### Q1: 如何使用真实的市场数据？

```python
# 从数据库加载
import pandas as pd

# 示例：从CSV加载
df_1m = pd.read_csv('market_data_1m.csv', parse_dates=['datetime'])
df_5m = pd.read_csv('market_data_5m.csv', parse_dates=['datetime'])
df_15m = pd.read_csv('market_data_15m.csv', parse_dates=['datetime'])

# 确保数据包含必需的列
required_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
for col in required_cols:
    if col not in df_1m.columns:
        raise ValueError(f"缺少必需的列: {col}")

# 计算因子
calculator = FactorCalculatorNumPy()
result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)
```

### Q2: NumPy版本还是Numba版本？

**使用NumPy版本（基线）的情况：**
- 调试和开发
- CPU核心数较少（<8核）
- 需要逐步执行和检查
- 数据量较小（<1000条）

**使用Numba版本（并行）的情况：**
- 生产环境
- 高核心数服务器（32-256核）
- 大量数据（>5000条）
- 追求极致性能

### Q3: 如何只计算特定类别的因子？

目前暂不支持，但可以通过以下方式筛选：

```python
# 计算所有因子
result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)

# 只保留J类因子
j_factor_names = ['ma5_ma20_cross', 'rsi_trend_consistency', ...]  # 完整列表
j_cols = ['datetime'] + [col for col in result.columns 
                         if any(col.startswith(name) for name in j_factor_names)]
result_j_only = result[j_cols]
```

### Q4: 如何验证计算结果是否正确？

```bash
# 运行验证脚本
python final_check.py

# 或使用main.py的验证功能
python main.py --mode numpy --verify
```

### Q5: 内存占用太高怎么办？

```python
# 方法1：减少数据量
df_1m = df_1m.tail(5000)  # 只保留最近5000条

# 方法2：分批计算
# （目前不支持，但可以手动分批处理数据）

# 方法3：使用更小的数据类型
df_1m['open'] = df_1m['open'].astype('float32')
df_1m['high'] = df_1m['high'].astype('float32')
# ...（其他列同样处理）
```

---

## 性能优化技巧

### 1. 数据预处理

```python
# 确保数据类型正确
df_1m = df_1m.astype({
    'open': 'float64',
    'high': 'float64',
    'low': 'float64',
    'close': 'float64',
    'volume': 'float64'
})

# 确保datetime列是datetime类型
df_1m['datetime'] = pd.to_datetime(df_1m['datetime'])

# 按时间排序
df_1m = df_1m.sort_values('datetime')
```

### 2. Numba预热

```python
# Numba首次运行会编译，可以先用小数据预热
small_df = df_1m.head(100)
_ = calculator.calculate_all_factors(small_df, small_df, small_df)

# 再用完整数据计算（会快很多）
result = calculator.calculate_all_factors(df_1m, df_5m, df_15m)
```

### 3. 并行度调整

```python
# 如果CPU核心数不是64，可以调整（暂不支持，使用默认64线程）
# 未来版本可能会支持自定义n_jobs参数
```

---

## 下一步

1. **阅读完整文档**：查看 `README.md` 了解更多细节
2. **查看项目总结**：阅读 `PROJECT_SUMMARY.md` 了解技术细节
3. **运行Jupyter Notebook**：使用 `factor_calculator.ipynb` 进行交互式实验
4. **真实数据测试**：使用自己的市场数据进行测试

---

有任何问题，请查看文档或联系维护者。
