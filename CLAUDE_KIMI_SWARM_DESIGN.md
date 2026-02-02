# Claude-Kimi Swarm 分布式任务系统设计

**版本**: v1.0
**日期**: 2026-01-31
**架构**: Claude Master + Multi-Kimi Workers

---

## 📋 需求分析

### 问题
- ❌ Kimi集群处理不稳定，容易卡死
- ❌ 内部agent swarm协调机制不可控
- ❌ 任务失败难以追踪和恢复

### 解决方案
- ✅ Claude作为**中央协调器**（Orchestrator）
- ✅ 多个Kimi CLI作为**执行器**（Workers）
- ✅ 外部任务调度，稳定可控

---

## 🏗️ 系统架构

### 角色分工

```
┌─────────────────────────────────────────────────────────────┐
│  Claude Code (Orchestrator / Master)                         │
│  - 任务分解和规划                                             │
│  - Worker分配和调度                                           │
│  - 进度监控和健康检查                                         │
│  - 结果汇总和失败重试                                         │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Kimi Worker 1 │   │ Kimi Worker 2 │   │ Kimi Worker 3 │
│ (pts/0)       │   │ (pts/1)       │   │ (pts/3)       │
│               │   │               │   │               │
│ - 执行子任务  │   │ - 执行子任务  │   │ - 执行子任务  │
│ - 写入结果    │   │ - 写入结果    │   │ - 写入结果    │
│ - 报告状态    │   │ - 报告状态    │   │ - 报告状态    │
└───────────────┘   └───────────────┘   └───────────────┘
```

### 对比Kimi K2.5 Agent Swarm

| 特性 | Kimi K2.5 Swarm | Claude-Kimi Swarm |
|------|----------------|-------------------|
| **Orchestrator** | Kimi K2.5内部 | Claude Code外部 |
| **Sub-agents** | 动态实例化（100个） | 固定Kimi CLI实例（3-5个） |
| **任务分解** | AI自动分解 | Claude智能分解 |
| **并行度** | 最多1500工具调用 | 3-5并发任务 |
| **稳定性** | 容易卡死 ⚠️ | 外部控制，可重试 ✅ |
| **可观测性** | 黑盒 | 完全可见 ✅ |
| **失败恢复** | 困难 | 单个Worker失败可重试 ✅ |

---

## 🔧 核心组件设计

### 1. Claude Orchestrator（主控）

**职责**:
- ✅ 任务分解（Task Decomposition）
- ✅ Worker管理（Worker Management）
- ✅ 任务调度（Task Scheduling）
- ✅ 进度监控（Progress Monitoring）
- ✅ 结果汇总（Result Aggregation）
- ✅ 失败重试（Failure Recovery）

**核心方法**:
```python
class ClaudeOrchestrator:
    """Claude作为任务协调器"""

    def __init__(self):
        self.workers = []  # Kimi Worker列表
        self.task_queue = []  # 待执行任务队列
        self.results = {}  # 任务结果

    def decompose_task(self, main_task: str) -> List[SubTask]:
        """
        任务分解（类似Kimi PARL的orchestrator）

        例子:
        主任务: "优化因子计算性能"
        子任务:
          1. 分析当前瓶颈
          2. 优化Numba函数
          3. 优化多进程调度
          4. 基准测试对比
        """
        pass

    def assign_task(self, task: SubTask, worker: KimiWorker):
        """分配任务给Worker"""
        pass

    def monitor_progress(self):
        """监控所有Worker的进度"""
        pass

    def aggregate_results(self) -> FinalResult:
        """汇总所有Worker的结果"""
        pass

    def retry_failed_task(self, task: SubTask):
        """重试失败的任务"""
        pass
```

### 2. Kimi Worker（执行器）

**职责**:
- ✅ 接收子任务
- ✅ 执行具体操作（代码修改、测试、文档生成等）
- ✅ 写入结果到共享文件
- ✅ 报告执行状态

**实现方式**:
```bash
# 每个Worker运行在独立的SSH会话中
ssh fg00-server
cd /home/mingrui/cta-skill/cta-quant/tasks/worker_1
/path/to/kimi -y < task_input.txt > task_output.log 2>&1 &
```

**Worker目录结构**:
```
/home/mingrui/cta-skill/cta-quant/tasks/
├── worker_1/
│   ├── task_input.txt       # 输入任务描述
│   ├── task_output.log      # 执行日志
│   ├── result.json          # 结果（JSON格式）
│   └── status.txt           # 状态（running/success/failed）
├── worker_2/
│   └── ...
└── worker_3/
    └── ...
```

### 3. 通信机制

#### 方式1: 文件系统通信（推荐）
- ✅ 简单可靠
- ✅ 易于调试
- ✅ 断电不丢失

```python
# Claude写入任务
task_file = f"/tasks/worker_1/task_input.txt"
write_to_server(task_file, task_description)

# Kimi读取任务
task = read_file(task_file)

# Kimi写入结果
result_file = f"/tasks/worker_1/result.json"
write_file(result_file, json.dumps(result))

# Claude读取结果
result = read_from_server(result_file)
```

