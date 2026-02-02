# CTA-Quant 项目文件目录结构

**版本**: v2.0.1 (2026-02-02)


**更新日期**: 2026-01-31
**版本**: v2.0 (含P0优先因子)

---

## 📁 完整目录树

```
C:\Users\Administrator\.claude\skills\cta-quant\
│
├─ .claude\
│   └─ rules\
│       ├─ project_rules.md                    # 项目规则
│       └─ swarm_execution_rules.md            # Swarm执行规则
│
├─ 5-templates\
│   └─ numba-256cores\                         # 三层因子架构 + P0
│       ├─ factors_3layer_main.py              # 主控制器（~600行）
│       ├─ layer1_base_calculator.py           # Layer1计算器（~1000行）
│       ├─ layer2_composite_calculator.py      # Layer2计算器（~500行）
│       ├─ layer3_combination_calculator.py    # Layer3计算器（~400行）
│       ├─ layer3_p0_calculator.py             # P0计算器（620行）⭐
│       ├─ indicators_new.py                   # 新版指标库（~800行）
│       ├─ indicators_derived.py               # 衍生指标库（~600行）
│       ├─ multiperiod_calculator.py           # 多周期计算器（~300行）
│       └─ factor_config.json                  # 因子配置（~500行）
│
├─ swarm_output\                               # Swarm执行输出
│   ├─ P0_VERIFICATION_REPORT.md               # P0验证报告
│   ├─ P0_IMPLEMENTATION_REPORT.md             # P0实现报告
│   ├─ P0_INTEGRATION_COMPLETE.md              # P0集成完成报告
│   ├─ SERVER_DEPLOY_P0_COMPLETE.md            # 服务器部署报告
│   ├─ P0_VALIDATION_COMPLETE.md               # P0验证完成报告
│   ├─ test_p0_factors.py                      # P0测试脚本
│   ├─ validate_p0_factors.py                  # P0验证脚本
│   ├─ p0_ic_analysis.csv                      # IC分析数据（99因子）
│   ├─ p0_validation_results.json              # 验证结果JSON
│   ├─ perf_test_256cores_last40.csv           # 性能测试结果
│   ├─ multiperiod_test_result.csv             # 多周期测试结果
│   ├─ integration_agent1_update_config.py     # 集成Agent 1
│   ├─ integration_agent2_update_layer3.py     # 集成Agent 2
│   ├─ integration_agent3_test_integration.py  # 集成Agent 3
│   ├─ integration_agent4_multiperiod_test.py  # 集成Agent 4
│   ├─ integration_agent5_final_report.py      # 集成Agent 5
│   ├─ server_deploy_agent1_upload.sh          # 部署Agent 1
│   ├─ server_deploy_agent2_config.sh          # 部署Agent 2
│   ├─ server_deploy_agent3_perf_test.sh       # 部署Agent 3
│   ├─ server_deploy_agent4_verify.sh          # 部署Agent 4
│   ├─ server_deploy_agent5_report.sh          # 部署Agent 5
│   └─ server_deploy_master.py                 # 部署主控制器
│
├─ P0_FACTOR_SUMMARY.md                        # P0因子完整总结⭐
├─ FILE_DIRECTORY_STRUCTURE.md                 # 本文件
└─ README.md                                    # 项目README

```

---

## 📂 核心代码文件详解

### 5-templates/numba-256cores/

#### 1. factors_3layer_main.py
- **功能**: 三层架构主控制器
- **行数**: ~600行
- **主要函数**:
  - `calculate_all_factors_3layer()` - 总入口
  - `calculate_multiperiod_factors()` - 多周期计算
  - `calculate_single_period_factors()` - 单周期计算
- **输入**: DataFrame (datetime, OHLCV)
- **输出**: 230列（单周期）或684列（多周期）
- **状态**: ✅ 已部署到服务器

#### 2. layer1_base_calculator.py
- **功能**: Layer1基础因子计算（77列）
- **行数**: ~1000行
- **因子类别**:
  - 趋势类: SMA, EMA, MACD, ADX等
  - 动量类: RSI, KDJ, CCI等
  - 波动类: ATR, Bollinger等
  - 成交量类: OBV, MFI等
- **技术**: Numba JIT加速
- **并行**: 256核multiprocessing
- **状态**: ✅ 已部署到服务器

