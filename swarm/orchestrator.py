"""
Claude-Kimi Swarm协调器

架构: Claude Master + Multi-Kimi Workers
灵感: Kimi K2.5 PARL架构
优势: 外部可控、稳定性高、失败可恢复
"""

import time
import json
import subprocess
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class SubTask:
    """子任务定义"""
    id: str
    description: str
    worker_id: Optional[int] = None
    status: str = "pending"
    result: str = ""
    error: str = ""
    start_time: float = 0
    end_time: float = 0
    retry_count: int = 0
    max_retries: int = 3

    def to_dict(self):
        return asdict(self)


class ClaudeOrchestrator:
    """
    Claude作为任务协调器

    职责:
    1. 任务分解（类似Kimi PARL的orchestrator）
    2. Worker管理和调度
    3. 进度监控和健康检查
    4. 结果汇总和失败重试
    """

    def __init__(
        self,
        num_workers: int = 3,
        server_host: str = "fg00-server",
        base_dir: str = "/home/mingrui/cta-skill/cta-quant/swarm"
    ):
        self.num_workers = num_workers
        self.server_host = server_host
        self.base_dir = base_dir

        self.workers = [f"worker_{i+1}" for i in range(num_workers)]
        self.task_queue: List[SubTask] = []
        self.running_tasks: Dict[str, SubTask] = {}
        self.completed_tasks: Dict[str, SubTask] = {}
        self.failed_tasks: Dict[str, SubTask] = {}

        # 初始化服务器目录
        self._init_server_dirs()

    def _init_server_dirs(self):
        """初始化服务器端目录结构"""
        print(f"\n{'='*80}")
        print(f"初始化Claude-Kimi Swarm环境")
        print(f"{'='*80}\n")

        for worker in self.workers:
            worker_dir = f"{self.base_dir}/workers/{worker}"
            cmd = f"ssh {self.server_host} 'mkdir -p {worker_dir}'"
            subprocess.run(cmd, shell=True, check=False)

        print(f"✅ 已创建{self.num_workers}个Worker目录")

    def decompose_task(self, main_task: str, context: str = "") -> List[SubTask]:
        """
        任务分解（Claude的核心能力）

        使用Claude的深度思考能力分解复杂任务

        参数:
            main_task: 主任务描述
            context: 额外上下文信息

        返回:
            子任务列表
        """
        print(f"\n{'='*80}")
        print(f"Claude任务分解中...")
        print(f"{'='*80}\n")
        print(f"主任务: {main_task}\n")

        # Claude分析任务并智能分解
        subtasks = self._analyze_and_split(main_task, context)

        print(f"✅ 分解为{len(subtasks)}个子任务:\n")
        for i, task in enumerate(subtasks, 1):
            print(f"  {i}. {task.description}")

        print()
        return subtasks

    def _analyze_and_split(self, task: str, context: str = "") -> List[SubTask]:
        """
        分析任务并智能分解

        这里是核心逻辑，Claude根据任务复杂度决定如何分解
        """
        # 示例实现：简单的关键词匹配分解
        # 实际使用时，可以调用Claude的推理能力进行更智能的分解

        if "优化" in task and "因子" in task:
            # 因子优化任务
            return [
                SubTask(id="1", description="分析当前因子计算瓶颈（profiling）"),
                SubTask(id="2", description="优化Numba JIT函数（去除不必要的类型转换）"),
                SubTask(id="3", description="优化多进程Pool调度（减少序列化开销）"),
                SubTask(id="4", description="运行基准测试并生成对比报告"),
            ]
        elif "重构" in task:
            # 代码重构任务
            return [
                SubTask(id="1", description="提取通用函数到utils模块"),
                SubTask(id="2", description="添加类型注解（mypy兼容）"),
                SubTask(id="3", description="优化导入语句和删除未使用代码"),
                SubTask(id="4", description="更新文档字符串（Google风格）"),
                SubTask(id="5", description="运行pylint和修复警告"),
            ]
        else:
            # 通用任务分解：按行拆分
            lines = [line.strip() for line in task.split('\n') if line.strip()]
            return [
                SubTask(id=str(i+1), description=line)
                for i, line in enumerate(lines)
            ]

    def assign_tasks(self, subtasks: List[SubTask]):
        """
        分配任务给Workers（负载均衡）

        策略:
        1. 优先分配给空闲Worker
        2. 如果都忙，排队等待
        3. 支持任务依赖（串行执行）
        """
        print(f"\n{'='*80}")
        print(f"任务分配中...")
        print(f"{'='*80}\n")

        for task in subtasks:
            worker_id = self._select_worker()

            if worker_id is not None:
                task.worker_id = worker_id
                task.status = "assigned"
                self._send_to_worker(worker_id, task)
                self.running_tasks[f"worker_{worker_id}"] = task
                print(f"✅ 任务 {task.id} 已分配给 Worker {worker_id}")
            else:
                # 所有Worker都忙，加入队列
                self.task_queue.append(task)
                print(f"⏳ 任务 {task.id} 加入等待队列")

    def _select_worker(self) -> Optional[int]:
        """选择空闲的Worker（简单轮询策略）"""
        for i in range(1, self.num_workers + 1):
            worker_key = f"worker_{i}"
            if worker_key not in self.running_tasks:
                return i
        return None

    def _send_to_worker(self, worker_id: int, task: SubTask):
        """
        发送任务到Worker

        方法: SSH写入任务文件 + 启动Kimi执行
        """
        worker_dir = f"{self.base_dir}/workers/worker_{worker_id}"

        # 1. 写入任务描述
        task_input = f"{worker_dir}/task_input.txt"
        cmd = f"ssh {self.server_host} 'echo \"{task.description}\" > {task_input}'"
        subprocess.run(cmd, shell=True, check=False)

        # 2. 写入任务元数据
        task_meta = f"{worker_dir}/task_meta.json"
        meta_data = {
            "task_id": task.id,
            "description": task.description,
            "assigned_at": time.time()
        }
        meta_json = json.dumps(meta_data)
        cmd = f"ssh {self.server_host} 'echo \\'{meta_json}\\' > {task_meta}'"
        subprocess.run(cmd, shell=True, check=False)

        # 3. 启动Kimi Worker（后台执行）
        kimi_wrapper = f"{self.base_dir}/kimi_wrapper.sh"
        cmd = f"ssh {self.server_host} 'bash {kimi_wrapper} {worker_id} &'"
        subprocess.run(cmd, shell=True, check=False)

        task.start_time = time.time()
        task.status = "running"

    def monitor_progress(self, check_interval: int = 5, timeout: int = 300):
        """
        监控所有Worker的进度

        参数:
            check_interval: 检查间隔（秒）
            timeout: 任务超时时间（秒）
        """
        print(f"\n{'='*80}")
        print(f"监控Worker进度中... (每{check_interval}秒检查一次)")
        print(f"{'='*80}\n")

        while self.running_tasks or self.task_queue:
            # 检查运行中的任务
            for worker_key, task in list(self.running_tasks.items()):
                worker_id = int(worker_key.split('_')[1])
                status = self._check_worker_status(worker_id)

                # 检查超时
                if time.time() - task.start_time > timeout:
                    print(f"⏰ Worker {worker_id} 任务超时，标记为失败")
                    status = "failed"
                    task.error = "timeout"

                if status == "success":
                    result = self._get_worker_result(worker_id)
                    task.result = result
                    task.status = "success"
                    task.end_time = time.time()
                    self.completed_tasks[task.id] = task
                    del self.running_tasks[worker_key]

                    elapsed = task.end_time - task.start_time
                    print(f"✅ Worker {worker_id} 完成任务 {task.id} (耗时: {elapsed:.1f}秒)")

                    # 分配下一个任务
                    self._assign_next_from_queue(worker_id)

                elif status == "failed":
                    print(f"❌ Worker {worker_id} 任务失败")
                    task.status = "failed"
                    task.end_time = time.time()
                    del self.running_tasks[worker_key]

                    # 重试逻辑
                    if task.retry_count < task.max_retries:
                        self._retry_task(task)
                    else:
                        print(f"❌ 任务 {task.id} 达到最大重试次数，放弃")
                        self.failed_tasks[task.id] = task

                    # 分配下一个任务
                    self._assign_next_from_queue(worker_id)

            time.sleep(check_interval)

        print(f"\n✅ 所有任务执行完毕")

    def _check_worker_status(self, worker_id: int) -> str:
        """检查Worker状态"""
        worker_dir = f"{self.base_dir}/workers/worker_{worker_id}"
        status_file = f"{worker_dir}/status.txt"

        cmd = f"ssh {self.server_host} 'cat {status_file} 2>/dev/null'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return "running"  # 文件不存在，默认运行中

    def _get_worker_result(self, worker_id: int) -> str:
        """获取Worker结果"""
        worker_dir = f"{self.base_dir}/workers/worker_{worker_id}"
        result_file = f"{worker_dir}/result.json"

        cmd = f"ssh {self.server_host} 'cat {result_file} 2>/dev/null'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return "{}"

    def _assign_next_from_queue(self, worker_id: int):
        """从队列中分配下一个任务"""
        if self.task_queue:
            next_task = self.task_queue.pop(0)
            next_task.worker_id = worker_id
            next_task.status = "assigned"
            self._send_to_worker(worker_id, next_task)
            self.running_tasks[f"worker_{worker_id}"] = next_task
            print(f"📋 从队列分配任务 {next_task.id} 给 Worker {worker_id}")

    def _retry_task(self, task: SubTask):
        """重试失败的任务"""
        task.retry_count += 1
        task.status = "retrying"
        print(f"🔄 重试任务 {task.id} (第{task.retry_count}次)")

        worker_id = self._select_worker()
        if worker_id is not None:
            task.worker_id = worker_id
            self._send_to_worker(worker_id, task)
            self.running_tasks[f"worker_{worker_id}"] = task
        else:
            # 加入队列等待
            self.task_queue.append(task)

    def aggregate_results(self) -> Dict:
        """汇总所有Worker的结果"""
        print(f"\n{'='*80}")
        print(f"汇总所有Worker结果...")
        print(f"{'='*80}\n")

        total_tasks = len(self.completed_tasks) + len(self.failed_tasks)
        success_count = len(self.completed_tasks)
        failed_count = len(self.failed_tasks)
        success_rate = (success_count / total_tasks * 100) if total_tasks > 0 else 0

        print(f"总任务数: {total_tasks}")
        print(f"成功: {success_count}")
        print(f"失败: {failed_count}")
        print(f"成功率: {success_rate:.1f}%\n")

        final_result = {
            "total_tasks": total_tasks,
            "success_count": success_count,
            "failed_count": failed_count,
            "success_rate": success_rate,
            "completed_tasks": [t.to_dict() for t in self.completed_tasks.values()],
            "failed_tasks": [t.to_dict() for t in self.failed_tasks.values()]
        }

        return final_result

    def generate_report(self, output_file: str = "swarm_report.md"):
        """生成执行报告"""
        results = self.aggregate_results()

        report = f"""# Claude-Kimi Swarm 执行报告

**生成时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}

## 📊 执行统计

- **总任务数**: {results['total_tasks']}
- **成功**: {results['success_count']}
- **失败**: {results['failed_count']}
- **成功率**: {results['success_rate']:.1f}%

## ✅ 已完成任务

"""
        for task_dict in results['completed_tasks']:
            elapsed = task_dict['end_time'] - task_dict['start_time']
            report += f"### 任务 {task_dict['id']}\n"
            report += f"- **描述**: {task_dict['description']}\n"
            report += f"- **执行器**: Worker {task_dict['worker_id']}\n"
            report += f"- **耗时**: {elapsed:.1f}秒\n"
            report += f"- **结果**:\n```json\n{task_dict['result']}\n```\n\n"

        if results['failed_tasks']:
            report += "## ❌ 失败任务\n\n"
            for task_dict in results['failed_tasks']:
                report += f"### 任务 {task_dict['id']}\n"
                report += f"- **描述**: {task_dict['description']}\n"
                report += f"- **重试次数**: {task_dict['retry_count']}\n"
                report += f"- **错误**: {task_dict['error']}\n\n"

        # 写入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report)

        print(f"✅ 报告已生成: {output_file}")

        return report


if __name__ == "__main__":
    # 使用示例
    orchestrator = ClaudeOrchestrator(num_workers=3)

    # 示例任务
    main_task = """
优化因子计算性能：
1. 分析当前瓶颈
2. 优化Numba函数
3. 优化多进程调度
4. 运行基准测试
"""

    # 分解任务
    subtasks = orchestrator.decompose_task(main_task)

    # 分配任务
    orchestrator.assign_tasks(subtasks)

    # 监控进度
    orchestrator.monitor_progress(check_interval=5, timeout=300)

    # 汇总结果
    results = orchestrator.aggregate_results()

    # 生成报告
    orchestrator.generate_report()

    print(f"\n{'='*80}")
    print(f"Claude-Kimi Swarm执行完成！")
    print(f"{'='*80}\n")
