# 服务器配置规则

## 版本: v1.1
## 创建日期: 2026-01-20
## 更新日期: 2026-01-23
## 适用范围: 所有需要服务器资源的项目

---

## ⚠️ 核心原则

**服务器配置统一管理**: 所有服务器相关配置（连接信息、计算资源、并行配置）统一在此文档记录，其他文档只引用此文档。

---

## 🤖 AI执行指令

**完整规则详见**: `general_rules.md` - AI执行行为规范章节

**核心要求**:
- 数据准备、向量化回测、参数优化、模型训练 → **直接默认服务器环境**
- ❌ 禁止询问 "本地还是服务器？"
- ✅ 直接生成 SSH 命令: `ssh mingrui@ip1.e0123.cn -p 1122`

---

## 📋 服务器配置

### Ubuntu 24 服务器 (量化交易优化)

```yaml
服务器:
  host: ip1.e0123.cn
  port: 1122
  user: mingrui
  用途: 量化回测、GA优化、向量化计算

计算资源:
  CPU核心: 256 (无限制)
  内存: 384GB
  GPU: RTX 4090 (48GB显存)  # ⚠️ 仅用于数据预处理和因子计算，策略回测禁止使用GPU
  线程限制: 0 (不限制)

数据库:
  # 详细配置请参考 database_config.md
  密码配置: 自动检测（详见 database_config.md）
```

### 服务器连接

**SSH连接**:
```bash
ssh mingrui@ip1.e0123.cn -p 1122
```

**工作目录**:
```bash
cd /home/mingrui/research
```

---

## 🔧 并行处理配置

### 强制使用256线程

**joblib并行示例**:
```python
from joblib import Parallel, delayed

# 必须使用 n_jobs=256
results = Parallel(n_jobs=256, backend='loky', verbose=1)(
    delayed(evaluate_params)(params) for params in all_params
)
```

**multiprocessing.Pool示例**:
```python
from multiprocessing import Pool

# 必须使用 processes=256
with Pool(processes=256) as pool:
    results = pool.map(evaluate_individual, population)
```

**检查清单**:
- [ ] 所有服务器回测脚本必须使用 n_jobs=256 或 processes=256
- [ ] 验证日志确认256进程启动

---

## ⚠️ 服务器连接失败处理

**处理流程**:
```
1. 首次连接服务器失败
   ↓
2. 运行 IP 查找脚本: python D:\ai_project\ip_find\ip_finder.py
   ↓
3. 使用新 IP 重新连接
   ↓
4. 如仍失败 -> 返回失败，终止任务
   ↓
   ❌ 禁止在本地运行大规模优化 (本地资源不足)
```

**重要规则**:
- 服务器连接是必须的，不允许降级到本地优化
- IP查找脚本只运行一次，不重复尝试
- 连接失败后必须明确告知用户，不要自动切换方案

### 🛠️ 实现工具

**服务器连接模块**: `5-templates/server_connection.py`

提供自动重试功能的连接工具：

```python
from server_connection import connect_server_with_retry

# 自动处理连接失败和IP查找
success, message = connect_server_with_retry(
    host="ip1.e0123.cn",
    port=1122,
    user="mingrui",
    retry_with_ip_finder=True  # 启用IP查找自动重试
)

if not success:
    print(f"❌ 服务器连接失败: {message}")
    sys.exit(1)

# 连接成功，继续执行任务
print("✅ 服务器连接成功，开始执行任务")
```

**使用示例**: `5-templates/example_server_task.py`

---

## 📚 相关规则

- `database_config.md` - 数据库配置规则
- `vectorized_backtest_standard.md` - 向量化回测标准
- `backtest_exit_strategy.md` - 出场策略规则

---

*创建日期: 2026-01-20*
*优先级: 高（所有涉及服务器的代码必须遵守）*
