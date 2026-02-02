#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整测试运行脚本

**测试流程**:
1. 训练信号触发模型
2. 运行向量化回测
3. 提取向量化因子数据
4. 运行VnPy事件驱动回测（需手动）
5. 验证数据一致性

作者: Claude Sonnet 4.5
日期: 2026-02-02
"""

import sys
import subprocess
from pathlib import Path
from datetime import datetime
import time

# 启用实时日志输出
import functools
print = functools.partial(print, flush=True)


def run_command(script_name, description):
    """
    运行Python脚本

    参数:
        script_name: 脚本文件名
        description: 脚本描述

    返回:
        bool: 是否成功
    """
    print("=" * 80)
    print(f"{description}")
    print("=" * 80)
    print(f"执行: python {script_name}\n")

    start_time = time.time()

    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=True,
            capture_output=False,
            text=True
        )

        elapsed = time.time() - start_time
        print(f"\n✅ 完成: {elapsed:.1f}秒")
        return True

    except subprocess.CalledProcessError as e:
        elapsed = time.time() - start_time
        print(f"\n❌ 失败: {elapsed:.1f}秒")
        print(f"错误: {e}")
        return False


def main():
    """主测试流程"""
    print("=" * 80)
    print("SC00信号触发策略 - 完整测试")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    total_start = time.time()
    results = {}

    # ========== 步骤1: 训练模型 ==========
    step1_success = run_command(
        "train_sc00_signal_driven.py",
        "[步骤1/5] 训练信号触发模型"
    )
    results['训练模型'] = step1_success

    if not step1_success:
        print("\n[ERROR] 训练失败，终止测试")
        return

    # ========== 步骤2: 向量化回测 ==========
    step2_success = run_command(
        "run_vnpy_backtest_signal_driven.py",
        "[步骤2/5] 运行向量化回测"
    )
    results['向量化回测'] = step2_success

    if not step2_success:
        print("\n[ERROR] 向量化回测失败，终止测试")
        return

    # ========== 步骤3: 提取向量化数据 ==========
    step3_success = run_command(
        "extract_vectorized_factors.py",
        "[步骤3/5] 提取向量化因子数据"
    )
    results['提取数据'] = step3_success

    if not step3_success:
        print("\n[ERROR] 数据提取失败，终止测试")
        return

    # ========== 步骤4: VnPy回测（提示手动运行） ==========
    print("\n" + "=" * 80)
    print("[步骤4/5] VnPy事件驱动回测")
    print("=" * 80)
    print("\n⚠️ **需要手动操作**:")
    print("  1. 确保VnPy已安装并配置好数据库连接")
    print("  2. 运行: python vnpy_strategy_sc00.py")
    print("  3. 等待回测完成并生成 VNPY_FACTOR_LOG_*.csv")
    print("\n按Enter键继续（完成VnPy回测后）...")

    input()

    # 检查VnPy日志文件是否存在
    vnpy_files = list(Path('.').glob('VNPY_FACTOR_LOG_*.csv'))
    if not vnpy_files:
        print("\n❌ 未找到VnPy因子日志文件")
        print("   请确保 vnpy_strategy_sc00.py 运行成功并生成了日志文件")
        results['VnPy回测'] = False
    else:
        print(f"\n✅ 找到VnPy日志文件: {vnpy_files[-1]}")
        results['VnPy回测'] = True

    # ========== 步骤5: 数据一致性验证 ==========
    if results['VnPy回测']:
        step5_success = run_command(
            "validate_consistency.py",
            "[步骤5/5] 验证数据一致性"
        )
        results['一致性验证'] = step5_success
    else:
        print("\n[跳过] 一致性验证（VnPy回测未完成）")
        results['一致性验证'] = False

    # ========== 生成总结报告 ==========
    total_elapsed = time.time() - total_start

    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)

    print(f"\n总耗时: {total_elapsed/60:.1f}分钟")

    print(f"\n步骤执行情况:")
    for step_name, success in results.items():
        status = "✅ 成功" if success else "❌ 失败"
        print(f"  {step_name:<15} {status}")

    # 检查是否全部成功
    all_success = all(results.values())

    if all_success:
        print("\n" + "=" * 80)
        print("✅ 所有测试完成！")
        print("=" * 80)
        print("\n查看报告:")
        print("  1. 训练报告: SC00_SignalDriven_*.pkl")
        print("  2. 向量化回测报告: SIGNAL_DRIVEN_BACKTEST_*.md")
        print("  3. 一致性验证报告: CONSISTENCY_VALIDATION_REPORT_*.md")
    else:
        print("\n" + "=" * 80)
        print("⚠️ 部分测试失败")
        print("=" * 80)
        print("\n请检查错误日志并修复问题")

    # 生成汇总报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    summary_path = f"TEST_SUMMARY_{timestamp}.md"

    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("# SC00信号触发策略 - 测试总结\n\n")
        f.write(f"**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**总耗时**: {total_elapsed/60:.1f}分钟\n\n")
        f.write("---\n\n")

        f.write("## 测试步骤\n\n")
        f.write("| 步骤 | 状态 |\n")
        f.write("|------|------|\n")

        for step_name, success in results.items():
            status = "✅ 成功" if success else "❌ 失败"
            f.write(f"| {step_name} | {status} |\n")

        f.write("\n---\n\n")

        if all_success:
            f.write("## 结论\n\n")
            f.write("✅ **所有测试通过**\n\n")
            f.write("信号触发策略已完成:\n")
            f.write("1. 模型训练\n")
            f.write("2. 向量化回测\n")
            f.write("3. VnPy事件驱动回测\n")
            f.write("4. 数据一致性验证\n\n")
            f.write("详细报告见各步骤生成的文件。\n")
        else:
            f.write("## 问题\n\n")
            f.write("⚠️ **部分测试失败**\n\n")
            f.write("失败步骤:\n")
            for step_name, success in results.items():
                if not success:
                    f.write(f"- {step_name}\n")
            f.write("\n请检查错误日志并修复。\n")

    print(f"\n汇总报告已保存: {summary_path}")
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
