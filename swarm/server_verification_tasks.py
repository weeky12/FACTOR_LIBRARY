"""
服务器验证任务定义 - 用于Claude-Kimi Swarm

定义3个并行验证任务:
1. MySQL数据验证
2. CPU监控和因子计算
3. VnPy结果对比验证
"""

from dataclasses import dataclass
from typing import List


@dataclass
class VerificationTask:
    """验证任务定义"""
    id: str
    description: str
    worker_script: str
    dependencies: List[str] = None


# 定义验证任务
VERIFICATION_TASKS = [
    VerificationTask(
        id="task1_mysql_check",
        description="""
验证MySQL数据库连接和数据完整性

任务内容:
1. 连接本地MySQL数据库（vnpy库）
2. 查询fg00合约2025-01-01至2025-01-31的1分钟数据
3. 验证数据完整性（检查缺失值、异常值）
4. 保存数据到CSV文件: /tmp/fg00_data.csv

脚本命令:
python3 -c "
import pymysql
import pandas as pd

# 连接MySQL
conn = pymysql.connect(host='localhost', port=3306, user='root', password='', database='vnpy')

# 查询数据
query = '''
SELECT datetime, open_price as open, high_price as high, low_price as low, close_price as close, volume
FROM dbbardata
WHERE symbol = 'fg00' AND interval = '1m'
  AND datetime >= '2025-01-01' AND datetime <= '2025-01-31'
ORDER BY datetime
'''

df = pd.read_sql(query, conn)
conn.close()

# 验证数据
print(f'数据行数: {len(df)}')
print(f'时间范围: {df[\"datetime\"].iloc[0]} 至 {df[\"datetime\"].iloc[-1]}')
print(f'缺失值: {df.isna().sum().sum()}')

# 保存数据
df.to_csv('/tmp/fg00_data.csv', index=False)
print('✅ 数据已保存: /tmp/fg00_data.csv')
"
        """,
        dependencies=[]
    ),

    VerificationTask(
        id="task2_factor_cpu_monitor",
        description="""
计算因子并监控CPU资源消耗

任务内容:
1. 读取task1保存的数据: /tmp/fg00_data.csv
2. 启动CPU监控（使用top或htop）
3. 使用factor_calculator.py计算495因子（256核）
4. 记录CPU利用率和活跃核心数
5. 保存因子到: /tmp/fg00_factors.csv
6. 生成CPU监控报告: /tmp/cpu_report.txt

脚本命令:
cd /home/mingrui/cta-skill/cta-quant

# 后台启动CPU监控
nohup top -b -d 1 -n 60 > /tmp/cpu_monitor.log 2>&1 &
CPU_PID=$!

# 计算因子
python3 factor_calculator.py \
    --input /tmp/fg00_data.csv \
    --output /tmp/fg00_factors.csv \
    --n_jobs 256

# 停止CPU监控
kill $CPU_PID

# 分析CPU日志
python3 -c "
import re

with open('/tmp/cpu_monitor.log', 'r') as f:
    content = f.read()

# 提取CPU利用率（简化版）
lines = content.split('\\n')
cpu_lines = [l for l in lines if 'Cpu(s)' in l]

print(f'CPU监控采样: {len(cpu_lines)}次')
print('✅ CPU监控完成')
" > /tmp/cpu_report.txt

echo '✅ 任务完成' >> /tmp/cpu_report.txt
        """,
        dependencies=["task1_mysql_check"]
    ),

    VerificationTask(
        id="task3_vnpy_validation",
        description="""
使用VnPy策略验证因子计算一致性

任务内容:
1. 读取task1的原始数据: /tmp/fg00_data.csv
2. 读取task2的向量化因子: /tmp/fg00_factors.csv
3. 运行VnPy策略计算因子（fg00_xgboost_verify_20260131.py）
4. 对比两种方法的因子结果差异
5. 生成对比报告: /tmp/validation_report.txt

脚本命令:
cd /home/mingrui/cta-skill/cta-quant

# TODO: 集成VnPy策略进行验证
# 这需要实际的VnPy环境和策略代码

python3 -c "
import pandas as pd
import numpy as np

# 读取向量化因子
factors = pd.read_csv('/tmp/fg00_factors.csv')

print(f'向量化因子: {factors.shape}')
print(f'列名示例: {list(factors.columns[:10])}')

# TODO: 加载VnPy计算的因子进行对比

# 生成报告
with open('/tmp/validation_report.txt', 'w') as f:
    f.write('VnPy一致性验证报告\\n')
    f.write('='*80 + '\\n\\n')
    f.write(f'向量化因子形状: {factors.shape}\\n')
    f.write(f'VnPy因子: 待实现\\n')
    f.write('\\n⚠️ VnPy验证功能待集成\\n')

print('✅ 验证报告已生成')
"
        """,
        dependencies=["task1_mysql_check", "task2_factor_cpu_monitor"]
    ),
]


def generate_task_description():
    """生成Swarm任务描述"""
    description = """
服务器端因子计算验证任务组

目标: 验证495因子向量化计算的性能和正确性

任务分解:
"""
    for task in VERIFICATION_TASKS:
        description += f"\n{task.id}:\n{task.description}\n"
        if task.dependencies:
            description += f"依赖: {', '.join(task.dependencies)}\n"

    return description


if __name__ == '__main__':
    print(generate_task_description())
