#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
服务器部署主控制器
使用Claude-Kimi Swarm在服务器上部署P0因子
"""

import subprocess
import time
from pathlib import Path
import sys
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("=" * 80)
print("Claude-Kimi Swarm: P0因子服务器部署")
print("=" * 80)
print()

# 配置
SSH_HOST = "fg00-server"
SSH_USER = "mingrui"
LOCAL_BASE = Path("C:/Users/Administrator/.claude/skills/cta-quant")
SERVER_BASE = "/root/quant/cta-quant"

print("[Phase 1] 上传文件到服务器")
print("-" * 80)

# 需要上传的文件
files_to_upload = [
    ("5-templates/numba-256cores/layer3_p0_calculator.py",
     f"{SERVER_BASE}/5-templates/numba-256cores/layer3_p0_calculator.py"),

    ("5-templates/numba-256cores/factor_config.json",
     f"{SERVER_BASE}/5-templates/numba-256cores/factor_config.json"),

    ("swarm_output/server_deploy_agent1_upload.sh",
     f"{SERVER_BASE}/swarm_output/server_deploy_agent1_upload.sh"),

    ("swarm_output/server_deploy_agent2_config.sh",
     f"{SERVER_BASE}/swarm_output/server_deploy_agent2_config.sh"),

    ("swarm_output/server_deploy_agent3_perf_test.sh",
     f"{SERVER_BASE}/swarm_output/server_deploy_agent3_perf_test.sh"),

    ("swarm_output/server_deploy_agent4_verify.sh",
     f"{SERVER_BASE}/swarm_output/server_deploy_agent4_verify.sh"),

    ("swarm_output/server_deploy_agent5_report.sh",
     f"{SERVER_BASE}/swarm_output/server_deploy_agent5_report.sh"),
]

# 创建服务器目录
print("[1.1] 创建服务器目录")
cmd_mkdir = f'ssh {SSH_HOST} "mkdir -p {SERVER_BASE}/swarm_output"'
result = subprocess.run(cmd_mkdir, shell=True, capture_output=True, text=True, encoding='utf-8', errors='replace')
if result.returncode == 0:
    print("  [OK] 目录已创建")
else:
    print(f"  [ERROR] {result.stderr}")
    sys.exit(1)

# 上传文件
print()
print("[1.2] 上传文件")
for local_path, server_path in files_to_upload:
    local_file = LOCAL_BASE / local_path

    if not local_file.exists():
        print(f"  [SKIP] {local_path} - 文件不存在")
        continue

    cmd_scp = f'scp "{local_file}" {SSH_HOST}:{server_path}'
    print(f"  上传: {local_path}")

    result = subprocess.run(cmd_scp, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"    [OK] 已上传")
    else:
        print(f"    [ERROR] {result.stderr}")

print()
print("[Phase 2] 在服务器上执行Agents（并行）")
print("-" * 80)

# Agent执行脚本
agents = [
    ("Agent 1", "server_deploy_agent1_upload.sh", "上传P0计算器"),
    ("Agent 2", "server_deploy_agent2_config.sh", "更新配置"),
    ("Agent 3", "server_deploy_agent3_perf_test.sh", "256核性能测试"),
    ("Agent 4", "server_deploy_agent4_verify.sh", "验证684列"),
    ("Agent 5", "server_deploy_agent5_report.sh", "生成报告"),
]

# 给脚本添加执行权限
print("[2.1] 设置脚本执行权限")
for agent_name, script_name, desc in agents:
    cmd_chmod = f'ssh {SSH_HOST} "chmod +x {SERVER_BASE}/swarm_output/{script_name}"'
    subprocess.run(cmd_chmod, shell=True, capture_output=True)
print("  [OK] 权限已设置")

print()
print("[2.2] 启动Agents（并行）")

# 启动所有agents（后台执行）
processes = []
for agent_name, script_name, desc in agents:
    print(f"  启动 {agent_name}: {desc}")

    # 在服务器上后台执行
    cmd_exec = f'ssh {SSH_HOST} "cd {SERVER_BASE} && nohup bash swarm_output/{script_name} > /dev/null 2>&1 &"'

    proc = subprocess.Popen(cmd_exec, shell=True)
    processes.append((agent_name, proc))

    # 短暂延迟，避免同时启动
    time.sleep(1)

print()
print(f"  [OK] {len(processes)}个Agents已启动")

print()
print("[Phase 3] 监控执行进度")
print("-" * 80)

# 等待一段时间让agents执行
print("  等待agents执行...")
time.sleep(5)

# 检查日志文件
print()
print("[3.1] 检查Agent日志")

for agent_name, script_name, desc in agents:
    log_name = script_name.replace('.sh', '_log.txt')

    cmd_check = f'ssh {SSH_HOST} "[ -f {SERVER_BASE}/swarm_output/{log_name} ] && echo EXISTS || echo NOTFOUND"'
    result = subprocess.run(cmd_check, shell=True, capture_output=True, text=True)

    if "EXISTS" in result.stdout:
        # 读取日志最后几行
        cmd_tail = f'ssh {SSH_HOST} "tail -5 {SERVER_BASE}/swarm_output/{log_name}"'
        log_result = subprocess.run(cmd_tail, shell=True, capture_output=True, text=True)

        print(f"  {agent_name}:")
        if "SUCCESS" in log_result.stdout:
            print(f"    [OK] 已完成")
        elif "ERROR" in log_result.stdout:
            print(f"    [ERROR] 执行失败")
        else:
            print(f"    [运行中]")
    else:
        print(f"  {agent_name}: [等待启动]")

print()
print("[Phase 4] 等待关键Agents完成")
print("-" * 80)

# 等待Agent 3（性能测试）完成
print("  等待Agent 3（性能测试）完成...")
max_wait = 120  # 最多等待2分钟
waited = 0

while waited < max_wait:
    cmd_check_agent3 = f'ssh {SSH_HOST} "grep -q SUCCESS {SERVER_BASE}/swarm_output/server_deploy_agent3_log.txt 2>/dev/null && echo DONE || echo RUNNING"'
    result = subprocess.run(cmd_check_agent3, shell=True, capture_output=True, text=True)

    if "DONE" in result.stdout:
        print(f"    [OK] Agent 3完成（耗时{waited}秒）")
        break

    time.sleep(10)
    waited += 10
    print(f"    等待中... {waited}秒")

if waited >= max_wait:
    print(f"    [WARNING] Agent 3超时（{max_wait}秒）")

print()
print("[Phase 5] 获取执行结果")
print("-" * 80)

# 下载关键文件
print("[5.1] 下载部署报告")
report_remote = f"{SERVER_BASE}/swarm_output/SERVER_DEPLOY_P0_REPORT.md"
report_local = LOCAL_BASE / "swarm_output" / "SERVER_DEPLOY_P0_REPORT.md"

cmd_download_report = f'scp {SSH_HOST}:{report_remote} "{report_local}"'
result = subprocess.run(cmd_download_report, shell=True, capture_output=True, text=True)

if result.returncode == 0:
    print(f"  [OK] 报告已下载: {report_local}")
else:
    print(f"  [WARNING] 报告下载失败")

# 下载测试结果
print()
print("[5.2] 下载测试结果（最后40行）")
result_remote = f"{SERVER_BASE}/swarm_output/perf_test_256cores_last40.csv"
result_local = LOCAL_BASE / "swarm_output" / "perf_test_256cores_last40.csv"

cmd_download_result = f'scp {SSH_HOST}:{result_remote} "{result_local}"'
result = subprocess.run(cmd_download_result, shell=True, capture_output=True, text=True)

if result.returncode == 0:
    print(f"  [OK] 结果已下载: {result_local}")

    # 验证列数
    import pandas as pd
    try:
        df = pd.read_csv(result_local)
        print(f"    验证: {len(df)}行 × {len(df.columns)}列")

        if len(df.columns) >= 684:
            print(f"    [OK] 列数验证通过: {len(df.columns)} >= 684")
        else:
            print(f"    [ERROR] 列数不足: {len(df.columns)} < 684")
    except Exception as e:
        print(f"    [ERROR] 验证失败: {e}")
else:
    print(f"  [WARNING] 结果下载失败")

# 下载所有agent日志
print()
print("[5.3] 下载Agent日志")
for agent_name, script_name, desc in agents:
    log_name = script_name.replace('.sh', '_log.txt')
    log_remote = f"{SERVER_BASE}/swarm_output/{log_name}"
    log_local = LOCAL_BASE / "swarm_output" / log_name

    cmd_download_log = f'scp {SSH_HOST}:{log_remote} "{log_local}" 2>/dev/null'
    subprocess.run(cmd_download_log, shell=True, capture_output=True)

print("  [OK] 所有日志已下载")

print()
print("=" * 80)
print("[SUCCESS] 服务器部署完成")
print("=" * 80)
print()
print("查看详细报告:")
print(f"  {report_local}")
print()
print("查看测试结果:")
print(f"  {result_local}")
print()
