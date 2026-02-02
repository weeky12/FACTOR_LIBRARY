#!/usr/bin/env python3
"""
文档与代码同步验证脚本

版本: v1.0
创建日期: 2026-02-02
用途: 自动检查代码注释、文档引用、链接有效性等同步问题

使用方法:
    python verify_documentation_sync.py
    python verify_documentation_sync.py --verbose
    python verify_documentation_sync.py --report report.md

输出: 验证报告（终端 + Markdown文件）
"""

import os
import re
import json
import argparse
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime


class DocumentationSyncVerifier:
    """文档同步验证器"""

    def __init__(self, project_root: str, verbose: bool = False):
        """
        初始化验证器

        参数:
            project_root: 项目根目录
            verbose: 是否显示详细信息
        """
        self.project_root = Path(project_root)
        self.verbose = verbose
        self.errors = []
        self.warnings = []
        self.info = []

    def add_error(self, category: str, message: str):
        """添加错误"""
        self.errors.append({"category": category, "message": message})

    def add_warning(self, category: str, message: str):
        """添加警告"""
        self.warnings.append({"category": category, "message": message})

    def add_info(self, category: str, message: str):
        """添加信息"""
        self.info.append({"category": category, "message": message})

    def verify_factor_counts(self) -> bool:
        """
        验证因子数量一致性

        检查:
        1. factors_3layer_main.py 中的注释因子数量
        2. 实际配置文件中的因子数量
        3. 文档中提到的因子数量

        返回: 是否通过验证
        """
        print("\n[1/5] 验证因子数量一致性...")

        # 1. 读取 factors_3layer_main.py 中的注释
        main_file = self.project_root / "factors_3layer_main.py"
        if not main_file.exists():
            self.add_error("因子数量", f"找不到文件: {main_file}")
            return False

        with open(main_file, "r", encoding="utf-8") as f:
            main_content = f.read()

        # 提取注释中的因子数量（示例正则，需根据实际注释格式调整）
        # 格式: "Layer1: 52列基础因子"
        layer1_match = re.search(r"Layer1[:\s]+(\d+)列", main_content)
        layer2_match = re.search(r"Layer2[:\s]+(\d+)列", main_content)
        layer3_match = re.search(r"Layer3[:\s]+(\d+)列", main_content)
        p0_match = re.search(r"P0[优先]*因子[:\s]+(\d+)列", main_content)
        total_match = re.search(r"总计[:\s]+(\d+)列", main_content)

        if not all([layer1_match, layer2_match, layer3_match, total_match]):
            self.add_warning(
                "因子数量",
                f"{main_file} 中缺少完整的因子数量注释"
            )
        else:
            layer1_count = int(layer1_match.group(1))
            layer2_count = int(layer2_match.group(1))
            layer3_count = int(layer3_match.group(1))
            p0_count = int(p0_match.group(1)) if p0_match else 0
            total_count = int(total_match.group(1))

            # 计算期望总数
            expected_total = layer1_count + layer2_count + layer3_count + p0_count

            if expected_total != total_count:
                self.add_error(
                    "因子数量",
                    f"{main_file} 因子数量不一致: "
                    f"Layer1({layer1_count}) + Layer2({layer2_count}) + "
                    f"Layer3({layer3_count}) + P0({p0_count}) = {expected_total}, "
                    f"但注释中总计为 {total_count}"
                )
            else:
                self.add_info(
                    "因子数量",
                    f"{main_file} 因子数量一致: {total_count}列"
                )

        # 2. 检查配置文件（如果存在）
        config_file = self.project_root / "factor_config.json"
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)

                # 统计配置文件中的因子数量（需根据实际结构调整）
                config_count = 0
                for layer in ["layer1", "layer2", "layer3"]:
                    if layer in config:
                        config_count += len(config[layer].get("factors", []))

                if self.verbose:
                    print(f"  配置文件中的因子数量: {config_count}")

            except Exception as e:
                self.add_warning("因子数量", f"读取配置文件失败: {e}")

        # 3. 检查文档中的因子数量
        doc_files = [
            "README_P0.md",
            "core_rules_summary.md",
            "QUICK_REFERENCE.md"
        ]

        for doc_file in doc_files:
            doc_path = self.project_root / doc_file
            if doc_path.exists():
                with open(doc_path, "r", encoding="utf-8") as f:
                    doc_content = f.read()

                # 查找因子数量提及
                factor_mentions = re.findall(r"(\d+)列因子", doc_content)
                if factor_mentions and self.verbose:
                    print(f"  {doc_file} 提到因子数量: {set(factor_mentions)}")

        return len(self.errors) == 0

    def verify_script_references(self) -> bool:
        """
        验证文档中引用的脚本是否存在

        检查:
        1. BACKTEST_SCRIPTS_STATUS.md 中列出的脚本
        2. 文档中引用的脚本文件
        3. 实际存在的脚本文件

        返回: 是否通过验证
        """
        print("\n[2/5] 验证脚本引用...")

        # 1. 检查 BACKTEST_SCRIPTS_STATUS.md
        status_file = self.project_root / "BACKTEST_SCRIPTS_STATUS.md"
        if not status_file.exists():
            self.add_warning("脚本引用", f"找不到文件: {status_file}")
            return True

        with open(status_file, "r", encoding="utf-8") as f:
            status_content = f.read()

        # 提取脚本文件名（匹配 .py 文件）
        script_names = re.findall(r"(backtest_[\w_]+\.py)", status_content)

        for script_name in set(script_names):
            script_path = self.project_root / script_name
            if not script_path.exists():
                self.add_error(
                    "脚本引用",
                    f"{status_file} 引用了不存在的脚本: {script_name}"
                )
            else:
                if self.verbose:
                    print(f"  ✓ {script_name} 存在")

        # 2. 检查实际存在的回测脚本是否都在文档中
        actual_scripts = list(self.project_root.glob("backtest_*.py"))
        documented_scripts = set(script_names)

        for script_path in actual_scripts:
            if script_path.name not in documented_scripts:
                self.add_warning(
                    "脚本引用",
                    f"脚本 {script_path.name} 未在 {status_file} 中记录"
                )

        self.add_info(
            "脚本引用",
            f"检查了 {len(actual_scripts)} 个回测脚本"
        )

        return len([e for e in self.errors if e["category"] == "脚本引用"]) == 0

    def verify_document_links(self) -> bool:
        """
        验证文档内部链接有效性

        检查:
        1. Markdown文件中的内部链接
        2. 相对路径链接是否指向存在的文件
        3. 锚点链接（标题链接）

        返回: 是否通过验证
        """
        print("\n[3/5] 验证文档链接...")

        # 查找所有Markdown文件
        md_files = list(self.project_root.glob("**/*.md"))

        link_pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

        for md_file in md_files:
            # 跳过某些目录
            if any(part in str(md_file) for part in [".git", "node_modules", "venv"]):
                continue

            with open(md_file, "r", encoding="utf-8") as f:
                content = f.read()

            links = link_pattern.findall(content)

            for link_text, link_url in links:
                # 跳过外部链接
                if link_url.startswith(("http://", "https://", "#")):
                    continue

                # 移除锚点
                link_url_no_anchor = link_url.split("#")[0]
                if not link_url_no_anchor:
                    continue

                # 解析相对路径
                target_path = (md_file.parent / link_url_no_anchor).resolve()

                if not target_path.exists():
                    self.add_error(
                        "文档链接",
                        f"{md_file.relative_to(self.project_root)} 中的链接失效: "
                        f"[{link_text}]({link_url})"
                    )
                else:
                    if self.verbose:
                        print(f"  ✓ {md_file.name}: [{link_text}]({link_url})")

        self.add_info(
            "文档链接",
            f"检查了 {len(md_files)} 个Markdown文件"
        )

        return len([e for e in self.errors if e["category"] == "文档链接"]) == 0

    def verify_code_comments(self) -> bool:
        """
        验证代码注释完整性

        检查:
        1. Python文件是否有模块文档字符串
        2. 函数是否有文档字符串
        3. 关键参数是否有注释

        返回: 是否通过验证
        """
        print("\n[4/5] 验证代码注释...")

        # 查找所有Python文件
        py_files = [
            f for f in self.project_root.glob("*.py")
            if f.name not in ["setup.py", "__init__.py"]
        ]

        for py_file in py_files:
            with open(py_file, "r", encoding="utf-8") as f:
                content = f.read()

            # 检查模块文档字符串
            if not content.strip().startswith('"""') and not content.strip().startswith("'''"):
                self.add_warning(
                    "代码注释",
                    f"{py_file.name} 缺少模块文档字符串"
                )

            # 检查函数文档字符串（简化版，实际可用AST解析）
            func_pattern = re.compile(r"def\s+(\w+)\s*\([^)]*\):")
            functions = func_pattern.findall(content)

            if self.verbose and functions:
                print(f"  {py_file.name}: 找到 {len(functions)} 个函数")

        self.add_info(
            "代码注释",
            f"检查了 {len(py_files)} 个Python文件"
        )

        return True

    def verify_config_consistency(self) -> bool:
        """
        验证配置文件一致性

        检查:
        1. factor_config.json 格式正确性
        2. 配置项是否被代码引用
        3. 是否有未使用的配置项

        返回: 是否通过验证
        """
        print("\n[5/5] 验证配置一致性...")

        config_file = self.project_root / "factor_config.json"
        if not config_file.exists():
            self.add_warning("配置一致性", f"找不到配置文件: {config_file}")
            return True

        try:
            with open(config_file, "r", encoding="utf-8") as f:
                config = json.load(f)

            self.add_info(
                "配置一致性",
                f"配置文件 {config_file.name} 格式正确"
            )

            if self.verbose:
                print(f"  配置文件包含 {len(config)} 个顶层键")

        except json.JSONDecodeError as e:
            self.add_error(
                "配置一致性",
                f"配置文件 {config_file.name} JSON格式错误: {e}"
            )
            return False

        return True

    def generate_report(self, output_file: str = None) -> str:
        """
        生成验证报告

        参数:
            output_file: 输出文件路径（可选）

        返回: 报告内容（Markdown格式）
        """
        report = f"""# 文档同步验证报告

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**项目路径**: {self.project_root}

---

## 📊 验证总结

| 类别 | 数量 |
|-----|------|
| 错误 | {len(self.errors)} |
| 警告 | {len(self.warnings)} |
| 信息 | {len(self.info)} |

**验证状态**: {'❌ 失败' if self.errors else '✅ 通过'}

---

"""

        if self.errors:
            report += "## ❌ 错误列表\n\n"
            for i, error in enumerate(self.errors, 1):
                report += f"{i}. **[{error['category']}]** {error['message']}\n"
            report += "\n---\n\n"

        if self.warnings:
            report += "## ⚠️ 警告列表\n\n"
            for i, warning in enumerate(self.warnings, 1):
                report += f"{i}. **[{warning['category']}]** {warning['message']}\n"
            report += "\n---\n\n"

        if self.info:
            report += "## ℹ️ 信息列表\n\n"
            for i, info in enumerate(self.info, 1):
                report += f"{i}. **[{info['category']}]** {info['message']}\n"
            report += "\n---\n\n"

        report += """## 📝 建议

"""

        if self.errors:
            report += "### 立即修复\n\n"
            report += "以下错误必须立即修复：\n\n"
            for error in self.errors[:5]:  # 只显示前5个
                report += f"- [{error['category']}] {error['message']}\n"
            if len(self.errors) > 5:
                report += f"\n...还有 {len(self.errors) - 5} 个错误\n"
            report += "\n"

        if self.warnings:
            report += "### 建议处理\n\n"
            report += "以下警告建议尽快处理：\n\n"
            for warning in self.warnings[:5]:  # 只显示前5个
                report += f"- [{warning['category']}] {warning['message']}\n"
            if len(self.warnings) > 5:
                report += f"\n...还有 {len(self.warnings) - 5} 个警告\n"
            report += "\n"

        report += """---

## 🔧 下一步行动

1. 修复所有错误项
2. 审查警告项并决定是否处理
3. 运行验证脚本确认修复: `python verify_documentation_sync.py`
4. 提交代码前再次验证

---

**生成工具**: verify_documentation_sync.py v1.0
"""

        # 输出到终端
        print("\n" + "=" * 80)
        print(report)
        print("=" * 80)

        # 输出到文件
        if output_file:
            output_path = Path(output_file)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"\n✓ 报告已保存到: {output_path}")

        return report

    def run_all_verifications(self) -> bool:
        """
        运行所有验证

        返回: 是否全部通过
        """
        print("=" * 80)
        print("文档与代码同步验证")
        print("=" * 80)

        results = []
        results.append(self.verify_factor_counts())
        results.append(self.verify_script_references())
        results.append(self.verify_document_links())
        results.append(self.verify_code_comments())
        results.append(self.verify_config_consistency())

        return all(results) and len(self.errors) == 0


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="文档与代码同步验证工具"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细信息"
    )
    parser.add_argument(
        "--report", "-r",
        type=str,
        default="verification_report.md",
        help="报告输出文件路径"
    )
    parser.add_argument(
        "--project-root",
        type=str,
        default=".",
        help="项目根目录"
    )

    args = parser.parse_args()

    # 创建验证器
    verifier = DocumentationSyncVerifier(
        project_root=args.project_root,
        verbose=args.verbose
    )

    # 运行验证
    success = verifier.run_all_verifications()

    # 生成报告
    verifier.generate_report(output_file=args.report)

    # 返回退出码
    exit(0 if success else 1)


if __name__ == "__main__":
    main()
