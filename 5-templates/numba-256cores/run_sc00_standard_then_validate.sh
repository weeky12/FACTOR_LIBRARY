#!/bin/bash
# SC00标准GA + 后验证期筛选
#
# 流程:
# 1. 运行标准GA优化（保存每代checkpoint）
# 2. GA完成后，加载所有10代checkpoint
# 3. 在验证期测试所有10个策略
# 4. 选出验证期最优策略

echo "================================================================================================"
echo "SC00 GA优化 + 验证期筛选工作流"
echo "================================================================================================"
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

cd /home/mingrui/cta-quant/5-templates/numba-256cores

# Step 1: 运行标准GA优化
echo "Step 1: 运行标准GA优化（SC00，10代，每代保存checkpoint）"
echo "========================================================================"
python3 run_optimization.py \
    --config ga_config_sc00_improved.json \
    --start-date 2023-01-01 \
    --end-date 2025-06-30 \
    --symbol SC00

if [ $? -ne 0 ]; then
    echo "❌ GA优化失败！"
    exit 1
fi

echo ""
echo "✅ GA优化完成"
echo ""

# Step 2: 验证期评估所有checkpoint
echo "Step 2: 验证期评估所有10代checkpoint"
echo "========================================================================"
python3 validate_all_checkpoints.py \
    --checkpoint-dir checkpoints_sc00_improved \
    --symbol SC00 \
    --val-start 2025-07-01 \
    --val-end 2025-10-27

if [ $? -ne 0 ]; then
    echo "❌ 验证期评估失败！"
    exit 1
fi

echo ""
echo "✅ 验证期评估完成"
echo ""

# Step 3: VnPy批量回测
echo "Step 3: VnPy批量回测（10个策略）"
echo "========================================================================"
python3 vnpy_batch_test_10_checkpoints.py \
    --checkpoint-dir checkpoints_sc00_improved \
    --symbol SC00.INE \
    --start 2025-07-01 \
    --end 2025-10-27

if [ $? -ne 0 ]; then
    echo "❌ VnPy回测失败！"
    exit 1
fi

echo ""
echo "✅ VnPy回测完成"
echo ""

# Step 4: 生成最终报告
echo "Step 4: 生成最终对比报告"
echo "========================================================================"
python3 generate_final_comparison_report.py \
    --checkpoint-dir checkpoints_sc00_improved \
    --output SC00_FINAL_COMPARISON_REPORT.md

echo ""
echo "================================================================================================"
echo "✅ 所有任务完成！"
echo "完成时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "================================================================================================"
echo ""
echo "生成文件:"
echo "  - checkpoints_sc00_improved/gen_0000.pkl ~ gen_0009.pkl"
echo "  - SC00_VALIDATION_RESULTS.json"
echo "  - SC00_VNPY_BACKTEST_RESULTS.json"
echo "  - SC00_FINAL_COMPARISON_REPORT.md"
echo ""
