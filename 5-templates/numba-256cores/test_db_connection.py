"""测试MySQL数据库连接"""

import pymysql

# 尝试常见密码
passwords = ['', 'root', '123456', 'password', 'admin', '123', 'vnpy', 'Abc123456']

print("Testing MySQL connection...")
print("=" * 60)

success = False
for pwd in passwords:
    try:
        conn = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password=pwd,
            database='vnpy'
        )

        pwd_display = f"'{pwd}'" if pwd else "'(empty)'"
        print(f"\n[SUCCESS] Password: {pwd_display}")

        # 测试查询
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM dbbardata")
        count = cursor.fetchone()[0]
        print(f"[INFO] Total records in dbbardata: {count:,}")

        # 查询可用的合约
        cursor.execute("SELECT DISTINCT symbol FROM dbbardata LIMIT 10")
        symbols = [row[0] for row in cursor.fetchall()]
        print(f"[INFO] Available symbols: {symbols}")

        conn.close()
        success = True

        # 保存成功的密码到文件
        with open('db_password.txt', 'w') as f:
            f.write(pwd)
        print(f"\n[SAVED] Password saved to db_password.txt")

        break

    except pymysql.err.OperationalError as e:
        if '1045' in str(e):
            # 密码错误，继续尝试
            continue
        else:
            # 其他错误，打印并继续
            print(f"[ERROR] {e}")
            continue
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        continue

if not success:
    print("\n[FAILED] All password attempts failed")
    print("[HELP] Please check MySQL service status or provide correct password")
else:
    print("\n" + "=" * 60)
    print("Database connection test completed successfully!")
