# evaluate_individual修复部署命令

**部署时间**: 2026-02-01
**部署包**: evaluate_fix.tar.gz (15KB)
**目标服务器**: fg00-server (ip1.e0123.cn:1122)

---

## 📦 部署包内容

```
evaluate_fix.tar.gz (15KB)
├── ga_optimizer/fitness.py           # 修复后（新增evaluate_individual函数）
├── ga_optimizer/__init__.py          # 修复后（导出evaluate_individual）
├── ga_optimizer/operators.py         # 修复后（新增select_tournament等函数）
├── test_evaluate_fix.py              # 验证测试脚本
└── FIX_REPORT.md                     # 修复报告
```

---

## 🚀 部署步骤（完整命令）

### 步骤1: 上传部署包到服务器

```bash
# 从本地上传（Windows/WSL环境）
scp C:/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/evaluate_fix.tar.gz fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/

# 验证上传成功
ssh fg00-server "ls -lh /home/mingrui/cta-quant/5-templates/numba-256cores/evaluate_fix.tar.gz"
```

### 步骤2: 服务器端解压部署

```bash
ssh fg00-server << 'ENDSSH'

cd /home/mingrui/cta-quant/5-templates/numba-256cores

# 备份原文件（安全起见）
tar -czf ga_optimizer_backup_$(date +%Y%m%d_%H%M%S).tar.gz ga_optimizer/fitness.py ga_optimizer/__init__.py ga_optimizer/operators.py

# 解压修复包
tar -xzf evaluate_fix.tar.gz

# 验证文件
echo "====== Verifying Files ======"
ls -lh ga_optimizer/fitness.py
ls -lh ga_optimizer/__init__.py
ls -lh ga_optimizer/operators.py
ls -lh test_evaluate_fix.py
ls -lh FIX_REPORT.md

# 检查evaluate_individual函数是否存在
echo "====== Checking evaluate_individual Function ======"
grep -n "^def evaluate_individual" ga_optimizer/fitness.py

# 检查__init__.py导出
grep -n "evaluate_individual" ga_optimizer/__init__.py

ENDSSH
```

### 步骤3: 运行功能验证测试

```bash
ssh fg00-server << 'ENDSSH'

cd /home/mingrui/cta-quant/5-templates/numba-256cores

echo "====== Running Function Verification Test ======"
python3 test_evaluate_fix.py

# 检查退出码
if [ $? -eq 0 ]; then
    echo "[SUCCESS] Verification test passed!"
else
    echo "[FAILED] Verification test failed!"
    exit 1
fi

ENDSSH
```

### 步骤4: 运行256核完整性能测试

```bash
ssh fg00-server << 'ENDSSH'

cd /home/mingrui/cta-quant/5-templates/numba-256cores

echo "====== Starting 256-Core Performance Test ======"
echo "Configuration:"
echo "  - Symbol: sc00"
echo "  - Date range: 2023-01-01 to 2025-12-31"
echo "  - Population: 20,000"
echo "  - Generations: 10"
echo "  - Workers: 256"
echo ""

# 运行优化器
nohup python3 run_optimization.py \
    --symbol sc00 \
    --start-date 2023-01-01 \
    --end-date 2025-12-31 \
    --population-size 20000 \
    --n-generations 10 \
    --combination-count 20 \
    --n-workers 256 \
    --checkpoint-dir checkpoints \
    --log-dir logs \
    > performance_test_$(date +%Y%m%d_%H%M%S).log 2>&1 &

# 获取进程ID
PID=$!
echo "Performance test started with PID: $PID"

# 等待3秒后检查状态
sleep 3

# 检查进程是否还在运行
if ps -p $PID > /dev/null; then
    echo "[OK] Process running normally"
    echo "Monitoring log file..."
    tail -f performance_test_*.log &
    TAIL_PID=$!

    # 等待30秒查看初始输出
    sleep 30
    kill $TAIL_PID 2>/dev/null

    echo ""
    echo "Performance test is running in background (PID: $PID)"
    echo "To monitor progress:"
    echo "  tail -f performance_test_*.log"
    echo "To check process:"
    echo "  ps -p $PID"
else
    echo "[FAILED] Process exited prematurely"
    echo "Check log file for errors:"
    cat performance_test_*.log
    exit 1
fi

ENDSSH
```

### 步骤5: 监控测试进度

```bash
# 实时查看日志
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && tail -f performance_test_*.log"

# 或者定期检查
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && tail -100 performance_test_*.log | grep -E '(Generation|有效个体|评估速度|CPU)'"
```

### 步骤6: 查看完整测试结果

```bash
ssh fg00-server << 'ENDSSH'

cd /home/mingrui/cta-quant/5-templates/numba-256cores

echo "====== Performance Test Results ======"

# 查找最新的日志文件
LOG_FILE=$(ls -t performance_test_*.log | head -1)

echo "Log file: $LOG_FILE"
echo ""

# 提取关键指标
echo "===== Generation Summary ====="
grep "Generation" $LOG_FILE | tail -10

echo ""
echo "===== Valid Individuals ====="
grep "有效个体" $LOG_FILE | tail -10

echo ""
echo "===== Evaluation Speed ====="
grep "评估速度" $LOG_FILE | tail -10

echo ""
echo "===== CPU Utilization ====="
grep "CPU" $LOG_FILE | tail -5

echo ""
echo "===== Best Individual ====="
grep -A 5 "最优个体" $LOG_FILE | tail -10

ENDSSH
```

