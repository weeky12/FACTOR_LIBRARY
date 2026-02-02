#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0验证 Agent 2: 检查P0因子计算逻辑"""

from pathlib import Path
import re

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_logic_check.txt')

print("P0 Agent 2: 检查P0因子计算逻辑...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("P0因子计算逻辑检查报告\n")
    f.write("="*80 + "\n\n")

    # 1. 检查layer3_combination_calculator.py
    f.write("【Layer3组合因子计算器】\n")
    layer3_file = base_dir / 'layer3_combination_calculator.py'

    if layer3_file.exists():
        content = layer3_file.read_text(encoding='utf-8')

        # 检查P0相关函数
        f.write("\n1. P0相关函数定义:\n")
        p0_functions = re.findall(r'def\s+(\w*[pP]0\w*)\s*\(', content)
        if p0_functions:
            for func in p0_functions:
                f.write(f"   ✅ {func}()\n")
        else:
            f.write(f"   ⚠️ 未找到P0相关函数定义\n")

        # 检查P0信号生成逻辑
        f.write("\n2. P0信号生成逻辑:\n")
        if 'p0_signal' in content.lower():
            # 查找p0_signal相关的代码行
            lines = content.split('\n')
            p0_lines = [i for i, line in enumerate(lines, 1) if 'p0_signal' in line.lower()]
            f.write(f"   找到 {len(p0_lines)} 处P0信号相关代码\n")
            f.write(f"   代码行号: {p0_lines[:10]}\n")
        else:
            f.write(f"   ⚠️ 未找到p0_signal相关代码\n")

        # 检查优先级设置
        f.write("\n3. 优先级设置:\n")
        if 'priority' in content.lower() or 'weight' in content.lower():
            priority_lines = [line.strip() for line in content.split('\n')
                            if 'priority' in line.lower() or 'weight' in line.lower()]
            f.write(f"   找到 {len(priority_lines)} 处优先级相关设置\n")
            if priority_lines:
                f.write(f"   示例:\n")
                for line in priority_lines[:3]:
                    if line:
                        f.write(f"     {line}\n")
        else:
            f.write(f"   ⚠️ 未找到优先级设置\n")

        # 检查因子组合方式
        f.write("\n4. 因子组合方式:\n")
        if 'rsi' in content.lower() and 'macd' in content.lower():
            f.write(f"   ✅ 包含RSI和MACD组合\n")
        if 'golden_cross' in content.lower() or 'death_cross' in content.lower():
            f.write(f"   ✅ 包含金叉/死叉信号\n")
        if 'overbought' in content.lower() or 'oversold' in content.lower():
            f.write(f"   ✅ 包含超买/超卖信号\n")

        # 统计函数数量
        f.write("\n5. 函数统计:\n")
        all_functions = re.findall(r'def\s+(\w+)\s*\(', content)
        f.write(f"   总函数数: {len(all_functions)}\n")
        f.write(f"   P0相关函数: {len(p0_functions)}\n")

    else:
        f.write("   ❌ layer3_combination_calculator.py 不存在\n")

    # 2. 检查factors_3layer_main.py
    f.write("\n【三层因子主计算器】\n")
    main_file = base_dir / 'factors_3layer_main.py'

    if main_file.exists():
        content = main_file.read_text(encoding='utf-8')

        f.write("\n1. Layer3集成检查:\n")
        if 'layer3' in content.lower():
            f.write(f"   ✅ 包含Layer3集成代码\n")

            # 检查是否调用了Layer3计算
            if 'calculate_layer3' in content.lower():
                f.write(f"   ✅ 调用了Layer3计算函数\n")
            else:
                f.write(f"   ⚠️ 未找到Layer3计算调用\n")
        else:
            f.write(f"   ❌ 未找到Layer3集成代码\n")

        f.write("\n2. P0因子输出检查:\n")
        if 'p0' in content.lower():
            f.write(f"   ✅ 包含P0相关代码\n")
        else:
            f.write(f"   ⚠️ 未找到P0相关代码\n")

    else:
        f.write("   ❌ factors_3layer_main.py 不存在\n")

    f.write("\n" + "="*80 + "\n")

print(f"P0 Agent 2: 完成，输出: {output_file}")
