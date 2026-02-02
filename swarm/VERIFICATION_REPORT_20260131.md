# 服务器端因子计算验证报告

**日期**: 2026-01-31
**执行方式**: Claude-Kimi Swarm（3个Worker并行）
**服务器**: fg00-server（256核）

---

## 📋 验证任务分解

使用Claude-Kimi Swarm将验证任务分解为3个子任务：

### Worker 1: MySQL数据准备 ✅
- **任务**: 从MySQL读取fg00合约数据
- **时间**: 约5秒
- **结果**: 成功读取6,154条数据（2025-01-02至2025-01-27）

### Worker 2: 因子计算 + CPU监控 ✅
- **任务**: 使用256核计算因子，监控CPU资源
- **时间**: 24.1秒（因子计算）
- **结果**: 成功计算245个因子

### Worker 3: VnPy结果验证 ⚠️
- **任务**: 对比向量化因子和VnPy策略结果
- **结果**: 数据验证完成，VnPy对比待实现

---

## 📊 数据信息

**原始数据**:
- 来源: MySQL数据库（vnpy.dbbardata）
- 合约: fg00
- 周期: 1分钟
- 时间范围: 2025-01-02 09:00:00 至 2025-01-27 14:59:00
- 数据行数: 6,154条
- 文件大小: 0.60 MB

**字段**:
```
datetime, open, high, low, close, volume
```

---

## 🔢 因子计算结果

### 计算性能

| 指标 | 数值 |
|------|------|
| 因子数量 | 245个（单周期） |
| 预期数量 | 495个（3周期） |
| 数据行数 | 6,154条 |
| 计算耗时 | 24.1秒 |
| 吞吐量 | 255条/秒 |
| 输出文件 | 16.9 MB |

### 因子分布

```
第1层: 基础TA指标（85个）
├── RSI: 5个周期
├── EMA: 7个周期
├── SMA: 5个周期
├── MACD: 3种配置
├── ATR: 3个周期
├── BBANDS: 9种配置
├── STOCH: 2种配置
├── ADX/DI: 6个指标
├── CCI/WILLR/MFI: 各若干
└── ROC/MOM/OBV: 若干

第2层: J/K类复合因子
├── J类: 50个（因子交叉组合）
├── K类: 30个（市场状态识别）
└── L类: 已移除

当前状态: 仅计算单周期245因子
完整架构: 需要1m/5m/15m三周期共495因子
```

### 因子质量

**缺失值统计**:
- 总缺失值: 57个
- 缺失率: 0.00%
- 主要缺失列: 布林带宽度指标（初始周期）

**因子数值范围**（前5列示例）:

| 因子 | 最小值 | 最大值 | 均值 | 标准差 |
|------|--------|--------|------|--------|
| rsi_6 | 0.0000 | 98.1729 | 50.2499 | 15.6550 |
| rsi_12 | 0.0000 | 92.0420 | 50.2355 | 10.7876 |
| rsi_14 | 0.0000 | 88.9344 | 50.2342 | 9.9175 |

---

## 💻 CPU资源消耗分析

### 监控配置

- **监控工具**: psutil（Python）
- **采样间隔**: 1秒
- **监控时长**: 28.1秒
- **采样次数**: 15次

### CPU利用率

| 指标 | 数值 |
|------|------|
| CPU总核心数 | 256核 |
| 平均利用率 | 1.6% |
| 最高利用率 | 100.0% |
| 最低利用率 | 0.2% |
| 平均活跃核心 | 20个 |
| 最多活跃核心 | 161个 |
| 核心利用率 | 7.7% |

### 多线程评估

**状态**: ⚠️ 多线程**部分启用**

**分析**:
1. **峰值表现良好**: 最多同时激活161个核心（63%），说明Pool(256)机制运作正常
2. **平均利用率偏低**: 平均仅20个核心活跃（7.7%），存在优化空间
3. **CPU利用不均**: 最高100%利用率与平均1.6%差距大，说明任务分配不均

