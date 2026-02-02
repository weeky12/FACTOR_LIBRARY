"""
服务器连接工具模块

实现服务器连接失败后自动运行IP查找脚本的机制
符合 2-core-rules/server_config.md 规范

版本: v1.0
创建日期: 2026-01-29
"""

import subprocess
import time
from typing import Optional, Tuple


def run_ip_finder() -> Tuple[bool, str]:
    """
    运行IP查找脚本

    返回:
        (是否成功, 输出信息)
    """
    ip_finder_path = r"D:\ai_project\ip_find\ip_finder.py"

    print("🔍 正在运行IP查找脚本...")
    print(f"   脚本路径: {ip_finder_path}")

    try:
        result = subprocess.run(
            ["python", ip_finder_path],
            capture_output=True,
            text=True,
            timeout=60,  # 60秒超时
            encoding='utf-8',
            errors='ignore'
        )

        output = result.stdout if result.stdout else result.stderr

        if result.returncode == 0:
            print("✅ IP查找脚本执行成功")
            if output:
                print(f"   输出: {output[:200]}")  # 只显示前200字符
            return True, output
        else:
            print(f"⚠️ IP查找脚本返回非零状态码: {result.returncode}")
            if output:
                print(f"   输出: {output[:200]}")
            return False, output

    except subprocess.TimeoutExpired:
        msg = "❌ IP查找脚本执行超时（60秒）"
        print(msg)
        return False, msg
    except FileNotFoundError:
        msg = f"❌ 找不到IP查找脚本: {ip_finder_path}"
        print(msg)
        return False, msg
    except Exception as e:
        msg = f"❌ IP查找脚本执行失败: {e}"
        print(msg)
        return False, str(e)


def test_ssh_connection(
    host: str = "ip1.e0123.cn",
    port: int = 1122,
    user: str = "mingrui",
    timeout: int = 10
) -> bool:
    """
    测试SSH连接是否可用

    参数:
        host: 服务器地址
        port: SSH端口
        user: 用户名
        timeout: 连接超时（秒）

    返回:
        是否连接成功
    """
    try:
        import paramiko

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            host,
            port=port,
            username=user,
            timeout=timeout,
            look_for_keys=True,
            allow_agent=True
        )
        ssh.close()
        return True
    except ImportError:
        print("⚠️ paramiko未安装，使用简单的socket测试")
        import socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    except Exception as e:
        print(f"   连接测试失败: {e}")
        return False


def connect_server_with_retry(
    host: str = "ip1.e0123.cn",
    port: int = 1122,
    user: str = "mingrui",
    timeout: int = 10,
    retry_with_ip_finder: bool = True
) -> Tuple[bool, str]:
    """
    连接服务器，失败时自动运行IP查找脚本重试

    符合 2-core-rules/server_config.md 规范：
    1. 首次连接失败 -> 运行IP查找脚本
    2. IP查找后重试一次
    3. 如仍失败 -> 返回失败，终止任务
    4. 禁止在本地运行大规模优化

    参数:
        host: 服务器地址
        port: SSH端口
        user: 用户名
        timeout: 连接超时（秒）
        retry_with_ip_finder: 是否在失败时运行IP查找脚本

    返回:
        (是否成功, 连接信息或错误信息)
    """
    print("="*60)
    print("🔌 正在连接服务器...")
    print(f"   服务器: {user}@{host}:{port}")
    print("="*60)

    # ===== 第1次尝试连接 =====
    print("\n[第1次尝试]")
    if test_ssh_connection(host, port, user, timeout):
        msg = f"✅ 服务器连接成功: {user}@{host}:{port}"
        print(msg)
        print("="*60 + "\n")
        return True, msg

    print(f"❌ 首次连接失败")

    # ===== 运行IP查找脚本 =====
    if not retry_with_ip_finder:
        msg = "❌ 服务器连接失败，未启用IP查找重试"
        print(msg)
        print("="*60 + "\n")
        return False, msg

    print("\n" + "-"*60)
    ip_finder_success, ip_finder_output = run_ip_finder()
    print("-"*60)

    if not ip_finder_success:
        msg = f"❌ IP查找脚本执行失败，无法重试连接\n{ip_finder_output}"
        print(msg)
        print("="*60 + "\n")
        return False, msg

    # 等待2秒，让IP更新生效
    print("\n⏳ 等待2秒，让IP更新生效...")
    time.sleep(2)

    # ===== 第2次尝试连接 =====
    print("\n[第2次尝试]")
    if test_ssh_connection(host, port, user, timeout):
        msg = f"✅ 服务器连接成功（第2次尝试）: {user}@{host}:{port}"
        print(msg)
        print("="*60 + "\n")
        return True, msg

    # ===== 连接失败，终止任务 =====
    msg = (
        f"❌ 服务器连接失败（已尝试2次）\n"
        f"   - 首次连接失败\n"
        f"   - 运行IP查找脚本: {'成功' if ip_finder_success else '失败'}\n"
        f"   - 第2次连接失败\n"
        f"\n⚠️ 根据规范，禁止在本地运行大规模优化（本地资源不足）\n"
        f"⚠️ 任务终止，请检查服务器状态或网络连接"
    )
    print(msg)
    print("="*60 + "\n")
    return False, msg


def get_ssh_command(
    host: str = "ip1.e0123.cn",
    port: int = 1122,
    user: str = "mingrui"
) -> str:
    """
    生成SSH连接命令

    返回:
        SSH命令字符串
    """
    return f"ssh {user}@{host} -p {port}"


def get_scp_command(
    local_file: str,
    remote_path: str,
    host: str = "ip1.e0123.cn",
    port: int = 1122,
    user: str = "mingrui",
    upload: bool = True
) -> str:
    """
    生成SCP文件传输命令

    参数:
        local_file: 本地文件路径
        remote_path: 远程路径
        host: 服务器地址
        port: SSH端口
        user: 用户名
        upload: True=上传，False=下载

    返回:
        SCP命令字符串
    """
    if upload:
        return f'scp -P {port} "{local_file}" {user}@{host}:{remote_path}'
    else:
        return f'scp -P {port} {user}@{host}:{remote_path} "{local_file}"'


# ==================== 使用示例 ====================

if __name__ == "__main__":
    """
    使用示例
    """

    print("【服务器连接工具模块 - 使用示例】\n")

    # 示例1: 测试连接并自动重试
    print("=" * 60)
    print("示例1: 测试连接并自动重试")
    print("=" * 60)
    success, message = connect_server_with_retry()

    if success:
        print("\n✅ 连接成功，可以继续执行任务")
        print("\n生成的SSH命令:")
        print(f"   {get_ssh_command()}")

        print("\n生成的SCP上传命令示例:")
        print(f"   {get_scp_command('local_script.py', '/home/mingrui/research/')}")

        print("\n生成的SCP下载命令示例:")
        print(f"   {get_scp_command('result.csv', '/home/mingrui/research/result.csv', upload=False)}")
    else:
        print("\n❌ 连接失败，任务终止")
        print(f"\n失败原因:\n{message}")

    print("\n" + "=" * 60)
    print("示例2: 只测试连接，不运行IP查找")
    print("=" * 60)
    success, message = connect_server_with_retry(retry_with_ip_finder=False)
    if not success:
        print("❌ 连接失败（未启用IP查找重试）")
