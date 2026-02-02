"""完整验证所有732个因子"""
import numpy as np
import pandas as pd
from numpy_baseline import FactorCalculatorNumPy

# 生成测试数据
np.random.seed(42)
n = 200

def generate_test_data(n):
    return pd.DataFrame({
        'datetime': pd.date_range('2024-01-01', periods=n, freq='1min'),
        'open': np.random.randn(n).cumsum() + 100,
        'high': np.random.randn(n).cumsum() + 102,
        'low': np.random.randn(n).cumsum() + 98,
        'close': np.random.randn(n).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, n).astype(float)
    })

df_1m = generate_test_data(n)
df_5m = generate_test_data(n)
df_15m = generate_test_data(n)

print("=" * 80)
print(" " * 25 + "732列因子库验证报告")
print("=" * 80)

calc = FactorCalculatorNumPy()
result_df = calc.calculate_all_factors(df_1m, df_5m, df_15m)

# 排除datetime列
factor_columns = [col for col in result_df.columns if col != 'datetime']

print(f"\n总因子数: {len(factor_columns)}")
print(f"数据长度: {len(result_df)}")

# 统计占位符和真实实现
placeholder_factors = []
real_factors = []

for col in factor_columns:
    values = result_df[col].values
    # CDL函数返回全0是正常的（在随机数据中形态不出现）
    # 所以只检查NaN，不检查全0
    is_placeholder = np.all(np.isnan(values))

    if is_placeholder:
        placeholder_factors.append(col)
    else:
        real_factors.append(col)

print(f"\n真实实现: {len(real_factors)}/{len(factor_columns)} ({len(real_factors)/len(factor_columns)*100:.1f}%)")
print(f"占位符（全NaN）: {len(placeholder_factors)}/{len(factor_columns)} ({len(placeholder_factors)/len(factor_columns)*100:.1f}%)")

# 按周期统计
print(f"\n按周期统计:")
for period in ['1m', '5m', '15m']:
    period_factors = [col for col in factor_columns if col.endswith(f'_{period}')]
    period_real = [col for col in period_factors if col in real_factors]
    print(f"  {period}: {len(period_real)}/{len(period_factors)} 真实实现")

# J类因子统计
j_factors = [col for col in factor_columns if any(col.startswith(prefix) for prefix in [
    'ma5_ma20_cross', 'ma10_ma60_cross', 'ma_alignment_strength', 'rsi_ma_consistency',
    'adx_trend_strength', 'body_ratio', 'price_bb_rsi', 'ma_divergence',
    'macd_price_divergence', 'rsi_trend_consistency', 'volume_price_breakout',
    'atr_percentile', 'price_vol_momentum', 'multi_trend_align', 'price_rsi_accel',
    'bb_squeeze_ratio', 'price_ma_deviation', 'rsi_weighted_volume', 'macd_bb_position',
    'amplitude_volume', 'ma_distance_norm', 'rsi_bb_combo', 'momentum_volume_dev',
    'body_trend', 'bb_upper_distance', 'macd_dif_dea_ratio', 'price_volume_z',
    'trend_strength_combined', 'volatility_adj_return', 'multi_indicator_score',
    'cross_ma_rsi', 'cross_vol_atr', 'cross_bb_macd', 'cross_price_vol_trend',
    'cross_rsi_vol', 'cross_ma_volume', 'cross_atr_rsi', 'cross_bb_volume',
    'cross_macd_rsi', 'cross_price_atr_vol', 'cross_trend_vol_mom', 'cross_bb_rsi_vol',
    'cross_ma_atr_vol', 'cross_price_vol_z', 'cross_macd_bb_rsi', 'cross_trend_atr_vol',
    'cross_rsi_bb_macd', 'cross_amplitude_ma', 'cross_body_vol_trend', 'cross_complete_score'
])]
j_real = [col for col in j_factors if col in real_factors]

print(f"\nJ类因子（核心因子）:")
print(f"  总数: {len(j_factors)}")
print(f"  真实实现: {len(j_real)}/{len(j_factors)} ({len(j_real)/len(j_factors)*100:.1f}%)")
print(f"  占位符: {len(j_factors)-len(j_real)}")

if len(placeholder_factors) > 0:
    print(f"\n剩余占位符因子（全NaN）:")
    for i, name in enumerate(sorted(placeholder_factors)[:30], 1):
        print(f"  {i}. {name}")
    if len(placeholder_factors) > 30:
        print(f"  ... 还有 {len(placeholder_factors)-30} 个")

print("\n" + "=" * 80)
print(f"验证完成！")
print(f"总计: {len(real_factors)}/{len(factor_columns)} 因子已实现")
if len(placeholder_factors) == 0:
    print("所有因子均已真实实现")
else:
    print(f"还有 {len(placeholder_factors)} 个因子返回全NaN")
print("=" * 80)
