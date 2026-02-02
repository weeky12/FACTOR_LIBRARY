# 常见问题（FAQ）

本文档汇总CTA量化交易开发中的常见问题和解决方案。

---

## 环境配置问题

### Q1: 如何自动检测数据库密码？

**A**: 使用以下代码模板：

```python
import platform

def get_db_password():
    return '123456' if platform.system() == 'Windows' else 'open_pwd'
```

详见：`../2-core-rules/database_config.md`

---

### Q2: 向量化数据初始化必须在服务器执行吗？

**A**: 是的，必须在服务器执行。

**原因**:
- 本地内存不足（16-32GB）
- 向量化数据需要100GB+内存
- 服务器配置：256核CPU + 384GB内存（详见 `../2-core-rules/server_config.md`）

详见：`../4-guides/multi-timeframe/01-concept.md`

---

## 策略开发问题

### Q3: VnPy策略可以使用JSON信号文件吗？

**A**: 不可以，严格禁止。

**原因**:
- 实盘交易需要实时计算信号
- JSON文件是静态的，无法适应市场变化

**正确做法**: 在on_bar中实时计算因子和信号

详见：`../2-core-rules/vnpy_strategy_rules.md`

---

### Q4: 向量化回测可以使用GPU加速吗？

**A**: 策略回测禁止使用GPU，只能用CPU（Numba JIT）。


详见：`../2-core-rules/vectorized_backtest_standard.md`

---

### Q4.1: 多进程遗传算法优化时CPU利用率很低怎么办？

**A**: 详见 `SKILL_UPDATE_CPU256.md`（已自动加载）

**简要方案**:
1. `@njit(nogil=True)` - 释放GIL
2. Pool在`__init__`创建 - 避免重复创建进程
3. SharedMemory - 零拷贝传递

**性能提升**: CPU 30%→100% | 8,000-12,000个体/秒 | 10-30倍加速

**完整解决方案**: 参考 `SKILL_UPDATE_CPU256.md` 第3章（包含完整代码模板、检查清单、性能监控）

---

### Q4.2: 如何验证CPU优化是否生效？

**A**: 详见 `SKILL_UPDATE_CPU256.md` 第3.4节"性能监控"

**快速检查**:
- CPU使用率应该80-100%（htop查看）
- 评估速度应该8000-12000个体/秒（查看日志输出）
- 进程数应该200+（`ps aux | grep python | wc -l`）

**完整监控方法**: 参考 `SKILL_UPDATE_CPU256.md` 第3.4节（包含详细监控命令和性能基准）

---

## 文件组织问题

### Q5: 代码文件应该放在哪里？

**A**: 

| 文件类型 | 存放位置 |
|---------|---------|
| 实验性代码 | `temp/` |
| 正式策略 | `strategies/` |
| 配置文件 | `configs/` |
| 标准脚本 | `scripts/` (仅backtest.py, optimize.py) |

**默认原则**: 如果不确定，就放 `temp/`

详见：`../2-core-rules/project_structure.md`

---

## 回测验证问题

### Q6: 如何确保VnPy回测与向量化回测结果一致？

**A**:

1. 使用相同的时序规则：信号在bar[i] → 入场在bar[i+1] open价
2. 使用pending_signal机制避免前视偏差
3. 使用相同的出场逻辑（反向信号出场）
4. 对比关键指标（总收益、交易次数、胜率）

**出场策略详细规则**: 参考 `../2-core-rules/backtest_exit_strategy.md`

详见：`../3-workflows/vectorized_to_vnpy.md`

---

## 性能优化问题

### Q7: 如何加速向量化回测？

**A**:

1. 使用Numba JIT装饰器
2. 避免逐bar循环，只循环信号点
3. 向量化计算因子（NumPy）
4. 使用256核并行（joblib n_jobs=256）

详见：`../4-guides/vectorized-backtest/05-best-practices.md`

---

## 因子计算问题

### Q8: 因子计算报错"配置文件不存在"怎么办？

**A**: 这是因为从非模块目录运行脚本时，ConfigManager无法自动找到配置文件。

**错误示例**:
```
FileNotFoundError: 配置文件不存在: /home/mingrui/factor_config.json
```

**解决方案**（任选一种）:

1. **切换到模块目录后运行**（推荐）:
```python
import os
os.chdir('/home/mingrui/research/cta-quant/5-templates/numba-256cores')
```

2. **设置环境变量**:
```bash
export CTA_QUANT_CONFIG_PATH=/home/mingrui/research/cta-quant/5-templates/numba-256cores/factor_config.json
```

3. **显式传入配置路径**:
```python
from config_manager import ConfigManager
config = ConfigManager.get_instance()
config.load('/path/to/factor_config.json')
```

**配置查找顺序**（优先级从高到低）:
1. 用户显式指定的路径
2. 环境变量 `CTA_QUANT_CONFIG_PATH`
3. 模块目录 `factor_config.json`
4. 当前目录 `factor_config.json`

详见：`../5-templates/numba-256cores/config_manager.py`

---

### Q9: 服务器SSH执行Python脚本时SQL报错怎么办？

**A**: 这是因为SSH命令中的反引号被shell解释为命令替换。

**错误示例**:
```
syntax error near '\\='1m'
```

**解决方案**:

1. **使用SCP上传脚本后执行**（推荐）:
```bash
scp script.py fg00-server:/tmp/
ssh fg00-server "python3 /tmp/script.py"
```

2. **避免在SSH命令中使用内联Python代码**

3. **如果必须使用反引号，用双引号包裹整个SQL**:
```python
pd.read_sql("""
    SELECT * FROM dbbardata WHERE `interval`='1m'
""", engine)
```

---

## 更多问题

如果您的问题未在此列出，请：

1. 查阅相应的核心规则文档（`2-core-rules/`）
2. 查看操作指南（`4-guides/`）的详细说明
3. 参考性能基准（`../5-references/performance_benchmarks.md`）

---

**最后更新**: 2026-01-31
