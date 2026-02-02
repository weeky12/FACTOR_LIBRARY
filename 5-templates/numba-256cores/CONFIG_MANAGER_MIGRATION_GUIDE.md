# ConfigManager 集中式配置管理迁移指南

**版本**: v2.0.1 (2026-02-02)


**创建日期**: 2026-01-31
**版本**: v1.0
**作者**: Claude Opus 4.5

---

## 1. 当前配置结构分析

### 1.1 factor_config.json 结构

```
factor_config.json (1599行)
├── metadata                      # 元数据
│   ├── version: "1.0.1-extended"
│   ├── created_date / updated_date
│   ├── description
│   └── total_factors: {layer1: 77, layer2: 37, layer3: 114, total: 228}
│
├── layer1_base_factors           # 第一层基础因子 (20个因子类型)
│   ├── description
│   ├── dependencies: ["OHLCV"]
│   ├── computation_type: "numba_jit"
│   └── factors: {RSI, EMA, SMA, MACD, ATR, BBANDS, STOCH, ADX...}
│
├── layer2_composite_factors      # 第二层复合因子 (25个因子类型)
│   ├── description
│   ├── dependencies: ["layer1"]
│   ├── computation_type: "numba_jit"
│   └── factors: {DMA, MACD_GOLDEN_CROSS, SAR_GOLDEN_CROSS, CCI_HIGH_LEVEL...}
│
├── layer3_combination_factors    # 第三层组合因子 (10个因子类型)
│   ├── description
│   ├── dependencies: ["layer1", "layer2"]
│   ├── computation_type: "numba_jit"
│   └── factors: {CCI_RAPID_CROSS, J_CLASS_FACTORS, K_CLASS_FACTORS, P1-P11...}
│
├── computation_order             # 计算顺序规则
├── validation_rules              # 验证规则
└── extension_guide               # 扩展指南
```

### 1.2 当前配置加载方式（问题分析）

| 文件 | 函数 | 问题 |
|------|------|------|
| `layer1_base_calculator.py:43` | `load_layer1_config()` | 独立加载，无缓存 |
| `layer2_composite_calculator.py:45` | `load_layer2_config()` | 独立加载，无缓存 |
| `layer3_combination_calculator.py:42` | `load_layer3_config()` | 独立加载，无缓存 |

**问题总结**:
1. **重复加载**: 每个Layer独立加载同一配置文件
2. **路径硬编码**: 默认路径 `factor_config.json` 写死
3. **无缓存机制**: 每次调用都重新解析JSON
4. **无验证机制**: 加载时不验证配置正确性
5. **无热更新**: 修改配置需重启程序

---

## 2. ConfigManager 设计方案

### 2.1 核心特性

| 特性 | 描述 | 实现方式 |
|------|------|----------|
| **单例模式** | 全局唯一配置实例 | `__new__` + 线程锁 |
| **统一入口** | 所有配置通过单一API获取 | `get_layer*_config()` |
| **配置缓存** | 避免重复解析JSON | 私有缓存变量 |
| **配置验证** | 加载时自动验证 | `validate()` 方法 |
| **热更新** | 支持运行时重新加载 | `reload()` 方法 |
| **环境适配** | 支持环境变量配置路径 | `CTA_QUANT_CONFIG_PATH` |
| **向后兼容** | 保持原有函数接口 | 兼容性函数包装 |

### 2.2 类图设计