#### 3. layer2_composite_calculator.py
- **功能**: Layer2复合因子计算（37列）
- **行数**: ~500行
- **主要因子**:
  - DMA复合指标
  - 价格形态识别
  - 趋势强度组合
  - 动量共振指标
- **技术**: Numba JIT加速
- **状态**: ✅ 已部署到服务器

#### 4. layer3_combination_calculator.py
- **功能**: Layer3组合因子计算（116列，含P0）
- **行数**: ~400行
- **包含**:
  - CCI快速穿越组合（2列）
  - J类因子交叉组合（50列）
  - K类市场状态识别（30列）
  - P0优先因子（32列）⭐
- **关键代码**:
  ```python
  # ===== 4. P0优先因子 (32列) =====
  from layer3_p0_calculator import calculate_all_p0_factors
  p0_results = calculate_all_p0_factors(df)
  ```
- **状态**: ✅ 已部署到服务器

#### 5. layer3_p0_calculator.py ⭐
- **功能**: P0优先因子计算（32列）
- **行数**: 620行
- **创建日期**: 2026-01-31
- **因子组**:
  - P1: DMA趋势（4个）
  - P2: MACD背离（4个）
  - P3: DKX趋势（3个）
  - P4: sKDJ极值（4个）
  - P5: KDJ金叉死叉（4个）⭐ 最优
  - P6: CCI极值（4个）
  - P7: SAR转向（4个）
  - P8: 信号组合（5个）⭐ 最优
- **主要函数**:
  ```python
  calculate_p1_dma_trend()
  calculate_p2_macd_divergence()
  calculate_p3_dkx_trend()
  calculate_p4_skdj_extreme()
  calculate_p5_kdj_cross()
  calculate_p6_cci_extreme()
  calculate_p7_sar_reversal()
  calculate_p8_signal_combination()
  calculate_all_p0_factors()  # 总入口
  ```
- **技术**: 全部使用@njit Numba加速
- **状态**: ✅ 已部署到服务器

#### 6. indicators_new.py
- **功能**: 新版技术指标库
- **行数**: ~800行
- **指标**:
  - SMA, EMA, MACD
  - RSI, KDJ, CCI
  - Bollinger, ATR
  - ADX, DI+, DI-
- **技术**: Numba JIT
- **状态**: ✅ 已部署到服务器

#### 7. indicators_derived.py
- **功能**: 衍生指标库
- **行数**: ~600行
- **指标**:
  - DMA (Different of Moving Average)
  - DKX (多空线)
  - sKDJ (慢速KDJ)
  - SAR (抛物线)
- **状态**: ✅ 已部署到服务器

#### 8. multiperiod_calculator.py
- **功能**: 多周期数据处理
- **行数**: ~300行
- **功能**:
  - `resample_to_5m()` - 重采样到5分钟
  - `resample_to_15m()` - 重采样到15分钟
  - `align_to_1m()` - 对齐到1分钟
- **状态**: ✅ 已部署到服务器

#### 9. factor_config.json
- **功能**: 因子配置文件
- **行数**: ~500行
- **更新日期**: 2026-01-31
- **内容**:
  ```json
  {
    "metadata": {
      "total_factors": {
        "layer1": 77,
        "layer2": 37,
        "layer3": 114,
        "total": 228,
        "multiperiod_total": 684
      },
      "updated_date": "2026-01-31"
    },
    "layer3_combination_factors": {
      "factors": [
        "CCI_FAST_CROSS",
        "J_FEATURES",
        "K_INTERACTIVE",
        "P1_DMA_TREND",      # P0新增
        "P2_MACD_DIVERGENCE", # P0新增
        "P3_DKX_TREND",       # P0新增
        "P4_SKDJ_EXTREME",    # P0新增
        "P5_KDJ_CROSS",       # P0新增
        "P6_CCI_EXTREME",     # P0新增
        "P7_SAR_REVERSAL",    # P0新增
        "P8_SIGNAL_COMBINATION" # P0新增
      ]
    }
  }
  ```
- **状态**: ✅ 已部署到服务器

---

## 📊 报告和文档文件

### swarm_output/

#### 验证和部署报告

1. **P0_VERIFICATION_REPORT.md**
   - 内容: P0因子验证（发现P0未实现）
   - 日期: 2026-01-31
   - Agent: Claude-Codex Swarm (5 agents)

