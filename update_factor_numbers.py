"""
批量更新cta-quant项目中的因子数量引用

版本: v2.0.1
日期: 2026-02-02

替换规则:
- "228列" → "230列" (单周期)
- "684列" → "690列" (多周期)
- "114列" → "116列" (Layer3)
- "32个P0因子" → "34个P0因子"
- "32列P0" → "34列P0"
- "P1-P8" → "P1-P11" (当提到P0因子时)
- "32列（P1-P8）" → "34列（P1-P11）"
"""

import os
import re
from pathlib import Path
from datetime import datetime

# 更新规则
REPLACEMENTS = [
    # 单周期因子数
    (r'\b228列\b', '230列'),
    (r'\b228个\b', '230个'),
    (r'\(228×', '(230×'),
    (r'228 × ', '230 × '),
    (r'228 x ', '230 x '),

    # 多周期因子数
    (r'\b684列\b', '690列'),
    (r'\b684个\b', '690个'),
    (r'×3=684', '×3=690'),
    (r'× 3 = 684', '× 3 = 690'),

    # Layer3因子数
    (r'\b114列\b', '116列'),
    (r'\b114个\b', '116个'),
    (r'Layer3（114', 'Layer3（116'),
    (r'Layer3: 114', 'Layer3: 116'),

    # P0因子数
    (r'32个P0因子', '34个P0因子'),
    (r'32列P0', '34列P0'),
    (r'P0：32列', 'P0：34列'),
    (r'P0: 32列', 'P0: 34列'),
    (r'P0因子（32', 'P0因子（34'),
    (r'P0因子: 32', 'P0因子: 34'),

    # P0因子范围
    (r'P1-P8', 'P1-P11'),
    (r'P1~P8', 'P1~P11'),
    (r'\(P1-P8\)', '(P1-P11)'),
    (r'（P1-P8）', '（P1-P11）'),
    (r'32列（P1-P8）', '34列（P1-P11）'),

    # 其他组合
    (r'228列 × 3周期 = 684', '230列 × 3周期 = 690'),
    (r'77\+37\+114', '77+37+116'),
    (r'CCI:2 \+ J类:50 \+ K类:30 \+ P0:32', 'CCI:2 + J类:50 + K类:30 + P0:34'),
]

# 排除的目录和文件
EXCLUDE_DIRS = {
    '__pycache__',
    'node_modules',
    '.git',
    'venv',
    'env',
    '.pytest_cache',
}

EXCLUDE_FILES = {
    'update_factor_numbers.py',
    'DOCUMENTATION_UPDATE_LOG.md',  # 避免更新日志文件本身
}

# 需要特殊处理的文件（标记为DEPRECATED）
DEPRECATED_FILES = [
    '2-core-rules\\732_factors_mandatory.md',
    '2-core-rules\\594_factors_verification.md',
]

def should_process_file(file_path):
    """判断文件是否应该处理"""
    # 检查文件扩展名
    if not file_path.suffix == '.md':
        return False

    # 检查文件名
    if file_path.name in EXCLUDE_FILES:
        return False

    # 检查是否在排除目录中
    for exclude_dir in EXCLUDE_DIRS:
        if exclude_dir in file_path.parts:
            return False

    return True

def is_deprecated_file(file_path, root_dir):
    """判断文件是否应该标记为DEPRECATED"""
    relative_path = file_path.relative_to(root_dir)
    relative_str = str(relative_path)

    for deprecated_pattern in DEPRECATED_FILES:
        if deprecated_pattern in relative_str:
            return True

    # 检查文件名中是否包含"732"或"594"
    if '732' in file_path.stem or '594' in file_path.stem:
        return True

    return False

def add_deprecated_warning(content):
    """在文件顶部添加DEPRECATED警告"""
    warning = """---
**⚠️ DEPRECATED WARNING - 此文档已过时**

此文档引用的因子数量已更新至v2.0.1标准：
- ~~228列~~ → 230列（单周期）
- ~~684列~~ → 690列（多周期）
- ~~114列~~ → 116列（Layer3）
- ~~32个P0因子~~ → 34个P0因子（P1-P11）

请参考最新文档：
- 主README: README_P0.md
- 因子总结: P0_FACTOR_SUMMARY.md
- 快速参考: QUICK_REFERENCE.md

**更新时间**: 2026-02-02
**版本**: v2.0.1

---

"""
    return warning + content

