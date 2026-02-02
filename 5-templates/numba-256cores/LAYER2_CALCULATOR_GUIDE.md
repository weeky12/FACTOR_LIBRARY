# Layer2复合因子计算器使用指南

## 概述

`layer2_composite_calculator.py` 是第二层复合因子计算引擎，基于第一层的基础因子进行复合计算，输出37列复合因子。

## 核心功能

### 因子类型

#### 1. DMA复合指标 (2列)
- `dma_10_50`: 短期MA - 长期MA的差值
- `dma_ama_10_50`: DMA的移动平均

#### 2. 金叉死叉信号 (8列)
- `macd_golden_cross`: MACD金叉（MACD上穿Signal）
- `macd_death_cross`: MACD死叉
- `sar_golden_cross`: SAR金叉（价格上穿SAR）
- `sar_death_cross`: SAR死叉
- `dma_golden_cross`: DMA金叉（DMA上穿AMA）
- `dma_death_cross`: DMA死叉
- `aroon_golden_cross`: AROON金叉（上线上穿下线）
- `aroon_death_cross`: AROON死叉

#### 3. CCI高位穿越事件 (3列)
- `cci_high_level`: CCI在高位（>300或<-300）
- `cci_cross_100_recent`: 6周期内穿越过100
- `cci_cross_neg100_recent`: 6周期内穿越过-100

#### 4. KDJK连续周期检测 (24列)
3组阈值 × 2方向 × 4检测类型 = 24列
- 阈值组: (85/15), (80/20), (75/25)
- 方向: above (高于阈值), below (低于阈值)
- 检测: 连续N周期满足条件
  - 1分钟: 6周期连续
  - 5/15分钟: 3周期连续

示例列名:
- `kdjk_above_85_6p`: K值连续6周期大于85
- `kdjk_below_15_6p`: K值连续6周期小于15

## 使用方法

### 1. Python API 调用

```python
from layer2_composite_calculator import calculate_layer2_factors, load_layer2_config

# 准备数据
df = pd.read_csv('ohlcv_data.csv')  # 必须包含: datetime, open, high, low, close, volume

# 先计算Layer1因子
from layer1_base_calculator import calculate_layer1_factors, load_layer1_config
layer1_config = load_layer1_config()
layer1_factors = calculate_layer1_factors(df, layer1_config, suffix='_1m', n_jobs=256)

# 计算Layer2因子
layer2_config = load_layer2_config()
layer2_factors = calculate_layer2_factors(
    df=df,
    layer1_factors=layer1_factors,
    config=layer2_config,
    suffix='_1m',
    consecutive_periods=6,  # 1分钟: 6, 5/15分钟: 3
    n_jobs=256
)

# 输出结果
print(layer2_factors.shape)  # (数据长度, 37)
print(layer2_factors.columns)
```

### 2. 独立测试

```bash
# 运行内置测试
python layer2_composite_calculator.py

# 运行详细测试套件
python test_layer2_detail.py
```

### 3. 多周期计算示例

```python
# 计算3个周期
periods_config = {
    '1m': {'data': df_1m, 'consecutive': 6},
    '5m': {'data': df_5m, 'consecutive': 3},
    '15m': {'data': df_15m, 'consecutive': 3}
}

all_factors = {}

for suffix, cfg in periods_config.items():
    # Layer1
    layer1 = calculate_layer1_factors(
        cfg['data'], layer1_config, suffix=f'_{suffix}', n_jobs=256
    )

    # Layer2
    layer2 = calculate_layer2_factors(
        cfg['data'], layer1, layer2_config,
        suffix=f'_{suffix}',
        consecutive_periods=cfg['consecutive'],
        n_jobs=256
    )

    all_factors[suffix] = layer2

# 合并所有周期
combined = pd.concat([all_factors['1m'], all_factors['5m'], all_factors['15m']], axis=1)
print(f"总因子数: {combined.shape[1]} 列")
```

## 配置说明

### 因子配置 (factor_config.json)

Layer2配置位于 `layer2_composite_factors` 节点：

```json
{
  "layer2_composite_factors": {
    "factors": {
      "DMA": {
        "type": "composite",
        "function": "dma_numba",
        "depends_on": {"layer1": ["SMA", "EMA"]},
        "params": {
          "configs": [
            {"short_period": 10, "long_period": 50}
          ]
        }
      },
      "MACD_GOLDEN_CROSS": {
        "type": "signal",
        "function": "detect_cross_above",
        "depends_on": {"layer1": ["MACD"]},
        "params": {
          "signal_pairs": [
            {"fast": "macd_12_26_9", "slow": "macd_signal_12_26_9"}
          ]
        }
      }
    }
  }
}
```

### 依赖验证

Layer2自动验证Layer1依赖：
- 如果缺少依赖因子，会跳过该因子并输出警告
- 例如: 如果Layer1没有SAR，则SAR金叉死叉会被跳过

## 性能优化

### 1. 并行计算

```python
# 单核（调试）
layer2_factors = calculate_layer2_factors(..., n_jobs=1)

# 4核（本地测试）
layer2_factors = calculate_layer2_factors(..., n_jobs=4)

# 256核（服务器）
layer2_factors = calculate_layer2_factors(..., n_jobs=256)
```

