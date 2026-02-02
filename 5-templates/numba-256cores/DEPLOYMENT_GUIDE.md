# 部署执行指南

**决策时间**: 2026-01-31
**选择期限**: 立即
**部署时间**: 当天或次日

---

## ✅ 快速决策流程

### Step 1: 评估需求（5分钟）

问题: 156列因子是否足够回测需求？

```
回答 YES → 执行方案A（推荐）
回答 NO  → 执行方案B（可选）
```

### Step 2: 执行方案（根据选择）

---

## 🟢 方案A执行流程（推荐）

**时间**: < 5分钟
**风险**: 低
**操作**: 零代码修改

### 步骤1: 文档确认

```bash
# 确认事项清单
- [ ] 156列因子已通过服务器验证
- [ ] 性能指标优秀（6.7秒）
- [ ] 层级分布合理（55+19+82）
- [ ] 代码无Bug，架构正确
```

### 步骤2: 标记版本

```bash
cd /c/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/

# 编辑 factor_config.json metadata部分
# 更改版本号
"version": "1.0.0-minimal"

# 添加注释
"version_note": "最小化配置集 - 156列因子，已验证可部署"
```

### 步骤3: 提交代码

```bash
git add factor_config.json
git commit -m "部署v1.0.0-minimal：156列因子配置（推荐方案A）"
git push origin main
```

### 步骤4: 部署到生产

```bash
# 上传到服务器
scp factor_config.json fg00-server:/path/to/production/

# 或使用部署脚本
./deploy.sh --version 1.0.0-minimal
```

### 完成！✅

生产环境部署完成，可开始回测验证。

---

## 🟡 方案B执行流程（可选）

**时间**: < 1小时
**风险**: 低
**操作**: 配置文件修改

### 步骤1: 备份原始配置

```bash
cd /c/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/

# 备份配置文件
cp factor_config.json factor_config.json.bak.v1.0.0
```

### 步骤2: 修改Layer1参数

编辑 `factor_config.json`，找到 `layer1_base_factors` -> `factors` 部分：

**修改项1：RSI周期扩展**
```json
// 原始配置
"RSI": {
  "params": {"periods": [6, 12, 14, 21, 28]}
}

// 修改为
"RSI": {
  "params": {"periods": [6, 12, 14, 21, 24, 28, 35]}
}
```

**修改项2：EMA周期扩展**
```json
// 原始配置
"EMA": {
  "params": {"periods": [5, 10, 20, 60, 120]}
}

// 修改为
"EMA": {
  "params": {"periods": [5, 10, 20, 30, 50, 60, 120, 200]}
}
```

**修改项3：SMA周期扩展**
```json
// 原始配置
"SMA": {
  "params": {"periods": [5, 10, 20, 60, 120]}
}

// 修改为
"SMA": {
  "params": {"periods": [5, 10, 20, 30, 50, 60, 120, 200]}
}
```

**修改项4：CCI周期扩展**
```json
// 原始配置
"CCI": {
  "params": {"periods": [14, 20]}
}

// 修改为
"CCI": {
  "params": {"periods": [14, 20, 28, 50]}
}
```

**修改项5：ATR周期扩展**
```json
// 原始配置
"ATR": {
  "params": {"periods": [14, 28]}
}

// 修改为
"ATR": {
  "params": {"periods": [7, 14, 21, 28]}
}
```

**修改项6：AROON周期扩展**
```json
// 原始配置
"AROON": {
  "params": {"periods": [25]}
}

// 修改为
"AROON": {
  "params": {"periods": [14, 25, 50]}
}
```

### 步骤3: 修改Layer2配置

在 `layer2_composite_factors` -> `factors` 添加以下新因子：

```json
// 添加EMA金叉死叉信号组（6个因子）
"EMA_GOLDEN_CROSS_5_10": {
  "type": "signal",
  "module": "indicators_derived",
  "function": "detect_cross_above",
  "depends_on": {"layer1": ["EMA"]},
  "params": {"signal_pairs": [{"fast": "ema_5", "slow": "ema_10"}]},
  "inputs": ["ema_5", "ema_10"],
  "outputs_per_pair": 1,
  "output_template": ["ema_golden_cross_5_10"],
  "description": "EMA(5)金叉EMA(10)"
},
"EMA_DEATH_CROSS_5_10": {
  "type": "signal",
  "module": "indicators_derived",
  "function": "detect_cross_below",
  "depends_on": {"layer1": ["EMA"]},
  "params": {"signal_pairs": [{"fast": "ema_5", "slow": "ema_10"}]},
  "inputs": ["ema_5", "ema_10"],
  "outputs_per_pair": 1,
  "output_template": ["ema_death_cross_5_10"],
  "description": "EMA(5)死叉EMA(10)"
},
// ... 类似添加其他组合（EMA_10_20, EMA_20_60, SMA_5_10, SMA_10_20, SMA_20_60）

// 添加CCI高位事件扩展（3列）
"CCI_HIGH_LEVEL_20": {
  "type": "derived",
  "module": "indicators_derived",
  "function": "cci_high_cross_events",
  "depends_on": {"layer1": ["CCI"]},
  "params": {"configs": [{"cci_period": 20, "lookback": 6}]},
  "inputs": ["cci_20"],
  "outputs_per_config": 3,
  "output_template": ["cci_high_level_20", "cci_cross_100_recent_20", "cci_cross_neg100_recent_20"],
  "description": "CCI(20)高位检测"
},

// 添加WILLR超买超卖检测（3列）
"WILLR_EXTREMUM": {
  "type": "derived",
  "module": "indicators_derived",
  "function": "willr_extremum_detector",
  "depends_on": {"layer1": ["WILLR"]},
  "params": {"configs": [{"threshold_low": -80, "threshold_high": -20}]},
  "inputs": ["willr_14"],
  "outputs_per_config": 3,
  "output_template": ["willr_oversold_signal", "willr_overbought_signal", "willr_composite"],
  "description": "威廉指标超买超卖事件检测"
}
```

