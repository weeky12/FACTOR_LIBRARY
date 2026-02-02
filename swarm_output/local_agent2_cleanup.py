#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""本地Agent 2: 清理历史版本文件"""

import os
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/local_cleanup_log.txt')

print("本地Agent 2: 清理历史版本文件...")

deleted_files = []
errors = []

# 定义需要删除的文件
files_to_delete = [
    # CSV文件
    'AGENT1_LAYER1_COLUMN_NAMES.csv',
    'factors_last40_rows_v1.0.1_multiperiod_588cols.csv',
    'factors_last40_rows_v1.0.1_multiperiod_588cols_4decimal.csv',
    'factors_last40_rows_v1.0.2_optimized.csv',

    # 导出脚本
    'export_last40_multiperiod.py',
    'export_last40_multiperiod_v2.py',

    # 备份文件
    'factors_numba_parallel.py.bak',
    'indicators_derived.py.bak',
    'indicators_new.py.bak',
    'test_multiperiod_factors.py.bak',
]

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("本地文件清理日志\n")
    f.write("="*80 + "\n\n")

    for filename in files_to_delete:
        file_path = base_dir / filename
        try:
            if file_path.exists():
                # 记录文件大小
                size = file_path.stat().st_size / 1024

                # 删除文件
                file_path.unlink()

                deleted_files.append(filename)
                f.write(f"✅ 已删除: {filename} ({size:.2f} KB)\n")
                print(f"  ✅ {filename}")
            else:
                f.write(f"⚠️ 文件不存在: {filename}\n")
        except Exception as e:
            errors.append((filename, str(e)))
            f.write(f"❌ 删除失败: {filename} - {e}\n")

    f.write("\n" + "="*80 + "\n")
    f.write(f"删除统计:\n")
    f.write(f"  成功: {len(deleted_files)} 个文件\n")
    f.write(f"  失败: {len(errors)} 个文件\n")
    f.write("="*80 + "\n")

print(f"本地Agent 2: 完成，删除 {len(deleted_files)} 个文件")
print(f"  日志: {output_file}")
