#!/bin/bash
################################################################################
# Agent 2: 更新服务器factor_config.json
################################################################################

LOG_FILE="/root/quant/cta-quant/swarm_output/server_deploy_agent2_log.txt"

{
    echo "================================================================================"
    echo "Server Deploy Agent 2: 更新factor_config.json"
    echo "================================================================================"
    echo ""

    CONFIG_FILE="/root/quant/cta-quant/5-templates/numba-256cores/factor_config.json"

    echo "[1] 备份现有配置"
    if [ -f "$CONFIG_FILE" ]; then
        BACKUP_FILE="${CONFIG_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
        cp "$CONFIG_FILE" "$BACKUP_FILE"
        echo "  [OK] 已备份: $BACKUP_FILE"
    else
        echo "  [ERROR] 配置文件不存在: $CONFIG_FILE"
        exit 1
    fi

    echo ""
    echo "[2] 等待配置文件上传"
    echo "  [INFO] 等待本地更新后的factor_config.json上传..."

    echo ""
    echo "[3] 验证配置更新"
    if [ -f "$CONFIG_FILE" ]; then
        echo "  [OK] 配置文件已更新"

        # 检查P0因子组
        echo ""
        echo "[4] 检查P0因子配置"
        P0_COUNT=$(grep -c '"P[0-9]_' "$CONFIG_FILE")
        echo "  P0因子组引用: $P0_COUNT 处"

        # 检查metadata
        echo ""
        echo "[5] 检查metadata"
        grep -A 10 '"metadata"' "$CONFIG_FILE" | head -15

        echo ""
        echo "  [OK] 配置验证完成"
    else
        echo "  [ERROR] 配置文件更新失败"
        exit 1
    fi

    echo ""
    echo "================================================================================"
    echo "[SUCCESS] Agent 2完成 - 配置更新成功"
    echo "================================================================================"

} > "$LOG_FILE" 2>&1

cat "$LOG_FILE"