2. **P0_IMPLEMENTATION_REPORT.md**
   - 内容: P0因子实现（Phase 1-2）
   - 包括: 配置提取、代码实现
   - 日期: 2026-01-31

3. **P0_INTEGRATION_COMPLETE.md**
   - 内容: P0集成完成报告
   - 包括: 5个agents并行执行结果
   - 验证: 230列（单周期）、690列（多周期）
   - 日期: 2026-01-31

4. **SERVER_DEPLOY_P0_COMPLETE.md**
   - 内容: 服务器部署报告
   - 性能: 256核，35.59秒，690列
   - 数据质量: NaN 0.02%, Inf 0
   - 日期: 2026-01-31

5. **P0_VALIDATION_COMPLETE.md**
   - 内容: P0因子IC/IR验证报告
   - Top 10因子: IC最高0.0924
   - 最佳周期: 10分钟（IR=0.122）
   - 日期: 2026-01-31

#### 测试脚本

6. **test_p0_factors.py**
   - 功能: P0因子基础测试
   - 测试: 200条数据，34个P0因子
   - 结果: 58 NaN, 0 Inf

7. **validate_p0_factors.py**
   - 功能: P0因子IC/IR验证
   - 数据: 14,734条（近3个月）
   - 输出: p0_ic_analysis.csv, p0_validation_results.json

#### 数据文件

8. **p0_ic_analysis.csv**
   - 格式: CSV
   - 内容: 99个P0因子的IC值（4个周期）
   - 列: factor, return_1, return_5, return_10, return_20

9. **p0_validation_results.json**
   - 格式: JSON
   - 内容: 验证结果统计
   - 包括: IC均值、IR、Top 10因子

10. **perf_test_256cores_last40.csv**
    - 格式: CSV
    - 内容: 256核性能测试结果（最后40行）
    - 维度: 40行 × 690列

11. **multiperiod_test_result.csv**
    - 格式: CSV
    - 内容: 多周期测试结果
    - 维度: 40行 × 690列

#### 集成Agents脚本

12-16. **integration_agent1-5_*.py**
    - Agent 1: 更新factor_config.json
    - Agent 2: 更新layer3_combination_calculator.py
    - Agent 3: 单周期测试（230列）
    - Agent 4: 多周期测试（690列）
    - Agent 5: 生成最终报告

#### 部署Agents脚本

17-21. **server_deploy_agent1-5_*.sh**
    - Agent 1: 上传P0计算器
    - Agent 2: 更新配置
    - Agent 3: 256核性能测试
    - Agent 4: 验证684列
    - Agent 5: 生成报告

22. **server_deploy_master.py**
    - 功能: 部署主控制器
    - 作用: 协调5个agents执行

---

## 🔧 规则和配置文件

### .claude/rules/

1. **project_rules.md**
   - 内容: 项目规则
   - 包括: 对话后打印信息模板
   - 更新: 2026-01-31

2. **swarm_execution_rules.md**
   - 内容: Swarm执行规则
   - 包括: 本地=Claude-Codex, 服务器=Claude-Kimi
   - 更新: 2026-01-31

---

## 📝 顶层文档文件

1. **P0_FACTOR_SUMMARY.md** ⭐
   - 内容: P0因子完整总结文档
   - 包括: 架构、文件清单、使用指南、验证结果
   - 行数: ~1500行
   - 创建: 2026-01-31

2. **FILE_DIRECTORY_STRUCTURE.md**
   - 内容: 本文件
   - 功能: 完整目录树和文件说明

3. **README.md**
   - 内容: 项目总览（待更新）
   - 建议内容: 快速开始、安装指南、使用示例

---

## 🌐 服务器镜像

### /home/mingrui/research/cta-quant/

**服务器**: fg00-server (ip1.e0123.cn:1122)

