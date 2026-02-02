"""
Claude-Kimi Swarm 使用示例

演示如何使用Claude协调器管理多个Kimi Workers执行任务
"""

from orchestrator import ClaudeOrchestrator


def example_1_factor_optimization():
    """示例1: 因子计算性能优化"""
    print("\n" + "="*80)
    print("示例1: 因子计算性能优化")
    print("="*80 + "\n")

    # 创建协调器（3个Kimi Workers）
    orchestrator = ClaudeOrchestrator(num_workers=3)

    # 定义主任务
    main_task = """
优化factors_numba_parallel.py的性能：
分析当前因子计算瓶颈（使用cProfile）
优化Numba JIT函数中的类型转换
优化Pool(256)的任务分配策略
运行基准测试并生成对比报告
"""

    # Claude分解任务
    subtasks = orchestrator.decompose_task(main_task)

    # 分配给Workers并执行
    orchestrator.assign_tasks(subtasks)

    # 监控进度
    orchestrator.monitor_progress(check_interval=10, timeout=600)

    # 汇总结果
    results = orchestrator.aggregate_results()

    # 生成报告
    orchestrator.generate_report("factor_optimization_report.md")

    return results


def example_2_code_refactoring():
    """示例2: 代码重构"""
    print("\n" + "="*80)
    print("示例2: 代码重构")
    print("="*80 + "\n")

    orchestrator = ClaudeOrchestrator(num_workers=3)

    main_task = """
重构train_fg00_NUMBA_256.py：
提取通用函数到utils/model_utils.py模块
为所有函数添加类型注解（mypy兼容）
优化import语句，删除未使用的导入
更新所有函数的文档字符串（Google风格）
运行pylint检查并修复所有warnings
"""

    subtasks = orchestrator.decompose_task(main_task)
    orchestrator.assign_tasks(subtasks)
    orchestrator.monitor_progress(check_interval=10, timeout=600)

    results = orchestrator.aggregate_results()
    orchestrator.generate_report("code_refactoring_report.md")

    return results


def example_3_parallel_tasks():
    """示例3: 并行执行独立任务"""
    print("\n" + "="*80)
    print("示例3: 并行执行独立任务")
    print("="*80 + "\n")

    orchestrator = ClaudeOrchestrator(num_workers=3)

    # 三个完全独立的任务，可以完全并行
    main_task = """
为indicators_numba.py添加单元测试
为factors_numba_parallel.py生成API文档
运行mypy类型检查并修复所有错误
"""

    subtasks = orchestrator.decompose_task(main_task)
    orchestrator.assign_tasks(subtasks)
    orchestrator.monitor_progress(check_interval=10, timeout=600)

    results = orchestrator.aggregate_results()
    orchestrator.generate_report("parallel_tasks_report.md")

    return results


def example_4_custom_decomposition():
    """示例4: 自定义任务分解"""
    print("\n" + "="*80)
    print("示例4: 自定义任务分解")
    print("="*80 + "\n")

    from orchestrator import SubTask

    orchestrator = ClaudeOrchestrator(num_workers=3)

    # 手动定义子任务（更精确的控制）
    subtasks = [
        SubTask(
            id="1",
            description="实现新的J类因子：j_factor_51到j_factor_60（多时间尺度特征）"
        ),
        SubTask(
            id="2",
            description="为新增的J类因子编写单元测试，覆盖率>90%"
        ),
        SubTask(
            id="3",
            description="更新JKL_FACTORS_DESCRIPTION.md文档，添加新因子说明"
        ),
        SubTask(
            id="4",
            description="运行完整训练流程，验证新因子的特征重要性"
        ),
    ]

    orchestrator.assign_tasks(subtasks)
    orchestrator.monitor_progress(check_interval=10, timeout=900)

    results = orchestrator.aggregate_results()
    orchestrator.generate_report("custom_decomposition_report.md")

    return results


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        example_num = int(sys.argv[1])
        examples = {
            1: example_1_factor_optimization,
            2: example_2_code_refactoring,
            3: example_3_parallel_tasks,
            4: example_4_custom_decomposition,
        }

        if example_num in examples:
            examples[example_num]()
        else:
            print(f"错误：示例{example_num}不存在")
            print("可用示例：1, 2, 3, 4")
    else:
        print("用法: python example_usage.py <示例编号>")
        print("\n可用示例:")
        print("  1 - 因子计算性能优化")
        print("  2 - 代码重构")
        print("  3 - 并行执行独立任务")
        print("  4 - 自定义任务分解")
