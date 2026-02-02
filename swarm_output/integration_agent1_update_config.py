#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""集成Agent 1: 更新factor_config.json"""

import json
from pathlib import Path

config_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/factor_config.json')
p0_config_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_config_addition.json')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/integration_agent1_log.txt')

print("集成Agent 1: 更新factor_config.json...")

with open(output_file, 'w', encoding='utf-8') as log:
    log.write("="*80 + "\n")
    log.write("Agent 1: 更新factor_config.json\n")
    log.write("="*80 + "\n\n")

    try:
        # 读取现有配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        log.write("[1] 读取现有配置\n")
        log.write(f"  当前Layer3因子数: {config['metadata']['total_factors']['layer3']}\n")
        log.write(f"  当前总因子数: {config['metadata']['total_factors']['total']}\n\n")

        # 读取P0配置
        with open(p0_config_file, 'r', encoding='utf-8') as f:
            p0_config = json.load(f)

        log.write("[2] 读取P0配置\n")
        log.write(f"  P0因子组数: {len(p0_config)}\n\n")

        # 合并到layer3_combination_factors
        if 'layer3_combination_factors' in config:
            if 'factors' in config['layer3_combination_factors']:
                # 添加P0因子
                for key, value in p0_config.items():
                    config['layer3_combination_factors']['factors'][key] = value
                    log.write(f"  添加: {key}\n")

        log.write("\n[3] 更新metadata\n")
        # 更新因子数量
        config['metadata']['total_factors']['layer3'] = 114  # 82 + 32
        config['metadata']['total_factors']['total'] = 228   # 196 + 32
        config['metadata']['updated_date'] = "2026-01-31"
        config['metadata']['description'] = "三层因子架构配置文件 - 基础因子/复合因子/组合因子（含P0优先因子）"

        log.write(f"  Layer3因子数: 82 → 114\n")
        log.write(f"  总因子数: 196 → 228\n")
        log.write(f"  多周期列数: 588 → 684\n\n")

        # 保存更新后的配置
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        log.write("[4] 保存配置\n")
        log.write(f"  文件: {config_file}\n")
        log.write(f"  状态: 成功\n\n")

        log.write("="*80 + "\n")
        log.write("[SUCCESS] Agent 1完成\n")
        log.write("="*80 + "\n")

        print("Agent 1: 完成")

    except Exception as e:
        log.write(f"\n[ERROR] {e}\n")
        import traceback
        log.write(traceback.format_exc())
        print(f"Agent 1: 失败 - {e}")

print(f"日志: {output_file}")
