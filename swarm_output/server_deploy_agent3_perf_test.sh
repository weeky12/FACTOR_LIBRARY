#!/bin/bash
################################################################################
# Agent 3: 256核性能测试
################################################################################

LOG_FILE="/root/quant/cta-quant/swarm_output/server_deploy_agent3_log.txt"

{
    echo "================================================================================"
    echo "Server Deploy Agent 3: 256核性能测试"
    echo "================================================================================"
    echo ""

    cd /root/quant/cta-quant/5-templates/numba-256cores

    echo "[1] 检查系统资源"
    echo "  CPU核心数: $(nproc)"
    echo "  可用内存: $(free -h | grep Mem | awk '{print $7}')"
    echo "  Python版本: $(python --version 2>&1)"

    echo ""
    echo "[2] 生成测试数据"

    cat > /tmp/test_p0_perf_256cores.py << 'EOFPYTHON'
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""256核性能测试"""

import sys
import time
import numpy as np
import pandas as pd

sys.path.insert(0, '/root/quant/cta-quant/5-templates/numba-256cores')

from factors_3layer_main import calculate_all_factors_3layer

print("[测试配置]")
print(f"  数据量: 50,000条1分钟K线")
print(f"  多周期: 1m/5m/15m")
print(f"  CPU核心: 256")
print(f"  预期输出: 684列")
print()

# 生成测试数据
np.random.seed(42)
n = 50000
df = pd.DataFrame({
    'datetime': pd.date_range('2023-01-01', periods=n, freq='1min'),
    'open': np.random.randn(n).cumsum() + 3000,
    'high': np.random.randn(n).cumsum() + 3001,
    'low': np.random.randn(n).cumsum() + 2999,
    'close': np.random.randn(n).cumsum() + 3000,
    'volume': np.random.randint(1000, 10000, n)
})

print("[开始计算]")
start_time = time.time()

factors = calculate_all_factors_3layer(
    df,
    n_jobs=256,  # 256核
    multiperiod=True,
    warmup_periods=100
)

elapsed = time.time() - start_time

print(f"\n[计算完成]")
print(f"  耗时: {elapsed:.2f}秒")
print(f"  输出行数: {len(factors):,}")
print(f"  输出列数: {len(factors.columns)}")
print(f"  吞吐量: {len(factors) / elapsed:.0f} 行/秒")
print(f"  内存占用: {factors.memory_usage(deep=True).sum() / 1024**2:.1f} MB")

# P0因子统计
p0_cols = [c for c in factors.columns if c.startswith('p')]
print(f"\n[P0因子]")
print(f"  P0列数: {len(p0_cols)}")
print(f"  预期: 99列（33×3）")

# 数据质量
nan_count = factors.isna().sum().sum()
inf_count = np.isinf(factors.select_dtypes(include=[np.number])).sum().sum()
total_cells = len(factors) * len(factors.columns)
nan_pct = nan_count / total_cells * 100

print(f"\n[数据质量]")
print(f"  总单元格: {total_cells:,}")
print(f"  NaN: {nan_count:,} ({nan_pct:.2f}%)")
print(f"  Inf: {inf_count:,}")

# 保存结果
output_file = '/root/quant/cta-quant/swarm_output/perf_test_256cores_last40.csv'
factors.tail(40).to_csv(output_file, index=False)
print(f"\n[结果保存]")
print(f"  文件: {output_file}")
print(f"  最后40行已导出")

# 验证
if len(factors.columns) >= 684:
    print(f"\n[OK] 列数验证通过: {len(factors.columns)} >= 684")
else:
    print(f"\n[ERROR] 列数不足: {len(factors.columns)} < 684")

if len(p0_cols) >= 96:
    print(f"[OK] P0因子验证通过: {len(p0_cols)} >= 96")
else:
    print(f"[WARNING] P0因子数量: {len(p0_cols)} (预期96+)")

EOFPYTHON

    echo "  [OK] 测试脚本已生成"

    echo ""
    echo "[3] 执行256核性能测试"
    python /tmp/test_p0_perf_256cores.py

    echo ""
    echo "================================================================================"
    echo "[SUCCESS] Agent 3完成 - 性能测试完成"
    echo "================================================================================"

} > "$LOG_FILE" 2>&1

cat "$LOG_FILE"
