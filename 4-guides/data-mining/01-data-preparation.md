# 数据准备阶段指南

## 文档信息

**来源**: 从 `数据挖掘工作流.md` 拆分
**版本**: v1.1
**拆分日期**: 2026-01-23
**适用范围**: 数据加载、清洗、预处理和服务器执行要求
**前置文档**:
- `初步向量化数据功能.md` - 数据准备和因子计算
- `规则模型到特征工程转换指南.md` - 理论基础

---

## ⚠️ 强制约束 (CRITICAL)

### 执行环境要求

**数据挖掘工作流必须在服务器上执行**

```
❌ 禁止在本地执行数据挖掘、因子处理、机器学习训练
✅ 必须在服务器上执行所有数据密集型计算任务
```

**原因:**
1. **内存需求巨大** - 732列因子数据、特征工程、机器学习模型训练需要大量内存
2. **计算资源密集** - 大规模并行处理、GPU加速（⚠️ GPU仅用于数据预处理和因子计算,策略回测禁止使用GPU）
3. **数据规模庞大** - 多年历史数据 + 多周期向量化 + 因子计算

**服务器配置**: 详见 `2-core-rules/server_config.md`（256核+384GB+RTX 4090）

**适用阶段:**
- ✅ 阶段1: 数据预处理（数据清洗,默认使用全部732列因子）
- ✅ 阶段2: 特征工程与交互（特征组合、非线性变换）
- ✅ 阶段3: 模型训练与验证（XGBoost、LightGBM、GA优化）
- ✅ 阶段4: 信号生成与回测（向量化回测、性能评估）
- ⚠️ 阶段5: 模型部署（实盘策略可在本地VnPy运行）

**⚠️ 相关配置**:
- **服务器配置**: 请参考 `server_config.md`（包含服务器连接信息、计算资源、并行配置）
- **数据库配置**: 请参考 `database_config.md`（包含完整配置参数、环境检测方法和代码模板）

**执行流程:**

**⚠️ 服务器连接**: 详见 `2-core-rules/server_config.md`

```bash
# Step 1: SSH连接服务器（完整连接信息参考 server_config.md）
ssh mingrui@ip1.e0123.cn -p 1122

# Step 2: 切换到研究目录
cd /home/mingrui/research

# Step 3: 执行数据挖掘工作流（默认使用全部732列因子）
python research/data_mining_workflow.py \
  --symbol FG00 \
  --start 2023-01-01 \
  --end 2025-12-31

# Step 4: 监控执行进度
tail -f logs/data_mining.log

# Step 5: 结果存储在服务器
# 输出: /home/mingrui/results/FG00_mining_results.json
```

**环境检查脚本:**
```python
import platform
import psutil

def check_execution_environment():
    """强制检查执行环境"""
    if platform.system() == 'Windows':
        raise EnvironmentError(
            "❌ 禁止在本地执行数据挖掘工作流！\n"
            "本工作流包含:\n"
            "  - 732列因子IC计算（内存密集）\n"
            "  - VIF去共线性分析（计算密集）\n"
            "  - 机器学习模型训练（CPU密集,GPU仅用于数据预处理）\n"
            "  - GA优化（内存密集,GPU仅用于参数搜索优化）\n"
            "  - ⚠️ 策略回测禁止使用GPU,必须使用CPU\n"
            "\n"
            "必须在服务器上执行\n"
            "服务器配置详见: 2-core-rules/server_config.md"
        )

    available_mem_gb = psutil.virtual_memory().available / 1024**3
    if available_mem_gb < 100:
        raise EnvironmentError(
            f"❌ 可用内存不足（{available_mem_gb:.1f} GB < 100GB）"
        )

    print(f"✅ 环境检查通过：{platform.system()}，可用内存 {available_mem_gb:.1f} GB")

# 工作流脚本开始时立即检查
check_execution_environment()
```

---

## 阶段1: 数据预处理

**⚠️ 重要**: 默认使用全部732列因子,不进行因子筛选或降维。因子选择由后期开发时决定。

### 1.1 数据加载与清洗

