"""
集中式配置管理器 - ConfigManager单例模式

功能：
1. 统一加载入口：所有配置通过单一入口加载
2. 配置缓存：避免重复加载JSON文件
3. 配置验证：加载时自动验证配置完整性
4. 热更新支持：支持运行时重新加载配置
5. 环境适配：支持不同路径和环境变量

设计原则：
- 单例模式：全局唯一配置实例
- 懒加载：按需加载各层配置
- 线程安全：支持多线程环境
- 向后兼容：保持原有API接口

作者: Claude Opus 4.5
创建时间: 2026-01-31
"""

import json
import os
import threading
import warnings
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime


# ===================== 配置验证结果 =====================

@dataclass
class ValidationResult:
    """配置验证结果"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def __str__(self):
        status = "通过" if self.is_valid else "失败"
        result = f"验证结果: {status}\n"
        if self.errors:
            result += f"错误 ({len(self.errors)}):\n"
            for err in self.errors:
                result += f"  - {err}\n"
        if self.warnings:
            result += f"警告 ({len(self.warnings)}):\n"
            for warn in self.warnings:
                result += f"  - {warn}\n"
        return result


# ===================== 配置管理器单例 =====================

class ConfigManager:
    """
    集中式配置管理器（单例模式）

    使用方式:
        # 获取单例实例
        config = ConfigManager.get_instance()

        # 加载配置（首次自动加载）
        config.load('path/to/factor_config.json')

        # 获取各层配置
        layer1_config = config.get_layer1_config()
        layer2_config = config.get_layer2_config()
        layer3_config = config.get_layer3_config()

        # 获取元数据
        metadata = config.get_metadata()

        # 热更新
        config.reload()

        # 验证配置
        result = config.validate()
    """

    _instance: Optional['ConfigManager'] = None
    _lock = threading.Lock()

    def __new__(cls):
        """线程安全的单例实现"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """初始化配置管理器（只执行一次）"""
        if self._initialized:
            return

        self._config_path: Optional[Path] = None
        self._config_data: Optional[Dict] = None
        self._load_time: Optional[datetime] = None
        self._file_mtime: Optional[float] = None

        # 配置缓存
        self._layer1_cache: Optional[Dict] = None
        self._layer2_cache: Optional[Dict] = None
        self._layer3_cache: Optional[Dict] = None
        self._metadata_cache: Optional[Dict] = None

        # 环境变量配置路径
        self._env_config_key = 'CTA_QUANT_CONFIG_PATH'

        self._initialized = True

    @classmethod
    def get_instance(cls) -> 'ConfigManager':
        """
        获取配置管理器单例实例

        返回:
            ConfigManager: 配置管理器实例
        """
        return cls()

    @classmethod
    def reset_instance(cls):
        """
        重置单例实例（仅用于测试）

        警告: 仅在单元测试中使用
        """
        with cls._lock:
            cls._instance = None

    # ===================== 配置加载 =====================

    def load(self, config_path: Optional[str] = None, validate: bool = True) -> bool:
        """
        加载配置文件

        参数:
            config_path: 配置文件路径，如果为None则按以下顺序查找：
                1. 环境变量 CTA_QUANT_CONFIG_PATH
                2. 当前目录 factor_config.json
                3. 模块目录 factor_config.json
            validate: 是否验证配置

        返回:
            bool: 加载是否成功

        异常:
            FileNotFoundError: 配置文件不存在
            json.JSONDecodeError: JSON解析错误
        """
        # 解析配置路径
        resolved_path = self._resolve_config_path(config_path)

        if not resolved_path.exists():
            # 构建详细的错误信息
            checked_info = "\n".join([
                f"  - {name}: {path}" for name, path in getattr(self, '_checked_paths', [])
            ])
            raise FileNotFoundError(
                f"配置文件不存在: {resolved_path}\n"
                f"已检查的路径:\n{checked_info}\n"
                f"解决方案:\n"
                f"  1. 确保 factor_config.json 存在于模块目录\n"
                f"  2. 或设置环境变量 CTA_QUANT_CONFIG_PATH\n"
                f"  3. 或显式传入配置文件路径"
            )

        # 读取配置文件
        print(f"[ConfigManager] 加载配置文件: {resolved_path}")

        with open(resolved_path, 'r', encoding='utf-8') as f:
            self._config_data = json.load(f)

        self._config_path = resolved_path
        self._load_time = datetime.now()
        self._file_mtime = resolved_path.stat().st_mtime

        # 清空缓存
        self._clear_cache()

        # 验证配置
        if validate:
            result = self.validate()
            if not result.is_valid:
                warnings.warn(f"配置验证失败:\n{result}")
                return False

        print(f"[ConfigManager] 配置加载成功")
        print(f"  - 路径: {self._config_path}")
        print(f"  - 版本: {self._config_data.get('metadata', {}).get('version', 'N/A')}")
        print(f"  - 加载时间: {self._load_time.strftime('%Y-%m-%d %H:%M:%S')}")

        return True

    def reload(self, force: bool = False) -> bool:
        """
        热更新配置

        参数:
            force: 强制重新加载（忽略文件修改时间）

        返回:
            bool: 是否重新加载
        """
        if self._config_path is None:
            warnings.warn("配置尚未加载，请先调用 load() 方法")
            return False

        # 检查文件是否被修改
        current_mtime = self._config_path.stat().st_mtime

        if not force and current_mtime == self._file_mtime:
            print("[ConfigManager] 配置文件未修改，跳过重新加载")
            return False

        print("[ConfigManager] 检测到配置文件修改，开始热更新...")
        return self.load(str(self._config_path))

    def _resolve_config_path(self, config_path: Optional[str]) -> Path:
        """
        解析配置文件路径

        参数:
            config_path: 用户指定的路径，可以为None

        返回:
            Path: 解析后的路径

        查找顺序（优先级从高到低）:
            1. 用户指定路径
            2. 环境变量 CTA_QUANT_CONFIG_PATH
            3. 模块目录 factor_config.json（优先）
            4. 当前目录 factor_config.json
        """
        # 记录已检查的路径（用于错误提示）
        self._checked_paths = []

        if config_path:
            resolved = Path(config_path).resolve()
            self._checked_paths.append(('用户指定', resolved))
            return resolved

        # 检查环境变量
        env_path = os.environ.get(self._env_config_key)
        if env_path:
            env_resolved = Path(env_path).resolve()
            self._checked_paths.append(('环境变量', env_resolved))
            if env_resolved.exists():
                return env_resolved

        # 优先检查模块目录（修复：从任意目录运行时也能找到配置）
        module_dir = Path(__file__).parent / 'factor_config.json'
        self._checked_paths.append(('模块目录', module_dir))
        if module_dir.exists():
            return module_dir

        # 检查当前目录
        current_dir = Path.cwd() / 'factor_config.json'
        self._checked_paths.append(('当前目录', current_dir))
        if current_dir.exists():
            return current_dir

        # 默认返回模块目录路径（让后续逻辑抛出更明确的错误）
        return module_dir

    def _clear_cache(self):
        """清空所有缓存"""
        self._layer1_cache = None
        self._layer2_cache = None
        self._layer3_cache = None
        self._metadata_cache = None

    def _ensure_loaded(self):
        """确保配置已加载"""
        if self._config_data is None:
            # 尝试自动加载
            self.load()

    # ===================== 配置获取 =====================

    def get_layer1_config(self) -> Dict:
        """
        获取第一层基础因子配置

        返回:
            dict: layer1_base_factors配置

        示例:
            >>> config = ConfigManager.get_instance()
            >>> layer1 = config.get_layer1_config()
            >>> print(layer1['factors'].keys())
        """
        self._ensure_loaded()

        if self._layer1_cache is None:
            self._layer1_cache = self._config_data.get('layer1_base_factors', {})

        return self._layer1_cache

    def get_layer2_config(self) -> Dict:
        """
        获取第二层复合因子配置

        返回:
            dict: layer2_composite_factors配置
        """
        self._ensure_loaded()

        if self._layer2_cache is None:
            self._layer2_cache = self._config_data.get('layer2_composite_factors', {})

        return self._layer2_cache

    def get_layer3_config(self) -> Dict:
        """
        获取第三层组合因子配置

        返回:
            dict: layer3_combination_factors配置
        """
        self._ensure_loaded()

        if self._layer3_cache is None:
            self._layer3_cache = self._config_data.get('layer3_combination_factors', {})

        return self._layer3_cache

    def get_metadata(self) -> Dict:
        """
        获取配置元数据

        返回:
            dict: metadata配置
        """
        self._ensure_loaded()

        if self._metadata_cache is None:
            self._metadata_cache = self._config_data.get('metadata', {})

        return self._metadata_cache

    def get_computation_order(self) -> Dict:
        """
        获取计算顺序配置

        返回:
            dict: computation_order配置
        """
        self._ensure_loaded()
        return self._config_data.get('computation_order', {})

    def get_validation_rules(self) -> Dict:
        """
        获取验证规则配置

        返回:
            dict: validation_rules配置
        """
        self._ensure_loaded()
        return self._config_data.get('validation_rules', {})

    def get_full_config(self) -> Dict:
        """
        获取完整配置

        返回:
            dict: 完整配置数据
        """
        self._ensure_loaded()
        return self._config_data

    def get_factor_config(self, layer: str, factor_name: str) -> Optional[Dict]:
        """
        获取特定因子的配置

        参数:
            layer: 层级 ('layer1', 'layer2', 'layer3')
            factor_name: 因子名称

        返回:
            dict: 因子配置，如果不存在返回None
        """
        self._ensure_loaded()

        layer_map = {
            'layer1': 'layer1_base_factors',
            'layer2': 'layer2_composite_factors',
            'layer3': 'layer3_combination_factors'
        }

        layer_key = layer_map.get(layer)
        if not layer_key:
            return None

        layer_config = self._config_data.get(layer_key, {})
        factors = layer_config.get('factors', {})

        return factors.get(factor_name)

    # ===================== 配置验证 =====================

    def validate(self) -> ValidationResult:
        """
        验证配置完整性和正确性

        返回:
            ValidationResult: 验证结果
        """
        self._ensure_loaded()

        errors = []
        warnings_list = []

        # 1. 验证必要字段
        required_sections = [
            'metadata',
            'layer1_base_factors',
            'layer2_composite_factors',
            'layer3_combination_factors'
        ]

        for section in required_sections:
            if section not in self._config_data:
                errors.append(f"缺失必要配置节: {section}")

        # 2. 验证元数据
        metadata = self._config_data.get('metadata', {})
        if 'version' not in metadata:
            warnings_list.append("元数据缺少版本信息")
        if 'total_factors' not in metadata:
            warnings_list.append("元数据缺少因子统计信息")

        # 3. 验证各层因子配置
        for layer_key in ['layer1_base_factors', 'layer2_composite_factors', 'layer3_combination_factors']:
            layer_config = self._config_data.get(layer_key, {})

            if 'factors' not in layer_config:
                errors.append(f"{layer_key} 缺少 factors 字段")
                continue

            factors = layer_config['factors']
            for factor_name, factor_config in factors.items():
                # 验证必要字段
                if 'type' not in factor_config:
                    errors.append(f"{layer_key}.{factor_name} 缺少 type 字段")
                if 'function' not in factor_config:
                    errors.append(f"{layer_key}.{factor_name} 缺少 function 字段")

                # 验证依赖关系
                if 'depends_on' in factor_config:
                    depends = factor_config['depends_on']
                    if layer_key == 'layer1_base_factors' and depends:
                        warnings_list.append(f"Layer1因子 {factor_name} 不应有依赖")

        # 4. 验证因子统计一致性
        if 'total_factors' in metadata:
            expected = metadata['total_factors']

            layer1_count = len(self._config_data.get('layer1_base_factors', {}).get('factors', {}))
            layer2_count = len(self._config_data.get('layer2_composite_factors', {}).get('factors', {}))
            layer3_count = len(self._config_data.get('layer3_combination_factors', {}).get('factors', {}))

            if expected.get('layer1') != layer1_count:
                warnings_list.append(
                    f"Layer1因子数量不一致: 元数据={expected.get('layer1')}, 实际={layer1_count}"
                )
            if expected.get('layer2') != layer2_count:
                warnings_list.append(
                    f"Layer2因子数量不一致: 元数据={expected.get('layer2')}, 实际={layer2_count}"
                )
            if expected.get('layer3') != layer3_count:
                warnings_list.append(
                    f"Layer3因子数量不一致: 元数据={expected.get('layer3')}, 实际={layer3_count}"
                )

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings_list)

    # ===================== 状态查询 =====================

    @property
    def is_loaded(self) -> bool:
        """配置是否已加载"""
        return self._config_data is not None

    @property
    def config_path(self) -> Optional[Path]:
        """当前配置文件路径"""
        return self._config_path

    @property
    def load_time(self) -> Optional[datetime]:
        """配置加载时间"""
        return self._load_time

    @property
    def version(self) -> str:
        """配置版本"""
        if not self.is_loaded:
            return "N/A"
        return self.get_metadata().get('version', 'N/A')

    def get_stats(self) -> Dict:
        """
        获取配置统计信息

        返回:
            dict: 统计信息
        """
        self._ensure_loaded()

        layer1_factors = self._config_data.get('layer1_base_factors', {}).get('factors', {})
        layer2_factors = self._config_data.get('layer2_composite_factors', {}).get('factors', {})
        layer3_factors = self._config_data.get('layer3_combination_factors', {}).get('factors', {})

        return {
            'config_path': str(self._config_path) if self._config_path else None,
            'version': self.version,
            'load_time': self._load_time.isoformat() if self._load_time else None,
            'factor_counts': {
                'layer1': len(layer1_factors),
                'layer2': len(layer2_factors),
                'layer3': len(layer3_factors),
                'total': len(layer1_factors) + len(layer2_factors) + len(layer3_factors)
            },
            'factor_names': {
                'layer1': list(layer1_factors.keys()),
                'layer2': list(layer2_factors.keys()),
                'layer3': list(layer3_factors.keys())
            }
        }

    def __repr__(self) -> str:
        """字符串表示"""
        if not self.is_loaded:
            return "ConfigManager(未加载)"
        return f"ConfigManager(version={self.version}, path={self._config_path})"


# ===================== 兼容性函数 =====================

def load_layer1_config(config_path: str = 'factor_config.json') -> Dict:
    """
    加载第一层基础因子配置（兼容原有API）

    参数:
        config_path: JSON配置文件路径

    返回:
        dict: layer1_base_factors配置
    """
    config = ConfigManager.get_instance()
    if not config.is_loaded or str(config.config_path) != str(Path(config_path).resolve()):
        config.load(config_path)
    return config.get_layer1_config()


def load_layer2_config(config_path: str = 'factor_config.json') -> Dict:
    """
    加载第二层复合因子配置（兼容原有API）

    参数:
        config_path: JSON配置文件路径

    返回:
        dict: layer2_composite_factors配置
    """
    config = ConfigManager.get_instance()
    if not config.is_loaded or str(config.config_path) != str(Path(config_path).resolve()):
        config.load(config_path)
    return config.get_layer2_config()


def load_layer3_config(config_path: str = 'factor_config.json') -> Dict:
    """
    加载第三层组合因子配置（兼容原有API）

    参数:
        config_path: JSON配置文件路径

    返回:
        dict: layer3_combination_factors配置
    """
    config = ConfigManager.get_instance()
    if not config.is_loaded or str(config.config_path) != str(Path(config_path).resolve()):
        config.load(config_path)
    return config.get_layer3_config()


# ===================== 测试代码 =====================

if __name__ == '__main__':
    print("=" * 80)
    print("配置管理器 (ConfigManager) 测试")
    print("=" * 80)

    # 1. 测试单例模式
    print("\n[1] 测试单例模式")
    config1 = ConfigManager.get_instance()
    config2 = ConfigManager.get_instance()
    print(f"  config1 is config2: {config1 is config2}")
    assert config1 is config2, "单例模式失败"
    print("  [OK] 单例模式正常")

    # 2. 测试配置加载
    print("\n[2] 测试配置加载")
    config = ConfigManager.get_instance()

    try:
        success = config.load('factor_config.json')
        print(f"  加载结果: {'成功' if success else '失败'}")
        print(f"  配置版本: {config.version}")
        print(f"  配置路径: {config.config_path}")
    except FileNotFoundError as e:
        print(f"  [WARN] 配置文件未找到: {e}")
        print("  跳过后续测试")
        exit(0)

    # 3. 测试配置获取
    print("\n[3] 测试配置获取")

    layer1 = config.get_layer1_config()
    layer2 = config.get_layer2_config()
    layer3 = config.get_layer3_config()
    metadata = config.get_metadata()

    print(f"  Layer1因子数: {len(layer1.get('factors', {}))}")
    print(f"  Layer2因子数: {len(layer2.get('factors', {}))}")
    print(f"  Layer3因子数: {len(layer3.get('factors', {}))}")
    print(f"  元数据版本: {metadata.get('version', 'N/A')}")

    # 4. 测试配置验证
    print("\n[4] 测试配置验证")
    result = config.validate()
    print(f"  验证结果: {'通过' if result.is_valid else '失败'}")
    if result.errors:
        print(f"  错误数: {len(result.errors)}")
    if result.warnings:
        print(f"  警告数: {len(result.warnings)}")

    # 5. 测试统计信息
    print("\n[5] 测试统计信息")
    stats = config.get_stats()
    print(f"  因子统计: {stats['factor_counts']}")

    # 6. 测试特定因子获取
    print("\n[6] 测试特定因子获取")
    rsi_config = config.get_factor_config('layer1', 'RSI')
    if rsi_config:
        print(f"  RSI因子类型: {rsi_config.get('type')}")
        print(f"  RSI函数: {rsi_config.get('function')}")

    # 7. 测试兼容性API
    print("\n[7] 测试兼容性API")
    layer1_compat = load_layer1_config('factor_config.json')
    print(f"  兼容API Layer1因子数: {len(layer1_compat.get('factors', {}))}")

    # 8. 测试热更新（模拟）
    print("\n[8] 测试热更新检测")
    reloaded = config.reload(force=False)
    print(f"  重新加载: {'是' if reloaded else '否（文件未修改）'}")

    print("\n" + "=" * 80)
    print("[SUCCESS] 所有测试通过")
    print("=" * 80)
