#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0验证 Agent 4: 分析factor_config.json配置"""

from pathlib import Path
import json

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_config_analysis.txt')

print("P0 Agent 4: 分析factor_config.json配置...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("factor_config.json配置分析报告\n")
    f.write("="*80 + "\n\n")

    config_file = base_dir / 'factor_config.json'

    if config_file.exists():
        f.write(f"【配置文件】\n")
        f.write(f"  路径: {config_file}\n")
        f.write(f"  大小: {config_file.stat().st_size / 1024:.2f} KB\n\n")

        try:
            config = json.loads(config_file.read_text(encoding='utf-8'))

            # 1. 顶层配置结构
            f.write("【顶层配置结构】\n")
            for key in config.keys():
                f.write(f"  - {key}\n")

            # 2. Layer1配置
            if 'layer1_base_factors' in config:
                layer1 = config['layer1_base_factors']
                f.write(f"\n【Layer1基础因子】\n")
                f.write(f"  因子数: {len(layer1)}\n")
                f.write(f"  示例因子:\n")
                for i, (key, val) in enumerate(list(layer1.items())[:5], 1):
                    f.write(f"    {i}. {key}\n")

            # 3. Layer2配置
            if 'layer2_composite_factors' in config:
                layer2 = config['layer2_composite_factors']
                f.write(f"\n【Layer2复合因子】\n")
                f.write(f"  因子数: {len(layer2)}\n")
                f.write(f"  示例因子:\n")
                for i, (key, val) in enumerate(list(layer2.items())[:5], 1):
                    f.write(f"    {i}. {key}\n")

            # 4. Layer3配置（关键）
            f.write(f"\n【Layer3组合因子】\n")
            if 'layer3_combinations' in config:
                layer3 = config['layer3_combinations']
                f.write(f"  ✅ 找到layer3_combinations配置\n")
                f.write(f"  因子数: {len(layer3)}\n")

                # 查找P0相关因子
                p0_factors = {}
                for key, val in layer3.items():
                    if 'p0' in key.lower() or (isinstance(val, dict) and 'p0' in str(val).lower()):
                        p0_factors[key] = val

                f.write(f"\n  P0相关因子数: {len(p0_factors)}\n")

                if p0_factors:
                    f.write(f"\n  P0因子详情:\n")
                    for key, val in list(p0_factors.items())[:10]:
                        f.write(f"\n    {key}:\n")
                        if isinstance(val, dict):
                            for k, v in val.items():
                                f.write(f"      {k}: {v}\n")
                        else:
                            f.write(f"      {val}\n")
                else:
                    f.write(f"\n  ⚠️ 未找到P0相关因子\n")

                # 显示所有Layer3因子
                f.write(f"\n  所有Layer3因子（前20）:\n")
                for i, key in enumerate(list(layer3.keys())[:20], 1):
                    f.write(f"    {i}. {key}\n")

            else:
                f.write(f"  ❌ 未找到layer3_combinations配置\n")
                f.write(f"\n  当前配置项:\n")
                for key in config.keys():
                    f.write(f"    - {key}\n")

            # 5. 检查是否有其他P0相关配置
            f.write(f"\n【其他P0相关配置】\n")
            found_p0 = False
            for key, val in config.items():
                if 'p0' in key.lower() or 'priority' in key.lower():
                    f.write(f"  {key}:\n")
                    if isinstance(val, dict):
                        f.write(f"    类型: dict, 长度: {len(val)}\n")
                    else:
                        f.write(f"    值: {val}\n")
                    found_p0 = True

            if not found_p0:
                f.write(f"  ⚠️ 未找到P0或priority相关配置\n")

        except Exception as e:
            f.write(f"  ❌ 解析配置失败: {e}\n")

    else:
        f.write(f"  ❌ 配置文件不存在: {config_file}\n")

    f.write("\n" + "="*80 + "\n")

print(f"P0 Agent 4: 完成，输出: {output_file}")