```
┌─────────────────────────────────────────────────────────┐
│                    ConfigManager                         │
├─────────────────────────────────────────────────────────┤
│ 类变量:                                                  │
│   _instance: Optional[ConfigManager]  # 单例实例         │
│   _lock: threading.Lock               # 线程锁          │
├─────────────────────────────────────────────────────────┤
│ 实例变量:                                                │
│   _config_path: Path                  # 配置文件路径     │
│   _config_data: Dict                  # 完整配置数据     │
│   _load_time: datetime                # 加载时间        │
│   _file_mtime: float                  # 文件修改时间     │
│   _layer1_cache: Dict                 # Layer1缓存      │
│   _layer2_cache: Dict                 # Layer2缓存      │
│   _layer3_cache: Dict                 # Layer3缓存      │
├─────────────────────────────────────────────────────────┤
│ 类方法:                                                  │
│   get_instance() -> ConfigManager     # 获取单例        │
│   reset_instance()                    # 重置（测试用）   │
├─────────────────────────────────────────────────────────┤
│ 实例方法:                                                │
│   load(path, validate) -> bool        # 加载配置        │
│   reload(force) -> bool               # 热更新          │
│   validate() -> ValidationResult      # 验证配置        │
│   get_layer1_config() -> Dict         # 获取Layer1      │
│   get_layer2_config() -> Dict         # 获取Layer2      │
│   get_layer3_config() -> Dict         # 获取Layer3      │
│   get_metadata() -> Dict              # 获取元数据      │
│   get_factor_config(layer, name)      # 获取特定因子    │
│   get_stats() -> Dict                 # 获取统计信息    │
├─────────────────────────────────────────────────────────┤
│ 属性:                                                    │
│   is_loaded: bool                     # 是否已加载      │
│   config_path: Path                   # 当前路径        │
│   load_time: datetime                 # 加载时间        │
│   version: str                        # 配置版本        │
└─────────────────────────────────────────────────────────┘
```

### 2.3 验证规则

```python
ValidationResult:
├── is_valid: bool            # 验证是否通过
├── errors: List[str]         # 错误列表（阻止加载）
│   ├── 缺失必要配置节
│   ├── 缺少 type 字段
│   └── 缺少 function 字段
└── warnings: List[str]       # 警告列表（不阻止加载）
    ├── 元数据缺少版本信息
    ├── 因子数量不一致
    └── Layer1因子不应有依赖
```

---

## 3. 迁移步骤

### 3.1 第一步：添加 config_manager.py

已创建文件：`config_manager.py`

### 3.2 第二步：修改各Layer计算器（可选）

**方案A: 使用兼容性函数（无需修改代码）**

ConfigManager 已导出兼容性函数：
```python
from config_manager import load_layer1_config, load_layer2_config, load_layer3_config
```

这些函数签名与原有函数完全一致，内部使用 ConfigManager 单例。

**方案B: 直接使用 ConfigManager（推荐）**

修改 `layer1_base_calculator.py`:
```python
# 原代码
from json import load
def load_layer1_config(config_path='factor_config.json'):
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    return config['layer1_base_factors']

# 新代码
from config_manager import ConfigManager

def load_layer1_config(config_path='factor_config.json'):
    config = ConfigManager.get_instance()
    if not config.is_loaded:
        config.load(config_path)
    return config.get_layer1_config()
```

### 3.3 第三步：更新导入语句

在需要使用配置的模块中：

```python
# 推荐方式
from config_manager import ConfigManager

config = ConfigManager.get_instance()
config.load('factor_config.json')

layer1_config = config.get_layer1_config()
layer2_config = config.get_layer2_config()
layer3_config = config.get_layer3_config()

# 或使用兼容性API
from config_manager import load_layer1_config, load_layer2_config, load_layer3_config

layer1_config = load_layer1_config('factor_config.json')
```

### 3.4 第四步：使用环境变量（可选）

设置环境变量以支持不同环境：

```bash
# Windows
set CTA_QUANT_CONFIG_PATH=D:\project\config\factor_config.json

# Linux
export CTA_QUANT_CONFIG_PATH=/opt/cta-quant/config/factor_config.json
```

---

## 4. API 使用示例

### 4.1 基本使用

```python
from config_manager import ConfigManager

# 获取单例实例
config = ConfigManager.get_instance()

# 加载配置
config.load('factor_config.json')

# 获取各层配置
layer1 = config.get_layer1_config()
layer2 = config.get_layer2_config()
layer3 = config.get_layer3_config()

# 获取特定因子配置
rsi_config = config.get_factor_config('layer1', 'RSI')
print(f"RSI周期: {rsi_config['params']['periods']}")
```

### 4.2 配置验证

```python
from config_manager import ConfigManager

config = ConfigManager.get_instance()
config.load('factor_config.json', validate=True)

# 手动验证
result = config.validate()
if not result.is_valid:
    print(f"错误: {result.errors}")
print(f"警告: {result.warnings}")
```

