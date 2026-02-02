---
title: 多周期向量化数据 - 核心概念
version: 2.1.0
author: AI_Generated
date: 2026-01-23
source: 初步向量化数据功能.md
part: 1/4
---

# 多周期向量化数据 - 核心概念

> **文档来源**: 本文档由 `初步向量化数据功能.md` 拆分而来
> **拆分时间**: 2026-01-23
> **说明**: 包含多周期数据架构、强制约束、核心概念和数据准备函数

---

---
title: VNPy 多周期向量化数据使用指南（列扩展方式）
version: 2.1.0
author: AI_Generated
date: 2026-01-19
updated: 2026-01-19 - 新增服务器执行强制约束
---

# VNPy 多周期向量化数据使用指南（列扩展方式）

## 概述

本文档说明如何在 CTA 策略中使用多周期（1分钟/5分钟/15分钟）向量化数据，采用**列扩展方式**（DataFrame + 前向填充对齐），结合 talib 技术指标库进行策略开发。

**核心特点**：
- ✅ **列扩展结构**：所有多周期数据对齐到1分钟时间线，通过增加列字段实现
- ✅ **前向填充对齐**：高周期数据使用 `reindex(..., method='ffill')` 对齐到1分钟索引
- ✅ **向量化友好**：每行数据包含完整的多周期信息，便于批量计算和特征工程
- ✅ **与向量化回测一致**：与 GA 优化和向量化回测使用相同的数据结构

**适用场景**：
- 需要同时参考多个时间周期的趋势判断
- 使用高周期过滤低周期信号
- 多时间框架趋势一致性策略
- 跨周期指标组合策略
- 向量化特征计算和 GA 优化

**技术栈**：
- `vnpy_ctastrategy`: CTA 策略引擎
- `pandas`: 数据处理和列扩展
- `ArrayManager`: 数据缓存和指标计算
- `talib`: 技术指标库

---

## ⚠️ 强制约束 (CRITICAL)

### 执行环境要求

**向量化数据初始化必须在服务器上执行**

```
❌ 禁止在本地执行向量化数据初始化
✅ 必须在服务器上执行向量化数据初始化
```

**原因:**
1. **内存需求巨大** - 多周期向量化数据会占用大量内存
2. **本地资源不足** - 本机内存可能不够，导致程序崩溃或系统卡顿
3. **数据量庞大** - 处理数年历史数据需要充足的内存和CPU资源

**内存占用估算（参考数据）:**

| 数据规模 | 1分钟数据 | 向量化后（含多周期+因子） | 内存占用 |
|---------|----------|------------------------|---------|
| **1年** | ~12万行 | 15列基础 + 244列因子 | ~20 GB |
| **3年** | ~36万行 | 15列基础 + 244列因子 | ~60 GB |
| **6年** | ~72万行 | 15列基础 + 244列因子 | ~120 GB |

**⚠️ 相关配置**:
- **服务器配置**: 详见 `2-core-rules/server_config.md`（包含服务器连接信息、计算资源、并行配置）
- **数据库配置**: 详见 `2-core-rules/database_config.md`（包含完整配置参数、环境检测方法和代码模板）

**正确执行流程:**

```bash
# Step 1: SSH连接服务器（完整配置详见 server_config.md）
ssh mingrui@ip1.e0123.cn -p 1122

# Step 2: 上传脚本到服务器
cd /home/mingrui/research
# (使用scp或git同步代码)

# Step 3: 在服务器上执行向量化数据初始化
python research/prepare_vectorized_data.py --symbol FG00 --start 2020-01-01 --end 2025-12-31

# Step 4: 向量化数据存储到服务器数据库或文件
# 输出: /home/mingrui/data/FG00_vectorized.parquet (或存入数据库)

# Step 5: 后续GA优化、因子挖掘等工作继续在服务器执行
python research/ga_optimizer.py --data /home/mingrui/data/FG00_vectorized.parquet
```

**检查清单:**

在执行向量化数据初始化前，必须确认：

```
□ 执行环境检查
  ├── [ ] 当前在服务器环境（Linux系统）
  ├── [ ] 可用内存 >= 100GB (使用 free -h 检查)
  └── [ ] 数据库配置使用 get_db_password() 自动检测（参考 database_config.md）

□ 数据规模评估
  ├── [ ] 预估数据行数（年数 × 12万行/年）
  ├── [ ] 预估因子数量（基础15列 + 因子244列）
  └── [ ] 预估内存占用（行数 × 列数 × 8字节 / 1024³）

□ 脚本准备
  ├── [ ] 脚本位于 research/ 目录
  ├── [ ] 使用 get_db_password() 自动检测环境（参考 database_config.md）
  └── [ ] 数据预处理可使用 PyTorch/CuPy（GPU加速），但策略回测禁止使用GPU

□ 输出路径
  ├── [ ] 数据输出到 /home/mingrui/data/ 目录
  └── [ ] 或存储到服务器数据库（vnpy数据库）
```

