#!/bin/bash
# 一键部署732列因子库到当前项目
# 使用方法：在项目根目录执行 bash ~/.claude/skills/cta-quant/5-templates/factor-library-732/deploy.sh

echo "=========================================="
echo "正在部署732列因子库到当前项目..."
echo "=========================================="

# 获取脚本所在目录（模板目录）
TEMPLATE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 创建目标目录
TARGET_DIR="temp/vectorized_factors"
echo ""
echo "步骤1: 创建目标目录 $TARGET_DIR"
mkdir -p "$TARGET_DIR"

# 复制所有核心文件
echo ""
echo "步骤2: 复制核心代码文件..."
cp "$TEMPLATE_DIR/numpy_baseline.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/numba_parallel_64.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/indicators_numpy.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/indicators_numba.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/main.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/factor_calculator.ipynb" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/quick_start.py" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/final_check.py" "$TARGET_DIR/"

echo "步骤3: 复制文档文件..."
cp "$TEMPLATE_DIR/README.md" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/PROJECT_SUMMARY.md" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/USAGE_GUIDE.md" "$TARGET_DIR/"

echo ""
echo "=========================================="
echo "✓ 部署完成！"
echo "=========================================="
echo ""
echo "因子库位置: $TARGET_DIR"
echo ""
echo "快速开始："
echo "  方式1（命令行）："
echo "    cd $TARGET_DIR"
echo "    python main.py --mode numba --verify"
echo ""
echo "  方式2（快速示例）："
echo "    cd $TARGET_DIR"
echo "    python quick_start.py"
echo ""
echo "  方式3（Jupyter Notebook，推荐）："
echo "    cd $TARGET_DIR"
echo "    jupyter notebook factor_calculator.ipynb"
echo ""
echo "验证部署："
echo "  cd $TARGET_DIR"
echo "  python final_check.py"
echo ""
echo "预期输出："
echo "  总因子数: 723"
echo "  真实实现: 723/723 (100.0%)"
echo "  J类核心因子: 150/150 (100.0%)"
echo "  ✓ 所有因子均已真实实现"
echo ""