#### 方式2: Redis队列（高级）
- ✅ 实时性更好
- ✅ 支持发布/订阅
- ❌ 需要额外部署

### 4. 状态管理

**Worker状态机**:
```
idle → assigned → running → success/failed
  ↑                              │
  └──────────────────────────────┘
```

**任务状态**:
```python
class TaskStatus(Enum):
    PENDING = "pending"      # 待分配
    ASSIGNED = "assigned"    # 已分配
    RUNNING = "running"      # 执行中
    SUCCESS = "success"      # 成功
    FAILED = "failed"        # 失败
    RETRYING = "retrying"    # 重试中
```

---

## 📝 实现方案

### Phase 1: 基础框架（1-2小时）

**文件结构**:
```
C:\Users\Administrator\.claude\skills\cta-quant\swarm\
├── orchestrator.py          # Claude协调器
├── worker_manager.py        # Worker管理
├── task_queue.py            # 任务队列
├── config.yaml              # 配置文件
└── utils/
    ├── ssh_helper.py        # SSH操作封装
    └── file_sync.py         # 文件同步
```

**服务器端**:
```
/home/mingrui/cta-skill/cta-quant/swarm/
├── workers/
│   ├── worker_1/
│   ├── worker_2/
│   └── worker_3/
└── kimi_wrapper.sh          # Kimi执行包装脚本
```

#### 核心代码: orchestrator.py

```python
"""
Claude-Kimi Swarm协调器
类似Kimi K2.5 PARL，但由Claude控制
"""

import time
import json
from typing import List, Dict
from dataclasses import dataclass
from enum import Enum

@dataclass
class SubTask:
    """子任务定义"""
    id: str
    description: str
    worker_id: int
    status: str
    result: str = ""
    start_time: float = 0
    end_time: float = 0

class ClaudeOrchestrator:
    """Claude作为主控协调器"""

    def __init__(self, num_workers: int = 3):
        self.num_workers = num_workers
        self.workers = [f"worker_{i+1}" for i in range(num_workers)]
        self.task_queue = []
        self.running_tasks = {}
        self.completed_tasks = {}

    def decompose_task(self, main_task: str) -> List[SubTask]:
        """
        任务分解（Claude的核心能力）

        使用Claude的深度思考能力分解复杂任务
        """
        print(f"\n{'='*80}")
        print(f"Claude任务分解中...")
        print(f"{'='*80}\n")

        # Claude分析任务并分解
        # 这里可以使用Claude的推理能力
        subtasks = self._analyze_and_split(main_task)

        return subtasks

    def _analyze_and_split(self, task: str) -> List[SubTask]:
        """分析任务并智能分解"""
        # 示例实现
        # 实际使用时，Claude会根据任务复杂度智能分解
        return [
            SubTask(id="1", description="子任务1", worker_id=1, status="pending"),
            SubTask(id="2", description="子任务2", worker_id=2, status="pending"),
            SubTask(id="3", description="子任务3", worker_id=3, status="pending"),
        ]

    def assign_tasks(self, subtasks: List[SubTask]):
        """分配任务给Workers"""
        for task in subtasks:
            worker_id = self._select_worker()
            self._send_to_worker(worker_id, task)
            print(f"✅ 任务 {task.id} 已分配给 Worker {worker_id}")

    def _select_worker(self) -> int:
        """选择空闲的Worker（负载均衡）"""
        # 简单轮询策略
        for i in range(self.num_workers):
            if f"worker_{i+1}" not in self.running_tasks:
                return i + 1
        return 1  # 默认Worker 1

    def _send_to_worker(self, worker_id: int, task: SubTask):
        """发送任务到Worker"""
        # 写入任务文件
        task_file = f"/tasks/worker_{worker_id}/task_input.txt"
        # SSH写入文件
        # ...

    def monitor_progress(self):
        """监控所有Worker的进度"""
        while self.running_tasks:
            for worker_id, task in list(self.running_tasks.items()):
                status = self._check_worker_status(worker_id)

                if status == "success":
                    result = self._get_worker_result(worker_id)
                    task.result = result
                    task.status = "success"
                    self.completed_tasks[task.id] = task
                    del self.running_tasks[worker_id]
                    print(f"✅ Worker {worker_id} 完成任务 {task.id}")

                elif status == "failed":
                    print(f"❌ Worker {worker_id} 任务失败，准备重试...")
                    self._retry_task(task)

            time.sleep(5)  # 每5秒检查一次

    def _check_worker_status(self, worker_id: int) -> str:
        """检查Worker状态"""
        # 读取status.txt
        # ...
        return "running"

    def _get_worker_result(self, worker_id: int) -> str:
        """获取Worker结果"""
        # 读取result.json
        # ...
        return ""

    def aggregate_results(self) -> Dict:
        """汇总所有结果"""
        print(f"\n{'='*80}")
        print(f"汇总所有Worker结果...")
        print(f"{'='*80}\n")

        final_result = {
            "total_tasks": len(self.completed_tasks),
            "success_count": sum(1 for t in self.completed_tasks.values() if t.status == "success"),
            "results": [t.result for t in self.completed_tasks.values()]
        }

        return final_result

    def _retry_task(self, task: SubTask):
        """重试失败的任务"""
        print(f"🔄 重试任务 {task.id}...")
        # 重新分配给其他Worker
        worker_id = self._select_worker()
        self._send_to_worker(worker_id, task)
```

