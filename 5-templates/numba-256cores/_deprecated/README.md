# 废弃脚本说明

此目录包含已废弃的脚本，仅供参考，不推荐使用。

---

## run_backtest_vectorized_detailed.py (v1)

**废弃日期**: 2026-02-02

**废弃原因**:
1. 存在逻辑bug：记录和执行不一致
2. 未使用pending signal机制
3. 手续费记录不完整
4. 交易执行时机错误

**问题详情**:

### Bug 1: 记录和执行逻辑不一致
```python
# Bug: 在当前bar记录状态，但交易在下一bar执行
for i in range(T):
    sig = signals[i]

    # 记录当前bar状态（延续上一bar）
    positions[i] = current_pos

    # 但交易在下一个bar执行
    next_open = opens[i + 1]
    # ... 交易执行
```

### Bug 2: 未使用pending signal机制
- v1在信号bar立即判断和记录
- v2使用pending signal，在下一bar执行（与VnPy一致）

### Bug 3: 手续费记录不完整
```python
# v1: 手续费在交易时扣除，但未记录到数组中
comm = entry_price * multiplier * commission_rate
equity -= comm
# 但 commissions[i] = 0.0  # 未记录！
```

**替代脚本**: `run_backtest_vectorized_detailed_v2.py`

**v2的改进**:
- 使用pending signal机制
- 在信号bar设置pending_signal，下一bar执行
- 完整记录每一bar的commission和pnl
- 与VnPy逻辑完全一致

**对比验证**:
```bash
# 使用v2运行回测
python run_backtest_vectorized_detailed_v2.py

# 使用VnPy验证
python run_backtest_vnpy_eventdriven_detailed.py

# 对比结果
python compare_vnpy_vs_vectorized.py
```

---

## factor_vnpy_eventdriven_old.py

**废弃日期**: 2026-02-02

**废弃原因**:
- 旧版本的VnPy事件驱动因子计算
- 已被 `factor_vnpy_eventdriven_v2.py` 替代
- 性能和准确性不如v2

**替代脚本**: `factor_vnpy_eventdriven_v2.py`

---

## factors_numba_parallel_v1_backup.py

**废弃日期**: 2026-01-31

**废弃原因**:
- v1版本的备份文件
- 已被新版本替代

**替代脚本**: `factors_numba_parallel.py`

---

## 注意事项

1. **不要使用废弃脚本**
   - 这些脚本存在已知问题
   - 结果可能不准确
   - 请使用推荐的替代脚本

2. **如需参考**
   - 可以查看代码了解历史实现
   - 但不要在生产环境使用

3. **定期清理**
   - 废弃脚本保留时间：3个月
   - 超过3个月后可考虑删除
   - 重要历史版本保留在git中

---

**维护者**: Claude Code
**最后更新**: 2026-02-02
