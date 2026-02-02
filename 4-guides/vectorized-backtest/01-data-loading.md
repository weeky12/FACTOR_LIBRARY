# 数据加载和环境准备

## 元数据

**拆分来源**: `向量化开发完整指南.md`
**版本**: v1.0
**创建日期**: 2026-01-23
**适用范围**: 向量化回测数据准备阶段
**内容说明**: 包含环境准备、数据库连接、1分钟K线加载、数据清洗、多周期数据准备

---

## 📋 目录

1. [环境准备](#环境准备)
2. [数据加载](#数据加载)
3. [数据清洗](#数据清洗)
4. [多周期数据准备](#多周期数据准备)

---

## 环境准备

### ⚠️ 重要约束

**执行环境要求**: 向量化开发必须在服务器上执行，禁止在本地执行。

**相关配置**:
- **服务器配置**: 请参考 `server_config.md`（包含服务器连接信息、计算资源、并行配置）
- **数据库配置**: 请参考 `database_config.md`（包含完整配置参数、环境检测方法和代码模板）

### Python环境

```bash
# 检查Python版本（需要3.8+）
python --version

# 安装必要依赖
pip install pandas numpy numba talib scipy joblib
```

### 验证环境

```python
import sys
import pandas as pd
import numpy as np
import numba
import talib

print(f"Python版本: {sys.version}")
print(f"Pandas版本: {pd.__version__}")
print(f"NumPy版本: {np.__version__}")
print(f"Numba版本: {numba.__version__}")
print(f"TA-Lib版本: {talib.__version__}")
```

---

## 数据加载

### 连接数据库

**自动环境检测方式**:
```python
from database_config import get_db_config
import pymysql

# 自动检测环境并获取配置
db_config = get_db_config()
conn = pymysql.connect(**db_config)

print(f"✅ 数据库连接成功")
```

### 加载1分钟K线数据

**基础加载**:
```python
import pandas as pd

sql = """
SELECT datetime, open_price, high_price, low_price, close_price, volume
FROM dbbardata
WHERE symbol = 'FG00' AND `interval` = '1m'
  AND datetime >= '2023-01-01' AND datetime <= '2025-12-31'
ORDER BY datetime
"""

df_1m = pd.read_sql(sql, conn, index_col='datetime', parse_dates=True)

conn.close()

print(f"✅ 数据加载完成: {len(df_1m)} 行")
print(f"时间范围: {df_1m.index[0]} ~ {df_1m.index[-1]}")
print(f"数据形状: {df_1m.shape}")
```

**参数化加载**:
```python
def load_1m_kline_data(symbol, start_date, end_date):
    """
    加载1分钟K线数据

    参数:
        symbol (str): 品种代码，如 'FG00'
        start_date (str): 起始日期，格式 'YYYY-MM-DD'
        end_date (str): 结束日期，格式 'YYYY-MM-DD'

    返回:
        pd.DataFrame: 1分钟K线数据
            索引: datetime
            列: open_price, high_price, low_price, close_price, volume
    """
    from database_config import get_db_config
    import pymysql

    db_config = get_db_config()
    conn = pymysql.connect(**db_config)

    sql = """
    SELECT datetime, open_price, high_price, low_price, close_price, volume
    FROM dbbardata
    WHERE symbol = %s AND `interval` = '1m'
      AND datetime >= %s AND datetime <= %s
    ORDER BY datetime
    """

    df = pd.read_sql(sql, conn,
                     params=(symbol, start_date, end_date),
                     index_col='datetime',
                     parse_dates=True)

    conn.close()

    print(f"✅ 数据加载完成: {symbol} ({len(df)} 行)")
    return df

# 使用示例
df_1m = load_1m_kline_data('FG00', '2023-01-01', '2025-12-31')
```

---

## 数据清洗

### 检查数据质量

```python
# 基础统计
print("数据基础统计:")
print(df_1m.describe())

# 检查缺失值
print(f"\n缺失值统计:")
print(df_1m.isnull().sum())

# 检查数据类型
print(f"\n数据类型:")
print(df_1m.dtypes)
```

### 处理缺失值

```python
# 前向填充
df_1m = df_1m.fillna(method='ffill').fillna(method='bfill')

# 验证
print(f"✅ 缺失值处理完成，剩余缺失值: {df_1m.isnull().sum().sum()}")
```

### 处理异常值

```python
# 检查异常值（价格不能为0或负数）
invalid_prices = (df_1m['close_price'] <= 0) | (df_1m['volume'] < 0)
print(f"异常值数量: {invalid_prices.sum()}")

# 删除异常值
df_1m = df_1m[(df_1m['close_price'] > 0) & (df_1m['volume'] >= 0)]

print(f"✅ 数据清洗完成: {len(df_1m)} 行")
```

### 完整清洗函数

```python
def clean_kline_data(df):
    """
    清洗K线数据

    参数:
        df (pd.DataFrame): 原始K线数据

    返回:
        pd.DataFrame: 清洗后的K线数据
    """
    print(f"原始数据: {len(df)} 行")

    # 1. 处理缺失值
    df = df.fillna(method='ffill').fillna(method='bfill')

    # 2. 删除异常值
    df = df[(df['close_price'] > 0) & (df['volume'] >= 0)]

    # 3. 检查重复索引
    df = df[~df.index.duplicated(keep='first')]

    # 4. 排序
    df = df.sort_index()

    print(f"清洗后数据: {len(df)} 行")
    return df

# 使用示例
df_1m = clean_kline_data(df_1m)
```

---

## 多周期数据准备

### 重采样到多周期

**生成5分钟和15分钟数据**:
```python
# 重采样到5分钟
df_5m = df_1m.resample('5T').agg({
    'open_price': 'first',
    'high_price': 'max',
    'low_price': 'min',
    'close_price': 'last',
    'volume': 'sum'
}).dropna()

# 重采样到15分钟
df_15m = df_1m.resample('15T').agg({
    'open_price': 'first',
    'high_price': 'max',
    'low_price': 'min',
    'close_price': 'last',
    'volume': 'sum'
}).dropna()

print(f"✅ 5分钟数据: {len(df_5m)} 行")
print(f"✅ 15分钟数据: {len(df_15m)} 行")
```

### 列扩展方式对齐

**前向填充对齐到1分钟时间线**:
```python
# 前向填充对齐到1分钟时间线（列扩展）
df_5m_aligned = df_5m.reindex(df_1m.index, method='ffill')
df_15m_aligned = df_15m.reindex(df_1m.index, method='ffill')

# 重命名列（添加周期后缀）
df_5m_aligned.columns = [f'{col}_5m' for col in df_5m_aligned.columns]
df_15m_aligned.columns = [f'{col}_15m' for col in df_15m_aligned.columns]

print(f"✅ 5分钟对齐: {df_5m_aligned.shape}")
print(f"✅ 15分钟对齐: {df_15m_aligned.shape}")
```

### 合并多周期数据

```python
# 合并（列扩展）
df_multi = pd.concat([df_1m, df_5m_aligned, df_15m_aligned], axis=1)

print(f"✅ 多周期数据准备完成: {df_multi.shape}")
print(f"列名: {df_multi.columns.tolist()}")
```

### 完整多周期准备函数

```python
def prepare_multi_period_data(df_1m, periods=['5T', '15T']):
    """
    准备多周期数据（列扩展方式）

    参数:
        df_1m (pd.DataFrame): 1分钟K线数据
        periods (list): 重采样周期列表，如 ['5T', '15T']

    返回:
        pd.DataFrame: 多周期合并数据
    """
    df_multi = df_1m.copy()

    for period in periods:
        # 重采样
        df_resampled = df_1m.resample(period).agg({
            'open_price': 'first',
            'high_price': 'max',
            'low_price': 'min',
            'close_price': 'last',
            'volume': 'sum'
        }).dropna()

        # 前向填充对齐
        df_aligned = df_resampled.reindex(df_1m.index, method='ffill')

        # 重命名列
        period_name = period.replace('T', 'm')  # '5T' -> '5m'
        df_aligned.columns = [f'{col}_{period_name}' for col in df_aligned.columns]

        # 合并
        df_multi = pd.concat([df_multi, df_aligned], axis=1)

        print(f"✅ {period_name} 周期数据已合并")

    print(f"✅ 多周期数据准备完成: {df_multi.shape}")
    return df_multi

# 使用示例
df_multi = prepare_multi_period_data(df_1m, periods=['5T', '15T'])
```

### 保存多周期数据

```python
# 保存到Parquet文件（高效压缩）
output_path = '/home/mingrui/data/FG00_multi_period_2023_2025.parquet'
df_multi.to_parquet(output_path, compression='snappy')

print(f"✅ 多周期数据已保存到: {output_path}")

# 验证保存
df_loaded = pd.read_parquet(output_path)
print(f"✅ 验证加载: {df_loaded.shape}")
```

---

## 完整示例

**数据准备完整流程**:
```python
"""
数据准备完整流程示例
保存为: research/data_preparation.py
"""

import pandas as pd
import numpy as np
from database_config import get_db_config
import pymysql

def prepare_data(symbol, start_date, end_date):
    """
    完整数据准备流程

    参数:
        symbol (str): 品种代码
        start_date (str): 起始日期
        end_date (str): 结束日期

    返回:
        pd.DataFrame: 多周期数据
    """
    # 1. 加载数据
    print(f"[1/4] 加载数据: {symbol}")
    db_config = get_db_config()
    conn = pymysql.connect(**db_config)

    sql = """
    SELECT datetime, open_price, high_price, low_price, close_price, volume
    FROM dbbardata
    WHERE symbol = %s AND `interval` = '1m'
      AND datetime >= %s AND datetime <= %s
    ORDER BY datetime
    """

    df_1m = pd.read_sql(sql, conn,
                        params=(symbol, start_date, end_date),
                        index_col='datetime',
                        parse_dates=True)
    conn.close()
    print(f"   数据加载: {len(df_1m)} 行")

    # 2. 数据清洗
    print(f"[2/4] 数据清洗")
    df_1m = df_1m.fillna(method='ffill').fillna(method='bfill')
    df_1m = df_1m[(df_1m['close_price'] > 0) & (df_1m['volume'] >= 0)]
    df_1m = df_1m[~df_1m.index.duplicated(keep='first')]
    df_1m = df_1m.sort_index()
    print(f"   清洗后: {len(df_1m)} 行")

    # 3. 多周期准备
    print(f"[3/4] 多周期数据准备")
    df_multi = df_1m.copy()

    for period in ['5T', '15T']:
        df_resampled = df_1m.resample(period).agg({
            'open_price': 'first',
            'high_price': 'max',
            'low_price': 'min',
            'close_price': 'last',
            'volume': 'sum'
        }).dropna()

        df_aligned = df_resampled.reindex(df_1m.index, method='ffill')
        period_name = period.replace('T', 'm')
        df_aligned.columns = [f'{col}_{period_name}' for col in df_aligned.columns]
        df_multi = pd.concat([df_multi, df_aligned], axis=1)

    print(f"   多周期数据: {df_multi.shape}")

    # 4. 保存数据
    print(f"[4/4] 保存数据")
    output_path = f'/home/mingrui/data/{symbol}_multi_period_{start_date[:4]}_{end_date[:4]}.parquet'
    df_multi.to_parquet(output_path, compression='snappy')
    print(f"   已保存到: {output_path}")

    return df_multi

# 执行
if __name__ == '__main__':
    df = prepare_data('FG00', '2023-01-01', '2025-12-31')
    print(f"\n✅ 数据准备完成")
```

---

## 参考文档

- **`database_config.md`** - 数据库配置规则
- **`c初步向量化数据功能.md`** - 多周期数据准备详细说明
- **`server_config.md`** - 服务器配置信息

---

## 注意事项

1. **执行环境**: 必须在服务器上执行，禁止在本地执行
2. **数据完整性**: 确保数据无缺失值、无异常值
3. **时间索引**: 确保时间索引单调递增，无重复
4. **列命名**: 多周期数据列名必须带周期后缀（如 `close_price_5m`）
5. **保存格式**: 使用Parquet格式保存，压缩方式为 `snappy`

---

**文档结束**