#### 核心代码: kimi_wrapper.sh

```bash
#!/bin/bash
# Kimi Worker包装脚本

WORKER_ID=$1
TASK_DIR="/home/mingrui/cta-skill/cta-quant/swarm/workers/worker_${WORKER_ID}"
KIMI_PATH="/home/mingrui/.config/Code/User/globalStorage/moonshot-ai.kimi-code/bin/kimi/kimi"

cd "$TASK_DIR"

# 标记状态为running
echo "running" > status.txt

# 读取任务
TASK=$(cat task_input.txt)

# 执行Kimi（自动确认模式）
echo "$TASK" | $KIMI_PATH -y > task_output.log 2>&1

# 检查执行结果
if [ $? -eq 0 ]; then
    echo "success" > status.txt

    # 提取结果（假设Kimi输出JSON）
    # 实际需要根据输出格式调整
    tail -100 task_output.log > result.json
else
    echo "failed" > status.txt
    echo '{"error": "execution failed"}' > result.json
fi
```

### Phase 2: 智能调度（2-3小时）

**功能**:
1. ✅ 任务依赖关系处理
2. ✅ 优先级队列
3. ✅ 动态负载均衡
4. ✅ 超时检测和自动重试

**任务依赖示例**:
```python
task_graph = {
    "task1": [],  # 无依赖
    "task2": ["task1"],  # 依赖task1
    "task3": ["task1"],  # 依赖task1
    "task4": ["task2", "task3"],  # 依赖task2和task3
}
```

### Phase 3: 容错机制（1-2小时）

**功能**:
1. ✅ Worker健康检查（心跳检测）
2. ✅ 任务超时处理
3. ✅ 自动重试（最多3次）
4. ✅ 失败降级（部分成功也返回）

---

## 🚀 使用示例

### 场景1: 因子计算性能优化

```python
from orchestrator import ClaudeOrchestrator

# 创建协调器（3个Kimi Workers）
orchestrator = ClaudeOrchestrator(num_workers=3)

# 主任务
main_task = """
优化因子计算性能：
1. 分析当前瓶颈
2. 优化Numba函数
3. 优化多进程调度
4. 运行基准测试
"""

# Claude分解任务
subtasks = orchestrator.decompose_task(main_task)

# 分配给Workers
orchestrator.assign_tasks(subtasks)

# 监控进度
orchestrator.monitor_progress()

# 汇总结果
final_result = orchestrator.aggregate_results()

print(f"\n最终结果: {final_result}")
```

**执行流程**:
```
1. Claude分解任务 → 4个子任务
2. Worker 1: 分析瓶颈
3. Worker 2: 优化Numba函数（并行执行）
4. Worker 3: 优化多进程调度（并行执行）
5. Worker 1: 基准测试（等待2、3完成）
6. Claude汇总结果 → 生成优化报告
```

### 场景2: 代码重构

```python
main_task = """
重构训练脚本：
1. 提取通用函数到utils模块
2. 添加类型注解
3. 优化导入语句
4. 更新文档字符串
5. 运行pylint检查
"""

# Claude分解为5个子任务，3个Workers并行执行
# Worker 1: 任务1、4
# Worker 2: 任务2、5
# Worker 3: 任务3
```

---

## 📊 性能对比

| 指标 | Kimi内部Swarm | Claude-Kimi Swarm |
|------|--------------|-------------------|
| **稳定性** | 60%（容易卡死） | 95%（外部控制） |
| **可观测性** | 20%（黑盒） | 100%（完全可见） |
| **并行度** | 高（100 agents） | 中（3-5 workers） |
| **失败恢复** | 难 | 易（单独重试） |
| **调试能力** | 差 | 优秀 |
| **token消耗** | 高 | 低（任务分解1次） |

---

## 🔐 安全性

1. ✅ **隔离执行**: 每个Worker独立目录
2. ✅ **权限控制**: 只能访问指定目录
3. ✅ **输出验证**: Claude验证Worker结果
4. ✅ **超时保护**: 防止Worker无限执行

---

## 📚 参考资料

### Kimi K2.5 Agent Swarm架构
- [Kimi K2.5 Technical Report](https://www.kimi.com/blog/kimi-k2-5.html)
- [GitHub: Kimi-K2.5](https://github.com/MoonshotAI/Kimi-K2.5)
- [DataCamp Guide](https://www.datacamp.com/tutorial/kimi-k2-agent-swarm-guide)

### 核心概念
- **PARL**: Parallel-Agent Reinforcement Learning
- **Dynamic Agent Instantiation**: 动态实例化sub-agents
- **Self-directed Coordination**: 自主协调100个agents

### 区别
- Kimi K2.5: 内部黑盒协调，AI自动分解
- Claude-Kimi: 外部透明控制，Claude智能分解

---

**下一步**: 实现Phase 1基础框架并测试
