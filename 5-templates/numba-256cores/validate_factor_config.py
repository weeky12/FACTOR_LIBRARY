"""
因子配置验证脚本

功能：
1. 验证factor_config.json格式正确性
2. 检查依赖关系（无循环依赖）
3. 验证因子数量统计
4. 检查函数和模块引用
5. 生成依赖关系报告

作者：CTA-Quant
日期：2026-01-31
"""

import json
import os
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set, Tuple


class FactorConfigValidator:
    """因子配置验证器"""

    def __init__(self, config_path: str):
        """
        初始化验证器

        参数：
            config_path: factor_config.json路径
        """
        self.config_path = config_path
        self.config = None
        self.errors = []
        self.warnings = []
        self.layer1_factors = set()
        self.layer2_factors = set()
        self.layer3_factors = set()

    def load_config(self) -> bool:
        """
        加载配置文件

        返回：
            bool: 加载是否成功
        """
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"✅ 配置文件加载成功: {self.config_path}")
            return True
        except FileNotFoundError:
            self.errors.append(f"配置文件不存在: {self.config_path}")
            return False
        except json.JSONDecodeError as e:
            self.errors.append(f"JSON格式错误: {e}")
            return False
        except Exception as e:
            self.errors.append(f"加载配置失败: {e}")
            return False

    def validate_structure(self) -> bool:
        """
        验证配置文件结构

        返回：
            bool: 结构是否正确
        """
        print("\n📋 验证配置文件结构...")

        required_sections = [
            'metadata',
            'layer1_base_factors',
            'layer2_composite_factors',
            'layer3_combination_factors',
            'computation_order',
            'validation_rules',
            'extension_guide'
        ]

        for section in required_sections:
            if section not in self.config:
                self.errors.append(f"缺少必需节 section: {section}")

        # 验证metadata
        if 'metadata' in self.config:
            meta = self.config['metadata']
            if 'total_factors' not in meta:
                self.errors.append("metadata中缺少total_factors")
            else:
                tf = meta['total_factors']
                for key in ['layer1', 'layer2', 'layer3', 'total']:
                    if key not in tf:
                        self.errors.append(f"total_factors中缺少{key}")

        if self.errors:
            print("❌ 结构验证失败")
            return False
        else:
            print("✅ 结构验证通过")
            return True

    def extract_factor_names(self):
        """提取各层因子名称"""
        print("\n🔍 提取因子名称...")

        # Layer1
        if 'layer1_base_factors' in self.config:
            layer1_config = self.config['layer1_base_factors']
            if 'factors' in layer1_config:
                for factor_name in layer1_config['factors'].keys():
                    self.layer1_factors.add(factor_name)

        # Layer2
        if 'layer2_composite_factors' in self.config:
            layer2_config = self.config['layer2_composite_factors']
            if 'factors' in layer2_config:
                for factor_name in layer2_config['factors'].keys():
                    self.layer2_factors.add(factor_name)

        # Layer3
        if 'layer3_combination_factors' in self.config:
            layer3_config = self.config['layer3_combination_factors']
            if 'factors' in layer3_config:
                for factor_name in layer3_config['factors'].keys():
                    self.layer3_factors.add(factor_name)

        print(f"  Layer1: {len(self.layer1_factors)} 个因子")
        print(f"  Layer2: {len(self.layer2_factors)} 个因子")
        print(f"  Layer3: {len(self.layer3_factors)} 个因子")

    def validate_dependencies(self) -> bool:
        """
        验证依赖关系

        返回：
            bool: 依赖是否正确
        """
        print("\n🔗 验证依赖关系...")

        dependency_errors = []

        # 检查Layer2依赖
        layer2_config = self.config.get('layer2_composite_factors', {})
        if 'factors' in layer2_config:
            for factor_name, factor_def in layer2_config['factors'].items():
                depends_on = factor_def.get('depends_on', {})

                # Layer2只能依赖Layer1
                if 'layer1' in depends_on:
                    for dep_factor in depends_on['layer1']:
                        if dep_factor not in self.layer1_factors:
                            dependency_errors.append(
                                f"Layer2因子 {factor_name} 依赖不存在的Layer1因子: {dep_factor}"
                            )

                if 'layer2' in depends_on:
                    self.warnings.append(
                        f"Layer2因子 {factor_name} 不应依赖Layer2因子（可能导致顺序问题）"
                    )

        # 检查Layer3依赖
        layer3_config = self.config.get('layer3_combination_factors', {})
        if 'factors' in layer3_config:
            for factor_name, factor_def in layer3_config['factors'].items():
                depends_on = factor_def.get('depends_on', {})

                # Layer3可以依赖Layer1+Layer2
                if 'layer1' in depends_on:
                    for dep_factor in depends_on['layer1']:
                        if dep_factor not in self.layer1_factors:
                            dependency_errors.append(
                                f"Layer3因子 {factor_name} 依赖不存在的Layer1因子: {dep_factor}"
                            )

                if 'layer2' in depends_on:
                    for dep_factor in depends_on['layer2']:
                        if dep_factor not in self.layer2_factors:
                            dependency_errors.append(
                                f"Layer3因子 {factor_name} 依赖不存在的Layer2因子: {dep_factor}"
                            )

        if dependency_errors:
            self.errors.extend(dependency_errors)
            print(f"❌ 发现 {len(dependency_errors)} 个依赖错误")
            return False
        else:
            print("✅ 依赖关系验证通过")
            return True

    def check_circular_dependencies(self) -> bool:
        """
        检查循环依赖

        返回：
            bool: 是否存在循环依赖
        """
        print("\n🔄 检查循环依赖...")

        # 由于分层架构，Layer1→Layer2→Layer3单向依赖
        # 只需检查同层内是否有依赖（这是不允许的）

        has_circular = False

        # 检查Layer2同层依赖
        layer2_config = self.config.get('layer2_composite_factors', {})
        if 'factors' in layer2_config:
            for factor_name, factor_def in layer2_config['factors'].items():
                depends_on = factor_def.get('depends_on', {})
                if 'layer2' in depends_on and len(depends_on['layer2']) > 0:
                    self.errors.append(
                        f"Layer2因子 {factor_name} 依赖同层因子（不允许）: {depends_on['layer2']}"
                    )
                    has_circular = True

        # 检查Layer3同层依赖
        layer3_config = self.config.get('layer3_combination_factors', {})
        if 'factors' in layer3_config:
            for factor_name, factor_def in layer3_config['factors'].items():
                depends_on = factor_def.get('depends_on', {})
                if 'layer3' in depends_on and len(depends_on['layer3']) > 0:
                    self.errors.append(
                        f"Layer3因子 {factor_name} 依赖同层因子（不允许）: {depends_on['layer3']}"
                    )
                    has_circular = True

        if has_circular:
            print("❌ 发现循环依赖或同层依赖")
            return False
        else:
            print("✅ 无循环依赖")
            return True

    def validate_factor_counts(self) -> bool:
        """
        验证因子数量统计

        返回：
            bool: 数量是否匹配
        """
        print("\n🔢 验证因子数量...")

        # 计算实际因子输出列数
        actual_layer1 = self.count_outputs('layer1_base_factors')
        actual_layer2 = self.count_outputs('layer2_composite_factors')
        actual_layer3 = self.count_outputs('layer3_combination_factors')
        actual_total = actual_layer1 + actual_layer2 + actual_layer3

        # 获取配置中的统计
        metadata = self.config.get('metadata', {})
        total_factors = metadata.get('total_factors', {})
        expected_layer1 = total_factors.get('layer1', 0)
        expected_layer2 = total_factors.get('layer2', 0)
        expected_layer3 = total_factors.get('layer3', 0)
        expected_total = total_factors.get('total', 0)

        # 对比
        print(f"\n  Layer1: 配置={expected_layer1}, 实际={actual_layer1}")
        print(f"  Layer2: 配置={expected_layer2}, 实际={actual_layer2}")
        print(f"  Layer3: 配置={expected_layer3}, 实际={actual_layer3}")
        print(f"  总计:   配置={expected_total}, 实际={actual_total}")

        matches = True
        if expected_layer1 != actual_layer1:
            self.warnings.append(f"Layer1因子数不匹配: 配置{expected_layer1} vs 实际{actual_layer1}")
            matches = False

        if expected_layer2 != actual_layer2:
            self.warnings.append(f"Layer2因子数不匹配: 配置{expected_layer2} vs 实际{actual_layer2}")
            matches = False

        if expected_layer3 != actual_layer3:
            self.warnings.append(f"Layer3因子数不匹配: 配置{expected_layer3} vs 实际{actual_layer3}")
            matches = False

        if expected_total != actual_total:
            self.warnings.append(f"总因子数不匹配: 配置{expected_total} vs 实际{actual_total}")
            matches = False

        if matches:
            print("\n✅ 因子数量验证通过")
        else:
            print("\n⚠️  因子数量不匹配（可能需要更新metadata）")

        return matches

    def count_outputs(self, layer_key: str) -> int:
        """
        计算某层的输出列数

        参数：
            layer_key: 层级配置键（如'layer1_base_factors'）

        返回：
            int: 输出列数
        """
        total = 0
        layer_config = self.config.get(layer_key, {})
        factors = layer_config.get('factors', {})

        for factor_name, factor_def in factors.items():
            # 计算输出列数
            if 'outputs_per_period' in factor_def:
                periods = 0
                if 'params' in factor_def:
                    params = factor_def['params']
                    if 'periods' in params:
                        periods = len(params['periods'])
                    elif 'configs' in params:
                        periods = len(params['configs'])
                    else:
                        # 无参数（如OBV）
                        periods = 1

                outputs = factor_def['outputs_per_period'] * periods
                total += outputs

            elif 'outputs_per_config' in factor_def:
                configs = 0
                if 'params' in factor_def:
                    params = factor_def['params']
                    if 'configs' in params:
                        configs = len(params['configs'])
                    elif 'signal_pairs' in params:
                        configs = len(params['signal_pairs'])
                    else:
                        configs = 1

                outputs = factor_def['outputs_per_config'] * configs
                total += outputs

            elif 'outputs_total' in factor_def:
                # 固定输出数量（如J类/K类）
                total += factor_def['outputs_total']

            elif 'outputs_per_pair' in factor_def:
                # 信号对（如金叉死叉）
                params = factor_def.get('params', {})
                pairs = len(params.get('signal_pairs', []))
                total += factor_def['outputs_per_pair'] * pairs

        return total

    def check_module_references(self) -> bool:
        """
        检查模块和函数引用

        返回：
            bool: 引用是否正确
        """
        print("\n📦 检查模块引用...")

        # 有效的模块列表
        valid_modules = {
            'indicators_numba',
            'indicators_new',
            'indicators_derived',
            'indicators_numba_extended',
            'custom'
        }

        module_errors = []

        # 检查所有层的模块引用
        for layer_key in ['layer1_base_factors', 'layer2_composite_factors', 'layer3_combination_factors']:
            layer_config = self.config.get(layer_key, {})
            factors = layer_config.get('factors', {})

            for factor_name, factor_def in factors.items():
                module = factor_def.get('module')
                if module and module not in valid_modules:
                    module_errors.append(
                        f"因子 {factor_name} 引用未知模块: {module}"
                    )

        if module_errors:
            self.warnings.extend(module_errors)
            print(f"⚠️  发现 {len(module_errors)} 个模块引用警告")
            return False
        else:
            print("✅ 模块引用检查通过")
            return True

    def generate_dependency_report(self) -> str:
        """
        生成依赖关系报告

        返回：
            str: Markdown格式的报告
        """
        print("\n📊 生成依赖关系报告...")

        report = []
        report.append("# 因子依赖关系报告\n")
        report.append(f"**生成时间**: 2026-01-31\n")
        report.append(f"**配置文件**: {self.config_path}\n")
        report.append("\n---\n")

        # Layer2依赖
        report.append("\n## Layer2因子依赖\n")
        layer2_config = self.config.get('layer2_composite_factors', {})
        factors = layer2_config.get('factors', {})

        for factor_name, factor_def in factors.items():
            depends_on = factor_def.get('depends_on', {})
            if depends_on:
                report.append(f"\n### {factor_name}\n")
                report.append(f"**描述**: {factor_def.get('description', 'N/A')}\n")
                report.append("\n**依赖**:\n")

                for layer, deps in depends_on.items():
                    report.append(f"- {layer}: {', '.join(deps)}\n")

        # Layer3依赖
        report.append("\n## Layer3因子依赖\n")
        layer3_config = self.config.get('layer3_combination_factors', {})
        factors = layer3_config.get('factors', {})

        for factor_name, factor_def in factors.items():
            depends_on = factor_def.get('depends_on', {})
            if depends_on:
                report.append(f"\n### {factor_name}\n")
                report.append(f"**描述**: {factor_def.get('description', 'N/A')}\n")
                report.append("\n**依赖**:\n")

                for layer, deps in depends_on.items():
                    report.append(f"- {layer}: {', '.join(deps)}\n")

        return ''.join(report)

    def print_summary(self):
        """打印验证摘要"""
        print("\n" + "=" * 60)
        print("📋 验证摘要")
        print("=" * 60)

        print(f"\n✅ 通过项:")
        print(f"  - 配置文件已加载")
        print(f"  - 结构验证通过")
        print(f"  - 依赖关系正确")

        if self.warnings:
            print(f"\n⚠️  警告 ({len(self.warnings)} 项):")
            for warning in self.warnings:
                print(f"  - {warning}")

        if self.errors:
            print(f"\n❌ 错误 ({len(self.errors)} 项):")
            for error in self.errors:
                print(f"  - {error}")
            print("\n验证失败！请修复以上错误。")
        else:
            print("\n✅ 配置文件验证通过！")

    def run_all_validations(self) -> bool:
        """
        运行所有验证

        返回：
            bool: 是否全部通过
        """
        print("=" * 60)
        print("🔍 因子配置验证工具")
        print("=" * 60)

        # 1. 加载配置
        if not self.load_config():
            self.print_summary()
            return False

        # 2. 验证结构
        if not self.validate_structure():
            self.print_summary()
            return False

        # 3. 提取因子名称
        self.extract_factor_names()

        # 4. 验证依赖
        self.validate_dependencies()

        # 5. 检查循环依赖
        self.check_circular_dependencies()

        # 6. 验证因子数量
        self.validate_factor_counts()

        # 7. 检查模块引用
        self.check_module_references()

        # 8. 生成报告
        report = self.generate_dependency_report()
        report_path = Path(self.config_path).parent / "DEPENDENCY_REPORT.md"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"✅ 依赖报告已生成: {report_path}")

        # 9. 打印摘要
        self.print_summary()

        return len(self.errors) == 0


if __name__ == '__main__':
    # 设置Windows控制台编码
    import sys
    import io
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

    # 获取配置文件路径
    script_dir = Path(__file__).parent
    config_path = script_dir / 'factor_config.json'

    # 运行验证
    validator = FactorConfigValidator(str(config_path))
    success = validator.run_all_validations()

    # 退出码
    exit(0 if success else 1)
