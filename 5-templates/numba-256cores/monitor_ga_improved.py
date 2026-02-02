#!/usr/bin/env python3
"""
GA优化实时监控脚本

功能:
- 每30秒检查日志输出
- 记录每代训练期Top5和验证期Top5
- 检测checkpoint保存
- 生成实时进度报告

使用:
    python3 monitor_ga_improved.py
"""

import time
import subprocess
from pathlib import Path
from datetime import datetime

def tail_log(log_file, lines=50):
    """读取日志最后N行"""
    try:
        result = subprocess.run(
            ['tail', f'-{lines}', log_file],
            capture_output=True,
            text=True
        )
        return result.stdout
    except:
        return ""

def main():
    log_file = Path('/home/mingrui/cta-quant/5-templates/numba-256cores/GA_SC00_IMP_RUN.log')
    checkpoint_dir = Path('/home/mingrui/cta-quant/5-templates/numba-256cores/checkpoints_sc00_improved')

    print("="*80)
    print("GA优化实时监控")
    print("="*80)
    print(f"日志文件: {log_file}")
    print(f"Checkpoint目录: {checkpoint_dir}")
    print("按Ctrl+C停止监控")
    print("="*80)

    last_generation = -1

    while True:
        try:
            # 读取最新日志
            log_content = tail_log(log_file, 100)

            # 检测当前代数
            if '第' in log_content and '代' in log_content:
                lines = log_content.split('\n')
                for line in lines:
                    if '第' in line and '代' in line and '/'in line:
                        try:
                            # 提取 "第 X/10 代"
                            parts = line.split('第')[1].split('/')[0].strip()
                            current_gen = int(parts)

                            if current_gen > last_generation:
                                last_generation = current_gen
                                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 进入第 {current_gen} 代")
                        except:
                            pass

            # 检测训练期Top5
            if '[训练期] Top5' in log_content:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 训练期评估完成")
                lines = log_content.split('\n')
                for i, line in enumerate(lines):
                    if '[训练期] Top5' in line:
                        # 打印后续5行
                        for j in range(1, 6):
                            if i+j < len(lines):
                                print(f"  {lines[i+j]}")
                        break

            # 检测验证期测试
            if '[验证期] 测试Top5' in log_content:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 验证期测试进行中")

            # 检测该代最佳
            if '[该代最佳]' in log_content:
                lines = log_content.split('\n')
                for i, line in enumerate(lines):
                    if '[该代最佳]' in line:
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] {line.strip()}")
                        # 打印后续2行
                        for j in range(1, 3):
                            if i+j < len(lines):
                                print(f"  {lines[i+j].strip()}")
                        break

            # 检测checkpoint保存
            if 'Checkpoint已保存' in log_content:
                lines = log_content.split('\n')
                for line in lines:
                    if 'Checkpoint已保存' in line:
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] {line.strip()}")

            # 检测完成
            if 'GA优化完成' in log_content:
                print(f"\n{'='*80}")
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ GA优化完成！")
                print("="*80)

                # 统计checkpoint数量
                if checkpoint_dir.exists():
                    checkpoints = list(checkpoint_dir.glob('gen_*.pkl'))
                    print(f"Checkpoint数量: {len(checkpoints)}")
                    for cp in sorted(checkpoints):
                        print(f"  - {cp.name}")

                break

            # 等待30秒
            time.sleep(30)

        except KeyboardInterrupt:
            print(f"\n\n监控已停止")
            break
        except Exception as e:
            print(f"\n错误: {e}")
            time.sleep(30)

if __name__ == '__main__':
    main()
