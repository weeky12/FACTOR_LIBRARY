# 遗传算法优化器使用指南

**创建时间**: 2026-02-01
**版本**: v1.0

---

## 快速开始

### 基本用法

```bash
# 使用默认配置运行
python run_optimization.py

# 指定配置文件
python run_optimization.py --config ga_config.json

# 指定数据范围
python run_optimization.py --start-date 2023-01-01 --end-date 2025-12-31

# 断点续训
python run_optimization.py --resume checkpoints/gen_0050.pkl

# 静默模式（减少输出）
python run_optimization.py --quiet
```

---

## 命令行参数

### 参数列表

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--config` | str | `ga_config.json` | 配置文件路径 |
| `--resume` | str | `None` | 恢复检查点文件名 |
| `--start-date` | str | `2022-01-01` | 数据开始日期 |
| `--end-date` | str | `2025-12-31` | 数据结束日期 |
| `--n-jobs` | int | 配置文件 | 并行核心数（覆盖配置） |
| `--quiet` | flag | `False` | 静默模式 |

### 参数详解

**--config**: 指定GA配置文件
```bash
python run_optimization.py --config my_config.json
```

**--resume**: 从检查点恢复训练
```bash
# 从第50代恢复
python run_optimization.py --resume gen_0050.pkl

# 检查点文件位于 checkpoints/ 目录
```

**--start-date / --end-date**: 指定数据范围
```bash
# 使用2023年数据
python run_optimization.py --start-date 2023-01-01 --end-date 2023-12-31
```

**--n-jobs**: 覆盖配置文件的并行核心数
```bash
# 本地测试使用8核
python run_optimization.py --n-jobs 8

# 服务器训练使用256核
python run_optimization.py --n-jobs 256
```

**--quiet**: 减少输出信息
```bash
python run_optimization.py --quiet
```

---

## 执行流程

### 完整流程（5步）

```
[1/5] 加载配置文件
  ✓ 读取 ga_config.json
  ✓ 验证参数合法性

[2/5] 加载K线数据
  ✓ 连接数据库（localhost:3306/vnpy）
  ✓ 查询IF888.CFFEX 1分钟数据
  ✓ 加载成功: 100,000 条

[3/5] 计算因子
  ✓ Layer1: 55列基础因子
  ✓ Layer2: 31列复合因子
  ✓ Layer3: 140列组合因子
  ✓ 多周期: 1分钟 + 5分钟 + 15分钟
  ✓ 总计: 684列因子

[4/5] 准备优化数据
  ✓ 提取因子数组 (T, 684)
  ✓ 提取价格数组
  ✓ NaN检查和统计

[5/5] 运行遗传算法优化
  ✓ 初始化种群（100,000个体）
  ✓ 进化迭代（100代）
  ✓ 并行评估（256核）
  ✓ 保存检查点（每10代）
  ✓ 输出最优结果
```

---

## 输出文件

### 自动生成的文件

```
cta-quant/5-templates/numba-256cores/
├── checkpoints/                    # 检查点目录
│   ├── gen_0010.pkl               # 第10代检查点
│   ├── gen_0020.pkl               # 第20代检查点
│   ├── ...
│   ├── gen_0100.pkl               # 第100代检查点
│   └── best_individual.pkl        # 最优个体（训练结束后）
│
└── logs/                           # 日志目录
    └── ga_optimization_YYYYMMDD_HHMMSS.log
```

### 检查点文件内容

每个检查点包含：
- `generation`: 当前代数
- `population`: 完整种群（100,000个体）
- `config`: 配置对象
- `best_fitness`: 当前最优适应度

### 日志文件内容

记录：
- 每代的最优适应度
- 每代的平均适应度
- 检查点保存记录
- 错误和警告信息

---

## 断点续训

### 使用场景

1. **训练中断**: 服务器重启、程序崩溃
2. **参数调整**: 修改配置后继续训练
3. **分阶段训练**: 先训练50代，再继续50代

### 恢复方法

**步骤1**: 查看可用检查点
```bash
ls checkpoints/
# 输出: gen_0010.pkl  gen_0020.pkl  gen_0030.pkl  ...
```

**步骤2**: 从检查点恢复
```bash
# 从第30代恢复
python run_optimization.py --resume gen_0030.pkl
```

**步骤3**: 验证恢复成功
```
[优化执行] 断点恢复: gen_0030.pkl
从第 30 代恢复，继续训练...