**违规处理:**

如果检测到在本地执行向量化数据初始化：

```python
import platform

def check_execution_environment():
    """检查执行环境，强制要求服务器"""
    if platform.system() == 'Windows':
        raise EnvironmentError(
            "❌ 错误：向量化数据初始化禁止在本地（Windows）执行！\n"
            "原因：\n"
            "  1. 本机内存不足（通常16-32GB），无法处理向量化数据\n"
            "  2. 多周期+因子数据会占用100GB+内存\n"
            "  3. 可能导致系统崩溃或长时间卡顿\n"
            "\n"
            "解决方案：\n"
            "  1. SSH连接服务器: ssh mingrui@ip1.e0123.cn -p 1122\n"
            "  2. 上传脚本到服务器 research/ 目录\n"
            "  3. 在服务器上执行: python research/prepare_vectorized_data.py\n"
            "\n"
            "服务器配置: 256核CPU + 384GB内存 + RTX 4090\n"
        )

    # 检查可用内存（Linux）
    import psutil
    available_mem_gb = psutil.virtual_memory().available / 1024**3

    if available_mem_gb < 100:
        raise EnvironmentError(
            f"❌ 错误：可用内存不足（当前 {available_mem_gb:.1f} GB，需要 >= 100GB）\n"
            "请释放内存或使用内存更大的服务器"
        )

    print(f"✅ 环境检查通过：{platform.system()}，可用内存 {available_mem_gb:.1f} GB")
```

**示例脚本（research/prepare_vectorized_data.py）:**

```python
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
向量化数据初始化脚本（必须在服务器执行）

使用方法:
  python research/prepare_vectorized_data.py --symbol FG00 --start 2020-01-01 --end 2025-12-31
"""

import platform
import psutil

# ========== 强制环境检查 ==========
def check_execution_environment():
    """强制检查执行环境"""
    if platform.system() == 'Windows':
        raise EnvironmentError("❌ 禁止在本地（Windows）执行向量化数据初始化！必须在服务器（Linux）上执行。")

    available_mem_gb = psutil.virtual_memory().available / 1024**3
    if available_mem_gb < 100:
        raise EnvironmentError(f"❌ 可用内存不足（{available_mem_gb:.1f} GB < 100GB）")

    print(f"✅ 环境检查通过：{platform.system()}，可用内存 {available_mem_gb:.1f} GB")

# 脚本开始时立即检查
check_execution_environment()

# ========== 后续数据处理代码 ==========
# ...
```

---

## 核心概念

### 1. 多周期数据架构（列扩展方式）

```
1分钟原始数据 (DataFrame)
    ↓ 重采样
5分钟数据 (DataFrame)
    ↓ 对齐到1分钟索引 (reindex + ffill)
5分钟数据列 (openx, highx, lowx, closex, volumex)
    ↓ 合并
15分钟数据 (DataFrame)
    ↓ 对齐到1分钟索引 (reindex + ffill)
15分钟数据列 (openx2, highx2, lowx2, closex2, volumex2)
    ↓
最终DataFrame (标准结构)
├── 1分钟列: open, high, low, close, volume (5列)
├── 5分钟列: openx, highx, lowx, closex, volumex (5列)
└── 15分钟列: openx2, highx2, lowx2, closex2, volumex2 (5列)
```

### 2. 数据对齐原则

**核心原则**: 所有多周期数据必须对齐到1分钟时间线

```python
# ✅ 正确方式：前向填充对齐
df_5m = resample_ohlcv(df_1m, '5T')  # 重采样5分钟
df_5m_aligned = df_5m.reindex(df_1m.index, method='ffill')  # 对齐到1分钟索引

df_15m = resample_ohlcv(df_1m, '15T')  # 重采样15分钟
df_15m_aligned = df_15m.reindex(df_1m.index, method='ffill')  # 对齐到1分钟索引

# 效果：每一行1分钟数据都包含对应时刻的5分钟和15分钟数据（前向填充）
# 09:00行: close=3004, closex=3006, closex2=3008
# 09:01行: close=3005, closex=3006, closex2=3008 (5分钟和15分钟数据保持不变，前向填充)
# 09:05行: close=3010, closex=3010, closex2=3008 (5分钟数据更新，15分钟仍填充)
# 09:15行: close=3011, closex=3010, closex2=3011 (15分钟数据更新)
```

### 3. 标准列命名规范

**标准列结构示例**:

