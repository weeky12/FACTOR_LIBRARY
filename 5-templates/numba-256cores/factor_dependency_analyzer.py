#!/usr/bin/env python3
"""
因子依赖关系分析器

功能：
1. 分析给定20个因子索引的依赖关系
2. 确定最小计算集合（包括依赖的Layer1/Layer2因子）
3. 生成优化的计算函数

示例：
    analyzer = FactorDependencyAnalyzer()
    required_factors = analyzer.analyze([2, 13, 16, ...])

    print(f"选中因子: 20个")
    print(f"需要计算: {len(required_factors)}个")
    print(f"节省算力: {(684-len(required_factors))/684:.1%}")
"""

import numpy as np
from typing import List, Set, Dict, Tuple
import pandas as pd


class FactorDependencyAnalyzer:
    """因子依赖关系分析器"""

    def __init__(self):
        # 三层因子结构（228个基础因子 × 3周期）
        self.layer1_count = 77   # Layer1基础因子
        self.layer2_count = 37   # Layer2复合因子
        self.layer3_count = 114  # Layer3组合因子
        self.total_per_period = 228  # 每周期总因子数

        # Layer2对Layer1的依赖（示例，需要根据实际代码完善）
        self.layer2_depends_on_layer1 = {
            # Layer2索引 → 依赖的Layer1索引集合
            # 例如：DMA依赖于close、ma等
            # 这里简化处理，假设每个Layer2平均依赖3个Layer1
        }

        # Layer3对Layer1/Layer2的依赖
        self.layer3_depends_on = {
            # Layer3索引 → 依赖的Layer1+Layer2索引集合
        }

    def get_layer_and_offset(self, factor_idx: int) -> Tuple[int, int]:
        """
        获取因子的层级和周期内偏移

        参数:
            factor_idx: 0-683的因子索引

        返回:
            (layer, offset_in_period)
            layer: 1/2/3
            offset_in_period: 该层内的偏移量
        """
        # 确定周期（0-227: 1m, 228-455: 5m, 456-683: 15m）
        period_idx = factor_idx // self.total_per_period
        in_period_offset = factor_idx % self.total_per_period

        # 确定层级
        if in_period_offset < self.layer1_count:
            layer = 1
            offset = in_period_offset
        elif in_period_offset < self.layer1_count + self.layer2_count:
            layer = 2
            offset = in_period_offset - self.layer1_count
        else:
            layer = 3
            offset = in_period_offset - self.layer1_count - self.layer2_count

        return layer, offset, period_idx

    def analyze(self, selected_indices: List[int]) -> Dict:
        """
        分析选中因子的依赖关系

        返回:
            {
                'selected': 选中的因子索引,
                'required_layer1': 需要计算的Layer1因子,
                'required_layer2': 需要计算的Layer2因子,
                'required_layer3': 需要计算的Layer3因子,
                'total_required': 总共需要计算的因子数,
                'optimization_ratio': 优化比例（节省的算力）
            }
        """
        selected = set(selected_indices)
        required_layer1 = set()
        required_layer2 = set()
        required_layer3 = set()

        # 遍历选中的因子
        for idx in selected:
            layer, offset, period = self.get_layer_and_offset(idx)

            if layer == 1:
                # Layer1因子直接加入
                required_layer1.add(idx)

            elif layer == 2:
                # Layer2因子 + 其依赖的Layer1
                required_layer2.add(idx)

                # 获取该Layer2因子依赖的Layer1（简化处理）
                # 实际需要根据factors_3layer_main.py的逻辑分析
                base_offset = offset
                # 假设Layer2平均依赖3个相邻的Layer1
                for i in range(max(0, base_offset-1), min(self.layer1_count, base_offset+2)):
                    dep_idx = period * self.total_per_period + i
                    required_layer1.add(dep_idx)

            elif layer == 3:
                # Layer3因子 + 其依赖的Layer1+Layer2
                required_layer3.add(idx)

                # Layer3通常依赖多个Layer1和Layer2（简化处理）
                # P0因子等需要特殊处理

                # 假设Layer3平均依赖5个Layer1和2个Layer2
                base_offset = offset
                for i in range(max(0, base_offset-2), min(self.layer1_count, base_offset+3)):
                    dep_idx = period * self.total_per_period + i
                    required_layer1.add(dep_idx)

                for i in range(max(0, base_offset-1), min(self.layer2_count, base_offset+1)):
                    dep_idx = period * self.total_per_period + self.layer1_count + i
                    required_layer2.add(dep_idx)

        total_required = len(required_layer1) + len(required_layer2) + len(required_layer3)
        optimization_ratio = (684 - total_required) / 684

        return {
            'selected': list(selected),
            'required_layer1': list(required_layer1),
            'required_layer2': list(required_layer2),
            'required_layer3': list(required_layer3),
            'total_required': total_required,
            'optimization_ratio': optimization_ratio,
            'summary': {
                'selected_count': len(selected),
                'layer1_count': len(required_layer1),
                'layer2_count': len(required_layer2),
                'layer3_count': len(required_layer3),
                'total_count': total_required,
                'saved_ratio': f"{optimization_ratio:.1%}"
            }
        }

    def generate_optimized_calculator(self, analysis_result: Dict, output_path: str):
        """
        生成优化的因子计算函数

        生成一个只计算必要因子的函数，避免计算全部684列
        """
        code = f'''#!/usr/bin/env python3
"""
优化的因子计算器（仅计算必要的{analysis_result['total_required']}个因子）

自动生成，请勿手动修改
"""

import numpy as np
import pandas as pd
from factors_3layer_main import calculate_layer1_factors, calculate_layer2_factors, calculate_layer3_factors


def calculate_selected_factors(df: pd.DataFrame) -> pd.DataFrame:
    """
    只计算选中策略需要的因子

    优化效果：
    - 原始: 684列因子
    - 优化: {analysis_result['total_required']}列因子
    - 节省: {analysis_result['optimization_ratio']:.1%}算力

    参数:
        df: K线数据（必须包含open, high, low, close, volume）

    返回:
        factors_df: 只包含必要因子的DataFrame
    """
    # Step 1: 计算Layer1（只计算需要的{len(analysis_result['required_layer1'])}个）
    layer1_indices = {analysis_result['required_layer1']}
    layer1_factors = calculate_layer1_factors(df, only_indices=layer1_indices)

    # Step 2: 计算Layer2（只计算需要的{len(analysis_result['required_layer2'])}个）
    layer2_indices = {analysis_result['required_layer2']}
    layer2_factors = calculate_layer2_factors(layer1_factors, only_indices=layer2_indices)

    # Step 3: 计算Layer3（只计算需要的{len(analysis_result['required_layer3'])}个）
    layer3_indices = {analysis_result['required_layer3']}
    layer3_factors = calculate_layer3_factors(layer1_factors, layer2_factors, only_indices=layer3_indices)

    # Step 4: 合并所有因子
    all_factors = pd.concat([layer1_factors, layer2_factors, layer3_factors], axis=1)

    return all_factors


def get_factor_indices_mapping():
    """
    获取优化后因子索引到原始684列索引的映射

    返回:
        dict: {{优化后索引: 原始索引}}
    """
    return {analysis_result['selected']}
'''

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(code)

        print(f"✅ 优化计算器已生成: {output_path}")


# 使用示例
if __name__ == '__main__':
    # SC00最优个体的因子索引
    sc00_best_factors = [
        2, 13, 16, 45, 48, 49, 58, 62, 69, 73, 76, 81,  # P0因子
        119, 238, 280, 398, 543, 546, 553, 645           # 非P0因子
    ]

    analyzer = FactorDependencyAnalyzer()
    result = analyzer.analyze(sc00_best_factors)

    print("="*80)
    print("因子依赖分析结果")
    print("="*80)
    print(f"选中因子数: {result['summary']['selected_count']}")
    print(f"需要计算:")
    print(f"  - Layer1: {result['summary']['layer1_count']}个")
    print(f"  - Layer2: {result['summary']['layer2_count']}个")
    print(f"  - Layer3: {result['summary']['layer3_count']}个")
    print(f"  - 总计: {result['summary']['total_count']}个")
    print(f"\n算力节省: {result['summary']['saved_ratio']}")
    print("="*80)

    # 生成优化计算器
    analyzer.generate_optimized_calculator(result, 'calculate_sc00_factors_optimized.py')