```
/home/mingrui/research/cta-quant/
│
├─ 5-templates/
│   └─ numba-256cores/
│       ├─ factors_3layer_main.py              ✅ 已同步
│       ├─ layer1_base_calculator.py           ✅ 已同步
│       ├─ layer2_composite_calculator.py      ✅ 已同步
│       ├─ layer3_combination_calculator.py    ✅ 已同步
│       ├─ layer3_p0_calculator.py             ✅ 已同步
│       ├─ indicators_new.py                   ✅ 已同步
│       ├─ indicators_derived.py               ✅ 已同步
│       ├─ multiperiod_calculator.py           ✅ 已同步
│       └─ factor_config.json                  ✅ 已同步
│
└─ swarm_output/
    ├─ validate_p0_factors.py                  ✅ 已同步
    ├─ p0_ic_analysis.csv                      ✅ 已同步
    ├─ p0_validation_results.json              ✅ 已同步
    └─ perf_test_256cores_last40.csv           ✅ 已同步
```

**同步状态**: ✅ 全部已同步（2026-01-31）

---

## 📈 文件大小统计

| 文件类型 | 数量 | 总大小（估算） |
|---------|------|--------------|
| Python代码（.py） | 18个 | ~8 MB |
| 配置文件（.json） | 2个 | ~50 KB |
| 报告文档（.md） | 10个 | ~500 KB |
| 数据文件（.csv） | 4个 | ~50 MB |
| Shell脚本（.sh） | 5个 | ~20 KB |
| **总计** | **39个** | **~60 MB** |

---

## 🔄 文件依赖关系

```
factors_3layer_main.py
  │
  ├─> layer1_base_calculator.py
  │     └─> indicators_new.py
  │
  ├─> layer2_composite_calculator.py
  │     └─> indicators_derived.py
  │
  ├─> layer3_combination_calculator.py
  │     ├─> layer3_p0_calculator.py ⭐
  │     │     └─> indicators_new.py
  │     │     └─> indicators_derived.py
  │     └─> indicators_new.py
  │
  ├─> multiperiod_calculator.py
  │
  └─> factor_config.json
```

---

## 🎯 关键文件速查

### 需要修改因子配置？
→ `factor_config.json`

### 需要修改P0因子？
→ `layer3_p0_calculator.py`

### 需要修改三层架构？
→ `factors_3layer_main.py`, `layer1/2/3_*.py`

### 需要查看验证结果？
→ `P0_VALIDATION_COMPLETE.md`, `p0_ic_analysis.csv`

### 需要查看部署状态？
→ `SERVER_DEPLOY_P0_COMPLETE.md`

### 需要了解完整架构？
→ `P0_FACTOR_SUMMARY.md` ⭐

---

## 📋 文件版本控制

| 文件 | 版本 | 更新日期 | 状态 |
|------|------|---------|------|
| factors_3layer_main.py | v2.0 | 2026-01-31 | ✅ 生产 |
| layer1_base_calculator.py | v2.0 | 2026-01-31 | ✅ 生产 |
| layer2_composite_calculator.py | v2.0 | 2026-01-31 | ✅ 生产 |
| layer3_combination_calculator.py | v2.0 | 2026-01-31 | ✅ 生产 |
| layer3_p0_calculator.py | v1.0 | 2026-01-31 | ✅ 生产 |
| factor_config.json | v2.0 | 2026-01-31 | ✅ 生产 |

---

## 🔍 快速查找

### 按功能查找

**因子计算**:
- Layer1: `layer1_base_calculator.py`
- Layer2: `layer2_composite_calculator.py`
- Layer3: `layer3_combination_calculator.py`
- P0: `layer3_p0_calculator.py` ⭐

**技术指标**:
- 基础: `indicators_new.py`
- 衍生: `indicators_derived.py`

**多周期**:
- 计算: `multiperiod_calculator.py`
- 主控: `factors_3layer_main.py`

**测试验证**:
- 基础测试: `test_p0_factors.py`
- IC/IR验证: `validate_p0_factors.py`

**报告文档**:
- 完整总结: `P0_FACTOR_SUMMARY.md` ⭐
- 集成报告: `P0_INTEGRATION_COMPLETE.md`
- 部署报告: `SERVER_DEPLOY_P0_COMPLETE.md`
- 验证报告: `P0_VALIDATION_COMPLETE.md`

---

## 📅 更新历史

### 2026-01-31
- ✅ 创建P0因子系统（32个因子）
- ✅ 部署到服务器（256核）
- ✅ IC/IR验证完成
- ✅ 完整文档系统

### 2026-01-26
- ✅ 三层因子架构（196列→588列）
- ✅ 服务器验证（256核）

---

**文档维护**: Claude Code + User
**最后更新**: 2026-01-31
**版本**: v2.0