第 31/100 代
================================================================================
最优适应度: 0.8523
...
```

### 注意事项

- ✓ 恢复时会加载完整种群（无需重新初始化）
- ✓ 配置参数会被检查点中的配置覆盖
- ✓ 数据需要重新加载（因子重新计算）
- ❌ 不能跨数据集恢复（日期范围必须一致）

---

## 结果解读

### 终端输出示例

```
================================================================================
优化结果摘要
================================================================================

【性能指标】
  最优适应度: 0.8735
  训练期收益: 145.30%
  训练期Sharpe: 2.67
  最大回撤: -8.45%
  胜率: 64.50%

【选中因子】
  因子数量: 10 个
  因子索引: [23, 56, 89, 123, 234, 345, 456, 567, 623, 678]

【因子列表】
  [ 23] rsi_14_1m
  [ 56] macd_hist_1m
  [ 89] bband_pctb_1m
  [123] atr_14_5m
  [234] kdjk_5m
  [345] volume_ratio_5m
  [456] price_ma_cross_15m
  [567] momentum_20_15m
  [623] rsi_macd_combo_15m
  [678] trend_strength_15m

================================================================================
```

### 指标说明

**适应度（Fitness）**
- 综合评分（0~1）
- 公式: `0.5 × Sharpe比率归一化 + 0.5 × 收益率归一化`

**训练期收益**
- 累计收益率（百分比）
- 基于反向信号出场策略

**Sharpe比率**
- 风险调整后收益
- 高于2.0为优秀

**最大回撤**
- 从峰值到谷值的最大跌幅
- 低于10%较优

**胜率**
- 盈利交易次数 / 总交易次数
- 高于60%较优

---

## 性能优化

### 本地测试（快速验证）

```bash
# 使用小种群、少代数、少核心
python run_optimization.py \
  --config ga_config_test.json \
  --n-jobs 8 \
  --start-date 2025-01-01 \
  --end-date 2025-03-31
```

**ga_config_test.json**:
```json
{
  "population_size": 1000,
  "n_generations": 10,
  "n_factors": 10,
  "n_workers": 8
}
```

### 服务器训练（完整优化）

```bash
# 使用大种群、多代数、256核
ssh fg00-server
cd /home/mingrui/cta-quant/5-templates/numba-256cores

python run_optimization.py \
  --config ga_config.json \
  --n-jobs 256
```

**ga_config.json**:
```json
{
  "population_size": 100000,
  "n_generations": 100,
  "n_factors": 10,
  "n_workers": 256
}
```

### 内存优化

**使用SharedMemory（推荐）**
```json
{
  "use_shared_memory": true
}
```

**好处**:
- 避免数据复制
- 节省内存（重要！）
- 加速并行评估

---

## 常见问题

### Q1: 数据库连接失败

**错误**:
```
RuntimeError: 数据库查询失败: Access denied for user 'root'@'localhost'
```

**解决**:
- Windows: 确保MySQL密码为 `123456`
- Linux: 确保MySQL密码为 `open_pwd`

### Q2: 内存不足

**错误**:
```
MemoryError: Unable to allocate array
```

**解决**:
```bash
# 减少种群大小
# 修改 ga_config.json
{
  "population_size": 10000  # 从100000降到10000
}
```

### Q3: 因子计算过慢

**问题**: 因子计算耗时超过1小时

**解决**:
```bash
# 增加并行核心数
python run_optimization.py --n-jobs 256

