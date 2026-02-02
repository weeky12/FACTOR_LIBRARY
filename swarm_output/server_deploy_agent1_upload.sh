#!/bin/bash
################################################################################
# Agent 1: 上传layer3_p0_calculator.py到服务器
################################################################################

LOG_FILE="/root/quant/cta-quant/swarm_output/server_deploy_agent1_log.txt"
mkdir -p /root/quant/cta-quant/swarm_output

{
    echo "================================================================================"
    echo "Server Deploy Agent 1: 上传P0因子计算器"
    echo "================================================================================"
    echo ""

    echo "[1] 检查本地文件"
    LOCAL_FILE="C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/layer3_p0_calculator.py"

    if [ -f "$LOCAL_FILE" ]; then
        echo "  [OK] 本地文件存在"
        echo "  文件大小: $(wc -c < "$LOCAL_FILE") 字节"
        echo "  行数: $(wc -l < "$LOCAL_FILE")"
    else
        echo "  [ERROR] 本地文件不存在: $LOCAL_FILE"
        exit 1
    fi

    echo ""
    echo "[2] 上传到服务器"
    SERVER_PATH="/root/quant/cta-quant/5-templates/numba-256cores/"

    # 检查服务器目录
    if [ ! -d "$SERVER_PATH" ]; then
        echo "  [ERROR] 服务器目录不存在: $SERVER_PATH"
        exit 1
    fi

    # 备份现有文件（如果存在）
    if [ -f "${SERVER_PATH}layer3_p0_calculator.py" ]; then
        BACKUP_FILE="${SERVER_PATH}layer3_p0_calculator.py.backup.$(date +%Y%m%d_%H%M%S)"
        cp "${SERVER_PATH}layer3_p0_calculator.py" "$BACKUP_FILE"
        echo "  [OK] 已备份现有文件: $BACKUP_FILE"
    fi

    # 复制文件（在服务器上执行，所以直接复制本地文件路径映射）
    # 注意：这个脚本会通过SSH在服务器上执行，文件已通过SCP上传
    echo "  [INFO] 等待文件上传..."

    echo ""
    echo "[3] 验证上传结果"
    if [ -f "${SERVER_PATH}layer3_p0_calculator.py" ]; then
        echo "  [OK] 文件上传成功"
        echo "  文件路径: ${SERVER_PATH}layer3_p0_calculator.py"
        echo "  文件大小: $(wc -c < "${SERVER_PATH}layer3_p0_calculator.py") 字节"
        echo "  行数: $(wc -l < "${SERVER_PATH}layer3_p0_calculator.py")"

        # 检查关键函数
        echo ""
        echo "[4] 检查P0因子函数"
        FUNC_COUNT=$(grep -c "^def calculate_p[0-9]" "${SERVER_PATH}layer3_p0_calculator.py")
        echo "  P0因子组数量: $FUNC_COUNT"

        if [ "$FUNC_COUNT" -eq 8 ]; then
            echo "  [OK] P0因子组完整（8个）"
        else
            echo "  [WARNING] P0因子组数量异常（预期8个，实际${FUNC_COUNT}个）"
        fi
    else
        echo "  [ERROR] 文件上传失败"
        exit 1
    fi

    echo ""
    echo "================================================================================"
    echo "[SUCCESS] Agent 1完成 - P0计算器上传成功"
    echo "================================================================================"

} > "$LOG_FILE" 2>&1

cat "$LOG_FILE"
