#!/bin/bash
# 因子计算工具部署脚本
# 用途: 一键部署factor_calculator.py到服务器

set -e  # 遇到错误立即退出

echo "=========================================="
echo "因子计算工具部署脚本"
echo "=========================================="
echo ""

# 配置变量
SERVER="fg00-server"
REMOTE_DIR="/home/mingrui/cta-skill/cta-quant"
LOCAL_DIR="."

# 需要部署的文件
FILES=(
    "factor_calculator.py"
    "FACTOR_CALCULATOR_GUIDE.md"
    "factors_numba_parallel.py"
    "indicators_numba.py"
    "indicators_numba_extended.py"
)

# 1. 检查本地文件
echo "1. 检查本地文件..."
for file in "${FILES[@]}"; do
    if [ ! -f "$LOCAL_DIR/$file" ]; then
        echo "❌ 错误: 文件不存在 - $file"
        exit 1
    fi
    echo "  ✅ $file"
done
echo ""

# 2. 测试SSH连接
echo "2. 测试SSH连接..."
if ssh -o ConnectTimeout=5 "$SERVER" "echo 'SSH连接正常'" > /dev/null 2>&1; then
    echo "  ✅ SSH连接成功: $SERVER"
else
    echo "  ❌ SSH连接失败: $SERVER"
    exit 1
fi
echo ""

# 3. 创建远程目录
echo "3. 创建远程目录..."
ssh "$SERVER" "mkdir -p $REMOTE_DIR"
echo "  ✅ 目录已创建: $REMOTE_DIR"
echo ""

# 4. 上传文件
echo "4. 上传文件到服务器..."
for file in "${FILES[@]}"; do
    echo "  上传: $file"
    scp "$LOCAL_DIR/$file" "$SERVER:$REMOTE_DIR/" > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "    ✅ 成功"
    else
        echo "    ❌ 失败"
        exit 1
    fi
done
echo ""

# 5. 设置执行权限
echo "5. 设置执行权限..."
ssh "$SERVER" "chmod +x $REMOTE_DIR/factor_calculator.py"
echo "  ✅ 权限已设置"
echo ""

# 6. 验证部署
echo "6. 验证部署..."
ssh "$SERVER" "ls -lh $REMOTE_DIR/factor_calculator.py"
echo ""

# 7. 测试运行（可选）
echo "7. 测试运行工具..."
ssh "$SERVER" "cd $REMOTE_DIR && python3 factor_calculator.py --help" || true
echo ""

echo "=========================================="
echo "✅ 部署完成！"
echo "=========================================="
echo ""
echo "服务器路径: $SERVER:$REMOTE_DIR"
echo ""
echo "使用方法:"
echo "  ssh $SERVER"
echo "  cd $REMOTE_DIR"
echo "  python3 factor_calculator.py --input data.csv --output factors.csv"
echo ""
echo "详细文档: $REMOTE_DIR/FACTOR_CALCULATOR_GUIDE.md"
echo ""
