# 服务器性能初步测试报告

**版本**: v2.0.1 (2026-02-02)


**测试日期**: 2026-02-01
**测试环境**: fg00-server (ip1.e0123.cn:1122)
**测试状态**: 初步测试（程序配置调试中）

---

## 1. 测试配置

### 硬件配置
- CPU核心数: 256核
- 服务器别名: fg00-server
- 主机地址: ip1.e0123.cn:1122

### 遗传算法配置（ga_config.json）
```json
{
  "population_size": 100000,
  "n_generations": 100,
  "n_factors": 10,
  "cx_prob": 0.7,
  "mut_prob": 0.2,
  "elite_size": 100,
  "tournament_size": 3,
  "p0_ratio": 0.6,
  "checkpoint_interval": 10,
  "n_workers": 256,
  "use_shared_memory": true,
  "log_level": "INFO"
}
```

### 性能测试配置（perf_config.json）
```json
{
  "population_size": 20000,
  "n_generations": 10,
  "n_factors": 20,
  "cx_prob": 0.7,
  "mut_prob": 0.2,
  "elite_size": 100,
  "tournament_size": 3,
  "p0_ratio": 0.6,
  "checkpoint_interval": 5,
  "n_workers": 256,
  "use_shared_memory": true,
  "log_level": "INFO"
}
```

### 数据配置
- 合约品种: sc00 (原油主力连续)
- 数据频率: 1分钟
- 数据周期: 2022-01-01 ~ 2025-12-31
- 实际数据: 2022-05-13 ~ 2025-10-27
- 数据量: 457,646 条

---

## 2. 部署过程

### 遇到的问题和解决方案

#### 问题1: 模块导入错误
**错误**: `ModuleNotFoundError: No module named 'chromosome'`

**原因**: `fitness.py` 使用了绝对导入而非相对导入

**解决方案**: 修改导入语句
```python
# 错误
from chromosome import FactorChromosome

# 正确
from .chromosome import FactorChromosome
```

#### 问题2: 缺失文件
**错误**: `ModuleNotFoundError: No module named 'indicators_derived'`

**解决方案**: 从本地上传缺失文件
```bash
scp indicators_derived.py fg00-server:/home/mingrui/cta-quant/5-templates/numba-256cores/
```

#### 问题3: 数据库合约不匹配
**错误**: 查询IF888.CFFEX合约无数据

**原因**: 服务器数据库只包含商品期货主力合约

**解决方案**: 修改查询合约为sc00（原油），数据量最大（457,646条）

#### 问题4: 数据库列名不匹配
**错误**: `数据缺失必要列: {'close', 'low', 'open', 'high'}`

**原因**: 数据库使用 `open_price`, `high_price`, `low_price`, `close_price`

**解决方案**: 添加列重命名代码
```python
df = df.rename(columns={
    "open_price": "open",
    "high_price": "high",
    "low_price": "low",
    "close_price": "close"
})
```

---

## 3. 因子计算性能（初步数据）

### 数据聚合
- 1分钟数据: 457,646 条
- 5分钟数据: 91,531 条（聚合后）
- 15分钟数据: 30,511 条（聚合后）

### Layer1 基础因子计算（1分钟周期）
- 并行核心: 256
- 任务数量: 48个
- 计算时间: 4.7秒
- 性能: 10.1个任务/秒
- 生成因子: 77列

### Layer2 复合因子计算（进行中）
- Layer1输入: 77列
- 后缀: _1m
- 连续周期: 6
- 并行核心: 256
- DMA指标: 2列
- Layer2任务: 27个
- 状态: 正在并行计算（测试被中断）

---

## 4. 已完成的准备工作

### 文件部署
已成功部署以下文件到服务器：
- `run_optimization.py` - 优化主程序
- `ga_config.json` - GA配置
- `perf_config.json` - 性能测试配置
- `factors_3layer_main.py` - 三层因子计算主程序
- `layer1_base_calculator.py` - Layer1计算器
- `layer2_composite_calculator.py` - Layer2计算器
- `layer3_combination_calculator.py` - Layer3计算器
- `factor_config.json` - 因子配置
- `indicators_derived.py` - 衍生指标库
- `ga_optimizer/` - GA优化器包（完整）