### 步骤4: 更新metadata

编辑 `factor_config.json` metadata部分：

```json
"metadata": {
  "version": "1.1.0-extended",
  "version_note": "扩展配置集 - 204列因子",
  "total_factors": {
    "layer1": 85,      // 从55改为85
    "layer2": 37,      // 从19改为37
    "layer3": 82,      // 保持不变
    "total": 204       // 从156改为204
  }
}
```

### 步骤5: 运行测试验证

```bash
cd /c/Users/Administrator/.claude/skills/cta-quant/5-templates/numba-256cores/

# 运行单周期因子计算测试
python -c "
from factors_3layer_main import calculate_all_factors_3layer
import pandas as pd
import numpy as np

# 生成测试数据（50000条）
np.random.seed(42)
df = pd.DataFrame({
    'open': np.random.randn(50000).cumsum() + 100,
    'high': np.random.randn(50000).cumsum() + 101,
    'low': np.random.randn(50000).cumsum() + 99,
    'close': np.random.randn(50000).cumsum() + 100,
    'volume': np.random.randint(1000, 10000, 50000)
})

# 执行计算
result = calculate_all_factors_3layer(df, n_jobs=256, multiperiod=False)

# 验证结果
print(f'✅ 计算完成')
print(f'   行数: {result.shape[0]}')
print(f'   列数: {result.shape[1]}')
print(f'   预期: 204列')
print(f'   状态: {\"✅ 通过\" if result.shape[1] == 204 else \"❌ 失败\"}')"

# 预期输出:
# ✅ 计算完成
#    行数: 50000
#    列数: 204
#    预期: 204列
#    状态: ✅ 通过
```

### 步骤6: 检查性能

```bash
# 查看计算时间是否在8.5秒左右
# 如果远超过，可能需要调整配置

# 检查是否有异常值
python -c "
import pandas as pd
result = pd.read_csv('factor_result.csv')  # 或从内存读取
print(f'NaN值数量: {result.isna().sum().sum()}')
print(f'Inf值数量: {np.isinf(result).sum().sum()}')
"
```

### 步骤7: 提交代码

```bash
git add factor_config.json
git commit -m "扩展配置到204列因子（方案B）"
git push origin main
```

### 步骤8: 部署到生产

```bash
scp factor_config.json fg00-server:/path/to/production/
./deploy.sh --version 1.1.0-extended
```

### 完成！✅

生产环境部署完成，204列因子配置已激活。

---

## 🔄 部署回滚方案

如果需要回到方案A（156列）：

```bash
# 恢复备份
cp factor_config.json.bak.v1.0.0 factor_config.json

# 提交变更
git add factor_config.json
git commit -m "回滚到v1.0.0-minimal（156列）"
git push origin main

# 重新部署
scp factor_config.json fg00-server:/path/to/production/
./deploy.sh --version 1.0.0-minimal
```

---

## ✅ 部署检查清单

### 部署前检查

方案A:
- [ ] 确认156列足够
- [ ] 查看历史回测数据
- [ ] 无代码修改
- [ ] 备份当前配置

方案B:
- [ ] 修改Layer1参数（6个指标）
- [ ] 修改Layer2信号对（12个）
- [ ] 更新metadata版本号
- [ ] 运行测试验证
- [ ] 检查计算性能（应为8.5秒左右）
- [ ] 备份原始配置

### 部署中检查

- [ ] 代码审核通过
- [ ] 测试环境验证
- [ ] 性能基准测试
- [ ] 无Git冲突

### 部署后检查

- [ ] 服务器日志无错误
- [ ] 因子计算验证
- [ ] 性能指标确认
- [ ] 回测验证（可选）

---

## 📞 故障排查

### 问题：计算报错

```bash
# 检查配置文件JSON格式
python -c "import json; json.load(open('factor_config.json'))"

# 检查依赖是否存在
grep -r "depends_on" factor_config.json | head -10
```

### 问题：计算时间过长

```bash
# 可能原因：Layer2信号对增加过多
# 解决方案：简化配置，只添加必要的信号对
```

### 问题：NaN值过多

```bash
# 添加预热期处理
warmup_periods = 100  # 去掉前100行
```

---

## 🎯 建议顺序

### 方案A部署流程（推荐）

```
1. 确认决策（5分钟）
2. 标记版本（2分钟）
3. 提交代码（2分钟）
4. 部署上线（1分钟）
━━━━━━━━━━━━━━━━━━
总计: < 10分钟 ✅
```

### 方案B部署流程（可选）

```
1. 备份配置（2分钟）
2. 修改Layer1（10分钟）
3. 修改Layer2（20分钟）
4. 更新metadata（2分钟）
5. 运行测试（10分钟）
6. 检查性能（5分钟）
7. 提交代码（2分钟）
8. 部署上线（2分钟）
━━━━━━━━━━━━━━━━━━
总计: < 60分钟 ✅
```

---

## 📋 最后确认

```
选择的方案: ___________（A或B）

执行日期: ___________

负责人签名: ___________

确认清单:
- [ ] 配置已验证
- [ ] 测试已通过
- [ ] 代码已审核
- [ ] 备份已完成
- [ ] 上线时间已确认
```

---

**部署指南完成**: 2026-01-31
**预计部署时间**: 方案A < 10分钟，方案B < 60分钟
**推荐方案**: 🟢 方案A（保持156列，快速部署）