### 2. 计算时间参考

基于测试结果 (5000条数据):
- 单核: ~0.01秒
- 4核: ~4.5秒 (并行开销)
- 8核: ~4.4秒

**注意**: Layer2计算任务数较少（13个），并行开销可能大于收益。对于小数据集建议单核。

### 3. Numba JIT 预热

首次运行时Numba需要编译，后续运行会快很多：
- 首次: ~15秒
- 后续: ~0.01秒

## 输出格式

### DataFrame结构

```python
# 列名格式: {因子名}_{参数}_{周期}
# 示例:
# - dma_10_50_1m
# - macd_golden_cross_1m
# - kdjk_above_85_6p_1m

# 数据类型
# - DMA: float (连续值)
# - 金叉死叉: float (1=发生, 0=未发生)
# - CCI事件: float (1=正向, -1=负向, 0=无)
# - KDJK连续: float (1=满足, 0=不满足)
```

### 示例输出

```python
>>> layer2_factors.head()

   dma_10_50_1m  dma_ama_10_50_1m  macd_golden_cross_1m  ...
0          NaN              NaN                   0.0  ...
1          NaN              NaN                   0.0  ...
2        0.123            0.150                   0.0  ...
3        0.145            0.148                   1.0  ...  # 金叉发生
4        0.160            0.151                   0.0  ...
```

## 常见问题

### Q1: Layer2输出列数不足37列？
**A**: 检查:
1. Layer1是否包含所有依赖因子
2. 时间周期设置是否正确（consecutive_periods）
3. 配置文件是否完整

### Q2: 金叉死叉信号全为0？
**A**: 可能原因:
1. 数据长度不足（需要足够的历史数据）
2. Layer1因子计算异常
3. 价格数据波动太小

### Q3: KDJK连续检测无结果？
**A**:
1. 确认KDJ_K值是否有效
2. 阈值设置可能过高/过低
3. 连续周期数可能过长

### Q4: 性能优化建议？
**A**:
1. 小数据集（<10000）: 使用单核（n_jobs=1）
2. 大数据集（>50000）: 使用多核（n_jobs=4-8）
3. 超大数据集: 考虑分批计算

## 测试验证

### 运行测试套件

```bash
# 完整测试（7个测试）
python test_layer2_detail.py

# 测试项:
# 1. 基本功能测试
# 2. DMA计算测试
# 3. 金叉死叉信号测试
# 4. CCI事件测试
# 5. KDJK连续周期测试
# 6. 多周期测试
# 7. 性能测试
```

### 预期输出

```
================================================================================
Layer2复合因子计算器 - 详细测试套件
================================================================================
[PASS] 基本功能测试通过
[PASS] DMA计算测试通过
[PASS] 金叉死叉信号测试通过
[PASS] CCI事件测试通过
[PASS] KDJK连续周期测试通过
[PASS] 多周期测试通过
[PASS] 性能测试完成

================================================================================
测试总结
================================================================================
通过: 7/7
失败: 0/7

[SUCCESS] 所有测试通过！
```

## 技术架构

### 计算流程

```
1. 加载Layer2配置 (factor_config.json)
   ↓
2. 验证Layer1依赖
   ↓
3. 计算DMA (Layer2内部依赖)
   ↓
4. 生成计算任务列表
   ↓
5. 并行计算 (256核)
   - 金叉死叉信号
   - CCI事件
   - KDJK连续检测
   ↓
6. 合并结果为DataFrame
```

### 依赖关系

```
Layer2 因子
  ├─ DMA (直接依赖OHLCV)
  ├─ MACD金叉死叉 (依赖Layer1.MACD)
  ├─ SAR金叉死叉 (依赖Layer1.SAR)
  ├─ DMA金叉死叉 (依赖Layer2.DMA)
  ├─ AROON金叉死叉 (依赖Layer1.AROON)
  ├─ CCI事件 (依赖Layer1.CCI)
  └─ KDJK连续 (依赖Layer1.KDJ_K)
```

## 扩展开发

### 添加新的复合因子

1. 在 `factor_config.json` 中添加配置
2. 实现计算函数（Numba JIT）
3. 添加到 `FUNCTION_MAP`
4. 更新 `calculate_composite_task` 处理逻辑

示例:
```json
{
  "NEW_COMPOSITE_FACTOR": {
    "type": "derived",
    "module": "custom_module",
    "function": "new_calculation",
    "depends_on": {"layer1": ["RSI", "EMA"]},
    "params": {...},
    "outputs_per_config": 2,
    "output_template": ["factor1_{param}", "factor2_{param}"]
  }
}
```

## 版本历史

- v1.0.0 (2026-01-31)
  - 初始版本
  - 支持37列复合因子
  - 配置驱动架构
  - 256核并行计算

## 作者

Worker3 - CTA量化策略项目
创建时间: 2026-01-31

## 相关文档

- [Layer1计算器指南](LAYER1_CALCULATOR_GUIDE.md)
- [因子配置说明](factor_config.json)
- [三层架构设计](FACTOR_ARCHITECTURE.md)
