"""
因子数量验证脚本

目的: 确认factors_3layer_main.py实际输出的因子列数
解决: 文档和代码中因子数量不一致的问题

运行: python verify_factor_counts.py
"""

import sys
import os

# 添加路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '5-templates/numba-256cores'))

import pandas as pd
import numpy as np
from factors_3layer_main import calculate_all_factors_3layer


def generate_test_data(n_rows=500):
    """生成测试数据"""
    print("生成测试数据...")
    dates = pd.date_range('2024-01-01', periods=n_rows, freq='1min')

    # 生成随机OHLCV数据
    np.random.seed(42)
    close = np.cumsum(np.random.randn(n_rows) * 0.01) + 100
    high = close + np.abs(np.random.randn(n_rows) * 0.5)
    low = close - np.abs(np.random.randn(n_rows) * 0.5)
    open_price = close + np.random.randn(n_rows) * 0.3
    volume = np.random.randint(1000, 10000, n_rows)

    df = pd.DataFrame({
        'datetime': dates,
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    print(f"测试数据行数: {len(df)}")
    return df


def verify_single_period():
    """验证单周期因子数量"""
    print("\n" + "="*80)
    print("验证单周期因子计算")
    print("="*80)

    df = generate_test_data(500)

    try:
        result = calculate_all_factors_3layer(
            df,
            n_jobs=1,
            multiperiod=False,
            warmup_periods=100
        )

        actual_count = len(result.columns)
        print(f"\n[OK] 单周期因子实际列数: {actual_count}")
        print(f"   数据行数: {len(result)}")
        print(f"   NaN比例: {result.isna().sum().sum() / (len(result) * len(result.columns)) * 100:.2f}%")

        # 检查因子名称前缀
        prefixes = {}
        for col in result.columns:
            prefix = col.split('_')[0] if '_' in col else col[:2]
            prefixes[prefix] = prefixes.get(prefix, 0) + 1

        print(f"\n   因子前缀分布:")
        for prefix, count in sorted(prefixes.items()):
            print(f"   - {prefix}: {count}列")

        return actual_count, result.columns.tolist()

    except Exception as e:
        print(f"\n[ERROR] 单周期计算失败: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def verify_multiperiod():
    """验证多周期因子数量"""
    print("\n" + "="*80)
    print("验证多周期因子计算")
    print("="*80)

    df = generate_test_data(500)

    try:
        result = calculate_all_factors_3layer(
            df,
            n_jobs=1,
            multiperiod=True,
            warmup_periods=100
        )

        actual_count = len(result.columns)
        print(f"\n[OK] 多周期因子实际列数: {actual_count}")
        print(f"   数据行数: {len(result)}")
        print(f"   NaN比例: {result.isna().sum().sum() / (len(result) * len(result.columns)) * 100:.2f}%")

        # 按周期分组统计
        period_counts = {
            '1m': 0,
            '5m': 0,
            '15m': 0,
            'unknown': 0
        }

        for col in result.columns:
            if '_1m' in col:
                period_counts['1m'] += 1
            elif '_5m' in col:
                period_counts['5m'] += 1
            elif '_15m' in col:
                period_counts['15m'] += 1
            else:
                period_counts['unknown'] += 1

        print(f"\n   按周期分布:")
        for period, count in period_counts.items():
            print(f"   - {period}: {count}列")

        return actual_count, period_counts

    except Exception as e:
        print(f"\n[ERROR] 多周期计算失败: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def compare_with_documentation():
    """对比文档中的数字"""
    print("\n" + "="*80)
    print("对比文档中的因子数量声明")
    print("="*80)

    documented_numbers = {
        'core_rules_summary.md': 594,
        'README_P0.md': 684,
        'factors_3layer_main.py (头部)': 168,
        'factors_3layer_main.py (注释)': 228,
        'factors_3layer_main.py (旧注释)': 588,
    }

    print("\n文档中的数字:")
    for source, number in documented_numbers.items():
        print(f"   - {source}: {number}列")

    return documented_numbers


def generate_report(single_count, multi_count, period_counts, factor_names):
    """生成验证报告"""
    print("\n" + "="*80)
    print("因子数量验证报告")
    print("="*80)

    report = []
    report.append("# 因子数量验证报告")
    report.append("")
    report.append("**验证日期**: 2026-02-02")
    report.append("**验证脚本**: verify_factor_counts.py")
    report.append("")
    report.append("---")
    report.append("")
    report.append("## 实际验证结果")
    report.append("")

    if single_count:
        report.append(f"### 单周期因子")
        report.append("")
        report.append(f"- **实际列数**: {single_count}")
        report.append(f"- **测试数据**: 500行 → 400行（去掉100行预热）")
        report.append("")

    if multi_count:
        report.append(f"### 多周期因子")
        report.append("")
        report.append(f"- **实际列数**: {multi_count}")
        report.append("")
        if period_counts:
            report.append("**周期分布**:")
            report.append(f"- 1m: {period_counts.get('1m', 0)}列")
            report.append(f"- 5m: {period_counts.get('5m', 0)}列")
            report.append(f"- 15m: {period_counts.get('15m', 0)}列")
            report.append("")

            if single_count and period_counts.get('1m', 0) > 0:
                expected = single_count * 3
                actual = multi_count
                report.append(f"**计算验证**: {single_count} × 3 = {expected}")
                if expected == actual:
                    report.append(f"[OK] 多周期 = 单周期×3（{actual} = {expected}）")
                else:
                    report.append(f"[WARNING] 多周期 ≠ 单周期×3（{actual} ≠ {expected}，差异={actual-expected}）")
                report.append("")

    report.append("---")
    report.append("")
    report.append("## 文档对比")
    report.append("")
    report.append("| 来源 | 声称数量 | 实际数量 | 一致性 |")
    report.append("|------|---------|---------|--------|")

    documented = compare_with_documentation()

    for source, doc_count in documented.items():
        if '单周期' in source or '228' in source or '168' in source or '196' in source:
            actual = single_count if single_count else '未测试'
            match = '[OK]' if actual == doc_count else '[NO]'
        else:
            actual = multi_count if multi_count else '未测试'
            match = '[OK]' if actual == doc_count else '[NO]'

        report.append(f"| {source} | {doc_count} | {actual} | {match} |")

    report.append("")
    report.append("---")
    report.append("")
    report.append("## 结论")
    report.append("")

    if single_count and multi_count:
        report.append(f"**权威数字**:")
        report.append(f"- 单周期: **{single_count}列**")
        report.append(f"- 多周期: **{multi_count}列** ({single_count}×3周期)")
        report.append("")
        report.append("**建议**:")
        report.append("1. 更新所有文档使用权威数字")
        report.append("2. 清理代码中的过时注释")
        report.append("3. 在核心文档中明确注明因子体系结构")
    else:
        report.append("[WARNING] 验证未完成，请检查错误信息")

    report.append("")
    report.append("---")
    report.append("")

    if factor_names and len(factor_names) > 0:
        report.append("## 附录：因子名称列表")
        report.append("")
        report.append("### 单周期因子（前20个）")
        report.append("")
        for i, name in enumerate(factor_names[:20], 1):
            report.append(f"{i}. {name}")

        if len(factor_names) > 20:
            report.append(f"... (共{len(factor_names)}个)")
        report.append("")

    # 保存报告
    report_text = '\n'.join(report)
    report_path = os.path.join(os.path.dirname(__file__), 'FACTOR_COUNT_VERIFICATION_REPORT.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_text)

    print(f"\n[OK] 报告已保存: {report_path}")
    print(report_text)


def main():
    """主函数"""
    print("="*80)
    print("因子数量验证工具")
    print("="*80)
    print("目的: 确认实际输出的因子列数，解决文档不一致问题")
    print("")

    # 验证单周期
    single_count, factor_names = verify_single_period()

    # 验证多周期
    multi_count, period_counts = verify_multiperiod()

    # 对比文档
    compare_with_documentation()

    # 生成报告
    generate_report(single_count, multi_count, period_counts, factor_names)

    print("\n" + "="*80)
    print("验证完成")
    print("="*80)


if __name__ == '__main__':
    main()
