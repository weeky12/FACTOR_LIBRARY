# VnPy 策略模板集合

**版本：v1.0**
**日期：2026-01-31**
**作者：CTA-Quant**

---

## 📋 模板文件索引

| 文件名 | 用途 | 推荐场景 |
|--------|------|----------|
| **vnpy_strategy_template.py** | 通用CTA策略模板 | 传统技术指标策略 |
| **vnpy_xgboost_fixed_holding_template.py** ⭐ | XGBoost专用模板 | **机器学习策略部署** |
| **vnpy_strategy_template_guide.md** | 使用指南 | 开发参考文档 |
| **README.md** | 本文档 | 快速导航 |

---

## 🚀 快速开始

### 场景1：部署XGBoost模型（推荐）

**1. 使用专用模板**
```python
# 文件：vnpy_xgboost_fixed_holding_template.py
from vnpy_xgboost_fixed_holding_template import XGBoostFixedHoldingStrategy
```

**2. 修改因子计算**
- 打开 `vnpy_xgboost_fixed_holding_template.py`
- 找到 `calculate_factors()` 方法（第168-236行）
- 修改为您训练时使用的因子（必须完全一致！）

**3. 配置参数**
```python
setting = {
    "holding_period": 10,  # 与训练脚本的 forward_window 一致
    "model_path": "D:/models/FG00_XGBoost_20260131.pkl",
    "signal_threshold_long": 0.60,
    "signal_threshold_short": 0.40,
    "fixed_size": 1
}
```

**4. 在VnPy中加载策略并启动**

---

### 场景2：开发传统技术指标策略

**1. 使用通用模板**
```python
# 文件：vnpy_strategy_template.py
from vnpy_strategy_template import SimpleCtaTemplate
```

**2. 自定义信号逻辑**
- 修改 `calculate_indicators()` 添加指标
- 修改 `generate_signals()` 实现信号逻辑
- 参考 `vnpy_strategy_template_guide.md` 的示例

**3. 配置参数并运行**

---

## 📚 核心概念

### 1. 训练与实盘匹配的重要性

**问题根源**：
- 训练时：固定持仓期（如10 bar）
- VnPy策略：反向信号出场（变动持仓期）
- 结果：训练盈利 → 实盘亏损 ❌

**解决方案**：
- 使用 `vnpy_xgboost_fixed_holding_template.py` ✅
- 持仓期与训练脚本的 `forward_window` 一致
- 因子计算与训练完全一致

### 2. 三大匹配要素

| 要素 | 训练侧 | VnPy策略侧 | 状态 |
|------|--------|-----------|------|
| **出场逻辑** | 固定10 bar | 固定10 bar（holding_period=10） | ✅ 一致 |
| **入场价格** | open[i+1] | 限价单成交 ≈ open[i+1] | ✅ 一致 |
| **基础因子** | 245个/周期 | 必须完全相同 | ⚠️ 需验证 |
| **应用周期** | 1m/5m/15m | 必须同时处理 | ⚠️ 需验证 |
| **总特征数** | 735个(245×3) | 必须完全匹配 | ⚠️ 需验证 |

### 3. 常见错误

| 错误 | 影响 | 修复方法 |
|------|------|----------|
| 使用反向信号出场 | 盈利变亏损 | 改用固定持仓期模板 |
| 因子计算不一致 | 模型预测错误 | 对照factors_numba_parallel.py修改 |
| 因子顺序不同 | 模型预测错误 | 严格按训练顺序排列 |
| holding_period ≠ forward_window | 策略失效 | 参数必须一致 |
| 只使用1m周期 | 特征数量不匹配(245 vs 735) | 实现1m/5m/15m多周期数据管理 |
| 因子数量错误 | 模型无法预测 | 确保实现245个基础因子×3周期=735个 |

---

## 📂 相关文件引用

### 参考策略（用户策略）
```
C:\Users\Administrator\strategies\fg00_14a.py
C:\Users\Administrator\strategies\fg00_skill_strategy_final.py
```

### 训练脚本
```
本地：C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores\train_fg00_NUMBA_256.py
服务器：/home/mingrui/cta-skill/cta-quant/5-templates/numba-256cores/train_fg00_NUMBA_256.py
```

### 配置文件
```
VnPy安装路径示例：C:\veighna_studio\
策略部署目录示例：C:\Users\Administrator\strategies\
```

---

## 🛠️ 开发流程

### XGBoost策略部署流程

```
1. 训练模型
   ├─ 使用 train_fg00_NUMBA_256.py
   ├─ 设置 forward_window=10（持仓期）
   ├─ 记录因子列表和计算公式
   └─ 保存模型文件（pickle格式）

2. 修改模板
   ├─ 复制 vnpy_xgboost_fixed_holding_template.py
   ├─ 修改 calculate_factors() 匹配训练因子
   ├─ 确认 holding_period = forward_window
   └─ 配置 model_path

3. 回测验证
   ├─ VnPy回测引擎运行
   ├─ 对比训练期望收益
   ├─ 检查持仓期是否固定
   └─ 验证因子计算正确性

4. 模拟盘测试
   ├─ 小仓位运行
   ├─ 监控实际执行
   └─ 观察收益是否符合预期

5. 实盘部署
   ├─ 确认回测/模拟盘一致性
   ├─ 最小手数启动
   └─ 持续监控
```

---

## 📖 文档导航

- **快速上手**：阅读 `vnpy_strategy_template_guide.md` 的"快速开始"部分
- **模块说明**：阅读 `vnpy_strategy_template_guide.md` 的"模块说明"部分
- **自定义开发**：参考 `vnpy_strategy_template_guide.md` 的"自定义开发"部分
- **调试技巧**：参考 `vnpy_strategy_template_guide.md` 的"调试技巧"部分
- **常见问题**：查看 `vnpy_strategy_template_guide.md` 的FAQ部分

---

## ⚠️ 重要提醒

### XGBoost用户必读

1. **必须使用固定持仓期模板**
   - 文件：`vnpy_xgboost_fixed_holding_template.py`
   - 不要使用通用模板（会导致出场逻辑不匹配）

2. **三大一致性检查**
   ```
   ✅ holding_period = forward_window（训练脚本）
   ✅ 因子计算公式完全一致
   ✅ 因子顺序完全一致
   ```

3. **部署前验证**
   - VnPy回测收益应接近训练预期（误差<10%）
   - 检查日志确认持仓期固定
   - 对比因子值分布

4. **模型文件格式**
   ```python
   # pickle保存的字典
   {
       'model': xgboost_model_object,
       'feature_cols': ['factor1', 'factor2', ...]  # 可选
   }
   ```

---

## 🔗 技术支持

- 训练诊断报告：参考项目根目录的诊断文档
- 向量化优化：参考 `train_fg00_NUMBA_256.py` 的标签生成函数
- VnPy官方文档：https://www.vnpy.com/docs/

---

## 📊 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v1.0 | 2026-01-31 | 初始版本，包含通用模板和XGBoost专用模板 |

---

**祝您交易顺利！** 🚀
