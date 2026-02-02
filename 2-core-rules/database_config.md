# MySQL数据库配置规则

## 版本: v2.0
## 创建日期: 2026-01-16
## 更新日期: 2026-01-16 (整理重复内容)

---

## ⚠️ 核心原则 (最高优先级)

### 明确区分本地数据库和服务器数据库配置

```
本地环境: Windows本机开发/调试
服务器环境: Ubuntu服务器大规模计算/优化
```

**重要**: 两个环境的密码不同，必须根据执行环境选择正确配置！

---

## 📋 数据库配置参数

### 配置对比表

| 配置项 | 本地 (Windows) | 服务器 (Ubuntu) |
|--------|----------------|-----------------|
| **操作系统** | Windows | Linux (Ubuntu) |
| **host** | 127.0.0.1 | 127.0.0.1 |
| **port** | 3306 | 3306 |
| **user** | root | root |
| **password** | **123456** | **open_pwd** |
| **database** | vnpy | vnpy |
| **charset** | utf8mb4 | utf8mb4 |
| **用途** | 开发/调试/验证 | 大规模优化 |
| **环境** | MySQL直接安装 | Docker容器 |

### 适用场景

**本地环境 (Windows)**:
- 本地开发和调试
- VnPy策略回测验证
- 小规模参数测试
- 策略代码开发

**服务器环境 (Ubuntu Docker)**:
- 大规模遗传算法优化 (百万级参数)
- GPU加速回测
- 服务器批量任务
- 高性能计算
- 数据库运行在Docker容器中，从服务器内部访问使用 127.0.0.1:3306

---

## 🔧 环境检测与配置获取

### 推荐方法: 根据操作系统自动选择

```python
import platform
import pymysql
from sqlalchemy import create_engine

def get_db_password() -> str:
    """根据操作系统返回正确的数据库密码"""
    if platform.system() == 'Windows':
        return '123456'  # 本地密码
    else:
        return 'open_pwd'  # 服务器密码

def get_db_config() -> dict:
    """根据操作系统自动选择数据库配置"""
    system = platform.system()
    
    if system == 'Windows':
        password = '123456'  # 本地密码
    elif system == 'Linux':
        password = 'open_pwd'  # 服务器密码
    else:
        raise RuntimeError(f"不支持的操作系统: {system}")
    
    return {
        'host': '127.0.0.1',
        'port': 3306,
        'user': 'root',
        'password': password,
        'database': 'vnpy',
        'charset': 'utf8mb4'
    }

# 使用示例
config = get_db_config()
conn = pymysql.connect(**config)

# SQLAlchemy连接
password = get_db_password()
db_url = f'mysql+pymysql://root:{password}@127.0.0.1:3306/vnpy'
engine = create_engine(db_url)
```

### 备选方法1: 使用环境变量

```python
import os
import pymysql

def get_db_config():
    """从环境变量读取数据库配置"""
    # 默认为本地配置
    password = os.getenv('MYSQL_PASSWORD', '123456')
    
    return {
        'host': '127.0.0.1',
        'port': 3306,
        'user': 'root',
        'password': password,
        'database': 'vnpy',
        'charset': 'utf8mb4'
    }

# 服务器上设置环境变量
# export MYSQL_PASSWORD=open_pwd

# 本地默认使用123456
config = get_db_config()
conn = pymysql.connect(**config)
```

### 备选方法2: 配置文件方式

**本地配置文件** (`db_config_local.json`):
```json
{
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "database": "vnpy",
    "charset": "utf8mb4"
}
```

**服务器配置文件** (`db_config_server.json`):
```json
{
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "open_pwd",
    "database": "vnpy",
    "charset": "utf8mb4"
}
```

**加载配置**:
```python
import json
import pymysql
import platform

def load_db_config():
    """根据环境加载配置文件"""
    system = platform.system()
    
    if system == 'Windows':
        config_file = 'db_config_local.json'
    else:
        config_file = 'db_config_server.json'
    
    with open(config_file, 'r') as f:
        return json.load(f)

config = load_db_config()
conn = pymysql.connect(**config)
```

---

## 📝 代码模板

### 基础连接模板

```python
import platform
import pymysql
from sqlalchemy import create_engine

# 获取密码
password = get_db_password()  # 使用上面的函数

# PyMySQL连接
conn = pymysql.connect(
    host='127.0.0.1',
    port=3306,
    user='root',
    password=password,
    database='vnpy',
    charset='utf8mb4'
)

# SQLAlchemy连接
db_url = f'mysql+pymysql://root:{password}@127.0.0.1:3306/vnpy'
engine = create_engine(db_url)
```

