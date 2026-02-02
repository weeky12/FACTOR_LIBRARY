#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""本地Agent 1: 扫描历史版本文件"""

import os
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/local_files_scan.txt')

print("本地Agent 1: 扫描历史版本文件...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("本地历史版本文件扫描\n")
    f.write("="*80 + "\n\n")

    # 扫描CSV文件
    f.write("【CSV文件】\n")
    csv_files = list(base_dir.glob("*.csv"))
    for csv_file in csv_files:
        size = csv_file.stat().st_size / 1024
        f.write(f"  {csv_file.name}: {size:.2f} KB\n")

    # 标记保留和删除
    f.write("\n【CSV清理建议】\n")
    f.write("  保留: factors_last40_rows_v1.0.3_smart.csv (最新版)\n")
    f.write("  删除:\n")
    for csv_file in csv_files:
        if 'v1.0.3' not in csv_file.name:
            f.write(f"    - {csv_file.name}\n")

    # 扫描导出脚本
    f.write("\n【导出脚本】\n")
    export_scripts = [f for f in base_dir.glob("export_*.py")]
    for script in export_scripts:
        size = script.stat().st_size / 1024
        f.write(f"  {script.name}: {size:.2f} KB\n")

    f.write("\n【脚本清理建议】\n")
    f.write("  保留: export_last40_multiperiod_v3_fixed.py (最新版)\n")
    f.write("  删除:\n")
    for script in export_scripts:
        if 'v3_fixed' not in script.name:
            f.write(f"    - {script.name}\n")

    # 扫描其他临时文件
    f.write("\n【其他文件】\n")
    temp_patterns = ['*_old.py', '*_backup.*', '*.bak', '*.tmp', '*_v1.py', '*_v2.py']
    temp_files = []
    for pattern in temp_patterns:
        temp_files.extend(base_dir.glob(pattern))

    if temp_files:
        for temp_file in temp_files:
            f.write(f"  {temp_file.name}\n")
        f.write("\n建议全部删除\n")
    else:
        f.write("  无临时文件\n")

    f.write("\n" + "="*80 + "\n")

print(f"本地Agent 1: 完成，输出: {output_file}")