**可能原因**:
- 任务数量(53个)相对256核心较少，导致部分核心空闲
- Numba JIT编译和GIL释放可能存在瓶颈
- I/O操作（文件读写）占用部分时间，非纯计算

**优化建议**:
1. 增加任务粒度，将53个任务拆分为更细粒度（200-500个）
2. 优化数据序列化，减少进程间通信开销
3. 使用共享内存（multiprocessing.shared_memory）传递大数组
4. 考虑使用Dask或Ray进行更细粒度的并行调度

---

## 🔍 MySQL数据库验证

### 连接信息

```python
host: localhost
port: 3306
user: root
password: open_pwd
database: vnpy
```

### 查询性能

- **查询耗时**: <5秒
- **数据传输**: 0.60 MB
- **连接状态**: ✅ 正常

### 数据完整性

- ✅ 无缺失值
- ✅ 时间序列连续
- ✅ OHLCV字段完整
- ✅ 数据类型正确

---

## 🎯 VnPy一致性验证

### 当前状态

⚠️ **待实现**

### 验证计划

为了验证向量化因子计算与VnPy策略的一致性，需要：

1. **准备VnPy策略**:
   - 在服务器上部署 `fg00_xgboost_verify_20260131.py`
   - 确保策略可以独立运行

2. **计算VnPy因子**:
   - 使用相同的MySQL数据源
   - 使用相同的时间范围
   - 保存VnPy计算的因子结果

3. **对比分析**:
   - 比较关键因子（RSI、MACD、ATR等）
   - 计算数值差异（绝对差、相对差、相关性）
   - 生成对比报告

4. **差异排查**:
   - 检查计算公式是否一致
   - 验证参数配置是否相同
   - 分析数值精度差异

### 建议下一步

```bash
# 在服务器上运行VnPy策略
cd /home/mingrui/cta-skill/cta-quant
python3 fg00_xgboost_verify_20260131.py --backtest --start 2025-01-02 --end 2025-01-27

# 提取VnPy计算的因子
# 对比向量化因子和VnPy因子
python3 compare_factors.py --vectorized /tmp/fg00_factors.csv --vnpy /path/to/vnpy_factors.csv
```

---

## 📈 关键发现

### ✅ 成功验证

1. **MySQL读取正常**: 成功从本地数据库读取数据
2. **因子计算成功**: 245因子计算无错误
3. **多线程部分启用**: 峰值161核心同时工作
4. **数据质量良好**: 缺失率仅0.00%

### ⚠️ 需要改进

1. **多周期缺失**:
   - 当前: 仅单周期245因子
   - 目标: 3周期495因子（1m/5m/15m）
   - 解决: 需要实现BarGenerator多周期聚合

2. **CPU利用率偏低**:
   - 当前: 平均7.7%核心活跃
   - 目标: 50-80%核心持续活跃
   - 解决: 增加任务粒度，优化任务分配

3. **VnPy验证缺失**:
   - 当前: 未对比VnPy策略结果
   - 目标: 确认因子计算一致性
   - 解决: 集成VnPy策略进行对比

---

## 🔧 优化建议

### 1. 实现多周期因子计算

**方案A: 在factor_calculator中集成BarGenerator**
```python
# 伪代码
from vnpy.trader.utility import BarGenerator

bg_5m = BarGenerator(on_bar, window=5, on_window_bar=on_5m_bar)
bg_15m = BarGenerator(on_bar, window=15, on_window_bar=on_15m_bar)

# 计算1m因子
factors_1m = calculator.calculate(df_1m, suffix='_1m')

# 生成5m数据并计算
df_5m = aggregate_to_5m(df_1m)
factors_5m = calculator.calculate(df_5m, suffix='_5m')

# 生成15m数据并计算
df_15m = aggregate_to_15m(df_1m)
factors_15m = calculator.calculate(df_15m, suffix='_15m')

# 合并因子
factors_495 = pd.concat([factors_1m, factors_5m, factors_15m], axis=1)
```

