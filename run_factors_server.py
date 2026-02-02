#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务器因子计算脚本 (684列, 256核)
"""
import sys
import os
import time
import pandas as pd
from sqlalchemy import create_engine

# 切换到模块目录，确保配置文件能被找到
MODULE_DIR = "/home/mingrui/research/cta-quant/5-templates/numba-256cores"
os.chdir(MODULE_DIR)
sys.path.insert(0, MODULE_DIR)

print("=" * 60)
print("CTA-Quant 因子计算 (684列, 256核)")
print("=" * 60)

# 加载数据
print("\n[1/3] 加载数据...")
engine = create_engine("mysql+pymysql://root:open_pwd@localhost:3306/vnpy")
df = pd.read_sql("""
    SELECT datetime, open_price as open, high_price as high,
           low_price as low, close_price as close, volume
    FROM dbbardata
    WHERE symbol='FG00' AND `interval`='1m'
    ORDER BY datetime
""", engine)

data_count = len(df)
date_min = df["datetime"].min()
date_max = df["datetime"].max()
print(f"数据量: {data_count} 条")
print(f"时间范围: {date_min} ~ {date_max}")

# 计算因子
print("\n[2/3] 计算因子 (多周期684列)...")
from factors_3layer_main import calculate_all_factors_3layer

start = time.time()
factors = calculate_all_factors_3layer(df, n_jobs=256, multiperiod=True, warmup_periods=100)
elapsed = time.time() - start

# 输出结果
print(f"\n[3/3] 计算完成!")
print(f"因子列数: {len(factors.columns)}")
print(f"数据行数: {len(factors)}")
print(f"计算耗时: {elapsed:.2f}秒")

# P0因子统计
p0_cols = [c for c in factors.columns if c.startswith("p")]
print(f"\nP0因子数量: {len(p0_cols)}")

# 显示前10列因子
print("\n前10列因子:")
for i, col in enumerate(factors.columns[:10]):
    print(f"  {i+1}. {col}")

# 显示后10列因子
print("\n后10列因子:")
for i, col in enumerate(factors.columns[-10:]):
    print(f"  {len(factors.columns)-9+i}. {col}")

print("\n" + "=" * 60)
print("因子计算完成")
print("=" * 60)
