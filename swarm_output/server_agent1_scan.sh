#!/bin/bash
# 服务器Agent 1: 扫描历史版本文件

BASE_DIR="/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores"
OUTPUT_FILE="/home/mingrui/cta-skill/cta-quant/server_files_scan.txt"

echo "服务器Agent 1: 扫描历史版本文件..."

cat > "$OUTPUT_FILE" << 'SCANEOF'
================================================================================
服务器历史版本文件扫描
================================================================================

【CSV文件】
SCANEOF

cd "$BASE_DIR" || exit 1

# 扫描CSV文件
for csv_file in *.csv; do
    if [ -f "$csv_file" ]; then
        size=$(du -k "$csv_file" | cut -f1)
        echo "  $csv_file: ${size} KB" >> "$OUTPUT_FILE"
    fi
done

# CSV清理建议
cat >> "$OUTPUT_FILE" << 'SUGGESTEOF'

【CSV清理建议】
  保留: factors_last40_rows_v1.0.3_smart.csv (最新版)
  删除:
    - factors_last40_rows_v1.0.1_multiperiod_588cols.csv
    - factors_last40_rows_v1.0.1_multiperiod_588cols_4decimal.csv
    - factors_last40_rows_v1.0.2_optimized.csv

【导出脚本】
SUGGESTEOF

# 扫描导出脚本
for script in export_*.py; do
    if [ -f "$script" ]; then
        size=$(du -k "$script" | cut -f1)
        echo "  $script: ${size} KB" >> "$OUTPUT_FILE"
    fi
done

cat >> "$OUTPUT_FILE" << 'SCRIPTEOF'

【脚本清理建议】
  保留: export_last40_multiperiod_v3_fixed.py (最新版)
  删除:
    - export_last40_multiperiod.py
    - export_last40_multiperiod_v2.py

================================================================================
SCRIPTEOF

echo "服务器Agent 1: 完成，输出: $OUTPUT_FILE"
cat "$OUTPUT_FILE"
