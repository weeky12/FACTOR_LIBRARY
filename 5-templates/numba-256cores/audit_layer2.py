#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Layer2 复合因子配置完整性审计脚本
"""

import json
import sys

def main():
    # 读取配置文件
    with open('factor_config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 提取layer2配置
    layer2 = config['layer2_composite_factors']['factors']

    # 详细审计报告
    audit_report = []
    audit_report.append("="*80)
    audit_report.append("Layer2 复合因子配置完整性审计报告")
    audit_report.append("="*80)
    audit_report.append("审计时间: 2026-01-31")
    audit_report.append("工作目录: C:\\Users\\Administrator\\.claude\\skills\\cta-quant\\5-templates\\numba-256cores")
    audit_report.append("")

    # 逐因子分析
    factors_analysis = {}
    total_columns = 0

    audit_report.append("一、逐因子配置和列数分析")
    audit_report.append("-"*80)

    for factor_name, factor_config in layer2.items():
        audit_report.append(f"\n[{factor_name}]")
        audit_report.append(f"  类型: {factor_config.get('type', 'N/A')}")
        audit_report.append(f"  模块: {factor_config.get('module', 'N/A')}")
        audit_report.append(f"  函数: {factor_config.get('function', 'N/A')}")

        # 确定计算列数
        if factor_name == "DMA":
            configs_count = len(factor_config['params'].get('configs', []))
            outputs_per_config = factor_config.get('outputs_per_config', 0)
            columns = configs_count * outputs_per_config
            audit_report.append(f"  配置项数: {configs_count}")
            audit_report.append(f"  单个配置输出列数: {outputs_per_config}")
            audit_report.append(f"  总列数计算: {configs_count} × {outputs_per_config} = {columns} 列")
            audit_report.append(f"  输出模板: {factor_config.get('output_template', [])}")
            factors_analysis[factor_name] = columns
            total_columns += columns

        elif factor_name in ["MACD_GOLDEN_CROSS", "MACD_DEATH_CROSS", "SAR_GOLDEN_CROSS", "SAR_DEATH_CROSS",
                             "DMA_GOLDEN_CROSS", "DMA_DEATH_CROSS", "AROON_GOLDEN_CROSS", "AROON_DEATH_CROSS"]:
            signal_pairs = factor_config['params'].get('signal_pairs', [])
            pairs_count = len(signal_pairs)
            outputs_per_pair = factor_config.get('outputs_per_pair', 0)
            columns = pairs_count * outputs_per_pair
            audit_report.append(f"  信号对数量: {pairs_count}")
            audit_report.append(f"  单个信号对输出列数: {outputs_per_pair}")
            audit_report.append(f"  总列数计算: {pairs_count} × {outputs_per_pair} = {columns} 列")
            if signal_pairs:
                audit_report.append(f"  信号对定义: {signal_pairs}")
            audit_report.append(f"  输出模板: {factor_config.get('output_template', [])}")
            factors_analysis[factor_name] = columns
            total_columns += columns

        elif factor_name == "CCI_HIGH_LEVEL":
            configs_count = len(factor_config['params'].get('configs', []))
            outputs_per_config = factor_config.get('outputs_per_config', 0)
            columns = configs_count * outputs_per_config
            audit_report.append(f"  配置项数: {configs_count}")
            audit_report.append(f"  单个配置输出列数: {outputs_per_config}")
            audit_report.append(f"  总列数计算: {configs_count} × {outputs_per_config} = {columns} 列")
            audit_report.append(f"  输出模板: {factor_config.get('output_template', [])}")
            if factor_config['params'].get('configs'):
                config_detail = factor_config['params']['configs'][0]
                audit_report.append(f"  CCI周期: {config_detail.get('cci_period')}")
                audit_report.append(f"  回溯周期: {config_detail.get('lookback')}")
            factors_analysis[factor_name] = columns
            total_columns += columns

        elif factor_name.startswith("KDJK_CONSECUTIVE"):
            configs_count = len(factor_config['params'].get('configs', []))
            outputs_per_config = factor_config.get('outputs_per_config', 0)
            columns = configs_count * outputs_per_config
            timeframe = factor_config.get('timeframe', 'N/A')
            audit_report.append(f"  时间周期: {timeframe}")
            audit_report.append(f"  配置项数: {configs_count}")
            audit_report.append(f"  单个配置输出列数: {outputs_per_config}")
            audit_report.append(f"  总列数计算: {configs_count} × {outputs_per_config} = {columns} 列")
            audit_report.append(f"  输出模板: {factor_config.get('output_template', [])}")
            audit_report.append(f"  配置详情:")
            for i, cfg in enumerate(factor_config['params'].get('configs', [])):
                audit_report.append(f"    配置{i+1}: 高阈值={cfg.get('threshold_high')}, 低阈值={cfg.get('threshold_low')}, 周期={cfg.get('periods')}")
            factors_analysis[factor_name] = columns
            total_columns += columns

    audit_report.append("\n" + "="*80)
    audit_report.append("二、Layer2总列数统计（单周期计算）")
    audit_report.append("="*80)

    for factor_name, columns in sorted(factors_analysis.items()):
        audit_report.append(f"  {factor_name:.<40} {columns:>3} 列")

    audit_report.append("-"*80)
    audit_report.append(f"  {'单周期总列数':.<40} {total_columns:>3} 列")
    audit_report.append("")

    # 获取metadata声称的列数
    metadata_layer2 = config['metadata']['total_factors'].get('layer2', 0)
    audit_report.append(f"配置文件metadata声称的layer2列数: {metadata_layer2} 列")
    audit_report.append("")

    # 对比分析
    audit_report.append("="*80)
    audit_report.append("三、对比分析与完整性检查")
    audit_report.append("="*80)

    if total_columns == metadata_layer2:
        audit_report.append(f"[PASS] 验证通过: 实际列数({total_columns}) = metadata声称({metadata_layer2})")
    else:
        audit_report.append(f"[FAIL] 验证失败: 实际列数({total_columns}) != metadata声称({metadata_layer2})")
        audit_report.append(f"  差异: {total_columns - metadata_layer2:+d} 列")

    audit_report.append("")

    # 关键配置检查
    audit_report.append("="*80)
    audit_report.append("四、关键配置详细检查")
    audit_report.append("="*80)

    # 1. SAR配置检查
    audit_report.append("\n[SAR金叉死叉配置检查]")
    sar_golden = layer2.get('SAR_GOLDEN_CROSS', {})
    sar_death = layer2.get('SAR_DEATH_CROSS', {})
    audit_report.append(f"  SAR_GOLDEN_CROSS信号对: {sar_golden.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  SAR_DEATH_CROSS信号对: {sar_death.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  SAR输出: {layer2.get('SAR_GOLDEN_CROSS', {}).get('output_template', [])}")

    # 2. DMA配置检查
    audit_report.append("\n[DMA配置检查]")
    dma = layer2.get('DMA', {})
    dma_golden = layer2.get('DMA_GOLDEN_CROSS', {})
    dma_death = layer2.get('DMA_DEATH_CROSS', {})
    audit_report.append(f"  DMA配置: {dma.get('params', {}).get('configs', [])}")
    audit_report.append(f"  DMA输出模板: {dma.get('output_template', [])}")
    audit_report.append(f"  DMA_GOLDEN_CROSS信号对: {dma_golden.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  DMA_DEATH_CROSS信号对: {dma_death.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  依赖关系检查:")
    audit_report.append(f"    DMA依赖: {dma.get('depends_on', {})}")
    audit_report.append(f"    DMA_GOLDEN_CROSS依赖: {dma_golden.get('depends_on', {})}")

    # 3. AROON配置检查
    audit_report.append("\n[AROON金叉死叉配置检查]")
    aroon_golden = layer2.get('AROON_GOLDEN_CROSS', {})
    aroon_death = layer2.get('AROON_DEATH_CROSS', {})
    audit_report.append(f"  AROON_GOLDEN_CROSS信号对: {aroon_golden.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  AROON_DEATH_CROSS信号对: {aroon_death.get('params', {}).get('signal_pairs', [])}")
    audit_report.append(f"  依赖的AROON: {aroon_golden.get('depends_on', {})}")

    # 4. CCI配置检查
    audit_report.append("\n[CCI高位事件配置检查]")
    cci_high = layer2.get('CCI_HIGH_LEVEL', {})
    audit_report.append(f"  配置: {cci_high.get('params', {}).get('configs', [])}")
    audit_report.append(f"  输出模板: {cci_high.get('output_template', [])}")
    audit_report.append(f"  描述: {cci_high.get('description', '')}")
    audit_report.append(f"  特殊说明: 高位事件定义为>300或<-300，6周期内穿越100/-100")

    # 5. KDJK配置检查
    audit_report.append("\n[KDJK连续周期配置检查]")
    kdjk_1m = layer2.get('KDJK_CONSECUTIVE_1M', {})
    kdjk_5m = layer2.get('KDJK_CONSECUTIVE_5M', {})
    kdjk_15m = layer2.get('KDJK_CONSECUTIVE_15M', {})

    audit_report.append(f"\n  KDJK_CONSECUTIVE_1M (1分钟):")
    audit_report.append(f"    周期配置: {len(kdjk_1m.get('params', {}).get('configs', []))} 个")
    for i, cfg in enumerate(kdjk_1m.get('params', {}).get('configs', [])):
        audit_report.append(f"      配置{i+1}: 高={cfg.get('threshold_high')}, 低={cfg.get('threshold_low')}, 连续周期={cfg.get('periods')}")

    audit_report.append(f"\n  KDJK_CONSECUTIVE_5M (5分钟):")
    audit_report.append(f"    周期配置: {len(kdjk_5m.get('params', {}).get('configs', []))} 个")
    for i, cfg in enumerate(kdjk_5m.get('params', {}).get('configs', [])):
        audit_report.append(f"      配置{i+1}: 高={cfg.get('threshold_high')}, 低={cfg.get('threshold_low')}, 连续周期={cfg.get('periods')}")

    audit_report.append(f"\n  KDJK_CONSECUTIVE_15M (15分钟):")
    audit_report.append(f"    周期配置: {len(kdjk_15m.get('params', {}).get('configs', []))} 个")
    for i, cfg in enumerate(kdjk_15m.get('params', {}).get('configs', [])):
        audit_report.append(f"      配置{i+1}: 高={cfg.get('threshold_high')}, 低={cfg.get('threshold_low')}, 连续周期={cfg.get('periods')}")

    audit_report.append(f"\n  关键约束说明:")
    audit_report.append(f"    - 1m周期: 6个连续周期")
    audit_report.append(f"    - 5m周期: 3个连续周期")
    audit_report.append(f"    - 15m周期: 3个连续周期")
    audit_report.append(f"    - 单周期计算时，只会计算其中一个时间周期的数据")

    audit_report.append("\n" + "="*80)
    audit_report.append("五、完整性总结")
    audit_report.append("="*80)

    audit_report.append(f"\n检查项目清单:")
    audit_report.append(f"  [OK] DMA因子: 配置数={len(layer2['DMA']['params']['configs'])} x 输出数={layer2['DMA']['outputs_per_config']} = {factors_analysis.get('DMA', 0)} 列")
    audit_report.append(f"  [OK] MACD金叉: 信号对数={len(layer2['MACD_GOLDEN_CROSS']['params']['signal_pairs'])} x 输出数={layer2['MACD_GOLDEN_CROSS']['outputs_per_pair']} = {factors_analysis.get('MACD_GOLDEN_CROSS', 0)} 列")
    audit_report.append(f"  [OK] MACD死叉: 信号对数={len(layer2['MACD_DEATH_CROSS']['params']['signal_pairs'])} x 输出数={layer2['MACD_DEATH_CROSS']['outputs_per_pair']} = {factors_analysis.get('MACD_DEATH_CROSS', 0)} 列")
    audit_report.append(f"  [OK] SAR金叉: 信号对数={len(layer2['SAR_GOLDEN_CROSS']['params']['signal_pairs'])} x 输出数={layer2['SAR_GOLDEN_CROSS']['outputs_per_pair']} = {factors_analysis.get('SAR_GOLDEN_CROSS', 0)} 列")
    audit_report.append(f"  [OK] SAR死叉: 信号对数={len(layer2['SAR_DEATH_CROSS']['params']['signal_pairs'])} x 输出数={layer2['SAR_DEATH_CROSS']['outputs_per_pair']} = {factors_analysis.get('SAR_DEATH_CROSS', 0)} 列")
    audit_report.append(f"  [OK] DMA金叉: 信号对数={len(layer2['DMA_GOLDEN_CROSS']['params']['signal_pairs'])} x 输出数={layer2['DMA_GOLDEN_CROSS']['outputs_per_pair']} = {factors_analysis.get('DMA_GOLDEN_CROSS', 0)} 列")
    audit_report.append(f"  [OK] DMA死叉: 信号对数={len(layer2['DMA_DEATH_CROSS']['params']['signal_pairs'])} x 输出数={layer2['DMA_DEATH_CROSS']['outputs_per_pair']} = {factors_analysis.get('DMA_DEATH_CROSS', 0)} 列")
    audit_report.append(f"  [OK] AROON金叉: 信号对数={len(layer2['AROON_GOLDEN_CROSS']['params']['signal_pairs'])} x 输出数={layer2['AROON_GOLDEN_CROSS']['outputs_per_pair']} = {factors_analysis.get('AROON_GOLDEN_CROSS', 0)} 列")
    audit_report.append(f"  [OK] AROON死叉: 信号对数={len(layer2['AROON_DEATH_CROSS']['params']['signal_pairs'])} x 输出数={layer2['AROON_DEATH_CROSS']['outputs_per_pair']} = {factors_analysis.get('AROON_DEATH_CROSS', 0)} 列")
    audit_report.append(f"  [OK] CCI高位: 配置数={len(layer2['CCI_HIGH_LEVEL']['params']['configs'])} x 输出数={layer2['CCI_HIGH_LEVEL']['outputs_per_config']} = {factors_analysis.get('CCI_HIGH_LEVEL', 0)} 列")
    audit_report.append(f"  [OK] KDJK_1M: 配置数={len(layer2['KDJK_CONSECUTIVE_1M']['params']['configs'])} x 输出数={layer2['KDJK_CONSECUTIVE_1M']['outputs_per_config']} = {factors_analysis.get('KDJK_CONSECUTIVE_1M', 0)} 列")
    audit_report.append(f"  [OK] KDJK_5M: 配置数={len(layer2['KDJK_CONSECUTIVE_5M']['params']['configs'])} x 输出数={layer2['KDJK_CONSECUTIVE_5M']['outputs_per_config']} = {factors_analysis.get('KDJK_CONSECUTIVE_5M', 0)} 列")
    audit_report.append(f"  [OK] KDJK_15M: 配置数={len(layer2['KDJK_CONSECUTIVE_15M']['params']['configs'])} x 输出数={layer2['KDJK_CONSECUTIVE_15M']['outputs_per_config']} = {factors_analysis.get('KDJK_CONSECUTIVE_15M', 0)} 列")

    audit_report.append(f"\n最终审计结论:")
    if total_columns == metadata_layer2:
        audit_report.append(f"  状态: [PASS] 配置完整")
        audit_report.append(f"  总列数: {total_columns} 列")
        audit_report.append(f"  与metadata匹配: 是")
    else:
        audit_report.append(f"  状态: [FAIL] 配置不完整或不匹配")
        audit_report.append(f"  实际列数: {total_columns} 列")
        audit_report.append(f"  metadata声称: {metadata_layer2} 列")
        audit_report.append(f"  差异: {total_columns - metadata_layer2:+d} 列")

    audit_report.append("\n" + "="*80)

    # 输出到文件
    output_file = "AGENT2_LAYER2_AUDIT.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(audit_report))

    print('\n'.join(audit_report))
    print(f"\n审计报告已保存到: {output_file}")

if __name__ == '__main__':
    main()
