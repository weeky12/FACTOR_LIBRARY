#!/bin/bash
# 服务器文件清理命令（手动执行或通过SSH）

BASE_DIR="/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores"

echo "========================================="
echo "服务器文件清理脚本"
echo "========================================="

cd "$BASE_DIR" || exit 1

echo ""
echo "[步骤1] 删除历史CSV文件..."

# 删除v1.0.1和v1.0.2版本的CSV
rm -v factors_last40_rows_v1.0.1_multiperiod_588cols.csv 2>/dev/null && echo "✅ 已删除: v1.0.1 版本"
rm -v factors_last40_rows_v1.0.1_multiperiod_588cols_4decimal.csv 2>/dev/null && echo "✅ 已删除: v1.0.1 4decimal版本"
rm -v factors_last40_rows_v1.0.2_optimized.csv 2>/dev/null && echo "✅ 已删除: v1.0.2 版本"

echo ""
echo "[步骤2] 删除历史导出脚本..."

# 删除v1和v2版本的导出脚本
rm -v export_last40_multiperiod.py 2>/dev/null && echo "✅ 已删除: v1 导出脚本"
rm -v export_last40_multiperiod_v2.py 2>/dev/null && echo "✅ 已删除: v2 导出脚本"

echo ""
echo "[步骤3] 删除临时和备份文件..."

# 删除.bak备份文件
rm -v *.bak 2>/dev/null && echo "✅ 已删除备份文件"

echo ""
echo "[步骤4] 验证保留文件..."

echo "保留的文件："
ls -lh factors_last40_rows_v1.0.3_smart.csv 2>/dev/null && echo "  ✅ v1.0.3 CSV文件存在"
ls -lh export_last40_multiperiod_v3_fixed.py 2>/dev/null && echo "  ✅ v3_fixed 导出脚本存在"

echo ""
echo "========================================="
echo "清理完成！"
echo "========================================="