def add_version_marker(content):
    """在文件顶部添加版本标记"""
    # 检查是否已有版本标记
    if 'version: v2.0.1' in content or '**版本: v2.0.1' in content:
        return content

    # 查找第一个# 标题
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.strip().startswith('# '):
            # 在标题后插入版本标记
            lines.insert(i + 1, '')
            lines.insert(i + 2, '**版本**: v2.0.1 (2026-02-02)')
            lines.insert(i + 3, '')
            return '\n'.join(lines)

    # 如果没找到标题，在开头添加
    version_marker = '**版本**: v2.0.1 (2026-02-02)\n\n'
    return version_marker + content

def update_file(file_path, root_dir, dry_run=False):
    """更新单个文件"""
    try:
        # 读取文件
        with open(file_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        content = original_content
        changes_made = []

        # 应用替换规则
        for pattern, replacement in REPLACEMENTS:
            matches = list(re.finditer(pattern, content))
            if matches:
                content = re.sub(pattern, replacement, content)
                changes_made.append((pattern, len(matches)))

        # 如果内容没有变化，跳过
        if content == original_content:
            return None

        # 检查是否是废弃文件
        if is_deprecated_file(file_path, root_dir):
            content = add_deprecated_warning(content)
        else:
            # 添加版本标记
            content = add_version_marker(content)

        # 如果是dry run，只返回变更信息
        if dry_run:
            return {
                'file': str(file_path.relative_to(root_dir)),
                'changes': changes_made,
                'is_deprecated': is_deprecated_file(file_path, root_dir)
            }

        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return {
            'file': str(file_path.relative_to(root_dir)),
            'changes': changes_made,
            'is_deprecated': is_deprecated_file(file_path, root_dir)
        }

    except Exception as e:
        return {
            'file': str(file_path.relative_to(root_dir)),
            'error': str(e)
        }

def generate_update_log(results):
    """生成更新日志"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    log = f"""# 文档因子数量更新日志

**更新时间**: {timestamp}
**更新版本**: v2.0.1
**更新范围**: cta-quant项目所有.md文档

---

## 更新规则

### 因子数量更新

| 项目 | 旧值 | 新值 | 说明 |
|------|------|------|------|
| 单周期因子 | 228列 | 230列 | Layer3增加2列（P10-P11） |
| 多周期因子 | 684列 | 690列 | 230列×3周期 |
| Layer3因子 | 114列 | 116列 | 新增P10-P11信号组合 |
| P0因子数量 | 32个 | 34个 | 新增P10-P11 |
| P0因子范围 | P1-P8 | P1-P11 | 完整P0因子范围 |

### P10-P11新增因子说明

- **P10**: 做多信号组合（DKX金叉 AND sKDJ的K>80）
- **P11**: 做空信号组合（DKX死叉 AND sKDJ的K<20）

---

## 更新文件列表

"""

    # 统计信息
    total_files = 0
    total_deprecated = 0
    total_errors = 0
    total_changes = 0

    # 普通更新文件
    normal_files = []
    deprecated_files = []
    error_files = []

    for result in results:
        if result is None:
            continue

        if 'error' in result:
            error_files.append(result)
            total_errors += 1
            continue

        total_files += 1
        total_changes += sum(count for _, count in result['changes'])

        if result.get('is_deprecated', False):
            deprecated_files.append(result)
            total_deprecated += 1
        else:
            normal_files.append(result)

    # 添加统计信息
    log += f"""### 统计摘要

- **总更新文件数**: {total_files}个
- **DEPRECATED标记**: {total_deprecated}个
- **总替换次数**: {total_changes}次
- **错误文件数**: {total_errors}个

---

### 1. 普通更新文件 ({len(normal_files)}个)

"""

    for result in normal_files:
        log += f"\n#### {result['file']}\n\n"
        log += "**更新内容**:\n"
        for pattern, count in result['changes']:
            log += f"- `{pattern}`: {count}处替换\n"

    if deprecated_files:
        log += f"\n---\n\n### 2. DEPRECATED标记文件 ({len(deprecated_files)}个)\n\n"
        log += "**说明**: 这些文件因包含过时的因子数量标准，已添加DEPRECATED警告。\n\n"

        for result in deprecated_files:
            log += f"\n#### {result['file']}\n\n"
            log += "**更新内容**:\n"
            for pattern, count in result['changes']:
                log += f"- `{pattern}`: {count}处替换\n"
            log += "- 已添加DEPRECATED警告至文件顶部\n"

    if error_files:
        log += f"\n---\n\n### 3. 错误文件 ({len(error_files)}个)\n\n"
        for result in error_files:
            log += f"- {result['file']}: {result['error']}\n"

    log += """

---

## 验证建议

更新完成后，建议执行以下验证：

1. **检查关键文档**:
   - README_P0.md
   - QUICK_REFERENCE.md
   - P0_FACTOR_SUMMARY.md
   - 5-templates/numba-256cores/README.md

2. **验证因子数量**:
   ```python
   from factors_3layer_main import calculate_all_factors_3layer
   factors = calculate_all_factors_3layer(df, multiperiod=True)
   assert factors.shape[1] == 690, "多周期因子数量不符"
   ```

3. **检查P0因子**:
   ```python
   p0 = [c for c in factors.columns if c.startswith('p')]
   assert len(p0) == 102, "P0因子数量不符（34×3）"
   ```

---

**生成时间**: {timestamp}
**脚本版本**: v2.0.1
"""

    return log

def main():
    """主函数"""
    # 设置Windows控制台UTF-8编码
    import sys
    if sys.platform == 'win32':
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'ignore')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'ignore')

    root_dir = Path(r'C:\Users\Administrator\.claude\skills\cta-quant')

    print("="*80)
    print("CTA-Quant文档因子数量批量更新工具")
    print("="*80)
    print(f"\n工作目录: {root_dir}")
    print("\n更新规则:")
    print("- 228列 → 230列（单周期）")
    print("- 684列 → 690列（多周期）")
    print("- 114列 → 116列（Layer3）")
    print("- 32个P0因子 → 34个P0因子")
    print("- P1-P8 → P1-P11")
    print("\n" + "="*80)

    # 第一步：Dry run，收集所有需要更新的文件
    print("\n第一步：扫描需要更新的文件...")

    results = []
    file_count = 0

    for file_path in root_dir.rglob('*.md'):
        if should_process_file(file_path):
            file_count += 1
            result = update_file(file_path, root_dir, dry_run=True)
            if result:
                results.append(result)

    print(f"\n扫描完成：")
    print(f"- 总扫描文件数: {file_count}个")
    print(f"- 需要更新文件数: {len(results)}个")

    if not results:
        print("\n没有需要更新的文件。")
        return

    # 显示预览
    print("\n需要更新的文件预览（前10个）：")
    for i, result in enumerate(results[:10]):
        if 'error' in result:
            print(f"{i+1}. {result['file']} - 错误: {result['error']}")
        else:
            deprecated_mark = " [DEPRECATED]" if result.get('is_deprecated') else ""
            changes_count = sum(count for _, count in result['changes'])
            print(f"{i+1}. {result['file']} - {changes_count}处替换{deprecated_mark}")

    if len(results) > 10:
        print(f"... 还有{len(results) - 10}个文件")

    # 自动继续（非交互模式）
    print("\n" + "="*80)
    print("\n自动执行更新（非交互模式）...")

    # 第二步：执行实际更新
    print("\n第二步：执行文件更新...")

    results = []
    for file_path in root_dir.rglob('*.md'):
        if should_process_file(file_path):
            result = update_file(file_path, root_dir, dry_run=False)
            if result:
                results.append(result)
                if 'error' not in result:
                    print(f"✓ {result['file']}")
                else:
                    print(f"✗ {result['file']} - {result['error']}")

    # 第三步：生成更新日志
    print("\n第三步：生成更新日志...")

    log_content = generate_update_log(results)
    log_path = root_dir / 'DOCUMENTATION_UPDATE_LOG.md'

    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(log_content)

    print(f"✓ 更新日志已生成: {log_path}")

    # 完成
    print("\n" + "="*80)
    print("更新完成！")
    print("="*80)
    print(f"\n总计:")
    print(f"- 更新文件数: {len([r for r in results if 'error' not in r])}个")
    print(f"- 错误文件数: {len([r for r in results if 'error' in r])}个")
    print(f"\n更新日志: {log_path}")
    print("\n建议：请检查DOCUMENTATION_UPDATE_LOG.md了解详细更新内容。")

if __name__ == '__main__':
    main()
