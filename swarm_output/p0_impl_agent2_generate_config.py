#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0实现 Agent 2: 生成factor_config.json的P0配置"""

from pathlib import Path
import json

output_file = Path('C:/Users/Administrator/.claude/skills/cta-quant/swarm_output/p0_config_addition.json')

print("P0实现 Agent 2: 生成P0配置...")

# P0因子配置
p0_config = {
    "P1_DMA_TREND": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p1_dma_trend",
        "depends_on": {
            "layer1": ["DMA"],
            "layer2": []
        },
        "params": {
            "dma_period": 10,
            "madma_period": 50
        },
        "inputs": ["close"],
        "outputs_total": 4,
        "output_template": [
            "p1_dma_bullish",
            "p1_dma_golden_cross",
            "p1_dma_death_cross",
            "p1_dma_strength"
        ],
        "description": "P1-DMA趋势因子：多空状态、金叉、死叉、强度"
    },

    "P2_MACD_DIVERGENCE": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p2_macd_divergence",
        "depends_on": {
            "layer1": ["MACD"],
            "layer2": []
        },
        "params": {
            "lookback": 20,
            "divergence_window": 5
        },
        "inputs": ["close", "macd_hist"],
        "outputs_total": 4,
        "output_template": [
            "p2_macd_divergence_high",
            "p2_macd_divergence_low",
            "p2_divergence_strength_high",
            "p2_divergence_strength_low"
        ],
        "description": "P2-MACD背离因子：高位背离、低位背离、背离强度"
    },

    "P3_DKX_TREND": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p3_dkx_trend",
        "depends_on": {
            "layer1": ["EMA", "SMA"],
            "layer2": []
        },
        "params": {
            "dkx_period": 10,
            "madkx_period": 50
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 3,
        "output_template": [
            "p3_dkx_bullish",
            "p3_dkx_golden_cross",
            "p3_dkx_death_cross"
        ],
        "description": "P3-DKX趋势因子：多空状态、金叉、死叉"
    },

    "P4_SKDJ_EXTREME": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p4_skdj_extreme",
        "depends_on": {
            "layer1": ["KDJ"],
            "layer2": []
        },
        "params": {
            "kperiod": 9,
            "dperiod": 3,
            "overbought": 80,
            "oversold": 20
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 4,
        "output_template": [
            "p4_skdj_k_overbought",
            "p4_skdj_k_oversold",
            "p4_skdj_d_overbought",
            "p4_skdj_d_oversold"
        ],
        "description": "P4-sKDJ极值因子：K/D超买超卖信号"
    },

    "P5_KDJ_CROSS": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p5_kdj_cross",
        "depends_on": {
            "layer1": ["KDJ"],
            "layer2": []
        },
        "params": {
            "kperiod": 9,
            "dperiod": 3
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 4,
        "output_template": [
            "p5_kdj_golden_cross",
            "p5_kdj_death_cross",
            "p5_kdj_golden_cross_low",
            "p5_kdj_death_cross_high"
        ],
        "description": "P5-KDJ金叉死叉因子：普通金叉死叉、低位金叉、高位死叉"
    },

    "P6_CCI_EXTREME": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p6_cci_extreme",
        "depends_on": {
            "layer1": ["CCI"],
            "layer2": []
        },
        "params": {
            "period": 14,
            "extreme_high": 200,
            "extreme_low": -200
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 4,
        "output_template": [
            "p6_cci_extreme_high",
            "p6_cci_extreme_low",
            "p6_cci_reversal_from_high",
            "p6_cci_reversal_from_low"
        ],
        "description": "P6-CCI极值因子：极端高低值、反转信号"
    },

    "P7_SAR_REVERSAL": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p7_sar_reversal",
        "depends_on": {
            "layer1": ["SAR"],
            "layer2": []
        },
        "params": {
            "acceleration": 0.02,
            "maximum": 0.2
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 4,
        "output_template": [
            "p7_sar_bullish",
            "p7_sar_reversal_up",
            "p7_sar_reversal_down",
            "p7_sar_distance"
        ],
        "description": "P7-SAR转向因子：多空状态、转向信号、距离"
    },

    "P8_SIGNAL_COMBINATION": {
        "type": "priority",
        "module": "layer3_combination_calculator",
        "function": "calculate_p8_signal_combination",
        "depends_on": {
            "layer1": ["RSI", "MACD", "KDJ"],
            "layer2": []
        },
        "params": {
            "rsi_period": 14,
            "macd_fast": 12,
            "macd_slow": 26,
            "kdj_period": 9
        },
        "inputs": ["high", "low", "close"],
        "outputs_total": 5,
        "output_template": [
            "p8_triple_overbought",
            "p8_triple_oversold",
            "p8_bullish_consensus",
            "p8_bearish_consensus",
            "p8_signal_strength"
        ],
        "description": "P8-信号组合因子：三重超买超卖、多空共振、信号强度"
    }
}

# 保存配置
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(p0_config, f, indent=2, ensure_ascii=False)

print(f"P0实现 Agent 2: 完成，输出: {output_file}")
print(f"  生成P0配置: 8个因子组，共32个因子")
