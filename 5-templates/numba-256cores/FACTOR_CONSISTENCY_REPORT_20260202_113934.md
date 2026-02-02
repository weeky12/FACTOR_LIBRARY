# 因子计算一致性验证报告

**生成时间**: 2026-02-02 11:39:34

---

## 数据信息

- 向量化数据: FACTOR_VECTORIZED_BATCH_20260202_111001.csv
- 事件驱动数据: FACTOR_VNPY_EVENTDRIVEN_20260202_113915.csv
- 对比记录数: 43,010

## 一致性结果

- 因子数量: 20
- 平均绝对差异: 0.0000000000
- 最大绝对差异: 0.0000000000
- 完美一致因子: 20/20

✅ **结论**: 向量化批量计算与VnPy事件驱动计算**完全一致**!

## 详细差异表

| factor                   |   mean_abs_diff |   max_abs_diff |   rmse |   rel_error |   vec_nan_count |   event_nan_count | nan_match   |
|:-------------------------|----------------:|---------------:|-------:|------------:|----------------:|------------------:|:------------|
| rsi_6_oversold_1m        |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| rsi_24_overbought_1m     |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| rsi_28_overbought_1m     |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| bband_middle_20_1m       |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| bband_pctb_20_1m         |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| stoch_k_9_1m             |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| willr_14_1m              |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| obv_1m                   |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| aroon_osc_25_1m          |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| adosc_3_10_1m            |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| kdj_j_9_1m               |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| sar_golden_cross_1m      |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| j4_1m                    |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| rsi_21_overbought_5m     |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| plus_di_14_5m            |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| k5_5m                    |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| cci_high_level_14_15m    |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| cci_high_level_20_15m    |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| ema_death_cross_5_10_15m |               0 |              0 |      0 |           0 |               0 |                 0 | True        |
| k24_15m                  |               0 |              0 |      0 |           0 |               0 |                 0 | True        |

---