**目标**: 加载732列因子数据,处理缺失值和异常值（保留全部因子）

```python
import pandas as pd
import numpy as np
import sys
sys.path.append('D:/ai_project/vnpy_code_skill/cta-research')

# 加载数据（使用初步向量化数据功能.md中的函数）
from docs.初步向量化数据功能 import (
    load_1m_data_from_mysql,
    prepare_multi_period_data,
    compute_features_with_signals
)

# Step 1: 加载1分钟数据
df_1m = load_1m_data_from_mysql('FG00', '2023-01-01', '2025-12-31')
print(f"原始数据: {len(df_1m)} 行")

# Step 2: 准备多周期数据
df_multi = prepare_multi_period_data(df_1m, periods=['5T', '15T'])

# Step 3: 计算完整因子（732列）
features, feature_names = compute_features_with_signals(df_multi)
print(f"因子数量: {len(feature_names)}")  # 732

# Step 4: 转换为DataFrame
df_factors = pd.DataFrame(features, columns=feature_names, index=df_multi.index)

# Step 5: 数据清洗
def clean_factor_data(df):
    """清洗因子数据"""
    # 1. 移除全NaN列
    df_clean = df.dropna(axis=1, how='all')
    print(f"移除全NaN列后: {df_clean.shape[1]} 列")

    # 2. 移除常数列（方差为0）
    variances = df_clean.var()
    non_constant = variances[variances > 1e-10].index
    df_clean = df_clean[non_constant]
    print(f"移除常数列后: {df_clean.shape[1]} 列")

    # 3. 处理无穷值
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan)

    # 4. 前向填充 + 后向填充（保留时序）
    df_clean = df_clean.fillna(method='ffill').fillna(method='bfill')

    # 5. 仍有NaN则填充0
    df_clean = df_clean.fillna(0)

    # 6. 异常值处理（3 sigma截断）
    for col in df_clean.columns:
        mean = df_clean[col].mean()
        std = df_clean[col].std()
        df_clean[col] = df_clean[col].clip(mean - 3*std, mean + 3*std)

    return df_clean

df_factors_clean = clean_factor_data(df_factors)
print(f"✅ 清洗后数据: {df_factors_clean.shape}")
print(f"✅ 使用全部 {len(df_factors_clean.columns)} 列因子（默认不进行筛选）")

# 保存清洗后的因子数据（全部732列）
df_factors_clean.to_parquet('output/stage1_factors_all.parquet')
print("✅ 阶段1完成: 数据预处理")
print(f"   输入: 732 列原始因子")
print(f"   输出: {len(df_factors_clean.columns)} 列完整因子（全部保留）")
```

---

## 共享内存与并行读写（机器学习挖掘因子推荐方式）

**目标**：在多进程训练/筛选/验证时避免反复拷贝大矩阵，提高CPU利用率和吞吐。

**⚠️ CPU并行优化完整方案**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）
- 本章节仅提供SharedMemory使用示例
- 完整的CPU优化方案（nogil + Pool重用 + SharedMemory）参考权威文档第3章

### 方案A：Python共享内存（适合单机多进程）

**适用场景**：XGBoost/LightGBM/Ridge 等需要并行评估多组参数或多模型训练。

```python
import numpy as np
from multiprocessing import shared_memory
from joblib import Parallel, delayed

def to_shared_ndarray(arr: np.ndarray, shm_name: str):
    """将numpy数组写入共享内存"""
    shm = shared_memory.SharedMemory(create=True, size=arr.nbytes, name=shm_name)
    shm_arr = np.ndarray(arr.shape, dtype=arr.dtype, buffer=shm.buf)
    shm_arr[:] = arr[:]
    return shm

def from_shared_ndarray(shm_name: str, shape, dtype):
    """从共享内存中读取numpy数组（只读）"""
    shm = shared_memory.SharedMemory(name=shm_name)
    arr = np.ndarray(shape, dtype=dtype, buffer=shm.buf)
    return shm, arr

# === 主进程 ===
X = df_factors_clean.values.astype(np.float32)
y = target.values.astype(np.float32)

shm_X = to_shared_ndarray(X, "shm_X")
shm_y = to_shared_ndarray(y, "shm_y")

def worker(train_idx, val_idx):
    shm_x, X_sh = from_shared_ndarray("shm_X", X.shape, X.dtype)
    shm_y, y_sh = from_shared_ndarray("shm_y", y.shape, y.dtype)
    # 只读使用，避免写入导致拷贝
    X_train, y_train = X_sh[train_idx], y_sh[train_idx]
    X_val, y_val = X_sh[val_idx], y_sh[val_idx]
    # ... 训练模型并返回指标 ...
    shm_x.close()
    shm_y.close()
    return metric

results = Parallel(n_jobs=256, backend="loky")(
    delayed(worker)(train_idx, val_idx) for train_idx, val_idx in splits
)

shm_X.close(); shm_X.unlink()
shm_y.close(); shm_y.unlink()
```