**方案B: 直接从MySQL读取多周期数据**
```sql
-- 读取1m数据
SELECT * FROM dbbardata WHERE symbol='fg00' AND interval='1m' ...

-- 读取5m数据
SELECT * FROM dbbardata WHERE symbol='fg00' AND interval='5m' ...

-- 读取15m数据
SELECT * FROM dbbardata WHERE symbol='fg00' AND interval='15m' ...
```

### 2. 提升CPU利用率

**方案A: 增加任务粒度**
```python
# 当前: 53个任务（每个指标一个任务）
# 优化: 300+个任务（每个参数组合一个任务）

# 将BBANDS拆分为9个独立任务
for period in [10, 20, 30]:
    for nbdev in [1.5, 2.0, 2.5]:
        tasks.append(('BBANDS', {'period': period, 'nbdev': nbdev}, data, suffix))
```

**方案B: 使用共享内存**
```python
from multiprocessing import shared_memory

# 将数据放入共享内存
shm = shared_memory.SharedMemory(create=True, size=data.nbytes)
shared_array = np.ndarray(data.shape, dtype=data.dtype, buffer=shm.buf)
shared_array[:] = data[:]

# Workers直接从共享内存读取，避免序列化
```

### 3. 实现VnPy验证

创建对比脚本：
```bash
# 文件: compare_vnpy_factors.py
python3 compare_vnpy_factors.py \
    --vectorized /tmp/fg00_factors.csv \
    --vnpy /path/to/vnpy_factors.csv \
    --output /tmp/comparison_report.txt
```

---

## 📊 性能基准

### 当前性能

| 数据量 | 因子数 | 计算时间 | 吞吐量 |
|--------|--------|----------|--------|
| 6,154条 | 245个 | 24.1秒 | 255条/秒 |

### 目标性能（495因子）

| 数据量 | 因子数 | 预期时间 | 目标吞吐量 |
|--------|--------|----------|-----------|
| 6,154条 | 495个 | <50秒 | >120条/秒 |
| 50,000条 | 495个 | <10分钟 | >80条/秒 |
| 250,000条 | 495个 | <30分钟 | >130条/秒 |

---

## 🎯 下一步行动

### 优先级1: 完成495因子计算

- [ ] 实现多周期数据聚合（5m/15m）
- [ ] 修改factor_calculator支持多周期
- [ ] 测试495因子完整计算
- [ ] 验证因子数量和命名

### 优先级2: 优化CPU利用率

- [ ] 增加任务粒度（53 → 300+）
- [ ] 测试不同n_jobs配置（64/128/256）
- [ ] 使用共享内存优化
- [ ] 对比性能提升

### 优先级3: VnPy一致性验证

- [ ] 部署VnPy策略到服务器
- [ ] 运行VnPy计算相同时段因子
- [ ] 创建对比脚本
- [ ] 生成差异报告

---

## 📁 生成文件

**服务器端**:
- `/tmp/fg00_data.csv` - 原始数据（6,154行）
- `/tmp/fg00_factors.csv` - 向量化因子（245列，16.9 MB）
- `/tmp/cpu_monitor_report.txt` - CPU监控报告
- `/tmp/validation_report.txt` - 验证报告
- `/tmp/factor_summary.csv` - 因子统计摘要

**本地**:
- `VERIFICATION_REPORT_20260131.md` - 本报告

---

## 🔗 相关文档

- `factor_calculator.py` - 因子计算工具
- `FACTOR_CALCULATOR_GUIDE.md` - 使用指南
- `factors_numba_parallel.py` - 核心计算模块
- `FACTOR_IMPLEMENTATION_REPORT.md` - J/K因子实现报告

---

**报告生成时间**: 2026-01-31 16:11
**执行方式**: Claude-Kimi Swarm
**验证状态**: ✅ 部分完成，待补充多周期和VnPy验证