---

## ✅ 成功验证标准

### 验证测试通过标准

```bash
python3 test_evaluate_fix.py
# 输出应包含:
# [OK] All Tests Passed!
# Ready to deploy to server for 256-core testing!
```

### 256核测试通过标准

**关键指标**:

1. **有效个体数**
   ```
   有效个体: 20000/20000  # 每代都应该是100%
   ```

2. **评估速度**
   ```
   评估速度: 8000-12000个/秒  # 256核并行
   ```

3. **CPU利用率**
   ```
   CPU利用率: 80-100%  # htop查看
   ```

4. **10代完成时间**
   ```
   总耗时: 20-30秒  # 预期范围
   ```

5. **无异常错误**
   ```
   日志中无ImportError, AttributeError等错误
   ```

---

## 🔍 故障排查

### 问题1: 导入失败

**症状**:
```
ImportError: cannot import name 'evaluate_individual'
```

**排查**:
```bash
ssh fg00-server "cd /home/mingrui/cta-quant/5-templates/numba-256cores && grep -n 'def evaluate_individual' ga_optimizer/fitness.py"

# 应该看到函数定义（约第679行）
```

### 问题2: 仍然返回None

**症状**:
```
有效个体: 0/20000
```

**排查**:
```bash
ssh fg00-server << 'ENDSSH'
cd /home/mingrui/cta-quant/5-templates/numba-256cores

# 创建最小测试
cat > test_minimal.py << 'EOF'
from ga_optimizer.fitness import evaluate_individual
print("Import successful!")
print(f"Function: {evaluate_individual}")
EOF

python3 test_minimal.py
ENDSSH
```

### 问题3: CPU利用率低

**症状**:
```
CPU利用率: < 30%
```

**排查**:
```bash
ssh fg00-server "htop"  # 查看实时CPU使用
ssh fg00-server "ps aux | grep python | wc -l"  # 查看worker进程数
```

---

## 📊 预期输出示例

### 验证测试成功输出

```
================================================================================
evaluate_individual Function Fix Verification Test
================================================================================

Test 1: Import evaluate_individual function
--------------------------------------------------------------------------------
[OK] Successfully imported: evaluate_individual, FitnessEvaluator

Test 2: Verify function signature
--------------------------------------------------------------------------------
Function signature: (individual, factor_data, factor_columns, prices, backtest_params, mode='train') -> Tuple[float, float, float]
Parameters: ['individual', 'factor_data', 'factor_columns', 'prices', 'backtest_params', 'mode']
[OK] Function signature matches expected

Test 3: Test function with sample data
--------------------------------------------------------------------------------
Test data prepared:
  Factor data shape: (100, 10)
  Price data length: 100
  Chromosome: 5 factors

[OK] Function call succeeded
  Returned value: (0.0234, 1.23, -0.056)
  Returned type: <class 'tuple'>
[OK] Return format correct: tuple of 3 floats
  - Total return: 0.0234
  - Sharpe ratio: 1.2300
  - Neg max drawdown: -0.0560

Test 4: Parallel evaluation test
--------------------------------------------------------------------------------
Testing parallel evaluation of 10 individuals...
[OK] Parallel evaluation succeeded
  Evaluated: 10 individuals
  Time: 1.23s
  Speed: 8.1 evals/sec
  Valid evaluations: 10/10
[OK] All evaluations succeeded (no failures)

================================================================================
All Tests Passed!
================================================================================
```

### 256核测试成功输出

```
Generation 1/10:
  有效个体: 20000/20000 (100.0%)
  评估速度: 10234个/秒
  CPU利用率: 95.3%
  最优适应度: 0.4567

Generation 2/10:
  有效个体: 20000/20000 (100.0%)
  评估速度: 11023个/秒
  CPU利用率: 97.1%
  最优适应度: 0.5123

...

Generation 10/10:
  有效个体: 20000/20000 (100.0%)
  评估速度: 10890个/秒
  CPU利用率: 96.8%
  最优适应度: 0.7234

总耗时: 24.3秒
平均速度: 10567个/秒
最优个体:
  - 收益率: 72.34%
  - 夏普比率: 3.45
  - 最大回撤: 8.23%
  - 胜率: 64.5%
```

---

## 📞 后续步骤

### 立即执行

1. 上传部署包（步骤1）
2. 解压部署（步骤2）
3. 运行验证测试（步骤3）
4. 启动256核测试（步骤4）

### 测试期间监控

5. 每10秒查看日志（步骤5）
6. 确认CPU利用率80%+
7. 确认评估速度8000+个/秒

### 测试完成后

8. 查看完整结果（步骤6）
9. 生成性能报告
10. 更新文档

---

**创建时间**: 2026-02-01
**文件路径**: evaluate_fix.tar.gz
**文件大小**: 15KB
**部署目标**: fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/