| 周期 | 列名规则 | 示例 | 数量 | 说明 |
|------|----------|------|------|------|
| **1分钟OHLCV** | 无后缀 | open, high, low, close, volume | 5 | 基础1分钟K线 |
| **5分钟OHLCV** | 后缀`x` | openx, highx, lowx, closex, volumex | 5 | 对齐到1分钟 |
| **15分钟OHLCV** | 后缀`x2` | openx2, highx2, lowx2, closex2, volumex2 | 5 | 对齐到1分钟 |
| **1分钟指标** | 后缀`2` | DKX2, MADKX2, DMA2, kdjK | 13 | 在1分钟数据上计算 |
| **5分钟指标** | 无后缀或`_5m` | DKX, MADKX, DIFF, DEA, MACD | 18 | 在5分钟数据上计算 |
| **15分钟指标** | 后缀`_15m` | RSI_15m, ATR_15m | N | 在15分钟数据上计算 |
| **ZigZag信号** | 无后缀 | ZIGZAG_001, ZIGZAG_0015, ZIGZAG_002 | 3 | 未来函数（仅训练用） |
| **BS组合信号** | 无后缀 | BS1, BS2, BS3, BS4 | 4 | 多信号组合（默认空） |

**命名规则记忆法**:
- **后缀`2`** = 1分钟指标（2代表更细的粒度）
- **无后缀** = 5分钟指标（默认主周期）
- **后缀`x`** = 5分钟OHLCV（x表示extended扩展）
- **后缀`x2`** = 15分钟OHLCV（2倍扩展）
- **ZIGZAG_XXX** = ZigZag信号（XXX为swing_pct参数，如001=0.01）
- **BS1-BS4** = 组合信号（1=买入, -1=卖出, 0=无信号）

---

## 多周期数据准备函数

### 核心函数：多周期数据向量化

**⚠️ 必要的导入声明**:
```python
import pandas as pd
import numpy as np
import talib  # 用于技术指标计算
from datetime import datetime, timedelta
```

**核心函数实现**:
```python
import pandas as pd
import numpy as np

def resample_ohlcv(df, freq):
    """
    重采样OHLCV数据
    
    参数:
        df: 1分钟DataFrame（index=datetime）
        freq: 目标频率（'5T'=5分钟, '15T'=15分钟）
    
    返回:
        重采样后的DataFrame
    """
    resampled = df.resample(freq).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    })
    resampled = resampled.dropna()
    return resampled


def align_to_1m(df_1m, df_higher):
    """
    将高周期数据对齐到1分钟索引（前向填充）
    
    参数:
        df_1m: 1分钟DataFrame（index=datetime）
        df_higher: 高周期DataFrame（index=datetime）
    
    返回:
        对齐到1分钟索引的DataFrame
    """
    aligned = df_higher.reindex(df_1m.index, method='ffill')
    return aligned


def prepare_multi_period_data(df_1m, periods=['5T', '15T']):
    """
    准备多周期向量化数据（列扩展方式）
    
    参数:
        df_1m: 1分钟OHLCV DataFrame（index=datetime）
        periods: 高周期列表（如['5T', '15T']）
    
    返回:
        包含所有周期数据的DataFrame（标准结构）
    """
    result = df_1m.copy()
    
    # 为每个高周期生成并对齐数据
    for i, freq in enumerate(periods):
        # 重采样
        df_higher = resample_ohlcv(df_1m, freq)
        
        # 确定后缀
        if i == 0:
            suffix = 'x'    # 第一个高周期（5分钟）
        elif i == 1:
            suffix = 'x2'   # 第二个高周期（15分钟）
        else:
            suffix = f'x{i+1}'
        
        # 重命名列
        df_higher_renamed = df_higher.rename(columns={
            'open': f'open{suffix}',
            'high': f'high{suffix}',
            'low': f'low{suffix}',
            'close': f'close{suffix}',
            'volume': f'volume{suffix}'
        })
        
        # 对齐到1分钟
        df_higher_aligned = align_to_1m(df_1m, df_higher_renamed)
        
        # 合并
        result = pd.concat([result, df_higher_aligned], axis=1)
    
    return result
```

### 数据示例

```
datetime             open   high   low    close  volume  openx  highx  lowx   closex  volumex  openx2  highx2  lowx2   closex2  volumex2
2024-12-01 09:00    3001   3005   3000   3004   100     3001   3006   3000   3005    500      3001    3010    2998    3008     1500
2024-12-01 09:01    3004   3006   3002   3005   110     3001   3006   3000   3005    500      3001    3010    2998    3008     1500
2024-12-01 09:02    3005   3007   3003   3006   105     3001   3006   3000   3005    500      3001    3010    2998    3008     1500
...
2024-12-01 09:05    3010   3012   3008   3011   120     3008   3012   3005   3011    600      3001    3010    2998    3008     1500
...
2024-12-01 09:15    3015   3017   3013   3016   130     3011   3017   3013   3016    650      3008    3012    3005    3011     1600
```

**关键观察**:
- 每行都有完整的1分钟、5分钟、15分钟数据
- 5分钟数据在09:00-09:04保持不变（前向填充），09:05更新
- 15分钟数据在09:00-09:14保持不变（前向填充），09:15更新

---

