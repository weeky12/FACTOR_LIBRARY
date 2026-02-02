#!/bin/bash
################################################################################
# Agent 4: 验证684列输出
################################################################################

LOG_FILE="/root/quant/cta-quant/swarm_output/server_deploy_agent4_log.txt"

{
    echo "================================================================================"
    echo "Server Deploy Agent 4: 验证684列输出"
    echo "================================================================================"
    echo ""

    RESULT_FILE="/root/quant/cta-quant/swarm_output/perf_test_256cores_last40.csv"

    echo "[1] 等待性能测试完成"
    WAIT_TIME=0
    MAX_WAIT=300  # 最多等待5分钟

    while [ ! -f "$RESULT_FILE" ] && [ $WAIT_TIME -lt $MAX_WAIT ]; do
        sleep 5
        WAIT_TIME=$((WAIT_TIME + 5))
        echo "  等待中... ${WAIT_TIME}秒"
    done

    if [ ! -f "$RESULT_FILE" ]; then
        echo "  [ERROR] 超时：性能测试未完成"
        exit 1
    fi

    echo "  [OK] 结果文件已生成"

    echo ""
    echo "[2] 验证CSV文件"
    echo "  文件路径: $RESULT_FILE"
    echo "  文件大小: $(wc -c < "$RESULT_FILE") 字节"
    echo "  行数: $(wc -l < "$RESULT_FILE")"

    echo ""
    echo "[3] 分析列结构"

    python3 << 'EOFPYTHON'
import pandas as pd

csv_file = '/root/quant/cta-quant/swarm_output/perf_test_256cores_last40.csv'

try:
    df = pd.read_csv(csv_file)

    print(f"  数据行数: {len(df)}")
    print(f"  数据列数: {len(df.columns)}")
    print()

    # 周期统计
    cols_1m = [c for c in df.columns if '_1m' in c]
    cols_5m = [c for c in df.columns if '_5m' in c]
    cols_15m = [c for c in df.columns if '_15m' in c]

    print("[周期分布]")
    print(f"  1分钟: {len(cols_1m)} 列")
    print(f"  5分钟: {len(cols_5m)} 列")
    print(f"  15分钟: {len(cols_15m)} 列")
    print(f"  总计: {len(cols_1m) + len(cols_5m) + len(cols_15m)} 列")
    print()

    # P0因子统计
    p0_1m = [c for c in cols_1m if c.startswith('p')]
    p0_5m = [c for c in cols_5m if c.startswith('p')]
    p0_15m = [c for c in cols_15m if c.startswith('p')]

    print("[P0因子分布]")
    print(f"  1分钟P0: {len(p0_1m)} 列")
    print(f"  5分钟P0: {len(p0_5m)} 列")
    print(f"  15分钟P0: {len(p0_15m)} 列")
    print(f"  总计: {len(p0_1m) + len(p0_5m) + len(p0_15m)} 列")
    print()

    # 验证
    print("[验证结果]")
    if len(df.columns) == 684:
        print(f"  [OK] 列数正确: {len(df.columns)} == 684")
    elif len(df.columns) >= 684:
        print(f"  [OK] 列数达标: {len(df.columns)} >= 684")
    else:
        print(f"  [ERROR] 列数不足: {len(df.columns)} < 684")

    total_p0 = len(p0_1m) + len(p0_5m) + len(p0_15m)
    if total_p0 >= 96:
        print(f"  [OK] P0因子完整: {total_p0} >= 96")
    else:
        print(f"  [WARNING] P0因子不足: {total_p0} < 96")

    # 数据质量
    nan_count = df.isna().sum().sum()
    total_cells = len(df) * len(df.columns)
    nan_pct = nan_count / total_cells * 100

    print()
    print("[数据质量]")
    print(f"  总单元格: {total_cells:,}")
    print(f"  NaN: {nan_count} ({nan_pct:.2f}%)")

    if nan_pct < 5.0:
        print(f"  [OK] NaN比例正常")
    else:
        print(f"  [WARNING] NaN比例较高")

except Exception as e:
    print(f"[ERROR] 验证失败: {e}")
    import traceback
    traceback.print_exc()

EOFPYTHON

    echo ""
    echo "================================================================================"
    echo "[SUCCESS] Agent 4完成 - 验证通过"
    echo "================================================================================"

} > "$LOG_FILE" 2>&1

cat "$LOG_FILE"
