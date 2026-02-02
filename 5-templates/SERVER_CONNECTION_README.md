# 服务器连接工具使用指南

## 📋 概述

`server_connection.py` 是一个通用的服务器连接工具模块，实现了符合 `2-core-rules/server_config.md` 规范的自动重试机制。

**核心功能**：
- ✅ 自动检测服务器连接状态
- ✅ 连接失败时自动运行IP查找脚本
- ✅ 只重试一次，符合规范要求
- ✅ 提供清晰的连接状态反馈

---

## 🚀 快速开始

### 基础用法

```python
from server_connection import connect_server_with_retry

# 检查服务器连接（启用自动重试）
success, message = connect_server_with_retry()

if success:
    print("✅ 服务器连接成功，可以继续执行任务")
else:
    print(f"❌ 服务器连接失败: {message}")
    exit(1)
```

### 完整示例

```python
import sys
from server_connection import connect_server_with_retry, get_ssh_command

def main():
    """执行需要服务器资源的任务"""

    # 步骤1: 检查服务器连接
    print("正在检查服务器连接...")
    success, message = connect_server_with_retry(
        host="ip1.e0123.cn",
        port=1122,
        user="mingrui",
        timeout=10,
        retry_with_ip_finder=True  # 启用IP查找自动重试
    )

    if not success:
        print(f"❌ 任务失败: {message}")
        sys.exit(1)

    # 步骤2: 生成SSH命令
    ssh_cmd = get_ssh_command()
    print(f"SSH连接命令: {ssh_cmd}")

    # 步骤3: 执行远程任务
    print("开始执行远程任务...")
    # ... 你的任务代码 ...

if __name__ == "__main__":
    main()
```

---

## 📚 API 文档

### connect_server_with_retry()

检查服务器连接，失败时自动运行IP查找脚本重试。

**参数**:
- `host` (str): 服务器地址，默认 "ip1.e0123.cn"
- `port` (int): SSH端口，默认 1122
- `user` (str): 用户名，默认 "mingrui"
- `timeout` (int): 连接超时（秒），默认 10
- `retry_with_ip_finder` (bool): 是否在失败时运行IP查找脚本，默认 True

**返回值**: `(success: bool, message: str)`
- `success`: 是否连接成功
- `message`: 连接状态信息或错误信息

**示例**:
```python
success, msg = connect_server_with_retry()
if success:
    print(f"✅ {msg}")
else:
    print(f"❌ {msg}")
```

---

### test_ssh_connection()

测试SSH连接是否可用（不运行IP查找脚本）。

**参数**:
- `host` (str): 服务器地址
- `port` (int): SSH端口
- `user` (str): 用户名
- `timeout` (int): 连接超时（秒）

**返回值**: `bool` - 是否连接成功

**示例**:
```python
if test_ssh_connection():
    print("✅ 服务器连接正常")
else:
    print("❌ 服务器连接失败")
```

---

### run_ip_finder()

手动运行IP查找脚本。

**返回值**: `(success: bool, output: str)`
- `success`: 是否执行成功
- `output`: 脚本输出信息

**示例**:
```python
success, output = run_ip_finder()
if success:
    print(f"✅ IP查找成功:\n{output}")
else:
    print(f"❌ IP查找失败:\n{output}")
```

---

### get_ssh_command()

生成SSH连接命令字符串。

**返回值**: `str` - SSH命令

**示例**:
```python
cmd = get_ssh_command()
print(f"使用此命令连接: {cmd}")
# 输出: ssh mingrui@ip1.e0123.cn -p 1122
```

---

### get_scp_command()

生成SCP文件传输命令。

**参数**:
- `local_file` (str): 本地文件路径
- `remote_path` (str): 远程路径
- `upload` (bool): True=上传，False=下载

**返回值**: `str` - SCP命令

**示例**:
```python
# 上传文件
upload_cmd = get_scp_command("local.py", "/home/mingrui/research/", upload=True)
print(upload_cmd)
# 输出: scp -P 1122 "local.py" mingrui@ip1.e0123.cn:/home/mingrui/research/

# 下载文件
download_cmd = get_scp_command("result.csv", "/home/mingrui/research/result.csv", upload=False)
print(download_cmd)
# 输出: scp -P 1122 mingrui@ip1.e0123.cn:/home/mingrui/research/result.csv "result.csv"
```