# 或减少数据量
python run_optimization.py --start-date 2025-01-01 --end-date 2025-12-31
```

### Q4: 检查点文件过大

**问题**: 检查点文件占用磁盘空间过多

**解决**:
```json
{
  "keep_last_n_checkpoints": 5  # 只保留最新5个（默认10个）
}
```

### Q5: 训练中断后无法恢复

**问题**: 找不到检查点文件

**检查**:
```bash
# 查看检查点目录
ls checkpoints/

# 确认配置中启用了自动保存
grep auto_save ga_config.json
# 输出应为: "auto_save": true
```

---

## 高级用法

### 多阶段训练

**阶段1**: 粗优化（大种群、少代数）
```bash
python run_optimization.py --config stage1_config.json
```

**stage1_config.json**:
```json
{
  "population_size": 100000,
  "n_generations": 50,
  "mut_prob": 0.3
}
```

**阶段2**: 细优化（小种群、多代数）
```bash
python run_optimization.py \
  --config stage2_config.json \
  --resume checkpoints/gen_0050.pkl
```

**stage2_config.json**:
```json
{
  "population_size": 10000,
  "n_generations": 50,
  "mut_prob": 0.1
}
```

### 参数网格搜索

**脚本**: `run_grid_search.sh`
```bash
#!/bin/bash

for n_factors in 5 10 15 20; do
  for p0_ratio in 0.4 0.6 0.8; do
    echo "训练: n_factors=$n_factors, p0_ratio=$p0_ratio"

    # 动态生成配置
    cat > grid_config.json <<EOF
{
  "n_factors": $n_factors,
  "p0_ratio": $p0_ratio,
  "population_size": 10000,
  "n_generations": 20
}
EOF

    # 运行优化
    python run_optimization.py \
      --config grid_config.json \
      --quiet \
      > results_${n_factors}_${p0_ratio}.log

  done
done

echo "网格搜索完成！"
```

### 自动化训练流水线

**脚本**: `auto_train.sh`
```bash
#!/bin/bash

# 1. 拉取最新数据
python update_database.py --start-date 2025-01-01

# 2. 运行优化
python run_optimization.py --n-jobs 256

# 3. 生成策略代码
python generate_strategy.py --input checkpoints/best_individual.pkl

# 4. 回测验证
python backtest_validation.py --strategy generated_strategy.py

# 5. 推送结果到Git
git add results/ && git commit -m "Auto train $(date)" && git push
```

---

## 技术细节

### 数据库自动检测

```python
# 自动检测操作系统并选择密码
password = '123456' if platform.system() == 'Windows' else 'open_pwd'
```

### 因子计算流程

```python
# 调用三层因子计算入口
factors_df = calculate_all_factors_3layer(
    df,
    n_jobs=256,
    multiperiod=True,  # 自动计算1m/5m/15m
    warmup_periods=100 # 去掉前100行减少NaN
)
```

### 并行评估架构

```python
# 使用SharedMemory避免数据复制
evaluator = ParallelEvaluator(
    factor_data=factor_data,      # 共享因子数据
    prices=prices,                 # 共享价格数据
    n_workers=256,                 # 256个进程
    use_shared_memory=True         # 启用共享内存
)

# 并行评估种群
population = evaluator.evaluate(population)
```

### 检查点保存策略

```python
# 每10代自动保存
if (generation + 1) % checkpoint_interval == 0:
    checkpoint_mgr.save(
        generation=generation,
        population=population,
        config=config,
        best_fitness=current_best.train_fitness
    )

# 只保留最新10个检查点（自动删除旧的）
keep_last_n_checkpoints=10
```

---

## 维护者

- **创建**: CTA-Quant Team
- **维护**: Claude Code
- **版本**: v1.0
- **日期**: 2026-02-01

---

## 相关文档

- `ga_optimizer/README_PARALLEL_EVALUATOR.md` - 并行评估器详解
- `ga_optimizer/README_CHROMOSOME.md` - 染色体编码详解
- `ga_optimizer/INTEGRATION_GUIDE.md` - 集成指南
- `ARCHITECTURE_DESIGN.md` - 系统架构设计

---

**状态**: ✅ 已完成
**测试**: ⏳ 待测试
