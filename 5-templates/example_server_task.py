"""
服务器任务执行示例

演示如何使用 server_connection.py 模块在脚本中实现自动重试

版本: v1.0
创建日期: 2026-01-29
"""

import sys
from server_connection import connect_server_with_retry, get_ssh_command


def execute_remote_task(task_name: str = "数据挖掘任务"):
    """
    执行需要服务器资源的任务

    参数:
        task_name: 任务名称
    """
    print(f"\n{'='*60}")
    print(f"📊 准备执行任务: {task_name}")
    print(f"{'='*60}\n")

    # ===== 步骤1: 检查服务器连接 =====
    print("[步骤1] 检查服务器连接...")
    success, message = connect_server_with_retry(
        host="ip1.e0123.cn",
        port=1122,
        user="mingrui",
        timeout=10,
        retry_with_ip_finder=True  # 启用IP查找自动重试
    )

    if not success:
        print(f"\n❌ 任务失败: 无法连接服务器")
        print(f"❌ 错误信息: {message}")
        print(f"\n⚠️ 根据规范，禁止在本地运行大规模优化（本地资源不足）")
        print(f"⚠️ 请检查服务器状态或网络连接后重试\n")
        sys.exit(1)

    print(f"✅ 服务器连接成功，可以继续执行任务\n")

    # ===== 步骤2: 生成SSH命令 =====
    print("[步骤2] 生成远程执行命令...")
    ssh_cmd = get_ssh_command()
    print(f"   SSH命令: {ssh_cmd}")

    # ===== 步骤3: 提示用户执行任务 =====
    print("\n" + "="*60)
    print("✅ 前置检查完成，可以执行以下任务:")
    print("="*60)

    print(f"""
【方式1】手动SSH连接执行:
    {ssh_cmd}
    cd /home/mingrui/research
    python your_script.py

【方式2】使用paramiko远程执行:
    import paramiko
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect('ip1.e0123.cn', port=1122, username='mingrui')
    stdin, stdout, stderr = ssh.exec_command('cd /home/mingrui/research && python your_script.py')
    print(stdout.read().decode())
    ssh.close()

【方式3】使用subprocess远程执行:
    import subprocess
    cmd = '{ssh_cmd} "cd /home/mingrui/research && python your_script.py"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(result.stdout)
""")

    print("="*60 + "\n")


def example_ga_optimization():
    """
    示例: 遗传算法参数优化任务
    """
    print("\n" + "="*60)
    print("📊 示例任务: 遗传算法参数优化（256核并行）")
    print("="*60 + "\n")

    # 检查服务器连接
    success, message = connect_server_with_retry()

    if not success:
        print("❌ 服务器连接失败，无法执行256核并行优化")
        print("❌ 任务终止")
        return False

    print("✅ 服务器连接成功\n")

    # 生成远程执行脚本
    remote_script = """
#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
遗传算法参数优化 - 256核并行
'''

from multiprocessing import Pool

def evaluate_individual(params):
    '''评估单个参数组合'''
    # 实际的回测逻辑
    return {'params': params, 'sharpe': 1.5}

# 主程序
if __name__ == '__main__':
    print("开始256核并行优化...")

    # 生成参数空间
    param_space = [{'param1': i, 'param2': j} for i in range(100) for j in range(100)]

    # 256核并行评估
    with Pool(processes=256) as pool:
        results = pool.map(evaluate_individual, param_space)

    print(f"优化完成，共评估 {len(results)} 个参数组合")
    print(f"最优Sharpe: {max(r['sharpe'] for r in results):.2f}")
"""

    print("生成的远程执行脚本:")
    print("-" * 60)
    print(remote_script)
    print("-" * 60)

    print("\n✅ 可以将上述脚本上传到服务器执行")
    ssh_cmd = get_ssh_command()
    print(f"\nSSH连接命令: {ssh_cmd}")

    return True


def example_xgboost_training():
    """
    示例: XGBoost模型训练任务
    """
    print("\n" + "="*60)
    print("📊 示例任务: XGBoost模型训练（594列因子）")
    print("="*60 + "\n")

    # 检查服务器连接
    success, message = connect_server_with_retry()

    if not success:
        print("❌ 服务器连接失败，无法执行模型训练")
        print("❌ 任务终止")
        return False

    print("✅ 服务器连接成功\n")

    print("接下来可以执行:")
    print("1. 上传因子计算脚本到服务器")
    print("2. 在服务器上计算594列因子")
    print("3. 使用XGBoost训练模型（256线程）")
    print("4. 下载训练结果和模型文件\n")

    ssh_cmd = get_ssh_command()
    print(f"SSH连接命令: {ssh_cmd}")
    print("工作目录: /home/mingrui/research")

    return True


# ==================== 主程序 ====================

if __name__ == "__main__":
    """
    主程序入口
    """
    print("\n" + "="*70)
    print(" "*15 + "服务器任务执行示例")
    print("="*70)

    # 选择要运行的示例
    examples = {
        "1": ("基础连接测试", lambda: execute_remote_task("基础连接测试")),
        "2": ("遗传算法优化", example_ga_optimization),
        "3": ("XGBoost训练", example_xgboost_training),
    }

    print("\n请选择要运行的示例:")
    for key, (name, _) in examples.items():
        print(f"  {key}. {name}")
    print("  0. 退出")

    try:
        choice = input("\n请输入选项 (默认: 1): ").strip()
        if not choice:
            choice = "1"

        if choice == "0":
            print("\n退出程序")
            sys.exit(0)

        if choice in examples:
            name, func = examples[choice]
            func()
        else:
            print(f"\n❌ 无效选项: {choice}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 执行错误: {e}")
        sys.exit(1)
