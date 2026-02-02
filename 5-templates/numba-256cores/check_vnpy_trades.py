import pandas as pd

# 读取日志
df = pd.read_csv('VNPY_EVENTDRIVEN_BACKTEST_LOG.csv', encoding='utf-8-sig')

# 查看总体统计
print("总行数:", len(df))
print("信号统计:")
print(df['signal'].value_counts())
print("\n仓位统计:")
print(df['position'].value_counts())

# 查看交易记录
trades = df[df['pnl'] != 0]
print(f"\n总交易次数: {len(trades)}")
print("\n前10笔交易:")
print(trades.head(10)[['datetime', 'signal', 'position', 'entry_price', 'price', 'equity', 'commission', 'pnl']])

# 查看最终结果
print("\n最终净值:", df['equity'].iloc[-1])
print("总盈亏:", trades['pnl'].sum())
print("总手续费:", df['commission'].sum())
