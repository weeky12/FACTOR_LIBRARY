"""查询数据库中可用的合约及数据量"""

import pymysql

conn = pymysql.connect(
    host='localhost',
    port=3306,
    user='root',
    password='open_pwd',
    database='vnpy'
)

cursor = conn.cursor()

# 查询所有合约及数据量
cursor.execute("""
    SELECT symbol, COUNT(*) as cnt
    FROM dbbardata
    GROUP BY symbol
    ORDER BY cnt DESC
    LIMIT 20
""")

results = cursor.fetchall()

print('可用合约及数据量：')
print('=' * 80)
print(f'{"合约":<15} {"数据量":>12}  {"起始日期":<20}  {"结束日期":<20}')
print('=' * 80)

for symbol, cnt in results:
    cursor.execute(f"""
        SELECT MIN(datetime), MAX(datetime)
        FROM dbbardata
        WHERE symbol='{symbol}'
    """)
    date_range = cursor.fetchone()
    start_date = str(date_range[0]) if date_range[0] else 'N/A'
    end_date = str(date_range[1]) if date_range[1] else 'N/A'

    print(f'{symbol:<15} {cnt:>12,}  {start_date:<20}  {end_date:<20}')

# 查询是否有股指期货数据
print('\n' + '=' * 80)
print('股指期货合约检查：')
print('=' * 80)

for prefix in ['IF', 'IH', 'IC', 'IM']:
    cursor.execute(f"""
        SELECT symbol, COUNT(*)
        FROM dbbardata
        WHERE symbol LIKE '{prefix}%'
        GROUP BY symbol
    """)
    if_results = cursor.fetchall()
    if if_results:
        for symbol, cnt in if_results:
            print(f'{symbol:<15} {cnt:>12,}条')
    else:
        print(f'{prefix}*        无数据')

conn.close()
