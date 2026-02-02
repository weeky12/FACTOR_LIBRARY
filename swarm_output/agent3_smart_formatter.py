#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Agent 3: 编写智能格式化函数"""

output_file = 'smart_formatter_function.py'

print("Agent 3: 编写智能格式化函数...")

code = '''#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""智能数值格式化函数"""

import pandas as pd
import numpy as np

def smart_format_value(value):
    """
    智能格式化单个数值

    规则:
    - NaN: 返回空字符串
    - 整数值（小数部分为0）: 返回整数格式（如 0, -3, 1）
    - 小数值: 返回4位小数格式（如 1.2345, -0.5678）

    参数:
        value: 数值

    返回:
        格式化后的字符串
    """
    if pd.isna(value):
        return ''

    # 检查是否为整数值（小数部分为0）
    if value == int(value):
        return str(int(value))
    else:
        # 保留4位小数
        formatted = f'{value:.4f}'
        # 去除尾部的0（但至少保留1位小数）
        formatted = formatted.rstrip('0').rstrip('.')
        # 如果去除后只剩整数部分，保留至少1位小数
        if '.' not in formatted:
            formatted = f'{value:.1f}'
        return formatted


def smart_format_dataframe(df):
    """
    智能格式化整个DataFrame

    参数:
        df: pandas DataFrame

    返回:
        格式化后的DataFrame（副本）
    """
    df_formatted = df.copy()

    # 对每一列应用智能格式化
    for col in df_formatted.columns:
        df_formatted[col] = df_formatted[col].apply(smart_format_value)

    return df_formatted


def export_smart_csv(df, filename):
    """
    导出智能格式化的CSV

    参数:
        df: pandas DataFrame（原始数值数据）
        filename: 输出文件名
    """
    with open(filename, 'w', encoding='utf-8') as f:
        # 写入标题
        f.write(','.join(df.columns) + '\\n')

        # 写入数据（逐行格式化）
        for _, row in df.iterrows():
            row_values = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    row_values.append('')  # NaN显示为空
                elif val == int(val):
                    row_values.append(str(int(val)))  # 整数值
                else:
                    # 小数值，保留4位小数，去除尾部0
                    formatted = f'{val:.4f}'
                    formatted = formatted.rstrip('0').rstrip('.')
                    if '.' not in formatted:
                        formatted = f'{val:.1f}'
                    row_values.append(formatted)
            f.write(','.join(row_values) + '\\n')

    print(f"CSV已导出: {filename}")


# 测试函数
if __name__ == "__main__":
    # 测试smart_format_value
    test_values = [
        (0.0, '0'),
        (-3.0, '-3'),
        (1.0, '1'),
        (1.2345, '1.2345'),
        (-0.5678, '-0.5678'),
        (1.2000, '1.2'),
        (1.2340, '1.234'),
        (float('nan'), ''),
    ]

    print("测试 smart_format_value:")
    for val, expected in test_values:
        result = smart_format_value(val)
        status = "✓" if result == expected else "✗"
        print(f"  {status} {val} -> {result} (期望: {expected})")
'''

with open(output_file, 'w', encoding='utf-8') as f:
    f.write(code)

print(f"Agent 3: 完成，输出: {output_file}")
