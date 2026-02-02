#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 3: 预热期问题诊断"""

import pandas as pd
import sys

csv_file = '../factors_last40_rows_v1.0.1_multiperiod_588cols.csv'
output_file = 'warmup_diagnosis.txt'

print("Agent 3: 开始预热期问题诊断...")

df = pd.read_csv(csv_file)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("预热期问题诊断报告\n")
    f.write("="*80 + "\n\n")

    f.write("【预热期配置】\n")
    f.write("  1分钟周期: 100条（对应5000条数据的前100行）\n")
    f.write("  5分钟周期: 20条（对应1000条数据的前20行）\n")
    f.write("  15分钟周期: 7条（对应334条数据的前7行）\n\n")

    f.write("【问题分析】\n\n")

    # 分析各周期的NaN情况
    nan_counts = df.isna().sum()

    for period, warmup in [('_1m', 100), ('_5m', 20), ('_15m', 7)]:
        period_cols = [c for c in df.columns if period in c]
        period_nan = nan_counts[period_cols]

        f.write(f"周期: {period}\n")
        f.write(f"  配置预热期: {warmup}条\n")
        f.write(f"  因子数量: {len(period_cols)}列\n")

        # 统计不同NaN比例的因子
        all_nan = (period_nan == len(df)).sum()
        high_nan = ((period_nan > len(df) * 0.9) & (period_nan < len(df))).sum()
        medium_nan = ((period_nan > len(df) * 0.5) & (period_nan <= len(df) * 0.9)).sum()
        low_nan = ((period_nan > 0) & (period_nan <= len(df) * 0.5)).sum()
        no_nan = (period_nan == 0).sum()

        f.write(f"  NaN分布:\n")
        f.write(f"    - 0% NaN: {no_nan}列\n")
        f.write(f"    - 1-50% NaN: {low_nan}列\n")
        f.write(f"    - 51-90% NaN: {medium_nan}列\n")
        f.write(f"    - 91-99% NaN: {high_nan}列\n")
        f.write(f"    - 100% NaN: {all_nan}列\n")

        # 检查可能需要更长预热期的因子
        if all_nan > 0:
            f.write(f"\n  ⚠️ 警告: {all_nan}列全为NaN，可能原因:\n")
            f.write(f"    1. 这些因子的计算依赖太长的历史数据\n")
            f.write(f"    2. 因子计算存在bug\n")
            f.write(f"    3. 预热期不足\n")

            all_nan_list = period_nan[period_nan == len(df)].index.tolist()
            f.write(f"\n  全为NaN的因子列表:\n")
            for col in all_nan_list[:15]:
                f.write(f"    - {col}\n")
            if len(all_nan_list) > 15:
                f.write(f"    ... (共{len(all_nan_list)}列)\n")

        f.write("\n")

    f.write("【诊断结论】\n\n")

    # 检查是否是数据提取的问题（最后40行）
    f.write("1. 数据提取位置问题\n")
    f.write("   - 导出的是5000条数据的最后40行\n")
    f.write("   - 索引范围: 4960-4999\n")
    f.write("   - 如果因子在去掉预热期后才开始计算，则:\n")
    f.write("     * 1m: 有效数据从第100行开始（索引100-4999）\n")
    f.write("     * 5m: 有效数据从第20行开始\n")
    f.write("     * 15m: 有效数据从第7行开始\n")
    f.write("   ✅ 最后40行应该都在有效范围内\n\n")

    # 检查1分钟周期的全NaN列
    cols_1m = [c for c in df.columns if '_1m' in c]
    all_nan_1m = nan_counts[cols_1m][nan_counts[cols_1m] == len(df)].index.tolist()

    if all_nan_1m:
        f.write(f"2. ⚠️ 1分钟周期存在{len(all_nan_1m)}列全为NaN\n")
        f.write("   这不正常！原因可能是:\n")
        f.write("   - 因子计算函数返回了全NaN数组\n")
        f.write("   - 因子未被正确计算\n")
        f.write("   - 数据对齐错误\n")
        f.write("\n   建议检查这些因子的计算逻辑:\n")
        for col in all_nan_1m[:10]:
            f.write(f"   - {col}\n")
    else:
        f.write("2. ✅ 1分钟周期无全NaN列\n\n")

    f.write("\n" + "="*80 + "\n")
    f.write("诊断完成\n")

print(f"Agent 3: 完成，输出文件: {output_file}")
