#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0验证 Agent 3: 测试P0因子计算"""

import sys
from pathlib import Path

base_dir = Path('C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores')
sys.path.insert(0, str(base_dir))

output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_calculation_test.txt')

print("P0 Agent 3: 测试P0因子计算...")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("="*80 + "\n")
    f.write("P0因子计算测试报告\n")
    f.write("="*80 + "\n\n")

    try:
        # 1. 导入模块测试
        f.write("【模块导入测试】\n")

        try:
            from factors_3layer_main import calculate_all_factors_3layer
            f.write("  ✅ factors_3layer_main.calculate_all_factors_3layer\n")
        except Exception as e:
            f.write(f"  ❌ factors_3layer_main导入失败: {e}\n")
            raise

        try:
            from layer3_combination_calculator import calculate_layer3_factors
            f.write("  ✅ layer3_combination_calculator.calculate_layer3_factors\n")
        except Exception as e:
            f.write(f"  ❌ layer3_combination_calculator导入失败: {e}\n")

        # 2. 生成测试数据
        f.write("\n【生成测试数据】\n")
        import pandas as pd
        import numpy as np

        np.random.seed(42)
        dates = pd.date_range('2025-01-01', periods=200, freq='1min')
        df = pd.DataFrame({
            'datetime': dates,
            'open': np.random.randn(200).cumsum() + 100,
            'high': np.random.randn(200).cumsum() + 101,
            'low': np.random.randn(200).cumsum() + 99,
            'close': np.random.randn(200).cumsum() + 100,
            'volume': np.random.randint(1000, 10000, 200)
        })
        f.write(f"  ✅ 生成测试数据: {len(df)}条\n")

        # 3. 计算因子（单周期，测试Layer3）
        f.write("\n【计算因子（单周期）】\n")
        try:
            factors = calculate_all_factors_3layer(
                df,
                n_jobs=4,  # 使用4核测试
                multiperiod=False,
                warmup_periods=50
            )
            f.write(f"  ✅ 因子计算成功\n")
            f.write(f"  数据行数: {len(factors)}\n")
            f.write(f"  因子列数: {len(factors.columns)}\n")

            # 4. 检查P0因子列
            f.write("\n【P0因子列检查】\n")
            p0_columns = [col for col in factors.columns if 'p0' in col.lower()]

            if p0_columns:
                f.write(f"  ✅ 找到 {len(p0_columns)} 个P0因子列\n\n")
                f.write(f"  P0因子列表:\n")
                for col in p0_columns[:20]:  # 显示前20个
                    f.write(f"    - {col}\n")
                if len(p0_columns) > 20:
                    f.write(f"    ... 还有 {len(p0_columns) - 20} 个\n")

                # 5. P0因子数据统计
                f.write("\n【P0因子数据统计】\n")
                for col in p0_columns[:5]:  # 前5个P0因子
                    f.write(f"\n  {col}:\n")
                    f.write(f"    数据类型: {factors[col].dtype}\n")
                    f.write(f"    非NaN值: {factors[col].notna().sum()}\n")
                    f.write(f"    NaN值: {factors[col].isna().sum()}\n")
                    f.write(f"    唯一值数: {factors[col].nunique()}\n")

                    # 显示值分布
                    if factors[col].notna().sum() > 0:
                        value_counts = factors[col].value_counts().head(5)
                        f.write(f"    值分布（前5）:\n")
                        for val, count in value_counts.items():
                            f.write(f"      {val}: {count}次\n")
            else:
                f.write(f"  ⚠️ 未找到P0因子列\n")
                f.write(f"\n  所有列名（前50）:\n")
                for col in factors.columns[:50]:
                    f.write(f"    - {col}\n")

        except Exception as e:
            f.write(f"  ❌ 因子计算失败: {e}\n")
            import traceback
            f.write(f"\n错误详情:\n{traceback.format_exc()}\n")

    except Exception as e:
        f.write(f"\n❌ 测试失败: {e}\n")
        import traceback
        f.write(f"\n错误详情:\n{traceback.format_exc()}\n")

    f.write("\n" + "="*80 + "\n")

print(f"P0 Agent 3: 完成，输出: {output_file}")
