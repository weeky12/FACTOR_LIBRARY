#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""集成Agent 4: 多周期测试"""

import sys
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
sys.path.insert(0, str(base_dir))

output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/integration_agent4_log.txt')

print("集成Agent 4: 多周期测试...")

with open(output_file, 'w', encoding='utf-8') as log:
    log.write("="*80 + "\n")
    log.write("Agent 4: 多周期测试（1m/5m/15m）\n")
    log.write("="*80 + "\n\n")

    try:
        import numpy as np
        import pandas as pd
        from factors_3layer_main import calculate_all_factors_3layer

        log.write("[1] 生成测试数据\n")
        np.random.seed(42)
        n = 1000  # 足够多的数据支持多周期
        df = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
            'open': np.random.randn(n).cumsum() + 100,
            'high': np.random.randn(n).cumsum() + 101,
            'low': np.random.randn(n).cumsum() + 99,
            'close': np.random.randn(n).cumsum() + 100,
            'volume': np.random.randint(1000, 10000, n)
        })
        log.write(f"  数据行数: {len(df)}\n\n")

        log.write("[2] 计算多周期因子（1m/5m/15m）\n")
        factors = calculate_all_factors_3layer(
            df,
            n_jobs=1,  # 避免Windows multiprocessing问题
            multiperiod=True,
            warmup_periods=100
        )
        log.write(f"  输出行数: {len(factors)}\n")
        log.write(f"  输出列数: {len(factors.columns)}\n")
        log.write(f"  预期列数: 684列（228×3）\n\n")

        # 统计各周期
        cols_1m = [c for c in factors.columns if '_1m' in c]
        cols_5m = [c for c in factors.columns if '_5m' in c]
        cols_15m = [c for c in factors.columns if '_15m' in c]

        log.write("[3] 周期统计\n")
        log.write(f"  1分钟: {len(cols_1m)}列\n")
        log.write(f"  5分钟: {len(cols_5m)}列\n")
        log.write(f"  15分钟: {len(cols_15m)}列\n")
        log.write(f"  总计: {len(cols_1m) + len(cols_5m) + len(cols_15m)}列\n\n")

        # P0因子统计
        p0_1m = [c for c in cols_1m if c.startswith('p')]
        p0_5m = [c for c in cols_5m if c.startswith('p')]
        p0_15m = [c for c in cols_15m if c.startswith('p')]

        log.write("[4] P0因子统计\n")
        log.write(f"  1分钟P0: {len(p0_1m)}列\n")
        log.write(f"  5分钟P0: {len(p0_5m)}列\n")
        log.write(f"  15分钟P0: {len(p0_15m)}列\n")
        log.write(f"  总计: {len(p0_1m) + len(p0_5m) + len(p0_15m)}列\n\n")

        # 数据质量
        log.write("[5] 数据质量检查\n")
        total_nan = factors.isna().sum().sum()
        total_cells = len(factors) * len(factors.columns)
        nan_pct = total_nan / total_cells * 100
        total_inf = np.isinf(factors.select_dtypes(include=[np.number])).sum().sum()

        log.write(f"  总单元格: {total_cells:,}\n")
        log.write(f"  NaN值: {total_nan} ({nan_pct:.2f}%)\n")
        log.write(f"  Inf值: {total_inf}\n\n")

        # 验证
        log.write("[6] 验证结果\n")
        if len(factors.columns) >= 684:
            log.write(f"  [OK] 列数正确 ({len(factors.columns)} >= 684)\n")
        else:
            log.write(f"  [WARNING] 列数不足 ({len(factors.columns)} < 684)\n")

        if nan_pct < 1.0:
            log.write(f"  [OK] NaN比例正常 ({nan_pct:.2f}% < 1%)\n")
        else:
            log.write(f"  [WARNING] NaN比例偏高 ({nan_pct:.2f}%)\n")

        # 保存结果
        csv_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/multiperiod_test_result.csv')
        factors.tail(40).to_csv(csv_file, index=False)
        log.write(f"\n[7] 保存测试结果（最后40行）\n")
        log.write(f"  文件: {csv_file}\n")

        log.write("\n="*80 + "\n")
        log.write("[SUCCESS] Agent 4完成\n")
        log.write("="*80 + "\n")

        print(f"Agent 4: 完成 - {len(factors.columns)}列")

    except Exception as e:
        log.write(f"\n[ERROR] {e}\n")
        import traceback
        log.write(traceback.format_exc())
        print(f"Agent 4: 失败 - {e}")

print(f"日志: {output_file}")
