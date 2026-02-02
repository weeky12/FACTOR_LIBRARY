#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0验证 Agent 1: 扫描P0相关文件和配置"""

import os
from pathlib import Path
import json

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_files_scan.txt')

print("P0 Agent 1: 扫描P0相关文件...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("P0优先因子文件扫描报告\n")
    f.write("="*80 + "\n\n")

    # 1. 扫描P0相关文档
    f.write("【P0相关文档】\n")
    p0_docs = []
    for md_file in base_dir.rglob("*.md"):
        try:
            content = md_file.read_text(encoding='utf-8', errors='ignore')
            if 'P0' in content or 'p0' in content.lower():
                p0_docs.append(str(md_file.relative_to(base_dir)))
        except:
            pass

    for doc in sorted(p0_docs):
        f.write(f"  - {doc}\n")

    f.write(f"\n共找到 {len(p0_docs)} 个P0相关文档\n")

    # 2. 扫描P0相关Python文件
    f.write("\n【P0相关Python文件】\n")
    p0_scripts = []
    for py_file in (base_dir / '5-templates' / 'numba-256cores').glob("*.py"):
        try:
            content = py_file.read_text(encoding='utf-8', errors='ignore')
            if 'p0' in content.lower() or 'priority' in content.lower():
                size = py_file.stat().st_size / 1024
                p0_scripts.append((py_file.name, size))
        except:
            pass

    for name, size in sorted(p0_scripts):
        f.write(f"  - {name}: {size:.2f} KB\n")

    f.write(f"\n共找到 {len(p0_scripts)} 个P0相关脚本\n")

    # 3. 检查因子配置文件
    f.write("\n【因子配置文件】\n")
    config_files = [
        '5-templates/numba-256cores/factor_config.json',
        '7-configs/standard_parameters.md',
    ]

    for config_file in config_files:
        full_path = base_dir / config_file
        if full_path.exists():
            size = full_path.stat().st_size / 1024
            f.write(f"  ✅ {config_file}: {size:.2f} KB\n")
        else:
            f.write(f"  ❌ {config_file}: 不存在\n")

    # 4. 检查Layer3组合因子文件
    f.write("\n【Layer3组合因子（P0信号）】\n")
    layer3_file = base_dir / '5-templates' / 'numba-256cores' / 'layer3_combination_calculator.py'
    if layer3_file.exists():
        size = layer3_file.stat().st_size / 1024
        f.write(f"  ✅ layer3_combination_calculator.py: {size:.2f} KB\n")

        # 读取内容统计P0因子
        try:
            content = layer3_file.read_text(encoding='utf-8')
            p0_count = content.lower().count('p0')
            f.write(f"     P0关键字出现次数: {p0_count}\n")
        except:
            pass
    else:
        f.write(f"  ❌ layer3_combination_calculator.py: 不存在\n")

    # 5. 检查factor_config.json中的P0配置
    f.write("\n【factor_config.json中的P0配置】\n")
    config_json = base_dir / '5-templates' / 'numba-256cores' / 'factor_config.json'
    if config_json.exists():
        try:
            config = json.loads(config_json.read_text(encoding='utf-8'))
            if 'layer3_combinations' in config:
                layer3 = config['layer3_combinations']
                f.write(f"  Layer3组合因子数: {len(layer3)}\n")

                # 统计P0相关配置
                p0_factors = [k for k in layer3.keys() if 'p0' in k.lower()]
                f.write(f"  P0优先因子数: {len(p0_factors)}\n")

                if p0_factors:
                    f.write(f"\n  P0因子列表:\n")
                    for p0_factor in p0_factors[:10]:  # 显示前10个
                        f.write(f"    - {p0_factor}\n")
                    if len(p0_factors) > 10:
                        f.write(f"    ... 还有 {len(p0_factors) - 10} 个\n")
            else:
                f.write(f"  ❌ 未找到layer3_combinations配置\n")
        except Exception as e:
            f.write(f"  ❌ 读取配置失败: {e}\n")
    else:
        f.write(f"  ❌ factor_config.json不存在\n")

    f.write("\n" + "="*80 + "\n")

print(f"P0 Agent 1: 完成，输出: {output_file}")
