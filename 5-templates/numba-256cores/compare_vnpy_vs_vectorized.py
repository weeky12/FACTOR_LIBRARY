"""
对比VnPy事件驱动回测 vs 向量化回测结果
"""

import pandas as pd

# 读取两个日志
vnpy = pd.read_csv('VNPY_EVENTDRIVEN_BACKTEST_LOG.csv', encoding='utf-8-sig')
vec = pd.read_csv('VECTORIZED_BACKTEST_LOG.csv', encoding='utf-8-sig')

print("=" * 80)
print("VnPy事件驱动回测 vs 向量化回测对比")
print("=" * 80)
print()

# VnPy结果
vnpy_trades = vnpy[vnpy['pnl'] != 0]
print("VnPy事件驱动回测结果:")
print(f"  最终净值: {vnpy['equity'].iloc[-1]:.2f}")
print(f"  总盈亏: {vnpy_trades['pnl'].sum():.2f}")
print(f"  总手续费: {vnpy['commission'].sum():.2f}")
print(f"  交易次数: {len(vnpy_trades)}")
print(f"  总bar数: {len(vnpy)}")
print()

# 向量化结果
vec_trades = vec[vec['pnl'] != 0]
print("向量化回测结果:")
print(f"  最终净值: {vec['equity'].iloc[-1]:.2f}")
print(f"  总盈亏: {vec_trades['pnl'].sum():.2f}")
print(f"  总手续费: {vec['commission'].sum():.2f}")
print(f"  交易次数: {len(vec_trades)}")
print(f"  总bar数: {len(vec)}")
print()

# 计算差异
print("=" * 80)
print("差异分析")
print("=" * 80)
equity_diff = vnpy['equity'].iloc[-1] - vec['equity'].iloc[-1]
pnl_diff = vnpy_trades['pnl'].sum() - vec_trades['pnl'].sum()
commission_diff = vnpy['commission'].sum() - vec['commission'].sum()
trade_diff = len(vnpy_trades) - len(vec_trades)

print(f"最终净值差异: {equity_diff:.2f}")
print(f"总盈亏差异: {pnl_diff:.2f}")
print(f"总手续费差异: {commission_diff:.2f}")
print(f"交易次数差异: {trade_diff}")
print()

if abs(equity_diff) < 0.01 and abs(pnl_diff) < 0.01 and abs(commission_diff) < 0.01 and trade_diff == 0:
    print("结论: 两种回测方法结果完全一致！")
else:
    print("结论: 两种回测方法存在差异，需要进一步分析。")
print()

# 逐bar对比（前100个有交易的bar）
print("=" * 80)
print("逐bar对比（前10笔交易）")
print("=" * 80)
print()

merge = pd.merge(
    vnpy_trades.head(10)[['datetime', 'signal', 'position', 'entry_price', 'pnl', 'equity']],
    vec_trades.head(10)[['datetime', 'signal', 'position', 'entry_price', 'pnl', 'equity']],
    on='datetime',
    suffixes=('_vnpy', '_vec')
)

for idx, row in merge.iterrows():
    print(f"交易时间: {row['datetime']}")
    print(f"  VnPy    - 信号:{row['signal_vnpy']:2d} 仓位:{row['position_vnpy']:2d} 入场价:{row['entry_price_vnpy']:8.2f} 盈亏:{row['pnl_vnpy']:8.2f} 净值:{row['equity_vnpy']:10.2f}")
    print(f"  向量化  - 信号:{row['signal_vec']:2d} 仓位:{row['position_vec']:2d} 入场价:{row['entry_price_vec']:8.2f} 盈亏:{row['pnl_vec']:8.2f} 净值:{row['equity_vec']:10.2f}")
    print()
