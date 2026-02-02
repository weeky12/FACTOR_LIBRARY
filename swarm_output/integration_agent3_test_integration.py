#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""集成Agent 3: 测试完整集成"""

import sys
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
sys.path.insert(0, str(base_dir))

output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/integration_agent3_log.txt')

print("集成Agent 3: 测试完整集成...")

with open(output_file, 'w', encoding='utf-8') as log:
    log.write("="*80 + "\n")
    log.write("Agent 3: 测试完整集成\n")
    log.write("="*80 + "\n\n")

    try:
        import numpy as np
        import pandas as pd
        from factors_3layer_main import calculate_all_factors_3layer

        log.write("[1] 生成测试数据\n")
        np.random.seed(42)
        n = 200
        df = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01', periods=n, freq='1min'),
            'open': np.random.randn(n).cumsum() + 100,
            'high': np.random.randn(n).cumsum() + 101,
            'low': np.random.randn(n).cumsum() + 99,
            'close': np.random.randn(n).cumsum() + 100,
            'volume': np.random.randint(1000, 10000, n)
        })
        log.write(f"  数据行数: {len(df)}\n\n")

        log.write("[2] 计算单周期因子（1m）\n")
        factors = calculate_all_factors_3layer(
            df,
            n_jobs=1,  # 避免Windows multiprocessing问题
            multiperiod=False,
            warmup_periods=50
        )
        log.write(f"  输出行数: {len(factors)}\n")
        log.write(f"  输出列数: {len(factors.columns)}\n")
        log.write(f"  预期列数: 228列（77+37+114）\n\n")

        # 统计P0因子
        p0_cols = [col for col in factors.columns if col.startswith('p')]
        log.write("[3] P0因子统计\n")
        log.write(f"  P0因子列数: {len(p0_cols)}\n")
        log.write(f"  预期: 32列\n")

        if len(p0_cols) > 0:
            log.write(f"\n  P0因子列表:\n")
            for col in sorted(p0_cols):
                log.write(f"    - {col}\n")

        # 数据质量检查
        log.write("\n[4] 数据质量检查\n")
        total_nan = factors.isna().sum().sum()
        total_inf = np.isinf(factors.select_dtypes(include=[np.number])).sum().sum()
        log.write(f"  NaN值总数: {total_nan}\n")
        log.write(f"  Inf值总数: {total_inf}\n")

        # 验证结果
        log.write("\n[5] 验证结果\n")
        if len(factors.columns) >= 228:
            log.write(f"  [OK] 列数正确（{len(factors.columns)} >= 228）\n")
        else:
            log.write(f"  [WARNING] 列数不足（{len(factors.columns)} < 228）\n")

        if len(p0_cols) >= 32:
            log.write(f"  [OK] P0因子完整（{len(p0_cols)} >= 32）\n")
        else:
            log.write(f"  [WARNING] P0因子不足（{len(p0_cols)} < 32）\n")

        log.write("\n="*80 + "\n")
        log.write("[SUCCESS] Agent 3完成\n")
        log.write("="*80 + "\n")

        print(f"Agent 3: 完成 - {len(factors.columns)}列 ({len(p0_cols)}个P0)")

    except Exception as e:
        log.write(f"\n[ERROR] {e}\n")
        import traceback
        log.write(traceback.format_exc())
        print(f"Agent 3: 失败 - {e}")

print(f"日志: {output_file}")