---

## 🔧 使用场景

### 场景1: 遗传算法参数优化

```python
from server_connection import connect_server_with_retry

def run_ga_optimization():
    """256核并行GA优化"""

    # 检查服务器连接
    success, _ = connect_server_with_retry()
    if not success:
        print("❌ 无法连接服务器，GA优化需要256核资源")
        return False

    print("✅ 服务器连接成功，开始256核并行优化...")

    # 执行优化任务
    # ... GA优化代码 ...

    return True
```

### 场景2: XGBoost模型训练

```python
from server_connection import connect_server_with_retry, get_ssh_command

def train_xgboost_model():
    """XGBoost模型训练（594列因子）"""

    # 检查服务器连接
    success, message = connect_server_with_retry()
    if not success:
        print(f"❌ 服务器连接失败: {message}")
        print("❌ XGBoost训练需要服务器资源（256线程）")
        return False

    print("✅ 服务器连接成功")
    print(f"SSH命令: {get_ssh_command()}")

    # 执行训练任务
    # ... XGBoost训练代码 ...

    return True
```

### 场景3: 因子计算

```python
from server_connection import connect_server_with_retry

def calculate_594_factors():
    """计算594列因子（3个周期）"""

    # 检查服务器连接
    success, _ = connect_server_with_retry()
    if not success:
        print("❌ 无法连接服务器")
        print("⚠️ 因子计算建议在服务器执行（资源充足）")

        # 询问是否在本地执行
        choice = input("是否在本地执行？(y/n): ")
        if choice.lower() != 'y':
            return False

    # 执行因子计算
    # ... 因子计算代码 ...

    return True
```

---

## ⚠️ 重要规则

根据 `2-core-rules/server_config.md` 规范：

1. **服务器连接是必须的** - 不允许降级到本地优化
2. **IP查找脚本只运行一次** - 不重复尝试
3. **连接失败后必须明确告知用户** - 不要自动切换方案

### 执行流程

```
1. 首次连接服务器
   ↓ 失败
2. 运行 IP 查找脚本 (D:\ai_project\ip_find\ip_finder.py)
   ↓ 成功
3. 第2次连接服务器
   ↓ 失败
4. 返回失败，终止任务
   ❌ 禁止在本地运行大规模优化
```

---

## 🧪 测试方法

### 测试1: 基础连接测试

```bash
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates
python server_connection.py
```

### 测试2: 使用示例脚本

```bash
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates
python example_server_task.py
```

选择要测试的场景：
- 1. 基础连接测试
- 2. 遗传算法优化示例
- 3. XGBoost训练示例

---

## 📝 依赖要求

**必需**:
- Python 3.7+
- `D:\ai_project\ip_find\ip_finder.py` 脚本存在

**可选**:
- `paramiko` - 用于更可靠的SSH连接测试
  ```bash
  pip install paramiko
  ```
  如果未安装，将自动降级为socket连接测试

---

## 🐛 故障排查

### 问题1: "找不到IP查找脚本"

**错误信息**:
```
❌ 找不到IP查找脚本: D:\ai_project\ip_find\ip_finder.py
```

**解决方法**:
1. 检查脚本路径是否正确
2. 确认文件存在
3. 如需修改路径，编辑 `server_connection.py` 第19行

### 问题2: "IP查找脚本执行超时"

**错误信息**:
```
❌ IP查找脚本执行超时（60秒）
```

**解决方法**:
1. 检查网络连接
2. 手动运行脚本测试: `python D:\ai_project\ip_find\ip_finder.py`
3. 如需调整超时，修改 `server_connection.py` 第28行的 `timeout=60`

### 问题3: "第2次连接仍失败"

**错误信息**:
```
❌ 服务器连接失败（已尝试2次）
```

**解决方法**:
1. 检查服务器状态
2. 手动运行IP查找脚本: `python D:\ai_project\ip_find\ip_finder.py`
3. 手动SSH测试: `ssh mingrui@ip1.e0123.cn -p 1122`
4. 联系服务器管理员

---

## 📞 支持

- **规范文档**: `2-core-rules/server_config.md`
- **使用示例**: `5-templates/example_server_task.py`
- **源代码**: `5-templates/server_connection.py`

---

**创建日期**: 2026-01-29
**版本**: v1.0
**维护者**: CTA量化交易工具包
