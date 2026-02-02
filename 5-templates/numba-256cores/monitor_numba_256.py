"""
监控Numba + 256核训练（重点监控CPU利用率）
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import paramiko
import time
from datetime import datetime

SERVER_CONFIG = {
    'hostname': 'ip1.e0123.cn',
    'port': 1122,
    'username': 'mingrui',
    'password': 'open_pwd'
}

def main():
    print("=" * 80)
    print("监控Numba + 256核训练")
    print("=" * 80)

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(
            hostname=SERVER_CONFIG['hostname'],
            port=SERVER_CONFIG['port'],
            username=SERVER_CONFIG['username'],
            password=SERVER_CONFIG['password'],
            timeout=10
        )

        round_num = 0
        while True:
            round_num += 1
            print(f"\n{'=' * 80}")
            print(f"监控轮次 #{round_num} - {datetime.now().strftime('%H:%M:%S')}")
            print(f"{'=' * 80}")

            # 检查主进程
            stdin, stdout, stderr = ssh.exec_command(
                "ps aux | grep 'train_fg00_NUMBA_256.py' | grep python3 | grep -v grep"
            )
            process_info = stdout.read().decode('utf-8')

            if not process_info.strip():
                print("\n❌ 训练进程已停止！")
                print("\n查看最终日志:")
                stdin, stdout, stderr = ssh.exec_command(
                    "tail -100 /home/mingrui/cta_research/train_numba_256.log"
                )
                print(stdout.read().decode('utf-8'))
                break

            # 解析主进程
            for line in process_info.strip().split('\n'):
                if 'python3' in line and 'grep' not in line:
                    parts = line.split()
                    print(f"\n✅ 主进程运行中")
                    print(f"  PID: {parts[1]}")
                    print(f"  CPU: {parts[2]}%")
                    print(f"  内存: {parts[3]}%")
                    print(f"  运行时间: {parts[9]}")
                    break

            # 检查所有Python进程（包括Worker）
            stdin, stdout, stderr = ssh.exec_command(
                "ps aux | grep python3 | grep -v grep | wc -l"
            )
            total_python_procs = stdout.read().decode('utf-8').strip()

            stdin, stdout, stderr = ssh.exec_command(
                "ps aux | grep python3 | grep -v grep | awk '{sum+=$3} END {print sum}'"
            )
            total_cpu = stdout.read().decode('utf-8').strip()

            print(f"\n🔥 Python进程总览:")
            print(f"  进程数: {total_python_procs}")
            print(f"  总CPU: {float(total_cpu):.0f}% （{float(total_cpu)/100:.1f}核）")

            # CPU总体使用（服务器级别）
            stdin, stdout, stderr = ssh.exec_command("top -b -n 1 | head -3")
            cpu_info = stdout.read().decode('utf-8')

            if cpu_info:
                lines = cpu_info.split('\n')
                if len(lines) > 2:
                    cpu_line = lines[2]
                    print(f"\n💻 服务器CPU总体:")
                    print(f"  {cpu_line.strip()}")

            # 最新日志（最后30行）
            stdin, stdout, stderr = ssh.exec_command(
                "tail -30 /home/mingrui/cta_research/train_numba_256.log"
            )
            log_content = stdout.read().decode('utf-8')

            print(f"\n📄 最新日志（最后30行）:")
            print("-" * 80)
            print(log_content)
            print("-" * 80)

            # 检查关键阶段
            if '256核并行因子计算' in log_content:
                print(f"\n⚡ 当前阶段: 因子计算（256核并行）")
                print(f"   预期CPU利用率: 80-100%")

            if 'XGBoost训练' in log_content or '开始训练' in log_content:
                print(f"\n🎯 当前阶段: XGBoost训练（256核）")
                print(f"   预期CPU利用率: 80-100%")

            if '训练完成' in log_content:
                print(f"\n✅✅✅ 训练已完成！✅✅✅")
                break

            # 等待30秒
            print(f"\n下次检查: 30秒后")
            time.sleep(30)

    except KeyboardInterrupt:
        print("\n\n用户中断监控")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        ssh.close()

if __name__ == '__main__':
    main()
