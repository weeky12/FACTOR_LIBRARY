#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0实现 Agent 1: 提取P0因子完整规格"""

from pathlib import Path
import re

design_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/temp/P0优先级因子设计.md')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_factors_spec.txt')

print("P0实现 Agent 1: 提取P0因子规格...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("P0因子完整规格（32个基础因子）\n")
    f.write("="*80 + "\n\n")

    if design_file.exists():
        content = design_file.read_text(encoding='utf-8')

        # 提取所有P类因子
        sections = re.split(r'###\s+【(P\d+)】', content)

        f.write("【P0因子总览】\n\n")

        factor_count = 0
        for i in range(1, len(sections), 2):
            category = sections[i]
            details = sections[i+1]

            # 提取类别名称和因子数
            title_match = re.search(r'(.*?)\((\d+)个\)', details)
            if title_match:
                category_name = title_match.group(1).strip()
                count = title_match.group(2)
                factor_count += int(count)

                f.write(f"{category}: {category_name} ({count}个)\n")

        f.write(f"\n总计: {factor_count}个基础因子\n")
        f.write(f"多周期: {factor_count} × 3 = {factor_count * 3}列\n")

        # 提取详细规格
        f.write("\n" + "="*80 + "\n")
        f.write("【P0因子详细规格】\n")
        f.write("="*80 + "\n\n")

        for i in range(1, len(sections), 2):
            category = sections[i]
            details = sections[i+1]

            f.write(f"\n{'='*80}\n")
            f.write(f"{category}类因子\n")
            f.write(f"{'='*80}\n\n")

            # 提取标题
            title_match = re.search(r'(.*?)\((\d+)个\)', details)
            if title_match:
                f.write(f"类别: {title_match.group(1).strip()}\n")
                f.write(f"因子数: {title_match.group(2)}\n\n")

            # 提取每个子因子
            sub_factors = re.findall(r'\*\*' + category + r'\.\d+\s+(.*?)\*\*\s*```python(.*?)```',
                                    details, re.DOTALL)

            for idx, (name, code) in enumerate(sub_factors, 1):
                f.write(f"  因子{idx}: {name.strip()}\n")
                f.write(f"  代码逻辑:\n")
                code_lines = code.strip().split('\n')
                for line in code_lines:
                    f.write(f"    {line}\n")
                f.write("\n")

        f.write("\n" + "="*80 + "\n")

    else:
        f.write("  ❌ 设计文档不存在\n")

print(f"P0实现 Agent 1: 完成，输出: {output_file}")