**要点**：
- 共享内存只读使用，避免写入导致复制或数据污染
- 训练前将 `DataFrame` 转为 `numpy`，减少进程间序列化成本
- 需要在所有子进程内通过 `SharedMemory(name=...)` 再次挂载

### data_package 共享内存存储示例（multiprocessing.shared_memory）

**适用场景**：将多个数组封装为 `data_package` 并在多进程共享。

```python
import json
import numpy as np
from multiprocessing import shared_memory

def build_data_package(df_factors, target, index):
    """构建data_package（先转numpy，避免序列化瓶颈）"""
    return {
        "X": df_factors.values.astype(np.float32),
        "y": target.values.astype(np.float32),
        "index": index.values.astype("datetime64[ns]")
    }

def save_package_to_shm(data_package, prefix="pkg"):
    """保存data_package到共享内存，返回元数据"""
    meta = {}
    for key, arr in data_package.items():
        shm = shared_memory.SharedMemory(create=True, size=arr.nbytes, name=f"{prefix}_{key}")
        shm_arr = np.ndarray(arr.shape, dtype=arr.dtype, buffer=shm.buf)
        shm_arr[:] = arr[:]
        meta[key] = {"name": shm.name, "shape": arr.shape, "dtype": str(arr.dtype)}
        shm.close()
    return meta

def load_package_from_shm(meta):
    """从共享内存加载data_package（只读）"""
    package = {}
    shm_handles = {}
    for key, info in meta.items():
        shm = shared_memory.SharedMemory(name=info["name"])
        arr = np.ndarray(info["shape"], dtype=np.dtype(info["dtype"]), buffer=shm.buf)
        package[key] = arr
        shm_handles[key] = shm
    return package, shm_handles

def cleanup_package_shm(shm_handles):
    """释放共享内存"""
    for shm in shm_handles.values():
        shm.close()
        shm.unlink()

# === 示例 ===
data_package = build_data_package(df_factors_clean, target, df_factors_clean.index)
meta = save_package_to_shm(data_package, prefix="data_pkg")

# 子进程中
pkg, shm_handles = load_package_from_shm(meta)
# pkg["X"], pkg["y"], pkg["index"] 可直接使用（只读）

# 主进程清理
cleanup_package_shm(shm_handles)
```

**要点**：
- `meta` 需要在主进程与子进程间传递（可用 `json.dumps(meta)`）
- 子进程只读使用共享内存，避免写入
- 训练结束后必须 `unlink()` 释放

### 多进程训练模板（共享内存 + TimeSeriesSplit）

**目标**：在多折时序验证中并行训练模型，避免反复拷贝大矩阵。

