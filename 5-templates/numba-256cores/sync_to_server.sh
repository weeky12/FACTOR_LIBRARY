#!/bin/bash
# 同步重构后的代码到服务器
# 使用方法: bash sync_to_server.sh

SERVER="fg00-server"
REMOTE_PATH="/home/mingrui/research/cta-quant/5-templates/numba-256cores"

echo "=========================================="
echo "同步重构代码到服务器"
echo "=========================================="
echo "服务器: $SERVER"
echo "远程路径: $REMOTE_PATH"
echo ""

# 需要同步的文件列表
FILES=(
    # 修改的核心文件
    "indicators_numba_extended.py"
    "layer1_base_calculator.py"
    "layer2_composite_calculator.py"
    "layer3_combination_calculator.py"
    "factors_numba_parallel.py"

    # 新增的模块
    "config_manager.py"
    "factor_contracts.py"
    "parallel_executor.py"

    # 新增的文档
    "CONFIG_MANAGER_MIGRATION_GUIDE.md"
    "PARALLEL_STRATEGY_DESIGN.md"
)

echo "同步文件列表:"
for file in "${FILES[@]}"; do
    echo "  - $file"
done
echo ""

# 创建远程备份目录
echo "[1/3] 创建远程备份目录..."
ssh $SERVER "mkdir -p $REMOTE_PATH/_deprecated"

# 备份远程旧文件
echo "[2/3] 备份远程旧文件..."
ssh $SERVER "cd $REMOTE_PATH && cp -f factors_numba_parallel.py _deprecated/factors_numba_parallel_v1_backup.py 2>/dev/null || true"

# 同步文件
echo "[3/3] 同步文件..."
for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "  上传: $file"
        scp -q "$file" "$SERVER:$REMOTE_PATH/$file"
    else
        echo "  [SKIP] 文件不存在: $file"
    fi
done

echo ""
echo "=========================================="
echo "同步完成！"
echo "=========================================="
echo ""
echo "验证命令:"
echo "  ssh $SERVER 'cd $REMOTE_PATH && python3 -c \"from factors_3layer_main import calculate_all_factors_3layer; print(\\\"OK\\\")\"'"
