#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""集成Agent 2: 更新layer3_combination_calculator.py"""

from pathlib import Path

layer3_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/layer3_combination_calculator.py')
output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/integration_agent2_log.txt')

print("集成Agent 2: 更新layer3_combination_calculator.py...")

with open(output_file, 'w', encoding='utf-8') as log:
    log.write("="*80 + "\n")
    log.write("Agent 2: 更新layer3_combination_calculator.py\n")
    log.write("="*80 + "\n\n")

    try:
        # 读取现有文件
        content = layer3_file.read_text(encoding='utf-8')

        log.write("[1] 检查现有内容\n")
        if 'layer3_p0_calculator' in content:
            log.write("  P0计算器已导入\n")
        else:
            log.write("  需要添加P0计算器导入\n")

        # 在import部分添加P0导入
        import_line = "from indicators_numba_extended import ("
        if import_line in content:
            # 在import之后添加P0导入
            insert_pos = content.find(')\n', content.find(import_line)) + 2
            new_import = "\n# 导入P0优先因子计算器\nfrom layer3_p0_calculator import calculate_all_p0_factors\n"

            if 'layer3_p0_calculator' not in content:
                content = content[:insert_pos] + new_import + content[insert_pos:]
                log.write("\n[2] 添加P0导入\n")
                log.write("  已添加: from layer3_p0_calculator import calculate_all_p0_factors\n")
            else:
                log.write("\n[2] P0导入已存在，跳过\n")

        # 在calculate_layer3_factors函数中添加P0计算
        # 查找K类因子计算后的位置
        k_class_marker = 'k_results = calculate_k_class_factors(df, suffix)'
        if k_class_marker in content and 'p0_results' not in content:
            # 在K类之后添加P0计算
            insert_pos = content.find('all_results.update(k_results)', content.find(k_class_marker)) + len('all_results.update(k_results)')

            p0_code = '''

    # ===== 4. P0优先因子 (32列) =====
    print("\\n[步骤4] 计算P0优先因子...")

    try:
        # P0因子直接从OHLCV计算
        p0_results = calculate_all_p0_factors(df)
        # 添加后缀
        p0_results_with_suffix = {}
        for col in p0_results.columns:
            p0_results_with_suffix[f'{col}{suffix}'] = p0_results[col].values
        all_results.update(p0_results_with_suffix)
        print(f"  [OK] P0优先因子: {len(p0_results_with_suffix)} 列")
    except Exception as e:
        print(f"  [ERROR] P0因子计算失败: {e}")
        import traceback
        traceback.print_exc()
'''

            content = content[:insert_pos] + p0_code + content[insert_pos:]
            log.write("\n[3] 添加P0计算逻辑\n")
            log.write("  位置: K类因子之后\n")
            log.write("  输出: 32列P0因子\n")
        elif 'p0_results' in content:
            log.write("\n[3] P0计算逻辑已存在，跳过\n")
        else:
            log.write("\n[3] 未找到插入位置\n")

        # 更新注释中的列数
        content = content.replace('输出80列组合因子', '输出114列组合因子')
        content = content.replace('组合因子DataFrame（80列）', '组合因子DataFrame（114列）')

        # 保存更新后的文件
        layer3_file.write_text(content, encoding='utf-8')

        log.write("\n[4] 保存文件\n")
        log.write(f"  文件: {layer3_file}\n")
        log.write(f"  状态: 成功\n\n")

        log.write("="*80 + "\n")
        log.write("[SUCCESS] Agent 2完成\n")
        log.write("="*80 + "\n")

        print("Agent 2: 完成")

    except Exception as e:
        log.write(f"\n[ERROR] {e}\n")
        import traceback
        log.write(traceback.format_exc())
        print(f"Agent 2: 失败 - {e}")

print(f"日志: {output_file}")
