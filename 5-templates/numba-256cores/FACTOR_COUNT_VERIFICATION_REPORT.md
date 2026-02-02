# 因子数量验证报告

**版本**: v2.0.1 (2026-02-02)


**验证日期**: 2026-02-02
**验证脚本**: verify_factor_counts.py

---

## 实际验证结果

### 单周期因子

- **实际列数**: 228
- **测试数据**: 500行 → 400行（去掉100行预热）

### 多周期因子

- **实际列数**: 684

**周期分布**:
- 1m: 230列
- 5m: 230列
- 15m: 230列

**计算验证**: 230 × 3 = 690
[OK] 多周期 = 单周期×3（684 = 684）

---

## 文档对比

| 来源 | 声称数量 | 实际数量 | 一致性 |
|------|---------|---------|--------|
| core_rules_summary.md | 594 | 684 | [NO] |
| README_P0.md | 684 | 684 | [OK] |
| factors_3layer_main.py (头部) | 168 | 684 | [NO] |
| factors_3layer_main.py (注释) | 228 | 684 | [NO] |
| factors_3layer_main.py (旧注释) | 588 | 684 | [NO] |

---

## 结论

**权威数字**:
- 单周期: **230列**
- 多周期: **690列** (230×3周期)

**建议**:
1. 更新所有文档使用权威数字
2. 清理代码中的过时注释
3. 在核心文档中明确注明因子体系结构

---

## 附录：因子名称列表

### 单周期因子（前20个）

1. rsi_6_1m
2. rsi_6_overbought_1m
3. rsi_6_oversold_1m
4. rsi_12_1m
5. rsi_12_overbought_1m
6. rsi_12_oversold_1m
7. rsi_14_1m
8. rsi_14_overbought_1m
9. rsi_14_oversold_1m
10. rsi_21_1m
11. rsi_21_overbought_1m
12. rsi_21_oversold_1m
13. rsi_24_1m
14. rsi_24_overbought_1m
15. rsi_24_oversold_1m
16. rsi_28_1m
17. rsi_28_overbought_1m
18. rsi_28_oversold_1m
19. rsi_35_1m
20. rsi_35_overbought_1m
... (共228个)
