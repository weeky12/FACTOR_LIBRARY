# 快速开始指南

**版本**: v1.0
**更新时间**: 2026-02-01

本指南将帮助您在5分钟内快速上手GA Optimizer（遗传算法因子组合优化器）。

---

## 📋 目录

1. [环境准备](#环境准备)
2. [5分钟快速上手](#5分钟快速上手)
3. [配置优化器](#配置优化器)
4. [运行优化](#运行优化)
5. [查看结果](#查看结果)
6. [高级用法](#高级用法)
7. [常见问题](#常见问题)

---

## 🔧 环境准备

### 系统要求
- **操作系统**: Windows 10/11 或 Linux（推荐Ubuntu 20.04+）
- **Python版本**: Python 3.8+
- **内存**: 最低4GB（推荐16GB+）
- **CPU**: 多核CPU（推荐256核服务器）
- **磁盘**: 至少10GB可用空间

### 安装依赖

```bash
# 安装核心依赖
pip install numpy pandas numba sqlalchemy pymysql

# 安装测试依赖（可选）
pip install pytest pytest-cov

# 安装可视化依赖（可选）
pip install matplotlib seaborn
```

**依赖版本建议**:
```
numpy>=1.21.0
pandas>=1.3.0
numba>=0.55.0
sqlalchemy>=1.4.0
pymysql>=1.0.0
```

### 数据库准备

GA Optimizer需要连接MySQL数据库读取K线数据。

**数据库配置**:
- 主机: localhost:3306
- 数据库: vnpy
- 用户名: root
- 密码:
  - Windows: `123456`
  - Linux: `open_pwd`

**数据表要求**:
- 表名: `dbbardata`
- 必需字段: `datetime`, `symbol`, `interval`, `open_price`, `high_price`, `low_price`, `close_price`, `volume`
- 品种: `IF888.CFFEX`（沪深300股指期货主力合约）
- 周期: `1m`（1分钟K线）

---

## ⚡ 5分钟快速上手

### 第1步: 克隆或下载项目

```bash
# 进入项目目录
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores
```

### 第2步: 检查配置文件

查看`ga_config.json`，确认配置合理：

```json
{
  "population_size": 1000,      // 种群大小（快速测试用1000，正式优化用100000）
  "n_generations": 10,          // 进化代数（快速测试用10，正式优化用100）
  "n_factors": 10,              // 选择因子数量
  "n_workers": 4                // 并行核心数（本地测试4核，服务器256核）
}
```

### 第3步: 运行优化

```bash
# 快速测试（使用默认配置）
python run_optimization.py --config ga_config.json
```

### 第4步: 查看结果

优化完成后，控制台会显示：

```
================================================================================
优化结果摘要
================================================================================

【性能指标】
  最优适应度: 1.8765
  训练期收益: 85.50%
  训练期Sharpe: 2.34
  最大回撤: -8.20%
  胜率: 62.50%

【选中因子】
  因子数量: 10 个
  因子索引: [3, 15, 27, 42, 58, 73, 89, 105, 121, 137]

【因子列表】
  [  3] p0_rsi_14_1m
  [ 15] p0_macd_12_26_9_1m
  [ 27] p0_bband_width_20_2_1m
  ...

================================================================================

✓ 最优个体已保存: checkpoints/best_individual.pkl
```

---

## ⚙️ 配置优化器

### 创建配置文件

创建`ga_config.json`（或修改现有配置）：

```json
{
  // ========== 遗传算法参数 ==========
  "population_size": 100000,      // 种群大小（越大越好，但内存消耗更大）
  "n_generations": 100,           // 进化代数（越多收敛越好）
  "n_factors": 20,                // 选择因子数量（推荐10-30）
  "p0_ratio": 0.6,                // P0因子比例（强制60%来自P0优先因子）

  // ========== 遗传算子概率 ==========
  "cx_prob": 0.8,                 // 交叉概率（推荐0.7-0.9）
  "mut_prob": 0.2,                // 变异概率（推荐0.1-0.3）
  "tournament_size": 3,           // 锦标赛选择大小（推荐3-5）
  "elite_size": 100,              // 精英保留数量（推荐100-500）

  // ========== 并行评估参数 ==========
  "n_workers": 256,               // 并行核心数（本地4-16，服务器256）
  "use_shared_memory": true,      // 使用SharedMemory（推荐true）

  // ========== 检查点参数 ==========
  "checkpoint_dir": "checkpoints",       // 检查点目录
  "checkpoint_interval": 10,             // 保存间隔（每10代保存一次）
  "auto_save": true,                     // 自动保存（推荐true）
  "keep_last_n_checkpoints": 5,          // 保留最近N个检查点

  // ========== 日志参数 ==========
  "log_dir": "logs",                     // 日志目录
  "log_level": "INFO",                   // 日志级别（DEBUG/INFO/WARNING/ERROR）
  "log_to_console": true,                // 控制台输出
  "log_to_file": true,                   // 文件输出

  // ========== 信号阈值参数 ==========
  "thresholds": [0.5, 0.6, 0.7]          // 投票阈值候选值
}
```

### 配置说明

**population_size（种群大小）**:
- 快速测试: 1,000 - 10,000
- 中等规模: 10,000 - 50,000
- 大规模优化: 100,000 - 200,000

**n_generations（进化代数）**:
- 快速测试: 10 - 20
- 中等规模: 50 - 100
- 充分收敛: 100 - 200

**n_factors（选择因子数）**:
- 少量因子: 5 - 10（更稳定，但可能欠拟合）
- 中等因子: 10 - 20（推荐）
- 大量因子: 20 - 30（更灵活，但可能过拟合）

**n_workers（并行核心数）**:
- 本地测试: 4 - 16（根据CPU核心数）
- 服务器优化: 128 - 256（充分利用服务器资源）

---

## 🚀 运行优化

### 基础运行

```bash
# 使用默认配置
python run_optimization.py --config ga_config.json
```

### 自定义数据范围

```bash
# 指定日期范围
python run_optimization.py \
  --config ga_config.json \
  --start-date 2023-01-01 \
  --end-date 2025-12-31
```

### 断点续训

```bash
# 从检查点恢复（例如从第50代继续）
python run_optimization.py \
  --config ga_config.json \
  --resume gen_0050.pkl
```

### 自定义并行核心数

```bash
# 覆盖配置文件中的n_workers
python run_optimization.py \
  --config ga_config.json \
  --n-jobs 128
```

### 静默模式

```bash
# 不打印详细信息（仅显示关键输出）
python run_optimization.py \
  --config ga_config.json \
  --quiet
```

---

## 📊 查看结果

### 控制台输出

优化过程中，控制台会实时显示：

```
================================================================================
第 10/100 代
================================================================================
[并行评估] 评估种群适应度 (256 workers)...
[并行评估] 评估完成: 100,000 个个体, 耗时 9.87s

最优适应度: 1.8765
平均适应度: 0.9234
最优收益率: 85.50%
最优Sharpe: 2.34

✓ 检查点已保存: checkpoints/gen_0010.pkl
```

### 检查点文件

检查点保存在`checkpoints/`目录：

```
checkpoints/
├── gen_0010.pkl
├── gen_0020.pkl
├── gen_0030.pkl
├── ...
└── best_individual.pkl  # 最优个体
```

### 日志文件

日志保存在`logs/`目录：

```
logs/
├── ga_optimizer_2026-02-01.log
└── ...
```

### 加载最优个体

```python
import pickle

# 加载最优个体
with open('checkpoints/best_individual.pkl', 'rb') as f:
    best_individual = pickle.load(f)

# 查看因子索引
print("选中因子索引:", best_individual.get_all_indices())

# 查看性能指标
print("适应度:", best_individual.train_fitness)
print("收益率:", best_individual.train_return)
print("Sharpe:", best_individual.train_sharpe)
```

---

## 🔥 高级用法

### 1. 编程式使用

```python
from ga_optimizer import GAOptimizer, GAConfig
import numpy as np

# 加载配置
config = GAConfig.load('ga_config.json')

# 准备数据
factor_data = np.random.randn(10000, 684)  # 示例数据
factor_names = [f'factor_{i}' for i in range(684)]

prices = {
    'open': np.random.rand(10000) * 1000 + 2000,
    'close': np.random.rand(10000) * 1000 + 2000
}

backtest_params = {
    'multiplier': 20,
    'commission': 0.0002,
    'slippage': 2,
    'capital': 50000
}

# 运行优化
optimizer = GAOptimizer(config)
best_individual = optimizer.optimize(
    factor_data=factor_data,
    factor_names=factor_names,
    prices=prices,
    backtest_params=backtest_params
)

# 查看结果
print("最优适应度:", best_individual.train_fitness)
```

### 2. 批量优化（多参数组合）

```python
import itertools

# 定义参数网格
param_grid = {
    'n_factors': [10, 15, 20],
    'cx_prob': [0.7, 0.8, 0.9],
    'mut_prob': [0.1, 0.2, 0.3]
}

# 遍历所有参数组合
for n_factors, cx_prob, mut_prob in itertools.product(
    param_grid['n_factors'],
    param_grid['cx_prob'],
    param_grid['mut_prob']
):
    config = GAConfig.load('ga_config.json')
    config.n_factors = n_factors
    config.cx_prob = cx_prob
    config.mut_prob = mut_prob

    print(f"\n运行配置: n_factors={n_factors}, cx_prob={cx_prob}, mut_prob={mut_prob}")

    optimizer = GAOptimizer(config)
    best_individual = optimizer.optimize(...)

    # 保存结果
    result_file = f"results/n{n_factors}_cx{cx_prob}_mut{mut_prob}.pkl"
    best_individual.save(result_file)
```

### 3. 自定义回测参数

```python
# 修改回测参数
backtest_params = {
    'multiplier': 20,        # 合约乘数（IF300是20，IC200是200）
    'commission': 0.0002,    # 手续费（万分之2）
    'slippage': 2,           # 滑点（2个点）
    'capital': 100000        # 初始资金（10万）
}

# 运行优化
best_individual = optimizer.optimize(
    factor_data=factor_data,
    factor_names=factor_names,
    prices=prices,
    backtest_params=backtest_params
)
```

### 4. 并行运行多个优化任务

```bash
# 在不同终端运行多个优化（使用不同配置）
python run_optimization.py --config ga_config_1.json &
python run_optimization.py --config ga_config_2.json &
python run_optimization.py --config ga_config_3.json &
```

---

## ❓ 常见问题

### Q1: 优化速度太慢怎么办？

**A1**:
- 减少`population_size`（如100,000 → 10,000）
- 减少`n_generations`（如100 → 50）
- 增加`n_workers`（使用更多CPU核心）
- 确保`use_shared_memory=true`（启用零拷贝）

### Q2: 内存不足怎么办？

**A2**:
- 减少`population_size`（种群大小是主要内存消耗）
- 确保`use_shared_memory=true`（节省99.8%内存）
- 减少`keep_last_n_checkpoints`（减少检查点占用）

### Q3: 如何从中断的训练恢复？

**A3**:
```bash
# 查看checkpoints目录，找到最新的检查点（如gen_0050.pkl）
python run_optimization.py --config ga_config.json --resume gen_0050.pkl
```

### Q4: 数据库连接失败怎么办？

**A4**:
- 检查MySQL是否启动: `systemctl status mysql`（Linux）或任务管理器（Windows）
- 检查密码是否正确: Windows用`123456`，Linux用`open_pwd`
- 检查数据表是否存在: `SELECT * FROM vnpy.dbbardata LIMIT 10;`

### Q5: 因子计算失败怎么办？

**A5**:
- 检查`factors_3layer_main.py`是否存在
- 检查因子计算依赖是否安装（numba, pandas, numpy）
- 检查数据是否包含NaN或Inf值

### Q6: 如何调整因子数量？

**A6**:
修改`ga_config.json`中的`n_factors`参数：
```json
{
  "n_factors": 15  // 从10改为15
}
```

### Q7: 如何查看中间代的结果？

**A7**:
```python
import pickle

# 加载第30代的检查点
with open('checkpoints/gen_0030.pkl', 'rb') as f:
    checkpoint = pickle.load(f)

# 查看最优个体
best_individual = checkpoint.best_individual
print("第30代最优适应度:", checkpoint.best_fitness)
```

### Q8: 如何可视化优化过程？

**A8**:
```python
import matplotlib.pyplot as plt
import pickle

# 加载最终检查点
with open('checkpoints/gen_0100.pkl', 'rb') as f:
    checkpoint = pickle.load(f)

# 提取适应度历史
fitness_history = [gen['best_fitness'] for gen in checkpoint.fitness_history]

# 绘制收敛曲线
plt.plot(fitness_history)
plt.xlabel('代数')
plt.ylabel('最优适应度')
plt.title('GA优化收敛曲线')
plt.savefig('convergence_curve.png')
plt.show()
```

### Q9: 如何在服务器上运行？

**A9**:
```bash
# SSH连接服务器
ssh mingrui@ip1.e0123.cn -p 1122

# 上传代码
scp -P 1122 -r numba-256cores/ mingrui@ip1.e0123.cn:/home/mingrui/

# 修改配置（使用256核）
vim ga_config.json
# 将 "n_workers": 4 改为 "n_workers": 256

# 后台运行
nohup python run_optimization.py --config ga_config.json > optimization.log 2>&1 &

# 查看日志
tail -f optimization.log
```

### Q10: 如何导出策略代码？

**A10**:
```python
from ga_optimizer.utils import save_best_individual_to_file

# 保存最优个体为JSON
save_best_individual_to_file(
    individual=best_individual,
    filepath='best_strategy.json',
    factor_columns=factor_columns,
    metadata={'date': '2026-02-01', 'version': 'v1.0'}
)

# 输出：
# {
#   "fitness": 1.8765,
#   "return": 0.855,
#   "sharpe": 2.34,
#   "factor_indices": [3, 15, 27, ...],
#   "factor_names": ["p0_rsi_14_1m", "p0_macd_12_26_9_1m", ...],
#   "thresholds": [0.5, 0.6, 0.7]
# }
```

---

## 📚 更多资源

### 文档
- [项目完成报告](FINAL_COMPLETION_REPORT.md) - 详细的技术文档
- [README](README.md) - 项目概览
- [PROJECT_STATUS](PROJECT_STATUS.md) - 项目状态

### 源码
- `ga_optimizer/` - 核心模块源码
- `tests/` - 单元测试代码
- `run_optimization.py` - 主入口脚本

### 联系方式
- 项目作者: CTA-Quant Team
- 创建日期: 2026-02-01

---

## 🎉 开始使用

现在您已经准备好开始使用GA Optimizer了！

```bash
# 快速开始
python run_optimization.py --config ga_config.json
```

祝您优化顺利！

---

**指南版本**: v1.0
**更新时间**: 2026-02-01