### 代码修复
已修复的问题：
1. 相对导入路径修正
2. 数据库查询合约更换
3. 数据库列名映射
4. 缺失文件补充

### 数据库验证
数据库中可用合约：
| 合约 | 周期 | 数据量 |
|------|------|--------|
| sc00 | 1m | 457,646 |
| ag00 | 1m | 398,395 |
| FG00 | 1m | 334,198 |
| sa00 | 1m | 288,003 |
| jm00 | 1m | 248,574 |

---

## 5. 下一步计划

### 短期任务
1. 完整运行因子计算流程（3个周期 × 230列）
2. 验证684列因子生成
3. 运行性能测试配置（20,000种群 × 10代）
4. 记录完整性能指标

### 中期任务
1. 运行完整GA优化（100,000种群 × 100代）
2. 设置检查点自动保存（每10代）
3. 监控256核CPU利用率
4. 收集训练过程数据

### 性能监控指标
需要收集的数据：
- 每代计算时间
- CPU利用率（256核）
- 内存使用情况
- 适应度进化曲线
- 收益率和Sharpe比率
- 最优因子组合

---

## 6. 技术细节

### Python环境
- Python版本: 3.12
- 关键依赖: NumPy, Numba, Pandas, SQLAlchemy, PyMySQL
- JIT编译: Numba已成功预热

### 并行计算
- 并行方式: multiprocessing
- 进程数: 256
- 共享内存: 已启用

### 数据库配置
- 数据库: MySQL
- 连接方式: SQLAlchemy + PyMySQL
- 用户: root
- 密码: open_pwd（Linux）/ 123456（Windows）

---

## 7. 当前状态

### 程序状态
- 配置: ✅ 完成
- 数据加载: ✅ 完成
- Layer1计算: ✅ 完成（4.7秒）
- Layer2计算: ⏳ 进行中（测试中断）
- Layer3计算: ⏸️ 等待
- GA优化: ⏸️ 等待

### 待验证项
- Layer2完整计算时间
- Layer3完整计算时间
- 684列因子生成验证
- 256核并行效率
- 完整优化流程耗时

---

## 8. 结论

### 初步观察
1. 服务器256核并行环境配置成功
2. Layer1基础因子计算性能良好（4.7秒/48任务）
3. 数据库连接和查询正常（45万+数据）
4. Numba JIT编译正常工作

### 潜在性能
基于Layer1性能（4.7秒），预估完整因子计算时间：
- Layer1: ~5秒（已验证）
- Layer2: ~10秒（预估，27任务）
- Layer3: ~5秒（预估，较少任务）
- 单周期总计: ~20秒
- 三周期总计: ~60秒

### 建议
1. 需要完整运行一次性能测试验证预估
2. 监控256核实际利用率
3. 优化内存使用（共享内存机制）
4. 设置合理的检查点间隔

---

**报告状态**: 初步测试版
**生成时间**: 2026-02-01 13:05:00
**下次更新**: 完整性能测试完成后

---

## 附录：执行日志摘要

```
================================================================================
遗传算法因子组合优化器
================================================================================
启动时间: 2026-02-01 13:03:49
配置文件: ga_config.json
数据范围: 2022-01-01 ~ 2025-12-31

[1/5] 加载配置文件
  ✓ 配置加载成功
  - 种群大小: 100,000
  - 进化代数: 100
  - 选择因子: 10 个
  - 并行核心: 256

[2/5] 加载K线数据
  ✓ 成功加载 457,646 条数据
  时间跨度: 2022-05-13 ~ 2025-10-27

[3/5] 计算因子
  1分钟数据: 457,646 条
  5分钟数据: 91,531 条
  15分钟数据: 30,511 条

  Layer1 (1m): 4.7秒, 77列 ✓
  Layer2 (1m): 进行中...
```