### 数据加载函数模板

```python
import platform
import pymysql
import pandas as pd
from typing import Tuple

def get_db_password() -> str:
    """根据操作系统返回正确的数据库密码"""
    if platform.system() == 'Windows':
        return '123456'  # 本地密码
    else:
        return 'open_pwd'  # 服务器密码

def load_data_from_mysql(symbol: str, start: str, end: str) -> pd.DataFrame:
    """
    从MySQL加载1分钟K线数据
    
    自动检测环境并使用正确的数据库密码
    
    Args:
        symbol: 合约代码 (如 'FG00', 'ag00')
        start: 开始日期 '2025-01-01'
        end: 结束日期 '2025-12-31'
    
    Returns:
        包含OHLCV数据的DataFrame
    """
    # 自动检测密码
    password = get_db_password()
    
    # 连接数据库
    conn = pymysql.connect(
        host='127.0.0.1',
        port=3306,
        user='root',
        password=password,
        database='vnpy',
        charset='utf8mb4'
    )
    
    # 查询数据
    query = """
    SELECT datetime, open_price, high_price, low_price, close_price, volume
    FROM dbbardata
    WHERE symbol = %s AND `interval` = '1m'
      AND datetime >= %s AND datetime <= %s
    ORDER BY datetime
    """
    
    df = pd.read_sql(query, conn, params=(symbol, start, end))
    conn.close()
    
    return df

# 使用示例
data = load_data_from_mysql('FG00', '2025-01-01', '2025-12-31')
print(f"加载数据: {len(data)} 条")
```

---

## ⚠️ 常见错误与安全建议

### 常见错误

#### 错误1: 混用密码

```python
# ❌ 错误: 在Windows本地使用服务器密码
conn = pymysql.connect(
    host='127.0.0.1',
    password='open_pwd',  # 错误! 本地密码应该是123456
    ...
)
# 错误信息: Access denied for user 'root'@'localhost'

# ✅ 正确: 使用自动检测
password = get_db_password()
conn = pymysql.connect(
    host='127.0.0.1',
    password=password,
    ...
)
```

#### 错误2: 硬编码密码

```python
# ❌ 错误: 硬编码密码，难以维护
password = 'open_pwd'  # 在本地环境会失败

# ✅ 正确: 使用配置函数
password = get_db_password()
```

#### 错误3: 忘记区分环境

```python
# ❌ 错误: 没有考虑环境差异
engine = create_engine('mysql+pymysql://root:123456@127.0.0.1:3306/vnpy')
# 在服务器上会失败

# ✅ 正确: 动态构建连接字符串
password = get_db_password()
db_url = f'mysql+pymysql://root:{password}@127.0.0.1:3306/vnpy'
engine = create_engine(db_url)
```

### 安全建议

#### 1. 不要在代码中硬编码密码

```python
# ❌ 避免
password = '123456'

# ✅ 推荐
password = get_db_password()  # 函数自动检测
password = os.getenv('MYSQL_PASSWORD')  # 环境变量
password = config['password']  # 配置文件
```

#### 2. 配置文件不要提交到Git

```.gitignore
# 数据库配置文件
db_config_local.json
db_config_server.json
.env
```

#### 3. 使用只读账户（生产环境）

```python
# 生产环境建议创建只读账户
# CREATE USER 'readonly'@'localhost' IDENTIFIED BY 'password';
# GRANT SELECT ON vnpy.* TO 'readonly'@'localhost';

config = {
    'user': 'readonly',  # 只读权限
    'password': 'readonly_pwd',
    ...
}
```

---

## 📚 相关规则

- `ag00_optimization.md` - 服务器资源配置
- `vectorized_backtest_standard.md` - 数据库查询标准
- `vnpy_strategy_rules.md` - VnPy策略开发规则

---

## 🎯 检查清单

**代码审查时必须检查**:
- [ ] 数据库密码根据环境自动选择（本地123456，服务器open_pwd）
- [ ] 没有硬编码密码在代码中
- [ ] 使用 `get_db_password()` 或环境变量
- [ ] 配置文件已添加到 `.gitignore`
- [ ] 代码在本地和服务器都能正确运行

---

*创建日期: 2026-01-16*  
*更新日期: 2026-01-16 (整理重复内容)*  
*优先级: 最高（所有涉及数据库的代码必须遵守）*  
*创建原因: 用户明确要求区分本地和服务器数据库密码*
