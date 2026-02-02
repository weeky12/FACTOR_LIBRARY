"""测试layer1计算器的详细输出"""

import pandas as pd
import numpy as np
from layer1_base_calculator import load_layer1_config, generate_layer1_tasks, calculate_factor_task

# 生成测试数据
np.random.seed(42)
n = 1000
df = pd.DataFrame({
    'open': np.random.rand(n) * 100 + 3000,
    'high': np.random.rand(n) * 100 + 3100,
    'low': np.random.rand(n) * 100 + 2900,
    'close': np.random.rand(n) * 100 + 3000,
    'volume': np.random.rand(n) * 10000 + 1000
})

config = load_layer1_config()
tasks = generate_layer1_tasks(df, config, suffix='_test')

print(f'Generated {len(tasks)} tasks\n')
print('=' * 80)

success_count = 0
fail_count = 0
total_columns = 0
failed_tasks = []

for i, task in enumerate(tasks):
    result = calculate_factor_task(task)
    if result:
        success_count += 1
        total_columns += len(result)
        status = 'OK'
    else:
        fail_count += 1
        status = 'FAILED'
        failed_tasks.append(task)

    print(f'[{i+1:2d}] {task["factor_name"]:15s} -> {len(result) if result else 0:2d} cols [{status}]')

print('=' * 80)
print(f'\nSuccess: {success_count}/{len(tasks)} tasks')
print(f'Failed: {fail_count}/{len(tasks)} tasks')
print(f'Total columns generated: {total_columns}')

if failed_tasks:
    print(f'\nFailed tasks details:')
    for task in failed_tasks:
        print(f"  - {task['factor_name']}: {task['function']} with params {task['params']}")