### 4.3 热更新

```python
from config_manager import ConfigManager

config = ConfigManager.get_instance()
config.load('factor_config.json')

# 修改 factor_config.json 后...

# 检测并重新加载
if config.reload():
    print("配置已更新")
else:
    print("配置未修改")

# 强制重新加载
config.reload(force=True)
```

### 4.4 统计信息

```python
from config_manager import ConfigManager

config = ConfigManager.get_instance()
config.load('factor_config.json')

stats = config.get_stats()
print(f"配置版本: {stats['version']}")
print(f"因子数量: {stats['factor_counts']}")
print(f"Layer1因子: {stats['factor_names']['layer1']}")
```

---

## 5. 与现有代码的兼容性

### 5.1 完全向后兼容

以下原有调用方式无需修改：

```python
# 原有代码（继续正常工作）
from layer1_base_calculator import load_layer1_config
layer1_config = load_layer1_config('factor_config.json')

# 或使用兼容性导入
from config_manager import load_layer1_config
layer1_config = load_layer1_config('factor_config.json')
```

### 5.2 渐进式迁移

可以按以下顺序逐步迁移：

1. **阶段1**: 添加 `config_manager.py`，不修改其他文件
2. **阶段2**: 修改导入语句，使用兼容性函数
3. **阶段3**: 重构为直接使用 ConfigManager
4. **阶段4**: 删除各Layer中的重复加载函数

---

## 6. 性能对比

| 指标 | 原方案 | ConfigManager |
|------|--------|---------------|
| 配置加载次数 | 每次调用都加载 | 仅首次加载 |
| JSON解析次数 | 3次（每层1次） | 1次 |
| 内存占用 | 3份配置副本 | 1份 + 缓存引用 |
| 文件I/O | 频繁 | 仅首次 |
| 热更新支持 | 无 | 有 |

---

## 7. 测试用例

### 7.1 单元测试

```python
import unittest
from config_manager import ConfigManager

class TestConfigManager(unittest.TestCase):

    def setUp(self):
        ConfigManager.reset_instance()  # 重置单例

    def test_singleton(self):
        """测试单例模式"""
        config1 = ConfigManager.get_instance()
        config2 = ConfigManager.get_instance()
        self.assertIs(config1, config2)

    def test_load_config(self):
        """测试配置加载"""
        config = ConfigManager.get_instance()
        result = config.load('factor_config.json')
        self.assertTrue(result)
        self.assertTrue(config.is_loaded)

    def test_layer1_config(self):
        """测试Layer1配置获取"""
        config = ConfigManager.get_instance()
        config.load('factor_config.json')
        layer1 = config.get_layer1_config()
        self.assertIn('factors', layer1)
        self.assertIn('RSI', layer1['factors'])

    def test_validation(self):
        """测试配置验证"""
        config = ConfigManager.get_instance()
        config.load('factor_config.json')
        result = config.validate()
        self.assertTrue(result.is_valid)
```

### 7.2 运行测试

```bash
cd C:\Users\Administrator\.claude\skills\cta-quant\5-templates\numba-256cores
python config_manager.py
```

---

## 8. 注意事项

1. **线程安全**: ConfigManager 使用线程锁保证单例的线程安全
2. **缓存失效**: 调用 `reload()` 会清空所有缓存
3. **环境变量优先**: 如果设置了 `CTA_QUANT_CONFIG_PATH`，优先使用
4. **验证选项**: 加载时可以通过 `validate=False` 跳过验证
5. **测试重置**: 单元测试中使用 `reset_instance()` 重置单例

---

## 9. 后续优化方向

1. **配置热更新监听**: 使用 watchdog 库监听文件变化
2. **配置覆盖支持**: 支持多配置文件合并
3. **配置加密**: 敏感配置加密存储
4. **远程配置**: 支持从远程服务器加载配置
5. **配置版本控制**: 记录配置变更历史

---

**维护者**: Claude Opus 4.5 + User
**版本历史**:
- v1.0 (2026-01-31): 初始版本
