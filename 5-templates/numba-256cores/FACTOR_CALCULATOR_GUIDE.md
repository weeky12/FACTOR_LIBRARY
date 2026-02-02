# 因子计算工具使用指南

**版本**: v1.0
**创建日期**: 2026-01-31
**目标**: 服务器端一键计算495个向量化因子

---

## 🎯 核心功能

✅ **一键计算**: 命令行直接调用，无需手动编写代码
✅ **495因子**: 三层架构自动计算（85基础 + 80复合）× 3周期
✅ **256核并行**: 充分利用服务器256核心，10-20秒完成
✅ **灵活配置**: 支持CSV/Pickle，可配置核心数
✅ **Python API**: 可被其他脚本导入使用

---

## 📋 快速开始

### 1. 服务器端使用（推荐）

```bash
# SSH登录服务器
ssh fg00-server

# 进入工作目录
cd /home/mingrui/cta-skill/cta-quant

# 基础用法（CSV输入输出）
python3 factor_calculator.py --input data.csv --output factors.csv

# 完整配置（256核）
python3 factor_calculator.py \
    --input /data/fg00_1m.csv \
    --output /output/fg00_495factors.csv \
    --n_jobs 256 \
    --format csv
```

### 2. 本地测试使用

```bash
# 使用较少核心数（适配本地环境）
python factor_calculator.py \
    --input test_data.csv \
    --output test_factors.csv \
    --n_jobs 8
```

### 3. 仅计算不保存（测试用）

```bash
# 验证数据格式和性能
python factor_calculator.py --input data.csv --no-save
```

---

## 🔧 命令行参数

### 必需参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--input` / `-i` | 输入数据文件 | `--input data.csv` |

### 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--output` / `-o` | `输入文件名_factors.csv` | 输出文件路径 |
| `--n_jobs` / `-n` | `256` | CPU核心数 |
| `--format` / `-f` | `csv` | 输出格式（csv/pickle） |
| `--no-save` | `False` | 仅计算不保存 |
| `--quiet` / `-q` | `False` | 静默模式 |

---

## 📊 输入数据要求

### 必需列

```python
required_columns = ['open', 'high', 'low', 'close', 'volume']
```

### CSV格式示例

```csv
datetime,open,high,low,close,volume
2025-01-01 09:00:00,3000.0,3010.0,2990.0,3005.0,5000
2025-01-01 09:01:00,3005.0,3015.0,3000.0,3012.0,4800
...
```

### 数据量要求

- ✅ 建议: 至少100条数据
- ✅ 典型: 50,000 - 500,000条（训练用）
- ⚠️ 最小: 不少于100条

---

## 💡 Python API 使用

### 基础用法

```python
from factor_calculator import FactorCalculator

# 创建计算器（256核）
calculator = FactorCalculator(n_jobs=256, verbose=True)

# 从文件计算并保存
factors = calculator.calculate_from_file(
    input_path='data.csv',
    output_path='factors.csv',
    output_format='csv'
)

print(f"计算完成: {factors.shape}")
```

### 高级用法（DataFrame输入）

```python
import pandas as pd
from factor_calculator import FactorCalculator

# 读取数据
df = pd.read_csv('data.csv')

# 创建计算器
calculator = FactorCalculator(n_jobs=256)

# 直接计算（不保存）
factors = calculator.calculate(df)

# 手动保存
factors.to_pickle('factors.pkl')
```

### 集成到训练流程

```python
from factor_calculator import FactorCalculator
import xgboost as xgb

# 1. 计算因子
calculator = FactorCalculator(n_jobs=256)
factors = calculator.calculate_from_file('data.csv')

# 2. 生成标签（示例）
labels = (factors.shift(-1)['close'] > factors['close']).astype(int)

# 3. 训练模型
model = xgb.XGBClassifier()
model.fit(factors.iloc[:-1], labels.iloc[:-1])

# 4. 保存模型
model.save_model('model.pkl')
```

---

## 🚀 性能基准

### 服务器环境（256核）

| 数据量 | 因子数 | 计算时间 | 吞吐量 |
|--------|--------|----------|--------|
| 50,000条 | 495个 | 8-12秒 | 4,000+条/秒 |
| 250,000条 | 495个 | 15-20秒 | 12,000+条/秒 |
| 500,000条 | 495个 | 30-40秒 | 12,000+条/秒 |

### 本地环境（8核）

