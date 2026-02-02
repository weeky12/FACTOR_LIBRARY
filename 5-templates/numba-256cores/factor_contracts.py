"""
因子层间数据契约定义

功能:
1. 定义Layer1/Layer2/Layer3之间的显式数据契约
2. 提供运行时契约验证
3. 自动生成列名（支持suffix）
4. 类型提示支持

设计原则:
- 显式声明 > 隐式假设
- 运行时验证防止错误传播
- 配置与代码分离

作者: CTA-Quant
创建时间: 2026-01-31
"""

from typing import List, Dict, Set, Optional, Tuple, Protocol, TypedDict
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd
import warnings


# =============================================================================
# 原始数据契约
# =============================================================================

class OHLCVColumns(Enum):
    """OHLCV标准列名"""
    OPEN = 'open'
    HIGH = 'high'
    LOW = 'low'
    CLOSE = 'close'
    VOLUME = 'volume'


class OHLCVInput(TypedDict):
    """OHLCV输入数据类型"""
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray


# =============================================================================
# Layer1 输出契约 (77列)
# =============================================================================

@dataclass
class Layer1Contract:
    """
    Layer1基础因子输出契约

    总计: 77列
    - RSI: 7周期 × 3输出 = 21列
    - EMA: 8周期 × 1输出 = 8列
    - SMA: 8周期 × 1输出 = 8列
    - MACD: 1配置 × 3输出 = 3列
    - ATR: 4周期 × 1输出 = 4列
    - BBANDS: 1配置 × 5输出 = 5列
    - STOCH: 1配置 × 2输出 = 2列
    - ADX: 1周期 × 1输出 = 1列
    - PLUS_DI: 1周期 × 1输出 = 1列
    - MINUS_DI: 1周期 × 1输出 = 1列
    - CCI: 4周期 × 1输出 = 4列
    - WILLR: 1周期 × 1输出 = 1列
    - MFI: 1周期 × 1输出 = 1列
    - ROC: 1周期 × 1输出 = 1列
    - MOM: 1周期 × 1输出 = 1列
    - OBV: 1列
    - SAR: 1配置 × 1输出 = 1列
    - AROON: 3周期 × 3输出 = 9列
    - ADOSC: 1配置 × 1输出 = 1列
    - KDJ: 1配置 × 3输出 = 3列
    """

    # RSI因子定义
    RSI_PERIODS: Tuple[int, ...] = (6, 12, 14, 21, 24, 28, 35)
    RSI_OUTPUTS: Tuple[str, ...] = ('rsi_{period}', 'rsi_{period}_overbought', 'rsi_{period}_oversold')

    # EMA因子定义
    EMA_PERIODS: Tuple[int, ...] = (5, 10, 20, 30, 50, 60, 120, 200)
    EMA_OUTPUTS: Tuple[str, ...] = ('ema_{period}',)

    # SMA因子定义
    SMA_PERIODS: Tuple[int, ...] = (5, 10, 20, 30, 50, 60, 120, 200)
    SMA_OUTPUTS: Tuple[str, ...] = ('sma_{period}',)

    # MACD因子定义
    MACD_CONFIGS: Tuple[Dict, ...] = (
        {'fast': 12, 'slow': 26, 'signal': 9},
    )
    MACD_OUTPUTS: Tuple[str, ...] = (
        'macd_{fast}_{slow}_{signal}',
        'macd_signal_{fast}_{slow}_{signal}',
        'macd_hist_{fast}_{slow}_{signal}'
    )

    # ATR因子定义
    ATR_PERIODS: Tuple[int, ...] = (7, 14, 21, 28)
    ATR_OUTPUTS: Tuple[str, ...] = ('atr_{period}',)

    # BBANDS因子定义
    BBANDS_CONFIGS: Tuple[Dict, ...] = (
        {'period': 20, 'nbdevup': 2, 'nbdevdn': 2},
    )
    BBANDS_OUTPUTS: Tuple[str, ...] = (
        'bband_upper_{period}',
        'bband_middle_{period}',
        'bband_lower_{period}',
        'bband_width_{period}',
        'bband_pctb_{period}'
    )

    # STOCH因子定义
    STOCH_CONFIGS: Tuple[Dict, ...] = (
        {'fastk_period': 9, 'slowk_period': 3, 'slowd_period': 3},
    )
    STOCH_OUTPUTS: Tuple[str, ...] = ('stoch_k_{fastk_period}', 'stoch_d_{fastk_period}')

    # ADX因子定义
    ADX_PERIODS: Tuple[int, ...] = (14,)
    ADX_OUTPUTS: Tuple[str, ...] = ('adx_{period}',)

    # PLUS_DI因子定义
    PLUS_DI_PERIODS: Tuple[int, ...] = (14,)
    PLUS_DI_OUTPUTS: Tuple[str, ...] = ('plus_di_{period}',)

    # MINUS_DI因子定义
    MINUS_DI_PERIODS: Tuple[int, ...] = (14,)
    MINUS_DI_OUTPUTS: Tuple[str, ...] = ('minus_di_{period}',)

    # CCI因子定义
    CCI_PERIODS: Tuple[int, ...] = (14, 20, 28, 50)
    CCI_OUTPUTS: Tuple[str, ...] = ('cci_{period}',)

    # WILLR因子定义
    WILLR_PERIODS: Tuple[int, ...] = (14,)
    WILLR_OUTPUTS: Tuple[str, ...] = ('willr_{period}',)

    # MFI因子定义
    MFI_PERIODS: Tuple[int, ...] = (14,)
    MFI_OUTPUTS: Tuple[str, ...] = ('mfi_{period}',)

    # ROC因子定义
    ROC_PERIODS: Tuple[int, ...] = (12,)
    ROC_OUTPUTS: Tuple[str, ...] = ('roc_{period}',)

    # MOM因子定义
    MOM_PERIODS: Tuple[int, ...] = (10,)
    MOM_OUTPUTS: Tuple[str, ...] = ('mom_{period}',)

    # OBV因子定义
    OBV_OUTPUTS: Tuple[str, ...] = ('obv',)

    # SAR因子定义
    SAR_CONFIGS: Tuple[Dict, ...] = (
        {'acceleration': 0.02, 'maximum': 0.2},
    )
    SAR_OUTPUTS: Tuple[str, ...] = ('sar_{acceleration}_{maximum}',)

    # AROON因子定义
    AROON_PERIODS: Tuple[int, ...] = (14, 25, 50)
    AROON_OUTPUTS: Tuple[str, ...] = ('aroon_up_{period}', 'aroon_down_{period}', 'aroon_osc_{period}')

    # ADOSC因子定义
    ADOSC_CONFIGS: Tuple[Dict, ...] = (
        {'fastperiod': 3, 'slowperiod': 10},
    )
    ADOSC_OUTPUTS: Tuple[str, ...] = ('adosc_{fastperiod}_{slowperiod}',)

    # KDJ因子定义
    KDJ_CONFIGS: Tuple[Dict, ...] = (
        {'fastk_period': 9, 'slowk_period': 3, 'slowd_period': 3},
    )
    KDJ_OUTPUTS: Tuple[str, ...] = ('kdj_k_{fastk_period}', 'kdj_d_{fastk_period}', 'kdj_j_{fastk_period}')

    @classmethod
    def get_all_columns(cls, suffix: str = '') -> List[str]:
        """
        获取Layer1所有输出列名

        参数:
            suffix: 时间周期后缀（如'_1m', '_5m', '_15m'）

        返回:
            列名列表
        """
        columns = []

        # RSI
        for period in cls.RSI_PERIODS:
            for template in cls.RSI_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # EMA
        for period in cls.EMA_PERIODS:
            for template in cls.EMA_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # SMA
        for period in cls.SMA_PERIODS:
            for template in cls.SMA_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # MACD
        for config in cls.MACD_CONFIGS:
            for template in cls.MACD_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # ATR
        for period in cls.ATR_PERIODS:
            for template in cls.ATR_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # BBANDS
        for config in cls.BBANDS_CONFIGS:
            for template in cls.BBANDS_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # STOCH
        for config in cls.STOCH_CONFIGS:
            for template in cls.STOCH_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # ADX
        for period in cls.ADX_PERIODS:
            for template in cls.ADX_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # PLUS_DI
        for period in cls.PLUS_DI_PERIODS:
            for template in cls.PLUS_DI_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # MINUS_DI
        for period in cls.MINUS_DI_PERIODS:
            for template in cls.MINUS_DI_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # CCI
        for period in cls.CCI_PERIODS:
            for template in cls.CCI_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # WILLR
        for period in cls.WILLR_PERIODS:
            for template in cls.WILLR_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # MFI
        for period in cls.MFI_PERIODS:
            for template in cls.MFI_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # ROC
        for period in cls.ROC_PERIODS:
            for template in cls.ROC_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # MOM
        for period in cls.MOM_PERIODS:
            for template in cls.MOM_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # OBV
        for template in cls.OBV_OUTPUTS:
            columns.append(template + suffix)

        # SAR
        for config in cls.SAR_CONFIGS:
            for template in cls.SAR_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # AROON
        for period in cls.AROON_PERIODS:
            for template in cls.AROON_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # ADOSC
        for config in cls.ADOSC_CONFIGS:
            for template in cls.ADOSC_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # KDJ
        for config in cls.KDJ_CONFIGS:
            for template in cls.KDJ_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        return columns

    @classmethod
    def get_column_count(cls) -> int:
        """获取总列数"""
        return len(cls.get_all_columns())

    @classmethod
    def validate(cls, df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """
        验证DataFrame是否满足Layer1输出契约

        参数:
            df: 待验证的DataFrame
            suffix: 时间周期后缀

        返回:
            (是否通过, 缺失列列表)
        """
        required_columns = cls.get_all_columns(suffix)
        missing = [col for col in required_columns if col not in df.columns]
        return len(missing) == 0, missing


# =============================================================================
# Layer2 输入依赖契约
# =============================================================================

@dataclass
class Layer2DependencyContract:
    """
    Layer2对Layer1的依赖契约

    Layer2需要从Layer1获取的列:
    - MACD: macd_12_26_9, macd_signal_12_26_9
    - SAR: sar_0.02_0.2
    - AROON: aroon_up_25, aroon_down_25
    - CCI: cci_14, cci_20, cci_28
    - EMA: ema_5, ema_10, ema_20, ema_60
    - SMA: sma_5, sma_10, sma_20, sma_60
    - KDJ: kdj_k_9
    """

    # MACD依赖
    REQUIRED_MACD: Tuple[str, ...] = (
        'macd_12_26_9',
        'macd_signal_12_26_9',
    )

    # SAR依赖
    REQUIRED_SAR: Tuple[str, ...] = (
        'sar_0.02_0.2',
    )

    # AROON依赖
    REQUIRED_AROON: Tuple[str, ...] = (
        'aroon_up_25',
        'aroon_down_25',
    )

    # CCI依赖
    REQUIRED_CCI: Tuple[str, ...] = (
        'cci_14',
        'cci_20',
        'cci_28',
    )

    # EMA依赖
    REQUIRED_EMA: Tuple[str, ...] = (
        'ema_5',
        'ema_10',
        'ema_20',
        'ema_60',
    )

    # SMA依赖
    REQUIRED_SMA: Tuple[str, ...] = (
        'sma_5',
        'sma_10',
        'sma_20',
        'sma_60',
    )

    # KDJ依赖
    REQUIRED_KDJ: Tuple[str, ...] = (
        'kdj_k_9',
    )

    @classmethod
    def get_required_layer1_columns(cls, suffix: str = '') -> List[str]:
        """
        获取Layer2依赖的所有Layer1列名

        参数:
            suffix: 时间周期后缀

        返回:
            必需的Layer1列名列表
        """
        columns = []

        for col in cls.REQUIRED_MACD:
            columns.append(col + suffix)
        for col in cls.REQUIRED_SAR:
            columns.append(col + suffix)
        for col in cls.REQUIRED_AROON:
            columns.append(col + suffix)
        for col in cls.REQUIRED_CCI:
            columns.append(col + suffix)
        for col in cls.REQUIRED_EMA:
            columns.append(col + suffix)
        for col in cls.REQUIRED_SMA:
            columns.append(col + suffix)
        for col in cls.REQUIRED_KDJ:
            columns.append(col + suffix)

        return columns

    @classmethod
    def validate_layer1_input(cls, layer1_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """
        验证Layer1输出是否满足Layer2的输入依赖

        参数:
            layer1_df: Layer1输出DataFrame
            suffix: 时间周期后缀

        返回:
            (是否通过, 缺失列列表)
        """
        required_columns = cls.get_required_layer1_columns(suffix)
        missing = [col for col in required_columns if col not in layer1_df.columns]
        return len(missing) == 0, missing


# =============================================================================
# Layer2 输出契约 (37列)
# =============================================================================

@dataclass
class Layer2Contract:
    """
    Layer2复合因子输出契约

    总计: 37列
    - DMA: 1配置 × 2输出 = 2列
    - MACD金叉/死叉: 2列
    - SAR金叉/死叉: 2列
    - DMA金叉/死叉: 2列
    - AROON金叉/死叉: 2列
    - CCI_HIGH_LEVEL: 3周期 × 3输出 = 9列
    - EMA金叉/死叉: 3对 × 2输出 = 6列
    - SMA金叉/死叉: 3对 × 2输出 = 6列
    - KDJK连续周期: 3阈值 × 2输出 = 6列
    """

    # DMA因子定义
    DMA_CONFIGS: Tuple[Dict, ...] = (
        {'short_period': 10, 'long_period': 50},
    )
    DMA_OUTPUTS: Tuple[str, ...] = (
        'dma_{short_period}_{long_period}',
        'dma_ama_{short_period}_{long_period}'
    )

    # 信号因子定义
    SIGNAL_OUTPUTS: Tuple[str, ...] = (
        'macd_golden_cross',
        'macd_death_cross',
        'sar_golden_cross',
        'sar_death_cross',
        'dma_golden_cross',
        'dma_death_cross',
        'aroon_golden_cross',
        'aroon_death_cross',
        'ema_golden_cross_5_10',
        'ema_death_cross_5_10',
        'ema_golden_cross_10_20',
        'ema_death_cross_10_20',
        'ema_golden_cross_20_60',
        'ema_death_cross_20_60',
        'sma_golden_cross_5_10',
        'sma_death_cross_5_10',
        'sma_golden_cross_10_20',
        'sma_death_cross_10_20',
        'sma_golden_cross_20_60',
        'sma_death_cross_20_60',
    )

    # CCI高位检测定义
    CCI_HIGH_PERIODS: Tuple[int, ...] = (14, 20, 28)
    CCI_HIGH_OUTPUTS: Tuple[str, ...] = (
        'cci_high_level_{period}',
        'cci_cross_100_recent_{period}',
        'cci_cross_neg100_recent_{period}'
    )

    # KDJK连续周期定义
    KDJK_THRESHOLDS: Tuple[Dict, ...] = (
        {'threshold_high': 85, 'threshold_low': 15, 'periods': 6},
        {'threshold_high': 80, 'threshold_low': 20, 'periods': 6},
        {'threshold_high': 75, 'threshold_low': 25, 'periods': 6},
    )
    KDJK_OUTPUTS: Tuple[str, ...] = (
        'kdjk_above_{threshold_high}_{periods}p',
        'kdjk_below_{threshold_low}_{periods}p'
    )

    @classmethod
    def get_all_columns(cls, suffix: str = '', timeframe: str = '1m') -> List[str]:
        """
        获取Layer2所有输出列名

        参数:
            suffix: 时间周期后缀
            timeframe: 时间周期（用于决定KDJK的周期数）

        返回:
            列名列表
        """
        columns = []

        # DMA
        for config in cls.DMA_CONFIGS:
            for template in cls.DMA_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        # 信号因子
        for output in cls.SIGNAL_OUTPUTS:
            columns.append(output + suffix)

        # CCI高位检测
        for period in cls.CCI_HIGH_PERIODS:
            for template in cls.CCI_HIGH_OUTPUTS:
                columns.append(template.format(period=period) + suffix)

        # KDJK连续周期
        # 根据timeframe调整periods
        periods = 6 if timeframe == '1m' else 3
        for threshold in cls.KDJK_THRESHOLDS:
            config = {**threshold, 'periods': periods}
            for template in cls.KDJK_OUTPUTS:
                columns.append(template.format(**config) + suffix)

        return columns

    @classmethod
    def get_column_count(cls, timeframe: str = '1m') -> int:
        """获取总列数"""
        return len(cls.get_all_columns(timeframe=timeframe))

    @classmethod
    def validate(cls, df: pd.DataFrame, suffix: str = '', timeframe: str = '1m') -> Tuple[bool, List[str]]:
        """
        验证DataFrame是否满足Layer2输出契约
        """
        required_columns = cls.get_all_columns(suffix, timeframe)
        missing = [col for col in required_columns if col not in df.columns]
        return len(missing) == 0, missing


# =============================================================================
# Layer3 输入依赖契约
# =============================================================================

@dataclass
class Layer3DependencyContract:
    """
    Layer3对Layer2的依赖契约

    Layer3需要从Layer2获取的列:
    - CCI快速穿越: cci_high_level_14, cci_cross_100_recent_14, cci_cross_neg100_recent_14

    注意: J类/K类/P0因子直接从OHLCV计算，不依赖Layer1/Layer2
    """

    # CCI快速穿越依赖（修复后的列名）
    REQUIRED_CCI_RAPID_CROSS: Tuple[str, ...] = (
        'cci_high_level_14',      # 注意: 使用正确的列名格式
        'cci_cross_100_recent_14',
        'cci_cross_neg100_recent_14',
    )

    @classmethod
    def get_required_layer2_columns(cls, suffix: str = '') -> List[str]:
        """
        获取Layer3依赖的所有Layer2列名

        参数:
            suffix: 时间周期后缀

        返回:
            必需的Layer2列名列表
        """
        columns = []

        for col in cls.REQUIRED_CCI_RAPID_CROSS:
            columns.append(col + suffix)

        return columns

    @classmethod
    def validate_layer2_input(cls, layer2_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """
        验证Layer2输出是否满足Layer3的输入依赖

        参数:
            layer2_df: Layer2输出DataFrame
            suffix: 时间周期后缀

        返回:
            (是否通过, 缺失列列表)
        """
        required_columns = cls.get_required_layer2_columns(suffix)
        missing = [col for col in required_columns if col not in layer2_df.columns]
        return len(missing) == 0, missing


# =============================================================================
# Layer3 输出契约 (114列)
# =============================================================================

@dataclass
class Layer3Contract:
    """
    Layer3组合因子输出契约

    总计: 114列
    - CCI快速穿越: 2列
    - J类因子: 50列 (j1-j50)
    - K类因子: 30列 (k1-k30)
    - P0优先因子: 32列 (8类)
    """

    # CCI快速穿越定义
    CCI_RAPID_CROSS_OUTPUTS: Tuple[str, ...] = (
        'cci_rapid_cross_up',
        'cci_rapid_cross_down'
    )

    # J类因子定义
    J_CLASS_COUNT: int = 50
    J_CLASS_TEMPLATE: str = 'j{index}'

    # K类因子定义
    K_CLASS_COUNT: int = 30
    K_CLASS_TEMPLATE: str = 'k{index}'

    # P0优先因子定义
    P0_OUTPUTS: Tuple[str, ...] = (
        # P1: DMA趋势因子 (4列)
        'p1_dma_bullish',
        'p1_dma_golden_cross',
        'p1_dma_death_cross',
        'p1_dma_strength',
        # P2: MACD背离因子 (4列)
        'p2_macd_divergence_high',
        'p2_macd_divergence_low',
        'p2_divergence_strength_high',
        'p2_divergence_strength_low',
        # P3: DKX趋势因子 (3列)
        'p3_dkx_bullish',
        'p3_dkx_golden_cross',
        'p3_dkx_death_cross',
        # P4: sKDJ极值因子 (4列)
        'p4_skdj_k_overbought',
        'p4_skdj_k_oversold',
        'p4_skdj_d_overbought',
        'p4_skdj_d_oversold',
        # P5: KDJ金叉死叉因子 (4列)
        'p5_kdj_golden_cross',
        'p5_kdj_death_cross',
        'p5_kdj_golden_cross_low',
        'p5_kdj_death_cross_high',
        # P6: CCI极值因子 (4列)
        'p6_cci_extreme_high',
        'p6_cci_extreme_low',
        'p6_cci_reversal_from_high',
        'p6_cci_reversal_from_low',
        # P7: SAR转向因子 (4列)
        'p7_sar_bullish',
        'p7_sar_reversal_up',
        'p7_sar_reversal_down',
        'p7_sar_distance',
        # P8: 信号组合因子 (5列)
        'p8_triple_overbought',
        'p8_triple_oversold',
        'p8_bullish_consensus',
        'p8_bearish_consensus',
        'p8_signal_strength',
    )

    @classmethod
    def get_all_columns(cls, suffix: str = '') -> List[str]:
        """
        获取Layer3所有输出列名

        参数:
            suffix: 时间周期后缀

        返回:
            列名列表
        """
        columns = []

        # CCI快速穿越
        for output in cls.CCI_RAPID_CROSS_OUTPUTS:
            columns.append(output + suffix)

        # J类因子
        for i in range(1, cls.J_CLASS_COUNT + 1):
            columns.append(cls.J_CLASS_TEMPLATE.format(index=i) + suffix)

        # K类因子
        for i in range(1, cls.K_CLASS_COUNT + 1):
            columns.append(cls.K_CLASS_TEMPLATE.format(index=i) + suffix)

        # P0优先因子
        for output in cls.P0_OUTPUTS:
            columns.append(output + suffix)

        return columns

    @classmethod
    def get_column_count(cls) -> int:
        """获取总列数"""
        return len(cls.get_all_columns())

    @classmethod
    def validate(cls, df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """
        验证DataFrame是否满足Layer3输出契约
        """
        required_columns = cls.get_all_columns(suffix)
        missing = [col for col in required_columns if col not in df.columns]
        return len(missing) == 0, missing


# =============================================================================
# 完整因子管道契约验证器
# =============================================================================

class FactorPipelineValidator:
    """
    因子计算管道契约验证器

    提供端到端的契约验证功能
    """

    @staticmethod
    def validate_ohlcv_input(df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """验证OHLCV输入数据"""
        required = ['open', 'high', 'low', 'close', 'volume']
        missing = [col for col in required if col not in df.columns]
        return len(missing) == 0, missing

    @staticmethod
    def validate_layer1_output(layer1_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """验证Layer1输出"""
        return Layer1Contract.validate(layer1_df, suffix)

    @staticmethod
    def validate_layer2_input(layer1_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """验证Layer2输入依赖"""
        return Layer2DependencyContract.validate_layer1_input(layer1_df, suffix)

    @staticmethod
    def validate_layer2_output(layer2_df: pd.DataFrame, suffix: str = '', timeframe: str = '1m') -> Tuple[bool, List[str]]:
        """验证Layer2输出"""
        return Layer2Contract.validate(layer2_df, suffix, timeframe)

    @staticmethod
    def validate_layer3_input(layer2_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """验证Layer3输入依赖"""
        return Layer3DependencyContract.validate_layer2_input(layer2_df, suffix)

    @staticmethod
    def validate_layer3_output(layer3_df: pd.DataFrame, suffix: str = '') -> Tuple[bool, List[str]]:
        """验证Layer3输出"""
        return Layer3Contract.validate(layer3_df, suffix)

    @classmethod
    def validate_full_pipeline(cls,
                               ohlcv_df: pd.DataFrame,
                               layer1_df: pd.DataFrame,
                               layer2_df: pd.DataFrame,
                               layer3_df: pd.DataFrame,
                               suffix: str = '',
                               timeframe: str = '1m') -> Dict[str, Tuple[bool, List[str]]]:
        """
        验证完整的因子计算管道

        参数:
            ohlcv_df: 原始OHLCV数据
            layer1_df: Layer1输出
            layer2_df: Layer2输出
            layer3_df: Layer3输出
            suffix: 时间周期后缀
            timeframe: 时间周期

        返回:
            {阶段名称: (是否通过, 缺失列列表)}
        """
        results = {}

        # 验证OHLCV输入
        results['ohlcv_input'] = cls.validate_ohlcv_input(ohlcv_df)

        # 验证Layer1输出
        results['layer1_output'] = cls.validate_layer1_output(layer1_df, suffix)

        # 验证Layer2输入依赖
        results['layer2_input'] = cls.validate_layer2_input(layer1_df, suffix)

        # 验证Layer2输出
        results['layer2_output'] = cls.validate_layer2_output(layer2_df, suffix, timeframe)

        # 验证Layer3输入依赖
        results['layer3_input'] = cls.validate_layer3_input(layer2_df, suffix)

        # 验证Layer3输出
        results['layer3_output'] = cls.validate_layer3_output(layer3_df, suffix)

        return results

    @classmethod
    def print_validation_report(cls, results: Dict[str, Tuple[bool, List[str]]]) -> None:
        """打印验证报告"""
        print("\n" + "=" * 60)
        print("因子管道契约验证报告")
        print("=" * 60)

        all_passed = True

        for stage, (passed, missing) in results.items():
            status = "✓ 通过" if passed else "✗ 失败"
            print(f"\n[{stage}] {status}")

            if not passed:
                all_passed = False
                print(f"  缺失列数: {len(missing)}")
                if len(missing) <= 5:
                    for col in missing:
                        print(f"    - {col}")
                else:
                    for col in missing[:5]:
                        print(f"    - {col}")
                    print(f"    ... 还有 {len(missing) - 5} 列")

        print("\n" + "-" * 60)
        if all_passed:
            print("总结: ✓ 所有契约验证通过")
        else:
            print("总结: ✗ 存在契约验证失败")
        print("=" * 60 + "\n")


# =============================================================================
# 测试代码
# =============================================================================

if __name__ == '__main__':
    print("因子数据契约定义测试")
    print("=" * 60)

    # 测试Layer1契约
    print("\n[Layer1 契约]")
    layer1_cols = Layer1Contract.get_all_columns('_1m')
    print(f"  总列数: {len(layer1_cols)}")
    print(f"  前5列: {layer1_cols[:5]}")

    # 测试Layer2依赖契约
    print("\n[Layer2 输入依赖]")
    layer2_deps = Layer2DependencyContract.get_required_layer1_columns('_1m')
    print(f"  依赖列数: {len(layer2_deps)}")
    print(f"  依赖列: {layer2_deps}")

    # 测试Layer2契约
    print("\n[Layer2 契约]")
    layer2_cols = Layer2Contract.get_all_columns('_1m', '1m')
    print(f"  总列数: {len(layer2_cols)}")
    print(f"  前5列: {layer2_cols[:5]}")

    # 测试Layer3依赖契约
    print("\n[Layer3 输入依赖]")
    layer3_deps = Layer3DependencyContract.get_required_layer2_columns('_1m')
    print(f"  依赖列数: {len(layer3_deps)}")
    print(f"  依赖列: {layer3_deps}")

    # 测试Layer3契约
    print("\n[Layer3 契约]")
    layer3_cols = Layer3Contract.get_all_columns('_1m')
    print(f"  总列数: {len(layer3_cols)}")
    print(f"  前5列: {layer3_cols[:5]}")

    # 总计
    print("\n" + "=" * 60)
    print("总计:")
    print(f"  Layer1: {len(layer1_cols)} 列")
    print(f"  Layer2: {len(layer2_cols)} 列")
    print(f"  Layer3: {len(layer3_cols)} 列")
    print(f"  总计: {len(layer1_cols) + len(layer2_cols) + len(layer3_cols)} 列")
    print("=" * 60)