```python
import numpy as np
from joblib import Parallel, delayed
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_squared_error
import xgboost as xgb

def train_one_split(meta, train_idx, val_idx):
    # 挂载共享内存
    pkg, shm_handles = load_package_from_shm(meta)
    X = pkg["X"]
    y = pkg["y"]

    X_train, y_train = X[train_idx], y[train_idx]
    X_val, y_val = X[val_idx], y[val_idx]

    # 模型训练（示例）
    model = xgb.XGBRegressor(
        objective="reg:squarederror",
        max_depth=6,
        learning_rate=0.05,
        n_estimators=300,
        subsample=0.8,
        colsample_bytree=0.8,
        n_jobs=1  # 每个子进程单核，避免过度线程竞争
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_val)
    mse = mean_squared_error(y_val, pred)

    # 关闭共享内存句柄（不unlink）
    for shm in shm_handles.values():
        shm.close()

    return mse

# === 主进程 ===
tscv = TimeSeriesSplit(n_splits=5)
splits = list(tscv.split(data_package["X"]))

scores = Parallel(n_jobs=256, backend="loky")(
    delayed(train_one_split)(meta, tr, va) for tr, va in splits
)

print("各折MSE:", scores)
print("平均MSE:", float(np.mean(scores)))
```

**要点**：
- 子进程模型 `n_jobs=1`，避免线程爆炸
- `Parallel(n_jobs=256)` 负责多进程并行
- 共享内存只读，用完即关闭句柄

### 方案B：内存映射（适合超大数据、可持久化）

```python
import numpy as np

# 写入
X = df_factors_clean.values.astype(np.float32)
np.save("output/stage1_factors_all.npy", X)

# 读出（共享页缓存，多个进程复用）
X_mmap = np.load("output/stage1_factors_all.npy", mmap_mode="r")
```

**要点**：
- 适合超大矩阵（>100GB）或频繁复用的数据集
- 多进程共享系统页缓存，减少物理内存占用

---

**⚠️ 重要说明**:
- **默认使用全部732列因子**,不进行IC筛选、VIF去共线性或因子分组选择
- 因子选择由后期开发时决定,模型会自动学习因子重要性
- **默认在服务器上回测**: 所有回测操作必须在服务器上执行（配置详见 `2-core-rules/server_config.md`）

---

### ~~1.2 IC计算与因子初筛~~（已删除 - 默认使用全部因子）

~~**目标**: 计算每个因子的IC（Information Coefficient）,筛选出IC显著的因子~~

**⚠️ 已删除**: 因子筛选功能已移除,默认使用全部732列因子。如需因子筛选,请在后期开发时决定。

---

## 数据质量检查清单

### 清洗后数据质量标准

- ✅ 无NaN值（所有缺失值已处理）
- ✅ 无Inf值（无穷值已截断）
- ✅ 无常数列（方差>1e-10）
- ✅ 异常值已截断（±3σ）
- ✅ 时序连续性保持（前向填充优先）
- ✅ 因子数量完整（保留全部有效列）

### 数据加载性能基准

**服务器环境**: 详见 `2-core-rules/server_config.md`

**性能基准**（基于服务器硬件）:
- 加载1分钟数据（3年）: 约5-10分钟
- 多周期转换: 约2-5分钟
- 计算732列因子: 约10-20分钟
- 数据清洗: 约1-2分钟
- **总计**: 约20-40分钟

**本地环境（禁止）**:
- ❌ 本地环境不应执行此工作流

---

## 常见问题

### Q1: 为什么不进行因子筛选？

**A**: 默认使用全部732列因子有以下优势：
1. **避免信息丢失**: 低IC因子可能在特定市场状态下有效
2. **模型自动选择**: XGBoost等模型会自动学习因子重要性
3. **简化流程**: 减少预处理步骤,加快开发迭代
4. **后期灵活性**: 因子选择留给后期开发决定

如需因子筛选,可在训练后使用SHAP或特征重要性进行事后分析。

### Q2: 数据清洗会影响因子有效性吗？

**A**: 我们的清洗策略已最小化影响：
- 使用前向填充（优先）保留时序信息
- 3σ截断保留99.7%的正常数据
- 只移除全NaN和常数列（无信息列）

### Q3: 多周期数据如何对齐？

**A**: `prepare_multi_period_data` 函数会：
1. 使用1分钟数据作为基准时间轴
2. 将5分钟、15分钟数据重采样到1分钟网格
3. 前向填充多周期数据（避免未来信息泄露）

---

## 下一步

完成数据准备后,请继续：
- **特征工程阶段**: 参考 `02-feature-engineering.md`
- **模型训练阶段**: 参考 `03-model-training.md`

---

**文档结束**