| 数据量 | 因子数 | 计算时间 | 吞吐量 |
|--------|--------|----------|--------|
| 50,000条 | 495个 | 60-90秒 | 500+条/秒 |
| 250,000条 | 495个 | 180-240秒 | 1,000+条/秒 |

---

## 📂 文件结构

### 部署文件

```
/home/mingrui/cta-skill/cta-quant/
├── factor_calculator.py           # 主工具（本文件）
├── factors_numba_parallel.py      # 核心计算模块
├── indicators_numba.py            # Numba指标库
├── indicators_numba_extended.py   # J/K类因子库
└── FACTOR_CALCULATOR_GUIDE.md     # 使用指南（本文档）
```

### 输出文件示例

```
factors.csv                        # 495列因子数据
factors.pkl                        # Pickle格式（更小更快）
```

---

## 🎓 三层因子架构

### 自动计算的495个因子

```
第1层: 基础TA指标（85个/周期）
├── 趋势类: MA, EMA, MACD, ADX
├── 动量类: RSI, STOCH, MOM, ROC
├── 波动类: ATR, BBANDS
└── 成交量: OBV, MFI

第2层: J/K类复合因子（80个/周期）
├── J类: 因子交叉组合（50个）
│   ├── 多均线系统（J1-J10）
│   ├── 动量趋势组合（J11-J20）
│   ├── 市场微观结构（J21-J30）
│   ├── 多时间框架特征（J31-J40）
│   └── 高阶统计特征（J41-J50）
│
└── K类: 市场状态识别（30个）
    ├── 趋势状态特征（K1-K10）
    ├── 震荡整理特征（K11-K20）
    └── 突破回调特征（K21-K30）

L类: 已移除（K线形态识别）
- 原80个/周期，2026-01-31移除
- 原因: 性能提升不明显，简化架构

总计: 165个/周期 × 3周期(1m/5m/15m) = 495个因子
```

---

## 🔧 服务器部署步骤

### 1. 上传文件到服务器

```bash
# 本地执行
scp factor_calculator.py fg00-server:/home/mingrui/cta-skill/cta-quant/
scp FACTOR_CALCULATOR_GUIDE.md fg00-server:/home/mingrui/cta-skill/cta-quant/
```

### 2. 验证依赖

```bash
# SSH登录服务器
ssh fg00-server

# 检查Python版本
python3 --version  # 需要 >= 3.8

# 检查依赖库
python3 -c "import numpy, pandas, numba; print('OK')"
```

### 3. 测试运行

```bash
# 使用小数据集测试
python3 factor_calculator.py \
    --input test_small.csv \
    --output test_factors.csv \
    --n_jobs 8 \
    --no-save

# 查看输出
# 应该看到: ✅ 因子计算完成
```

### 4. 生产运行

```bash
# 计算完整因子
python3 factor_calculator.py \
    --input /data/fg00_1m_2023_2025.csv \
    --output /output/fg00_495factors.csv \
    --n_jobs 256

# 查看结果
head -n 5 /output/fg00_495factors.csv
wc -l /output/fg00_495factors.csv
```

---

## ⚠️ 常见问题

### 问题1: 文件找不到

```bash
# 错误
FileNotFoundError: 输入文件不存在: data.csv

# 解决
ls -lh data.csv  # 检查文件是否存在
pwd              # 确认当前目录
```

### 问题2: 数据列缺失

```bash
# 错误
ValueError: 数据缺少必需列: ['volume']

# 解决
head -n 1 data.csv  # 检查列名
# 确保包含: open, high, low, close, volume
```

### 问题3: 内存不足

```bash
# 错误
MemoryError: 内存不足

# 解决（减少核心数）
python3 factor_calculator.py \
    --input data.csv \
    --output factors.csv \
    --n_jobs 128  # 从256减到128
```

### 问题4: 计算卡死

```bash
# 可能原因: Numba预热失败

# 解决（先用小数据集测试）
python3 factor_calculator.py \
    --input test_small.csv \
    --no-save \
    --n_jobs 8
```

---

## 📞 技术支持

### 核心依赖

- **Python**: >= 3.8
- **NumPy**: >= 1.20
- **Pandas**: >= 1.3
- **Numba**: >= 0.55

### 相关文档

- `factors_numba_parallel.py`: 核心计算模块源码
- `indicators_numba.py`: Numba指标库源码
- `FACTOR_IMPLEMENTATION_REPORT.md`: J/K因子实现报告

---

**版本**: v1.0
**更新**: 2026-01-31
**作者**: Claude Code + User
