#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从GA最优结果自动生成VnPy策略文件

功能:
1. 读取GA训练结果JSON
2. 解析因子索引 → 名称 + 周期映射
3. 生成完整的VnPy策略Python文件
4. 支持多周期因子（1m/5m/15m）投票逻辑

使用方式:
    python generate_vnpy_strategy_auto.py ga_result_validated_20260209.json

输出:
    vnpy_strategy_ga_validated.py  — 可直接在VnPy回测框架中运行的策略文件

创建时间: 2026-02-09
"""

import os
import sys
import json
import argparse
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional


# ============================================================================
# L类K线形态因子 — TA-Lib CDL函数查找表（61个）
# 用于 _generate_factor_signal_code() 中 L_ 前缀因子的代码生成
# ============================================================================
CDL_LOOKUP = {
    'L_two_crows': 'CDL2CROWS',
    'L_three_black_crows': 'CDL3BLACKCROWS',
    'L_three_inside': 'CDL3INSIDE',
    'L_three_line_strike': 'CDL3LINESTRIKE',
    'L_three_outside': 'CDL3OUTSIDE',
    'L_three_stars_south': 'CDL3STARSINSOUTH',
    'L_three_white_soldiers': 'CDL3WHITESOLDIERS',
    'L_abandoned_baby': 'CDLABANDONEDBABY',
    'L_advance_block': 'CDLADVANCEBLOCK',
    'L_belt_hold': 'CDLBELTHOLD',
    'L_breakaway': 'CDLBREAKAWAY',
    'L_closing_marubozu': 'CDLCLOSINGMARUBOZU',
    'L_conceal_baby_swallow': 'CDLCONCEALBABYSWALL',
    'L_counterattack': 'CDLCOUNTERATTACK',
    'L_dark_cloud_cover': 'CDLDARKCLOUDCOVER',
    'L_doji': 'CDLDOJI',
    'L_doji_star': 'CDLDOJISTAR',
    'L_dragonfly_doji': 'CDLDRAGONFLYDOJI',
    'L_engulfing': 'CDLENGULFING',
    'L_evening_doji_star': 'CDLEVENINGDOJISTAR',
    'L_evening_star': 'CDLEVENINGSTAR',
    'L_gap_sideside_white': 'CDLGAPSIDESIDEWHITE',
    'L_gravestone_doji': 'CDLGRAVESTONEDOJI',
    'L_hammer': 'CDLHAMMER',
    'L_hanging_man': 'CDLHANGINGMAN',
    'L_harami': 'CDLHARAMI',
    'L_harami_cross': 'CDLHARAMICROSS',
    'L_high_wave': 'CDLHIGHWAVE',
    'L_hikkake': 'CDLHIKKAKE',
    'L_hikkake_modified': 'CDLHIKKAKEMOD',
    'L_homing_pigeon': 'CDLHOMINGPIGEON',
    'L_identical_three_crows': 'CDLIDENTICAL3CROWS',
    'L_in_neck': 'CDLINNECK',
    'L_inverted_hammer': 'CDLINVERTEDHAMMER',
    'L_kicking': 'CDLKICKING',
    'L_kicking_by_length': 'CDLKICKINGBYLENGTH',
    'L_ladder_bottom': 'CDLLADDERBOTTOM',
    'L_long_legged_doji': 'CDLLONGLEGGEDDOJI',
    'L_long_line': 'CDLLONGLINE',
    'L_marubozu': 'CDLMARUBOZU',
    'L_matching_low': 'CDLMATCHINGLOW',
    'L_mat_hold': 'CDLMATHOLD',
    'L_morning_doji_star': 'CDLMORNINGDOJISTAR',
    'L_morning_star': 'CDLMORNINGSTAR',
    'L_on_neck': 'CDLONNECK',
    'L_piercing': 'CDLPIERCING',
    'L_rickshaw_man': 'CDLRICKSHAWMAN',
    'L_rise_fall_three_methods': 'CDLRISEFALL3METHODS',
    'L_separating_lines': 'CDLSEPARATINGLINES',
    'L_shooting_star': 'CDLSHOOTINGSTAR',
    'L_short_line': 'CDLSHORTLINE',
    'L_spinning_top': 'CDLSPINNINGTOP',
    'L_stalled_pattern': 'CDLSTALLEDPATTERN',
    'L_stick_sandwich': 'CDLSTICKSANDWICH',
    'L_takuri': 'CDLTAKURI',
    'L_tasuki_gap': 'CDLTASUKIGAP',
    'L_thrusting': 'CDLTHRUSTING',
    'L_tristar': 'CDLTRISTAR',
    'L_unique_three_river': 'CDLUNIQUE3RIVER',
    'L_upside_gap_two_crows': 'CDLUPSIDEGAP2CROWS',
    'L_xside_gap_three_methods': 'CDLXSIDEGAP3METHODS',
}

# L类自定义因子名称集合（20个，用于快速判断）
L_CUSTOM_FACTORS = {
    'L_long_upper_shadow', 'L_long_lower_shadow', 'L_cross_star',
    'L_bald_bullish_candle', 'L_bald_bearish_candle',
    'L_gap_up', 'L_gap_down', 'L_island_reversal',
    'L_consecutive_limit_up', 'L_consecutive_limit_down',
    'L_shrink_cross_star', 'L_surge_bullish', 'L_surge_bearish',
    'L_bullish_engulfing', 'L_bearish_engulfing',
    'L_evening_star_custom', 'L_morning_star_custom',
    'L_three_crows_custom', 'L_three_soldiers_custom',
    'L_double_pattern_dist',
}


def load_ga_result(json_path: str) -> dict:
    """
    加载GA训练结果

    参数:
        json_path: GA结果JSON文件路径

    返回:
        dict: GA结果数据
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data


def load_factor_names(csv_path: str) -> List[str]:
    """
    从因子CSV文件加载因子名称列表

    参数:
        csv_path: 因子CSV文件路径

    返回:
        List[str]: 因子名称列表
    """
    df = pd.read_csv(csv_path, nrows=0)  # 只读表头
    price_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
    factor_cols = [col for col in df.columns if col not in price_cols]
    return factor_cols


def map_factor_index_to_info(
    factor_index: int,
    factor_names: List[str],
    factors_per_period: int = 217
) -> Dict:
    """
    将因子索引映射到名称、周期等信息

    因子布局: 0-216: 1m因子, 217-433: 5m因子, 434-650: 15m因子

    参数:
        factor_index: 因子索引 (0-650)
        factor_names: 完整因子名称列表 (651个)
        factors_per_period: 每个周期的因子数 (217)

    返回:
        dict: {
            'index': 因子索引,
            'name': 因子名称,
            'base_name': 基础因子名（不含周期后缀）,
            'period': 周期字符串 ('1m', '5m', '15m'),
            'period_minutes': 周期分钟数 (1, 5, 15),
        }
    """
    name = factor_names[factor_index] if factor_index < len(factor_names) else f'unknown_{factor_index}'

    # 从名称提取周期
    # MTF因子（多周期共振）不带_1m/_5m/_15m后缀，需要特殊处理
    if name.startswith('MTF'):
        period = 'mtf'
        period_minutes = 0  # 跨周期，无单一周期
        base_name = name
    elif name.endswith('_1m'):
        period = '1m'
        period_minutes = 1
        base_name = name[:-3]
    elif name.endswith('_5m'):
        period = '5m'
        period_minutes = 5
        base_name = name[:-3]
    elif name.endswith('_15m'):
        period = '15m'
        period_minutes = 15
        base_name = name[:-4]
    else:
        # 回退到索引推算
        if factor_index < factors_per_period:
            period = '1m'
            period_minutes = 1
        elif factor_index < factors_per_period * 2:
            period = '5m'
            period_minutes = 5
        else:
            period = '15m'
            period_minutes = 15
        base_name = name

    return {
        'index': factor_index,
        'name': name,
        'base_name': base_name,
        'period': period,
        'period_minutes': period_minutes,
    }


def classify_factors_by_period(
    factor_indices: List[int],
    factor_names: List[str]
) -> Dict[str, List[Dict]]:
    """
    按周期分类因子

    参数:
        factor_indices: 因子索引列表
        factor_names: 因子名称列表

    返回:
        dict: {'1m': [...], '5m': [...], '15m': [...], 'mtf': [...]}
              mtf = 多周期共振因子（MTF1-MTF20），不归属单一周期
    """
    classified = {'1m': [], '5m': [], '15m': [], 'mtf': []}

    for idx in factor_indices:
        info = map_factor_index_to_info(idx, factor_names)
        classified[info['period']].append(info)

    return classified


def generate_strategy_code(
    ga_result: dict,
    factor_names: List[str],
    output_symbol: str = 'FG888.CZCE'
) -> str:
    """
    生成完整的VnPy策略代码

    参数:
        ga_result: GA训练结果
        factor_names: 因子名称列表
        output_symbol: 合约代码

    返回:
        str: 完整的Python策略代码
    """
    # 支持三种格式:
    # 1. 嵌套结构 {'best_individual': {...}}
    # 2. 互补策略 {'complement_individual': {...}}
    # 3. 扁平结构 {直接字段}
    if 'best_individual' in ga_result:
        best = ga_result['best_individual']
    elif 'complement_individual' in ga_result:
        best = ga_result['complement_individual']
        # 补充互补策略的性能数据
        if 'train_return' not in best:
            comp_train = ga_result.get('complement_train_performance', {})
            best['train_return'] = comp_train.get('return', 0)
            best['train_sharpe'] = comp_train.get('sharpe', 0)
            comp_val = ga_result.get('complement_val_performance', {})
            best['val_return'] = comp_val.get('return', 0)
            best['val_sharpe'] = comp_val.get('sharpe', 0)
    else:
        best = ga_result  # 扁平结构，整个文件就是best_individual
    config = ga_result.get('config', {})

    # 获取因子索引
    p0_indices = best['p0_factor_indices']
    nonp0_indices = best['nonp0_factor_indices']
    all_indices = p0_indices + nonp0_indices

    # 按周期分类
    classified = classify_factors_by_period(all_indices, factor_names)

    # 性能信息（支持扁平和嵌套两种JSON格式）
    if 'train_return' in best:
        # 扁平格式: train_return, val_return 直接字段
        train_return = best.get('train_return', 0)
        train_sharpe = best.get('train_sharpe', 0)
        val_return = best.get('val_return', 0)
        val_sharpe = best.get('val_sharpe', 0)
    elif 'train' in best and isinstance(best['train'], dict):
        # 嵌套格式: train.return, validation.return
        train_return = best['train'].get('return', 0)
        train_sharpe = best['train'].get('sharpe', 0)
        val_info = best.get('validation', {})
        val_return = val_info.get('return', 0)
        val_sharpe = val_info.get('sharpe', 0)
    else:
        train_return = train_sharpe = val_return = val_sharpe = 0
    best_gen = ga_result.get('best_gen', ga_result.get('generation', 0))

    # 生成因子名称列表字符串
    factors_1m = classified['1m']
    factors_5m = classified['5m']
    factors_15m = classified['15m']
    factors_mtf = classified.get('mtf', [])

    n_factors = len(all_indices)

    # 开始生成代码
    code = f'''#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
VnPy事件驱动策略 — GA训练/验证双重评估结果

自动生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
生成工具: generate_vnpy_strategy_auto.py

GA训练结果:
- 最优个体来自第 {best_gen} 代
- 训练集收益: {train_return:.2%}
- 训练集Sharpe: {train_sharpe:.2f}
- 验证集收益: {val_return:.2%}
- 验证集Sharpe: {val_sharpe:.2f}
- 训练/验证分割: {config.get('train_ratio', 0.65):.0%}/{1 - config.get('train_ratio', 0.65):.0%}

因子组合: {n_factors}个因子
- 1分钟因子: {len(factors_1m)}个
- 5分钟因子: {len(factors_5m)}个
- 15分钟因子: {len(factors_15m)}个
- MTF多周期共振因子: {len(factors_mtf)}个
- P0因子: {len(p0_indices)}个, 非P0因子: {len(nonp0_indices)}个

出场规则: 反向信号出场（多因子投票）
"""

import sys
from pathlib import Path

# 添加项目路径
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from vnpy.trader.constant import Interval
from vnpy_ctastrategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    BarGenerator,
    ArrayManager,
)
from vnpy.trader.constant import Direction
import numpy as np
import talib
from typing import Dict, List
from datetime import datetime


# ========== 因子配置 ==========

# 因子索引（从GA最优个体提取）
FACTOR_INDICES = {all_indices}

# P0因子索引
P0_INDICES = {p0_indices}

# 非P0因子索引
NONP0_INDICES = {nonp0_indices}

# 因子名称映射
FACTOR_NAMES = {{
'''

    # 添加因子名称映射
    for idx in all_indices:
        if idx < len(factor_names):
            code += f"    {idx}: '{factor_names[idx]}',\n"
    code += '}\n\n'

    # 按周期分组的因子
    code += '# 按周期分组\n'
    code += f'FACTORS_1M = {[f["name"] for f in factors_1m]}\n'
    code += f'FACTORS_5M = {[f["name"] for f in factors_5m]}\n'
    code += f'FACTORS_15M = {[f["name"] for f in factors_15m]}\n'
    code += f'FACTORS_MTF = {[f["name"] for f in factors_mtf]}\n\n'

    # 策略类
    code += f'''
class GAValidatedStrategy(CtaTemplate):
    """
    GA训练/验证双重评估策略

    使用{n_factors}个精选因子生成交易信号
    因子来自GA优化，经过验证集筛选防止过拟合
    """

    author = "CTA-Quant GA Optimizer"

    # 策略参数
    vote_threshold = {n_factors // 2}      # 投票阈值（超过半数因子才开仓）
    fixed_size = 1              # 固定手数

    # 策略变量
    long_votes = 0              # 做多票数
    short_votes = 0             # 做空票数
    bar_count = 0               # K线计数器

    parameters = [
        "vote_threshold",
        "fixed_size",
    ]

    variables = [
        "long_votes",
        "short_votes",
        "bar_count",
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """构造函数"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        # 1分钟数据管理器
        self.bg = BarGenerator(self.on_bar)
        self.am = ArrayManager(size=200)

'''

    # 5分钟和15分钟 BarGenerator
    # MTF因子需要5m和15m都初始化
    need_5m = bool(factors_5m or factors_mtf)
    need_15m = bool(factors_15m or factors_mtf)

    if need_5m:
        code += '''        # 5分钟数据管理器
        self.bg_5m = BarGenerator(
            self.on_bar, window=5, on_window_bar=self.on_5min_bar
        )
        self.am_5m = ArrayManager(size=100)

'''
    if need_15m:
        code += '''        # 15分钟数据管理器
        self.bg_15m = BarGenerator(
            self.on_bar, window=15, on_window_bar=self.on_15min_bar
        )
        self.am_15m = ArrayManager(size=100)

'''

    code += '''        # 各周期因子值缓存
        self.factor_signals_1m = {}   # 1m因子信号
        self.factor_signals_5m = {}   # 5m因子信号
        self.factor_signals_15m = {}  # 15m因子信号
        self.factor_signals_mtf = {}  # MTF多周期共振因子信号

        self.write_log("策略初始化完成")
        self.write_log(f"  投票阈值: {self.vote_threshold}")
        self.write_log(f"  因子数量: " + str(len(FACTOR_INDICES)))

    def on_init(self):
        """策略初始化回调"""
        self.write_log("策略初始化中...")
        self.load_bar(10)
        self.write_log("历史数据加载完成")

    def on_start(self):
        """策略启动回调"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止回调"""
        self.write_log("策略停止")

    def on_tick(self, tick: TickData):
        """Tick数据更新回调"""
        self.bg.update_tick(tick)

    def on_bar(self, bar: BarData):
        """1分钟K线更新回调"""
        # 撤销未成交限价单（防止堆积）
        self.cancel_all()

        # 更新数组管理器
        self.am.update_bar(bar)
        self.bar_count += 1

'''

    # 更新5m/15m BarGenerator
    if need_5m:
        code += '        self.bg_5m.update_bar(bar)\n'
    if need_15m:
        code += '        self.bg_15m.update_bar(bar)\n'

    code += '''
        if not self.am.inited:
            return

        # 计算1分钟因子信号
        self._calculate_1m_signals()
'''

    # MTF因子计算
    if factors_mtf:
        code += '''
        # 计算MTF多周期共振因子信号
        self._calculate_mtf_signals()
'''

    code += '''
        # 汇总投票并交易
        self._vote_and_trade(bar)

        self.put_event()

'''

    # 5分钟回调（有5m因子或MTF因子时需要）
    if need_5m:
        code += '    def on_5min_bar(self, bar: BarData):\n'
        code += '        """5分钟K线回调"""\n'
        code += '        self.am_5m.update_bar(bar)\n\n'
        if factors_5m:
            code += '        if not self.am_5m.inited:\n'
            code += '            return\n\n'
            code += '        # 计算5分钟因子信号\n'
            code += '        self._calculate_5m_signals()\n\n'
        else:
            # 仅MTF需要5m，不计算单独的5m因子
            code += '        pass  # 5m AM仅供MTF因子使用\n\n'

    # 15分钟回调（有15m因子或MTF因子时需要）
    if need_15m:
        code += '    def on_15min_bar(self, bar: BarData):\n'
        code += '        """15分钟K线回调"""\n'
        code += '        self.am_15m.update_bar(bar)\n\n'
        if factors_15m:
            code += '        if not self.am_15m.inited:\n'
            code += '            return\n\n'
            code += '        # 计算15分钟因子信号\n'
            code += '        self._calculate_15m_signals()\n\n'
        else:
            # 仅MTF需要15m，不计算单独的15m因子
            code += '        pass  # 15m AM仅供MTF因子使用\n\n'

    # 1分钟因子计算方法
    code += '    def _calculate_1m_signals(self):\n'
    code += '        """计算1分钟周期因子信号"""\n'
    if not factors_1m:
        code += '        pass  # 无1分钟因子\n\n'
    else:
        code += '        close = self.am.close\n'
        code += '        high = self.am.high\n'
        code += '        low = self.am.low\n'
        code += '        open = self.am.open\n'
        code += '        volume = self.am.volume.astype(np.float64)\n\n'
        for f in factors_1m:
            code += _generate_factor_signal_code(f, 'self.factor_signals_1m')
        code += '\n'

    # 5分钟因子计算方法
    if factors_5m:
        code += '    def _calculate_5m_signals(self):\n'
        code += '        """计算5分钟周期因子信号"""\n'
        code += '        close = self.am_5m.close\n'
        code += '        high = self.am_5m.high\n'
        code += '        low = self.am_5m.low\n'
        code += '        open = self.am_5m.open\n'
        code += '        volume = self.am_5m.volume.astype(np.float64)\n\n'
        for f in factors_5m:
            code += _generate_factor_signal_code(f, 'self.factor_signals_5m')
        code += '\n'

    # 15分钟因子计算方法
    if factors_15m:
        code += '    def _calculate_15m_signals(self):\n'
        code += '        """计算15分钟周期因子信号"""\n'
        code += '        close = self.am_15m.close\n'
        code += '        high = self.am_15m.high\n'
        code += '        low = self.am_15m.low\n'
        code += '        open = self.am_15m.open\n'
        code += '        volume = self.am_15m.volume.astype(np.float64)\n\n'
        for f in factors_15m:
            code += _generate_factor_signal_code(f, 'self.factor_signals_15m')
        code += '\n'

    # MTF多周期共振因子计算方法
    if factors_mtf:
        code += '    def _calculate_mtf_signals(self):\n'
        code += '        """计算MTF多周期共振因子信号（需要三个AM同时inited）"""\n'
        code += '        if not self.am.inited:\n'
        code += '            return\n'
        code += '        if not hasattr(self, "am_5m") or not self.am_5m.inited:\n'
        code += '            return\n'
        code += '        if not hasattr(self, "am_15m") or not self.am_15m.inited:\n'
        code += '            return\n\n'
        code += '        # 三个周期的数据\n'
        code += '        close_1m = self.am.close\n'
        code += '        high_1m = self.am.high\n'
        code += '        low_1m = self.am.low\n'
        code += '        open_1m = self.am.open\n'
        code += '        close_5m = self.am_5m.close\n'
        code += '        high_5m = self.am_5m.high\n'
        code += '        low_5m = self.am_5m.low\n'
        code += '        close_15m = self.am_15m.close\n'
        code += '        high_15m = self.am_15m.high\n'
        code += '        low_15m = self.am_15m.low\n\n'
        for f in factors_mtf:
            code += _generate_mtf_factor_code(f, 'self.factor_signals_mtf')
        code += '\n'

    # 投票和交易逻辑
    code += '''    def _vote_and_trade(self, bar: BarData):
        """汇总所有因子投票并生成交易信号"""
        # 合并所有周期的因子信号
        all_signals = {}
        all_signals.update(self.factor_signals_1m)
        all_signals.update(self.factor_signals_5m)
        all_signals.update(self.factor_signals_15m)
        all_signals.update(self.factor_signals_mtf)

        if not all_signals:
            return

        # 统计投票
        self.long_votes = sum(1 for v in all_signals.values() if v == 1)
        self.short_votes = sum(1 for v in all_signals.values() if v == -1)

        # 生成信号
        pos = self.pos

        # 做多信号：多头票数超过阈值
        if self.long_votes > self.vote_threshold:
            if pos == 0:
                self.buy(bar.close_price, self.fixed_size)
            elif pos < 0:
                # 反向信号出场：平空 + 开多
                self.cover(bar.close_price, abs(pos))
                self.buy(bar.close_price, self.fixed_size)

        # 做空信号：空头票数超过阈值
        elif self.short_votes > self.vote_threshold:
            if pos == 0:
                self.short(bar.close_price, self.fixed_size)
            elif pos > 0:
                # 反向信号出场：平多 + 开空
                self.sell(bar.close_price, pos)
                self.short(bar.close_price, self.fixed_size)

    def on_order(self, order: OrderData):
        """订单更新回调"""
        pass

    def on_trade(self, trade: TradeData):
        """成交更新回调"""
        self.write_log(
            f"成交: {trade.direction.value} {trade.volume}@{trade.price}"
        )
        self.put_event()

    def on_stop_order(self, stop_order: StopOrder):
        """停止单更新回调"""
        pass

    def _compute_kdj_k(self, high, low, close, period=9):
        """
        计算自定义KDJ的K值（2/3指数平滑，非talib.STOCH的SMA平滑）

        公式: RSV = (close - LL) / (HH - LL) * 100
              K = 2/3 * prev_K + 1/3 * RSV
        遍历全部数据，无需维护状态
        """
        n = len(close)
        if n < period:
            return 50.0
        k = 50.0
        for i in range(period - 1, n):
            hh = np.max(high[max(0, i - period + 1):i + 1])
            ll = np.min(low[max(0, i - period + 1):i + 1])
            if hh == ll:
                rsv = 50.0
            else:
                rsv = (close[i] - ll) / (hh - ll) * 100
            k = 2.0 / 3.0 * k + 1.0 / 3.0 * rsv
        return k

    def _compute_kdj_kd(self, high, low, close, period=9):
        """
        计算自定义KDJ的K和D值

        K = 2/3 * prev_K + 1/3 * RSV
        D = 2/3 * prev_D + 1/3 * K
        遍历全部数据，无需维护状态
        """
        n = len(close)
        if n < period:
            return 50.0, 50.0
        k = 50.0
        d = 50.0
        for i in range(period - 1, n):
            hh = np.max(high[max(0, i - period + 1):i + 1])
            ll = np.min(low[max(0, i - period + 1):i + 1])
            if hh == ll:
                rsv = 50.0
            else:
                rsv = (close[i] - ll) / (hh - ll) * 100
            k = 2.0 / 3.0 * k + 1.0 / 3.0 * rsv
            d = 2.0 / 3.0 * d + 1.0 / 3.0 * k
        return k, d

    def _compute_sma_rsi(self, close, period=14):
        """
        SMA-based RSI (不是Wilder指数平滑, 与服务器layer3_mtf_calculator一致)

        算法: gains/losses用简单移动平均(SMA)而非指数平滑(EMA)
        """
        n = len(close)
        if n < period + 1:
            return 50.0
        deltas = close[1:] - close[:-1]
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0
        rs = avg_gain / avg_loss
        return 100.0 - 100.0 / (1.0 + rs)

    def _compute_ema_macd_hist(self, close, fast=12, slow=26, signal_p=9):
        """
        计算MACD柱状图最新值 (使用talib.EMA, 与服务器ema_numba alpha=2/(span+1)一致)

        返回: (hist_current, hist_prev) 当前和前一bar的MACD柱值
        """
        ema_fast = talib.EMA(close, timeperiod=fast)
        ema_slow = talib.EMA(close, timeperiod=slow)
        macd_line = ema_fast - ema_slow
        signal_line = talib.EMA(macd_line, timeperiod=signal_p)
        hist = macd_line - signal_line
        if np.isnan(hist[-1]):
            return 0.0, 0.0
        prev = hist[-2] if len(hist) >= 2 and not np.isnan(hist[-2]) else 0.0
        return float(hist[-1]), float(prev)

    def _compute_rolling_mean(self, arr, window):
        """
        计算滚动均值的最新值 (等价于服务器rolling_mean_numba)
        """
        if len(arr) < window:
            return float('nan')
        return float(np.mean(arr[-window:]))
'''

    return code


def _generate_mtf_factor_code(factor_info: Dict, signal_dict: str) -> str:
    """
    为MTF类多周期共振因子生成VnPy策略信号计算代码

    MTF因子需要同时访问三个周期(1m/5m/15m)的ArrayManager数据。
    生成的代码引用 close_1m/close_5m/close_15m 等变量，
    这些变量在 _calculate_mtf_signals() 方法开头已定义。

    支持MTF1-MTF20共20个因子:
      MTF1-MTF5:   RSI共振 (SMA-based RSI, 不是talib.RSI!)
      MTF6-MTF10:  MACD共振 (EMA-based MACD柱)
      MTF11-MTF15: 趋势共振 (均线位置/排列)
      MTF16-MTF20: 动量共振 (ROC/RSI斜率)

    参数:
        factor_info: 因子信息字典 {'name': 'MTF1_rsi_res', 'base_name': 'MTF1_rsi_res', ...}
        signal_dict: 信号存储字典名称 (如 'self.factor_signals_mtf')

    返回:
        str: Python代码字符串
    """
    name = factor_info['name']
    base = factor_info['base_name']
    code = ''

    # 从因子名提取MTF编号
    import re
    mtf_match = re.match(r'MTF(\d+)', base)
    if not mtf_match:
        code += f"        # {name}: 未知MTF因子，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"
        return code

    mtf_num = int(mtf_match.group(1))

    # ================================================================
    # MTF1-MTF5: RSI共振因子
    # 三周期SMA-RSI全部<os→+1, 全部>ob→-1
    # ================================================================
    if 1 <= mtf_num <= 5:
        # 参数组合
        rsi_params = {
            1: (14, 70, 30),
            2: (14, 75, 25),
            3: (14, 80, 20),
            4: (9,  70, 30),
            5: (21, 70, 30),
        }
        rsi_p, ob, os_val = rsi_params[mtf_num]
        code += f"        # {name}: RSI共振 (period={rsi_p}, ob={ob}, os={os_val})\n"
        code += f"        # 必须用SMA-based RSI, 不是talib.RSI!\n"
        code += f"        _rsi_1m = self._compute_sma_rsi(close_1m, {rsi_p})\n"
        code += f"        _rsi_5m = self._compute_sma_rsi(close_5m, {rsi_p})\n"
        code += f"        _rsi_15m = self._compute_sma_rsi(close_15m, {rsi_p})\n"
        code += f"        if _rsi_1m < {os_val} and _rsi_5m < {os_val} and _rsi_15m < {os_val}:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _rsi_1m > {ob} and _rsi_5m > {ob} and _rsi_15m > {ob}:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ================================================================
    # MTF6-MTF10: MACD共振因子
    # ================================================================
    elif mtf_num == 6:
        # MTF6: 标准MACD(12/26/9)共振 — 三周期hist全>0→+1, 全<0→-1
        code += f"        # {name}: 标准MACD共振 (12/26/9)\n"
        code += f"        _h1m, _ = self._compute_ema_macd_hist(close_1m, 12, 26, 9)\n"
        code += f"        _h5m, _ = self._compute_ema_macd_hist(close_5m, 12, 26, 9)\n"
        code += f"        _h15m, _ = self._compute_ema_macd_hist(close_15m, 12, 26, 9)\n"
        code += f"        if _h1m > 0 and _h5m > 0 and _h15m > 0:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _h1m < 0 and _h5m < 0 and _h15m < 0:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 7:
        # MTF7: 快速MACD(8/21/5)共振
        code += f"        # {name}: 快速MACD共振 (8/21/5)\n"
        code += f"        _h1m, _ = self._compute_ema_macd_hist(close_1m, 8, 21, 5)\n"
        code += f"        _h5m, _ = self._compute_ema_macd_hist(close_5m, 8, 21, 5)\n"
        code += f"        _h15m, _ = self._compute_ema_macd_hist(close_15m, 8, 21, 5)\n"
        code += f"        if _h1m > 0 and _h5m > 0 and _h15m > 0:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _h1m < 0 and _h5m < 0 and _h15m < 0:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 8:
        # MTF8: 标准MACD共振 + 1m柱正在扩大
        code += f"        # {name}: MACD共振+柱扩大 (12/26/9)\n"
        code += f"        _h1m, _h1m_prev = self._compute_ema_macd_hist(close_1m, 12, 26, 9)\n"
        code += f"        _h5m, _ = self._compute_ema_macd_hist(close_5m, 12, 26, 9)\n"
        code += f"        _h15m, _ = self._compute_ema_macd_hist(close_15m, 12, 26, 9)\n"
        code += f"        _expanding = abs(_h1m) > abs(_h1m_prev)\n"
        code += f"        if _h1m > 0 and _h5m > 0 and _h15m > 0 and _expanding:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _h1m < 0 and _h5m < 0 and _h15m < 0 and _expanding:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 9:
        # MTF9: 超快MACD(5/13/3)共振
        code += f"        # {name}: 超快MACD共振 (5/13/3)\n"
        code += f"        _h1m, _ = self._compute_ema_macd_hist(close_1m, 5, 13, 3)\n"
        code += f"        _h5m, _ = self._compute_ema_macd_hist(close_5m, 5, 13, 3)\n"
        code += f"        _h15m, _ = self._compute_ema_macd_hist(close_15m, 5, 13, 3)\n"
        code += f"        if _h1m > 0 and _h5m > 0 and _h15m > 0:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _h1m < 0 and _h5m < 0 and _h15m < 0:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 10:
        # MTF10: 标准MACD + 至少2周期柱刚翻正/负
        code += f"        # {name}: MACD柱翻转共振 (至少2周期刚翻方向)\n"
        code += f"        _h1m, _h1m_prev = self._compute_ema_macd_hist(close_1m, 12, 26, 9)\n"
        code += f"        _h5m, _h5m_prev = self._compute_ema_macd_hist(close_5m, 12, 26, 9)\n"
        code += f"        _h15m, _h15m_prev = self._compute_ema_macd_hist(close_15m, 12, 26, 9)\n"
        code += f"        if _h1m > 0 and _h5m > 0 and _h15m > 0:\n"
        code += f"            _flips = int(_h1m_prev <= 0) + int(_h5m_prev <= 0) + int(_h15m_prev <= 0)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _flips >= 2 else 0\n"
        code += f"        elif _h1m < 0 and _h5m < 0 and _h15m < 0:\n"
        code += f"            _flips = int(_h1m_prev >= 0) + int(_h5m_prev >= 0) + int(_h15m_prev >= 0)\n"
        code += f"            {signal_dict}['{name}'] = -1 if _flips >= 2 else 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ================================================================
    # MTF11-MTF15: 趋势共振因子
    # ================================================================
    elif mtf_num == 11:
        # MTF11: MA20单均线共振 (close > MA20 * 1.001)
        code += f"        # {name}: MA20趋势共振 (三周期close vs MA20, 距离>0.1%)\n"
        code += f"        _ma20_1m = talib.SMA(close_1m, timeperiod=20)\n"
        code += f"        _ma20_5m = talib.SMA(close_5m, timeperiod=20)\n"
        code += f"        _ma20_15m = talib.SMA(close_15m, timeperiod=20)\n"
        code += f"        if not np.isnan(_ma20_1m[-1]) and not np.isnan(_ma20_5m[-1]) and not np.isnan(_ma20_15m[-1]):\n"
        code += f"            _above = (close_1m[-1] > _ma20_1m[-1] * 1.001 and\n"
        code += f"                      close_5m[-1] > _ma20_5m[-1] * 1.001 and\n"
        code += f"                      close_15m[-1] > _ma20_15m[-1] * 1.001)\n"
        code += f"            _below = (close_1m[-1] < _ma20_1m[-1] * 0.999 and\n"
        code += f"                      close_5m[-1] < _ma20_5m[-1] * 0.999 and\n"
        code += f"                      close_15m[-1] < _ma20_15m[-1] * 0.999)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _above else (-1 if _below else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 12:
        # MTF12: MA50中期均线共振
        code += f"        # {name}: MA50趋势共振 (三周期close vs MA50, 距离>0.1%)\n"
        code += f"        _ma50_1m = talib.SMA(close_1m, timeperiod=50)\n"
        code += f"        _ma50_5m = talib.SMA(close_5m, timeperiod=50)\n"
        code += f"        _ma50_15m = talib.SMA(close_15m, timeperiod=50)\n"
        code += f"        if not np.isnan(_ma50_1m[-1]) and not np.isnan(_ma50_5m[-1]) and not np.isnan(_ma50_15m[-1]):\n"
        code += f"            _above = (close_1m[-1] > _ma50_1m[-1] * 1.001 and\n"
        code += f"                      close_5m[-1] > _ma50_5m[-1] * 1.001 and\n"
        code += f"                      close_15m[-1] > _ma50_15m[-1] * 1.001)\n"
        code += f"            _below = (close_1m[-1] < _ma50_1m[-1] * 0.999 and\n"
        code += f"                      close_5m[-1] < _ma50_5m[-1] * 0.999 and\n"
        code += f"                      close_15m[-1] < _ma50_15m[-1] * 0.999)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _above else (-1 if _below else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 13:
        # MTF13: 多均线排列共振 (MA5>MA20>MA50 三周期一致)
        code += f"        # {name}: 多均线排列共振 (MA5>MA20>MA50)\n"
        code += f"        _ma5_1m = talib.SMA(close_1m, timeperiod=5)\n"
        code += f"        _ma20_1m = talib.SMA(close_1m, timeperiod=20)\n"
        code += f"        _ma50_1m = talib.SMA(close_1m, timeperiod=50)\n"
        code += f"        _ma5_5m = talib.SMA(close_5m, timeperiod=5)\n"
        code += f"        _ma20_5m = talib.SMA(close_5m, timeperiod=20)\n"
        code += f"        _ma50_5m = talib.SMA(close_5m, timeperiod=50)\n"
        code += f"        _ma5_15m = talib.SMA(close_15m, timeperiod=5)\n"
        code += f"        _ma20_15m = talib.SMA(close_15m, timeperiod=20)\n"
        code += f"        _ma50_15m = talib.SMA(close_15m, timeperiod=50)\n"
        code += f"        _valid = (not np.isnan(_ma50_1m[-1]) and not np.isnan(_ma50_5m[-1]) and not np.isnan(_ma50_15m[-1]))\n"
        code += f"        if _valid:\n"
        code += f"            _bull = (_ma5_1m[-1]>_ma20_1m[-1]>_ma50_1m[-1] and\n"
        code += f"                     _ma5_5m[-1]>_ma20_5m[-1]>_ma50_5m[-1] and\n"
        code += f"                     _ma5_15m[-1]>_ma20_15m[-1]>_ma50_15m[-1])\n"
        code += f"            _bear = (_ma5_1m[-1]<_ma20_1m[-1]<_ma50_1m[-1] and\n"
        code += f"                     _ma5_5m[-1]<_ma20_5m[-1]<_ma50_5m[-1] and\n"
        code += f"                     _ma5_15m[-1]<_ma20_15m[-1]<_ma50_15m[-1])\n"
        code += f"            {signal_dict}['{name}'] = 1 if _bull else (-1 if _bear else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 14:
        # MTF14: EMA20共振 (close > EMA20 * 1.001)
        code += f"        # {name}: EMA20趋势共振\n"
        code += f"        _ema20_1m = talib.EMA(close_1m, timeperiod=20)\n"
        code += f"        _ema20_5m = talib.EMA(close_5m, timeperiod=20)\n"
        code += f"        _ema20_15m = talib.EMA(close_15m, timeperiod=20)\n"
        code += f"        if not np.isnan(_ema20_1m[-1]) and not np.isnan(_ema20_5m[-1]) and not np.isnan(_ema20_15m[-1]):\n"
        code += f"            _above = (close_1m[-1] > _ema20_1m[-1] * 1.001 and\n"
        code += f"                      close_5m[-1] > _ema20_5m[-1] * 1.001 and\n"
        code += f"                      close_15m[-1] > _ema20_15m[-1] * 1.001)\n"
        code += f"            _below = (close_1m[-1] < _ema20_1m[-1] * 0.999 and\n"
        code += f"                      close_5m[-1] < _ema20_5m[-1] * 0.999 and\n"
        code += f"                      close_15m[-1] < _ema20_15m[-1] * 0.999)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _above else (-1 if _below else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 15:
        # MTF15: MA20 + 斜率为正
        code += f"        # {name}: MA20趋势+斜率共振\n"
        code += f"        _ma20_1m = talib.SMA(close_1m, timeperiod=20)\n"
        code += f"        _ma20_5m = talib.SMA(close_5m, timeperiod=20)\n"
        code += f"        _ma20_15m = talib.SMA(close_15m, timeperiod=20)\n"
        code += f"        if (not np.isnan(_ma20_1m[-1]) and not np.isnan(_ma20_5m[-1]) and\n"
        code += f"            not np.isnan(_ma20_15m[-1]) and len(_ma20_1m) >= 6 and\n"
        code += f"            len(_ma20_5m) >= 6 and len(_ma20_15m) >= 6):\n"
        code += f"            _slope_1m = _ma20_1m[-1] - _ma20_1m[-6] if not np.isnan(_ma20_1m[-6]) else 0\n"
        code += f"            _slope_5m = _ma20_5m[-1] - _ma20_5m[-6] if not np.isnan(_ma20_5m[-6]) else 0\n"
        code += f"            _slope_15m = _ma20_15m[-1] - _ma20_15m[-6] if not np.isnan(_ma20_15m[-6]) else 0\n"
        code += f"            _bull = (close_1m[-1] > _ma20_1m[-1] and _slope_1m > 0 and\n"
        code += f"                     close_5m[-1] > _ma20_5m[-1] and _slope_5m > 0 and\n"
        code += f"                     close_15m[-1] > _ma20_15m[-1] and _slope_15m > 0)\n"
        code += f"            _bear = (close_1m[-1] < _ma20_1m[-1] and _slope_1m < 0 and\n"
        code += f"                     close_5m[-1] < _ma20_5m[-1] and _slope_5m < 0 and\n"
        code += f"                     close_15m[-1] < _ma20_15m[-1] and _slope_15m < 0)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _bull else (-1 if _bear else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ================================================================
    # MTF16-MTF20: 动量共振因子
    # ================================================================
    elif mtf_num == 16:
        # MTF16: ROC(10)共振
        code += f"        # {name}: ROC(10)共振 (三周期ROC方向一致)\n"
        code += f"        if len(close_1m) >= 11 and len(close_5m) >= 11 and len(close_15m) >= 11:\n"
        code += f"            _roc_1m = (close_1m[-1] - close_1m[-11]) / (close_1m[-11] + 1e-10)\n"
        code += f"            _roc_5m = (close_5m[-1] - close_5m[-11]) / (close_5m[-11] + 1e-10)\n"
        code += f"            _roc_15m = (close_15m[-1] - close_15m[-11]) / (close_15m[-11] + 1e-10)\n"
        code += f"            if _roc_1m > 0 and _roc_5m > 0 and _roc_15m > 0:\n"
        code += f"                {signal_dict}['{name}'] = 1\n"
        code += f"            elif _roc_1m < 0 and _roc_5m < 0 and _roc_15m < 0:\n"
        code += f"                {signal_dict}['{name}'] = -1\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 17:
        # MTF17: ROC(20)共振
        code += f"        # {name}: ROC(20)共振 (三周期ROC方向一致)\n"
        code += f"        if len(close_1m) >= 21 and len(close_5m) >= 21 and len(close_15m) >= 21:\n"
        code += f"            _roc_1m = (close_1m[-1] - close_1m[-21]) / (close_1m[-21] + 1e-10)\n"
        code += f"            _roc_5m = (close_5m[-1] - close_5m[-21]) / (close_5m[-21] + 1e-10)\n"
        code += f"            _roc_15m = (close_15m[-1] - close_15m[-21]) / (close_15m[-21] + 1e-10)\n"
        code += f"            if _roc_1m > 0 and _roc_5m > 0 and _roc_15m > 0:\n"
        code += f"                {signal_dict}['{name}'] = 1\n"
        code += f"            elif _roc_1m < 0 and _roc_5m < 0 and _roc_15m < 0:\n"
        code += f"                {signal_dict}['{name}'] = -1\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 18:
        # MTF18: RSI斜率共振 (RSI(14)的5期斜率方向一致)
        code += f"        # {name}: RSI斜率共振 (SMA-RSI斜率方向一致)\n"
        code += f"        # 计算当前和5期前的RSI，用差值作为斜率\n"
        code += f"        _rsi_now_1m = self._compute_sma_rsi(close_1m, 14)\n"
        code += f"        _rsi_now_5m = self._compute_sma_rsi(close_5m, 14)\n"
        code += f"        _rsi_now_15m = self._compute_sma_rsi(close_15m, 14)\n"
        code += f"        _rsi_prev_1m = self._compute_sma_rsi(close_1m[:-5], 14) if len(close_1m) > 5 else _rsi_now_1m\n"
        code += f"        _rsi_prev_5m = self._compute_sma_rsi(close_5m[:-5], 14) if len(close_5m) > 5 else _rsi_now_5m\n"
        code += f"        _rsi_prev_15m = self._compute_sma_rsi(close_15m[:-5], 14) if len(close_15m) > 5 else _rsi_now_15m\n"
        code += f"        _slope_1m = _rsi_now_1m - _rsi_prev_1m\n"
        code += f"        _slope_5m = _rsi_now_5m - _rsi_prev_5m\n"
        code += f"        _slope_15m = _rsi_now_15m - _rsi_prev_15m\n"
        code += f"        if _slope_1m > 0 and _slope_5m > 0 and _slope_15m > 0:\n"
        code += f"            {signal_dict}['{name}'] = 1\n"
        code += f"        elif _slope_1m < 0 and _slope_5m < 0 and _slope_15m < 0:\n"
        code += f"            {signal_dict}['{name}'] = -1\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 19:
        # MTF19: 价格动量(5期)共振
        code += f"        # {name}: 价格动量共振 (三周期close-close[-5]方向一致)\n"
        code += f"        if len(close_1m) >= 6 and len(close_5m) >= 6 and len(close_15m) >= 6:\n"
        code += f"            _mom_1m = close_1m[-1] - close_1m[-6]\n"
        code += f"            _mom_5m = close_5m[-1] - close_5m[-6]\n"
        code += f"            _mom_15m = close_15m[-1] - close_15m[-6]\n"
        code += f"            if _mom_1m > 0 and _mom_5m > 0 and _mom_15m > 0:\n"
        code += f"                {signal_dict}['{name}'] = 1\n"
        code += f"            elif _mom_1m < 0 and _mom_5m < 0 and _mom_15m < 0:\n"
        code += f"                {signal_dict}['{name}'] = -1\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif mtf_num == 20:
        # MTF20: ROC(10) + RSI(14)斜率 双重确认共振
        code += f"        # {name}: ROC+RSI双重共振 (ROC>0 AND RSI斜率>0, 三周期一致)\n"
        code += f"        if len(close_1m) >= 11 and len(close_5m) >= 11 and len(close_15m) >= 11:\n"
        code += f"            _roc_1m = (close_1m[-1] - close_1m[-11]) / (close_1m[-11] + 1e-10)\n"
        code += f"            _roc_5m = (close_5m[-1] - close_5m[-11]) / (close_5m[-11] + 1e-10)\n"
        code += f"            _roc_15m = (close_15m[-1] - close_15m[-11]) / (close_15m[-11] + 1e-10)\n"
        code += f"            _rsi_now_1m = self._compute_sma_rsi(close_1m, 14)\n"
        code += f"            _rsi_now_5m = self._compute_sma_rsi(close_5m, 14)\n"
        code += f"            _rsi_now_15m = self._compute_sma_rsi(close_15m, 14)\n"
        code += f"            _rsi_prev_1m = self._compute_sma_rsi(close_1m[:-5], 14) if len(close_1m) > 5 else _rsi_now_1m\n"
        code += f"            _rsi_prev_5m = self._compute_sma_rsi(close_5m[:-5], 14) if len(close_5m) > 5 else _rsi_now_5m\n"
        code += f"            _rsi_prev_15m = self._compute_sma_rsi(close_15m[:-5], 14) if len(close_15m) > 5 else _rsi_now_15m\n"
        code += f"            _rs1 = _rsi_now_1m - _rsi_prev_1m\n"
        code += f"            _rs5 = _rsi_now_5m - _rsi_prev_5m\n"
        code += f"            _rs15 = _rsi_now_15m - _rsi_prev_15m\n"
        code += f"            _bull = (_roc_1m > 0 and _roc_5m > 0 and _roc_15m > 0 and\n"
        code += f"                     _rs1 > 0 and _rs5 > 0 and _rs15 > 0)\n"
        code += f"            _bear = (_roc_1m < 0 and _roc_5m < 0 and _roc_15m < 0 and\n"
        code += f"                     _rs1 < 0 and _rs5 < 0 and _rs15 < 0)\n"
        code += f"            {signal_dict}['{name}'] = 1 if _bull else (-1 if _bear else 0)\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    else:
        # 未知MTF编号
        code += f"        # {name}: 未知MTF编号{mtf_num}，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"

    return code


def _get_p0_signal_expression(factor_name: str) -> str:
    """
    根据fitness.py信号规则返回P0因子的信号映射表达式

    优先级匹配（与fitness.py generate_single_factor_signal一致）:
    1. 'cross' or 'golden' → +1 (包括death_cross，因为含'cross')
    2. 'death' → -1
    3. 'long_signal_combo' → +1
    4. 'short_signal_combo' → -1
    5. 默认 → value>0→+1 (P0二值因子简化为 value==1→+1)

    参数:
        factor_name: 完整因子名称（含周期后缀）

    返回:
        str: 信号表达式字符串
    """
    if 'cross' in factor_name or 'golden' in factor_name:
        return "1 if _p0_val else 0"
    elif 'death' in factor_name:
        return "-1 if _p0_val else 0"
    elif 'long_signal_combo' in factor_name:
        return "1 if _p0_val else 0"
    elif 'short_signal_combo' in factor_name:
        return "-1 if _p0_val else 0"
    else:
        # 默认规则: P0因子值为0/1，>0 → +1
        return "1 if _p0_val else 0"


def _generate_p0_factor_code(factor_info: Dict, signal_dict: str) -> str:
    """
    为P0类因子生成正确的信号计算代码

    P0因子必须使用layer3_p0_calculator.py中的完整公式，
    而不是匹配通用指标处理器（如MACD/CCI等）。

    支持P1-P11全部P0因子类型:
    - P1: DMA趋势
    - P2: MACD背离
    - P3: DKX趋势
    - P4: sKDJ极端
    - P5: KDJ金叉/死叉
    - P6: CCI极端 (阈值±200)
    - P7: SAR反转
    - P8: 多空共识 (RSI+MACD+KDJ三重确认)
    - P10: 做多信号组合 (DKX金叉+KDJ超买)
    - P11: 做空信号组合 (DKX死叉+KDJ超卖)

    参数:
        factor_info: 因子信息字典
        signal_dict: 信号存储字典名称

    返回:
        str: Python代码字符串
    """
    name = factor_info['name']
    base = factor_info['base_name']
    signal_expr = _get_p0_signal_expression(name)

    code = ''

    # P1: DMA因子
    if '_p1_' in base:
        if 'strength' in base:
            # P0_p1_dma_strength: 连续值 = (DMA - MADMA) / close
            # 信号规则: >0 → +1, <0 → -1
            code += f"        # {name}: P0_P1 DMA强度 (DMA - MADMA) / close\n"
            code += f"        _ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        _ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        _dma = _ma10 - _ma50\n"
            code += f"        _madma = talib.SMA(_dma, timeperiod=10)\n"
            code += f"        if not np.isnan(_madma[-1]) and close[-1] > 0:\n"
            code += f"            _strength = (_dma[-1] - _madma[-1]) / close[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _strength > 0 else (-1 if _strength < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'bearish' in base:
            code += f"        # {name}: P0_P1 DMA空头 (DMA < MADMA)\n"
            code += f"        _ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        _ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        _dma = _ma10 - _ma50\n"
            code += f"        _madma = talib.SMA(_dma, timeperiod=10)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_madma[-1]) and _dma[-1] < _madma[-1]) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        else:
            code += f"        # {name}: P0_P1 DMA多头 (DMA > MADMA)\n"
            code += f"        _ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        _ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        _dma = _ma10 - _ma50\n"
            code += f"        _madma = talib.SMA(_dma, timeperiod=10)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_madma[-1]) and _dma[-1] > _madma[-1]) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"

    # P2: MACD divergence (3 sub-factors)
    elif '_p2_' in base:
        if 'divergence_strength_high' in base:
            # P0_p2_divergence_strength_high: continuous float = price_gain - macd_decline
            # Source: layer3_p0_calculator.py
            code += f"        # {name}: P0_P2 divergence_strength_high\n"
            code += f"        _macd, _signal, _hist = talib.MACD(close)\n"
            code += f"        _div_window = 5\n"
            code += f"        if len(close) >= _div_window + 1 and not np.isnan(_hist[-1]) and not np.isnan(_hist[-1 - _div_window]):\n"
            code += f"            _price_gain = (close[-1] - close[-1 - _div_window]) / (close[-1 - _div_window] + 1e-10)\n"
            code += f"            _macd_decline = (_hist[-1] - _hist[-1 - _div_window]) / (abs(_hist[-1 - _div_window]) + 1e-6)\n"
            code += f"            _p0_val = _price_gain - _macd_decline\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _p0_val > 0 else (-1 if _p0_val < 0 else 0)\n\n"
        elif 'divergence_strength_low' in base:
            # P0_p2_divergence_strength_low: continuous float = macd_rise - price_loss
            code += f"        # {name}: P0_P2 divergence_strength_low\n"
            code += f"        _macd, _signal, _hist = talib.MACD(close)\n"
            code += f"        _div_window = 5\n"
            code += f"        if len(close) >= _div_window + 1 and not np.isnan(_hist[-1]) and not np.isnan(_hist[-1 - _div_window]):\n"
            code += f"            _price_loss = (close[-1] - close[-1 - _div_window]) / (close[-1 - _div_window] + 1e-10)\n"
            code += f"            _macd_rise = (_hist[-1] - _hist[-1 - _div_window]) / (abs(_hist[-1 - _div_window]) + 1e-6)\n"
            code += f"            _p0_val = _macd_rise - _price_loss\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _p0_val > 0 else (-1 if _p0_val < 0 else 0)\n\n"
        elif 'macd_divergence' in base:
            # P0_p2_macd_divergence: discrete ternary (bullish=+1, bearish=-1)
            code += f"        # {name}: P0_P2 MACD divergence\n"
            code += f"        _macd, _signal, _hist = talib.MACD(close)\n"
            code += f"        if not np.isnan(_hist[-1]) and not np.isnan(_hist[-2]):\n"
            code += f"            _price_new_high = close[-1] >= np.max(close[-20:])\n"
            code += f"            _price_new_low = close[-1] <= np.min(close[-20:])\n"
            code += f"            _macd_falling = _hist[-1] < _hist[-2]\n"
            code += f"            _macd_rising = _hist[-1] > _hist[-2]\n"
            code += f"            if _price_new_low and _macd_rising:\n"
            code += f"                _p0_val = 1\n"
            code += f"            elif _price_new_high and _macd_falling:\n"
            code += f"                _p0_val = -1\n"
            code += f"            else:\n"
            code += f"                _p0_val = 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = _p0_val\n\n"
        else:
            # Unknown P2 variant, fallback
            code += f"        # {name}: P0_P2 unknown variant\n"
            code += f"        _macd, _signal, _hist = talib.MACD(close)\n"
            code += f"        if not np.isnan(_hist[-1]) and not np.isnan(_hist[-2]):\n"
            code += f"            _price_new_high = close[-1] >= np.max(close[-20:])\n"
            code += f"            _price_new_low = close[-1] <= np.min(close[-20:])\n"
            code += f"            _macd_falling = _hist[-1] < _hist[-2]\n"
            code += f"            _macd_rising = _hist[-1] > _hist[-2]\n"
            code += f"            if _price_new_low and _macd_rising:\n"
            code += f"                _p0_val = 1\n"
            code += f"            elif _price_new_high and _macd_falling:\n"
            code += f"                _p0_val = -1\n"
            code += f"            else:\n"
            code += f"                _p0_val = 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = _p0_val\n\n"

    # P3: DKX趋势因子 (TYP = (3*close + open + high + low) / 6, DKX周期=20, MADKX周期=10)
    elif '_p3_' in base:
        if 'bearish' in base:
            code += f"        # {name}: P0_P3 DKX空头趋势 (DKX < MADKX)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_madkx[-1]) and _dkx[-1] < _madkx[-1]) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        else:
            code += f"        # {name}: P0_P3 DKX多头趋势 (DKX > MADKX)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_madkx[-1]) and _dkx[-1] > _madkx[-1]) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"

    # P4: sKDJ极端因子 (自定义KDJ 2/3平滑)
    # skdj_k_extreme用K值, skdj_d_extreme用D值
    # 超卖(<20)→+1(看涨), 超买(>80)→-1(看跌), 其他→0
    elif '_p4_' in base:
        if 'skdj_d' in base:
            # P0_p4_skdj_d_extreme: 用D值判断极端
            code += f"        # {name}: P0_P4 sKDJ D极端 (D<20→+1超卖看涨, D>80→-1超买看跌)\n"
            code += f"        _k, _d = self._compute_kdj_kd(high, low, close, period=9)\n"
            code += f"        if _d < 20:\n"
            code += f"            {signal_dict}['{name}'] = 1\n"
            code += f"        elif _d > 80:\n"
            code += f"            {signal_dict}['{name}'] = -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # P0_p4_skdj_k_extreme: 用K值判断极端
            code += f"        # {name}: P0_P4 sKDJ K极端 (K<20→+1超卖看涨, K>80→-1超买看跌)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if _k < 20:\n"
            code += f"            {signal_dict}['{name}'] = 1\n"
            code += f"        elif _k > 80:\n"
            code += f"            {signal_dict}['{name}'] = -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P5: KDJ金叉/死叉因子
    elif '_p5_' in base:
        if 'death' in base:
            code += f"        # {name}: P0_P5 KDJ死叉 (K下穿D)\n"
            code += f"        _k, _d = self._compute_kdj_kd(high, low, close, period=9)\n"
            code += f"        _k_prev, _d_prev = self._compute_kdj_kd(high[:-1], low[:-1], close[:-1], period=9)\n"
            code += f"        _p0_val = 1 if (_k < _d and _k_prev >= _d_prev) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        else:
            code += f"        # {name}: P0_P5 KDJ金叉 (K上穿D)\n"
            code += f"        _k, _d = self._compute_kdj_kd(high, low, close, period=9)\n"
            code += f"        _k_prev, _d_prev = self._compute_kdj_kd(high[:-1], low[:-1], close[:-1], period=9)\n"
            code += f"        _p0_val = 1 if (_k > _d and _k_prev <= _d_prev) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"

    # P6: CCI极端因子 (阈值±200，不是±100！)
    elif '_p6_' in base:
        if 'high' in base:
            code += f"        # {name}: P0_P6 CCI超买极端 (CCI > 200)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_cci[-1]) and _cci[-1] > 200) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'low' in base:
            code += f"        # {name}: P0_P6 CCI超卖极端 (CCI < -200)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        _p0_val = 1 if (not np.isnan(_cci[-1]) and _cci[-1] < -200) else 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'reversal' in base:
            # P6 cci_reversal: CCI从极端区回归 (需要前bar比较)
            # 从低位回升(前bar < -200, 当前bar >= -200) → +1
            # 从高位回落(前bar > 200, 当前bar <= 200) → -1
            code += f"        # {name}: P0_P6 CCI反转 (从极端区回归)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        _cci_prev = talib.CCI(high[:-1], low[:-1], close[:-1], timeperiod=14)\n"
            code += f"        if len(_cci) >= 1 and len(_cci_prev) >= 1 and not np.isnan(_cci[-1]) and not np.isnan(_cci_prev[-1]):\n"
            code += f"            if _cci_prev[-1] < -200 and _cci[-1] >= -200:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _cci_prev[-1] > 200 and _cci[-1] <= 200:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # P6 cci_extreme (默认): CCI极端ternary信号
            # CCI < -200 → +1 (超卖看涨)
            # CCI > +200 → -1 (超买看跌)
            # 否则 → 0
            code += f"        # {name}: P0_P6 CCI极端 (ternary: 超卖+1/超买-1)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        if not np.isnan(_cci[-1]):\n"
            code += f"            if _cci[-1] < -200:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _cci[-1] > 200:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P7: SAR反转因子
    elif '_p7_' in base:
        if 'bullish' in base:
            code += f"        # {name}: P0_P7 SAR多头反转 (价格上穿SAR)\n"
            code += f"        _sar = talib.SAR(high, low)\n"
            code += f"        if not np.isnan(_sar[-1]) and not np.isnan(_sar[-2]):\n"
            code += f"            _p0_val = 1 if (close[-1] > _sar[-1] and close[-2] <= _sar[-2]) else 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'bearish' in base:
            code += f"        # {name}: P0_P7 SAR空头反转 (价格下穿SAR)\n"
            code += f"        _sar = talib.SAR(high, low)\n"
            code += f"        if not np.isnan(_sar[-1]) and not np.isnan(_sar[-2]):\n"
            code += f"            _p0_val = 1 if (close[-1] < _sar[-1] and close[-2] >= _sar[-2]) else 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'reversal' in base:
            # P7 sar_reversal: 穿越事件（瞬时），非持续趋势
            # 权威定义(layer3_p0_calculator.py):
            #   rev_up = (close[t] > sar[t]) & (close[t-1] <= sar[t-1]) → +1
            #   rev_down = (close[t] < sar[t]) & (close[t-1] >= sar[t-1]) → -1
            code += f"        # {name}: P0_P7 SAR穿越事件 (reversal, 瞬时双向)\n"
            code += f"        _sar = talib.SAR(high, low)\n"
            code += f"        if len(_sar) >= 2 and not np.isnan(_sar[-1]) and not np.isnan(_sar[-2]):\n"
            code += f"            if close[-1] > _sar[-1] and close[-2] <= _sar[-2]:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif close[-1] < _sar[-1] and close[-2] >= _sar[-2]:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'distance' in base:
            # P7 sar_distance: (close - sar) / close 归一化距离
            # 信号规则: >0 → +1, <0 → -1
            code += f"        # {name}: P0_P7 SAR距离 (distance, 双向)\n"
            code += f"        _sar = talib.SAR(high, low)\n"
            code += f"        if not np.isnan(_sar[-1]):\n"
            code += f"            _dist = (close[-1] - _sar[-1]) / close[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _dist > 0 else (-1 if _dist < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # P7 sar_trend (默认fallback): SAR在价格下方(多头)=+1, 上方(空头)=-1
            code += f"        # {name}: P0_P7 SAR趋势 (trend, 双向)\n"
            code += f"        _sar = talib.SAR(high, low)\n"
            code += f"        if not np.isnan(_sar[-1]):\n"
            code += f"            {signal_dict}['{name}'] = 1 if close[-1] > _sar[-1] else (-1 if close[-1] < _sar[-1] else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P8: 多空共识因子 (RSI+MACD+KDJ三重确认)
    elif '_p8_' in base:
        if 'signal_strength' in base:
            # P0_p8_signal_strength: 连续值 = sum(rsi_bull-rsi_bear + macd_bull-macd_bear + kdj_bull-kdj_bear)
            # 范围: -3 到 +3, 信号规则: >0 → +1, <0 → -1
            code += f"        # {name}: P0_P8 信号强度 (RSI+MACD+KDJ共振, 范围-3~+3)\n"
            code += f"        _rsi = talib.RSI(close, timeperiod=14)\n"
            code += f"        _, _, _hist = talib.MACD(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if not np.isnan(_rsi[-1]) and not np.isnan(_hist[-1]):\n"
            code += f"            _rsi_score = (1 if _rsi[-1] > 50 else 0) - (1 if _rsi[-1] < 50 else 0)\n"
            code += f"            _macd_score = (1 if _hist[-1] > 0 else 0) - (1 if _hist[-1] < 0 else 0)\n"
            code += f"            _kdj_score = (1 if _k > 50 else 0) - (1 if _k < 50 else 0)\n"
            code += f"            _strength = _rsi_score + _macd_score + _kdj_score\n"
            code += f"            {signal_dict}['{name}'] = 1 if _strength > 0 else (-1 if _strength < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'bearish' in base:
            code += f"        # {name}: P0_P8 空头共识 (RSI<50 AND MACD柱<0 AND KDJ_K<50)\n"
            code += f"        _rsi = talib.RSI(close, timeperiod=14)\n"
            code += f"        _, _, _hist = talib.MACD(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if not np.isnan(_rsi[-1]) and not np.isnan(_hist[-1]):\n"
            code += f"            _p0_val = 1 if (_rsi[-1] < 50 and _hist[-1] < 0 and _k < 50) else 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'bullish' in base:
            code += f"        # {name}: P0_P8 多头共识 (RSI>50 AND MACD柱>0 AND KDJ_K>50)\n"
            code += f"        _rsi = talib.RSI(close, timeperiod=14)\n"
            code += f"        _, _, _hist = talib.MACD(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if not np.isnan(_rsi[-1]) and not np.isnan(_hist[-1]):\n"
            code += f"            _p0_val = 1 if (_rsi[-1] > 50 and _hist[-1] > 0 and _k > 50) else 0\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"
        elif 'triple_extreme' in base:
            # P0_p8_triple_extreme: RSI<30+hist<0+K<20->+1, RSI>70+hist>0+K>80->-1
            code += f"        # {name}: P0_P8 triple_extreme (oversold->+1, overbought->-1)\n"
            code += f"        _rsi = self._compute_sma_rsi(close, period=14)\n"
            code += f"        _hist_cur, _hist_prev = self._compute_ema_macd_hist(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if _rsi < 30 and _hist_cur < 0 and _k < 20:\n"
            code += f"            {signal_dict}['{name}'] = 1\n"
            code += f"        elif _rsi > 70 and _hist_cur > 0 and _k > 80:\n"
            code += f"            {signal_dict}['{name}'] = -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'consensus' in base:
            # P0_p8_consensus: RSI>50+hist>0+K>50->+1, RSI<50+hist<0+K<50->-1
            code += f"        # {name}: P0_P8 consensus (bull->+1, bear->-1)\n"
            code += f"        _rsi = self._compute_sma_rsi(close, period=14)\n"
            code += f"        _hist_cur, _hist_prev = self._compute_ema_macd_hist(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if _rsi > 50 and _hist_cur > 0 and _k > 50:\n"
            code += f"            {signal_dict}['{name}'] = 1\n"
            code += f"        elif _rsi < 50 and _hist_cur < 0 and _k < 50:\n"
            code += f"            {signal_dict}['{name}'] = -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # P0_P8 fallback: consensus logic
            code += f"        # {name}: P0_P8 fallback\n"
            code += f"        _rsi = self._compute_sma_rsi(close, period=14)\n"
            code += f"        _hist_cur, _hist_prev = self._compute_ema_macd_hist(close)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if _rsi > 50 and _hist_cur > 0 and _k > 50:\n"
            code += f"            {signal_dict}['{name}'] = 1\n"
            code += f"        elif _rsi < 50 and _hist_cur < 0 and _k < 50:\n"
            code += f"            {signal_dict}['{name}'] = -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P10: 信号组合 (v3.0 ternary: DKX金叉&K>80=+1, DKX死叉&K<20=-1, 其他=0)
    # DKX公式: TYP = (3*close + open + high + low) / 6, DKX = SMA(TYP, 20), MADKX = SMA(DKX, 10)
    elif '_p10_' in base:
        code += f"        # {name}: P0_P10 信号组合 (金叉&K>80=+1, 死叉&K<20=-1)\n"
        code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
        code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
        code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
        code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
        code += f"        if not np.isnan(_madkx[-1]) and not np.isnan(_madkx[-2]):\n"
        code += f"            _dkx_golden = _dkx[-1] > _madkx[-1] and _dkx[-2] <= _madkx[-2]\n"
        code += f"            _dkx_death = _dkx[-1] < _madkx[-1] and _dkx[-2] >= _madkx[-2]\n"
        code += f"            if _dkx_golden and _k > 80:\n"
        code += f"                {signal_dict}['{name}'] = 1\n"
        code += f"            elif _dkx_death and _k < 20:\n"
        code += f"                {signal_dict}['{name}'] = -1\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P11: 做空信号组合 (DKX死叉 AND KDJ_K < 20)
    # DKX公式: TYP = (3*close + open + high + low) / 6, DKX = SMA(TYP, 20), MADKX = SMA(DKX, 10)
    elif '_p11_' in base:
        code += f"        # {name}: P0_P11 做空信号组合 (DKX死叉 AND KDJ_K<20)\n"
        code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
        code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
        code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
        code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
        code += f"        if not np.isnan(_madkx[-1]) and not np.isnan(_madkx[-2]):\n"
        code += f"            _dkx_death = _dkx[-1] < _madkx[-1] and _dkx[-2] >= _madkx[-2]\n"
        code += f"            _p0_val = 1 if (_dkx_death and _k < 20) else 0\n"
        code += f"        else:\n"
        code += f"            _p0_val = 0\n"
        code += f"        {signal_dict}['{name}'] = {signal_expr}\n\n"


    # P12: MACD粘合+DKX方向因子 (2个子变体)
    # 权威定义: is_squeeze = |MACD_line| < 0.3 * ATR14(SMA), 信号 = is_squeeze * dkx_dir
    elif '_p12_' in base:
        if 'squeeze_dkx' in base:
            # P0_p12_macd_squeeze_dkx: 粘合+DKX金叉→+1, 粘合+DKX死叉→-1 (稀疏事件)
            code += f"        # {name}: P0_P12 MACD粘合+DKX金叉/死叉\n"
            code += f"        _p12_ema_fast = talib.EMA(close, timeperiod=12)\n"
            code += f"        _p12_ema_slow = talib.EMA(close, timeperiod=26)\n"
            code += f"        _p12_macd_l = _p12_ema_fast - _p12_ema_slow\n"
            code += f"        _p12_tr = talib.TRANGE(high, low, close)\n"
            code += f"        _p12_atr14 = talib.SMA(_p12_tr, timeperiod=14)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        if (not np.isnan(_p12_macd_l[-1]) and not np.isnan(_p12_atr14[-1]) and _p12_atr14[-1] > 0\n"
            code += f"                and not np.isnan(_madkx[-1]) and not np.isnan(_madkx[-2])):\n"
            code += f"            _is_squeeze = abs(_p12_macd_l[-1]) < 0.3 * _p12_atr14[-1]\n"
            code += f"            _dkx_golden = _dkx[-1] > _madkx[-1] and _dkx[-2] <= _madkx[-2]\n"
            code += f"            _dkx_death = _dkx[-1] < _madkx[-1] and _dkx[-2] >= _madkx[-2]\n"
            code += f"            if _is_squeeze and _dkx_golden:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _is_squeeze and _dkx_death:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # P0_p12_macd_squeeze_state: 粘合态×DKX方向 (持续方向型)
            code += f"        # {name}: P0_P12 MACD粘合态 x DKX方向\n"
            code += f"        _p12_ema_fast = talib.EMA(close, timeperiod=12)\n"
            code += f"        _p12_ema_slow = talib.EMA(close, timeperiod=26)\n"
            code += f"        _p12_macd_l = _p12_ema_fast - _p12_ema_slow\n"
            code += f"        _p12_tr = talib.TRANGE(high, low, close)\n"
            code += f"        _p12_atr14 = talib.SMA(_p12_tr, timeperiod=14)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        if not np.isnan(_p12_macd_l[-1]) and not np.isnan(_p12_atr14[-1]) and _p12_atr14[-1] > 0 and not np.isnan(_madkx[-1]):\n"
            code += f"            _is_squeeze = abs(_p12_macd_l[-1]) < 0.3 * _p12_atr14[-1]\n"
            code += f"            _dkx_dir = 1 if _dkx[-1] > _madkx[-1] else (-1 if _dkx[-1] < _madkx[-1] else 0)\n"
            code += f"            {signal_dict}['{name}'] = _dkx_dir if _is_squeeze else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # P15: ATR先放后缩+趋势因子
    elif '_p15_' in base:
        if 'squeeze_trend' in base:
            code += f"        # {name}: P0_P15 ATR squeeze + DMA趋势方向\n"
            code += f"        _tr = talib.TRANGE(high, low, close)\n"
            code += f"        _atr = talib.SMA(_tr, timeperiod=14)\n"
            code += f"        _atr_ma50 = talib.SMA(_atr, timeperiod=50)\n"
            code += f"        _atr_max20 = talib.MAX(_atr, timeperiod=20)\n"
            code += f"        _dma_short = talib.SMA(close, timeperiod=10)\n"
            code += f"        _dma_long = talib.SMA(close, timeperiod=50)\n"
            code += f"        _dma_arr = _dma_short - _dma_long\n"
            code += f"        _madma = talib.SMA(_dma_arr, timeperiod=10)\n"
            code += f"        if (not np.isnan(_atr[-1]) and not np.isnan(_atr_ma50[-1])\n"
            code += f"                and not np.isnan(_atr_max20[-1]) and _atr_max20[-1] > 0\n"
            code += f"                and not np.isnan(_madma[-1])):\n"
            code += f"            _decline = (_atr_max20[-1] - _atr[-1]) / _atr_max20[-1]\n"
            code += f"            _is_squeeze = 1.0 if (_atr[-1] > _atr_ma50[-1] * 0.8 and _decline > 0.15) else 0.0\n"
            code += f"            _dma_val = _dma_short[-1] - _dma_long[-1]\n"
            code += f"            _dma_dir = 1.0 if _dma_val > _madma[-1] else (-1.0 if _dma_val < _madma[-1] else 0.0)\n"
            code += f"            _p0_val = int(_is_squeeze * _dma_dir)\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = _p0_val\n\n"
        elif 'decline_ratio' in base:
            code += f"        # {name}: P0_P15 ATR回落比例三值化\n"
            code += f"        _tr = talib.TRANGE(high, low, close)\n"
            code += f"        _atr = talib.SMA(_tr, timeperiod=14)\n"
            code += f"        _atr_max20 = talib.MAX(_atr, timeperiod=20)\n"
            code += f"        if not np.isnan(_atr[-1]) and not np.isnan(_atr_max20[-1]) and _atr_max20[-1] > 0:\n"
            code += f"            _decline = (_atr_max20[-1] - _atr[-1]) / _atr_max20[-1]\n"
            code += f"            _p0_val = 1 if _decline > 0.2 else (-1 if _decline < 0.02 else 0)\n"
            code += f"        else:\n"
            code += f"            _p0_val = 0\n"
            code += f"        {signal_dict}['{name}'] = _p0_val\n\n"
        else:
            code += f"        # {name}: P0_P15 未知子类型，默认为0\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # P16: DMA极端+均线回归因子
    elif '_p16_' in base:
        if 'dma_extreme_recovery' in base:
            code += f"        # {name}: P0_P16 DMA极值回升 (百分位极低+回升+DKX多=+1)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        _ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        _ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        if len(close) >= 100 and not np.isnan(_ma50[-1]) and not np.isnan(_madkx[-1]) and close[-1] > 0 and close[-2] > 0:\n"
            code += f"            _dma = _ma10 - _ma50\n"
            code += f"            _dma_norm = np.zeros(len(close))\n"
            code += f"            for _i in range(len(close)):\n"
            code += f"                if not np.isnan(_dma[_i]) and close[_i] > 0:\n"
            code += f"                    _dma_norm[_i] = _dma[_i] / close[_i]\n"
            code += f"            _recent = _dma_norm[-100:]\n"
            code += f"            _rmax, _rmin = np.max(_recent), np.min(_recent)\n"
            code += f"            _rng = _rmax - _rmin\n"
            code += f"            _dkx_dir = 1 if _dkx[-1] > _madkx[-1] else (-1 if _dkx[-1] < _madkx[-1] else 0)\n"
            code += f"            if _rng > 0:\n"
            code += f"                _pct = (_dma_norm[-1] - _rmin) / _rng\n"
            code += f"                if _pct < 0.2 and _dma_norm[-1] > _dma_norm[-2] and _dkx_dir == 1:\n"
            code += f"                    {signal_dict}['{name}'] = 1\n"
            code += f"                elif _pct > 0.8 and _dma_norm[-1] < _dma_norm[-2] and _dkx_dir == -1:\n"
            code += f"                    {signal_dict}['{name}'] = -1\n"
            code += f"                else:\n"
            code += f"                    {signal_dict}['{name}'] = 0\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'dkx_momentum_rebound' in base:
            code += f"        # {name}: P0_P16 DKX动量反弹 (DKX>MADKX方向变化+动量确认)\n"
            code += f"        _typical = (3.0 * close + open + high + low) / 6.0\n"
            code += f"        _dkx = talib.SMA(_typical, timeperiod=20)\n"
            code += f"        _madkx = talib.SMA(_dkx, timeperiod=10)\n"
            code += f"        if (not np.isnan(_dkx[-1]) and not np.isnan(_madkx[-1])\n"
            code += f"                and not np.isnan(_dkx[-2]) and not np.isnan(_madkx[-2])):\n"
            code += f"            _diff_curr = _dkx[-1] - _madkx[-1]\n"
            code += f"            _diff_prev = _dkx[-2] - _madkx[-2]\n"
            code += f"            if _diff_prev < 0 and _diff_curr > 0:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _diff_prev > 0 and _diff_curr < 0:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            code += f"        # {name}: P0_P16 未知子类型，默认为0\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # P17: CCI+KDJ+价格三重反转因子
    elif '_p17_' in base:
        if 'cci_kdj_fast_reversal' in base:
            code += f"        # {name}: P0_P17 CCI+KDJ+价格三重反转\n"
            code += f"        # CCI从-100回升 AND K>60 AND close上涨5bar → +1(三重看涨)\n"
            code += f"        # CCI从+100回落 AND K<40 AND close下跌5bar → -1(三重看跌)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        _k = self._compute_kdj_k(high, low, close, period=9)\n"
            code += f"        if (len(close) >= 7 and not np.isnan(_cci[-1]) and not np.isnan(_cci[-2])):\n"
            code += f"            _cci_recover_low = (_cci[-2] < -100 and _cci[-1] >= -100)\n"
            code += f"            _cci_recover_high = (_cci[-2] > 100 and _cci[-1] <= 100)\n"
            code += f"            _price_up = (close[-1] > close[-6])\n"
            code += f"            _price_down = (close[-1] < close[-6])\n"
            code += f"            if _cci_recover_low and _k > 60 and _price_up:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _cci_recover_high and _k < 40 and _price_down:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'cci_range' in base:
            code += f"        # {name}: P0_P17 CCI波幅活跃度\n"
            code += f"        # rolling20 CCI range / MA50(range) > 1.5 → +1(活跃)\n"
            code += f"        # rolling20 CCI range / MA50(range) < 0.5 → -1(沉寂)\n"
            code += f"        _cci = talib.CCI(high, low, close, timeperiod=14)\n"
            code += f"        _cci_max20 = talib.MAX(_cci, timeperiod=20)\n"
            code += f"        _cci_min20 = talib.MIN(_cci, timeperiod=20)\n"
            code += f"        _cci_range = _cci_max20 - _cci_min20\n"
            code += f"        _cci_range_ma50 = talib.SMA(_cci_range, timeperiod=50)\n"
            code += f"        if (not np.isnan(_cci_range[-1]) and not np.isnan(_cci_range_ma50[-1])\n"
            code += f"                and _cci_range_ma50[-1] > 0):\n"
            code += f"            _ratio = _cci_range[-1] / _cci_range_ma50[-1]\n"
            code += f"            if _ratio > 1.5:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _ratio < 0.5:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            code += f"        # {name}: P0_P17 未知子类型，默认为0\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # 未知P0因子类型
    else:
        code += f"        # {name}: P0未知类型，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"

    return code


# ============================================================================
# V类量价因子专用处理器
# ============================================================================

# V类因子参数表（与layer3_v_calculator.py完全一致）
V_PARAMS = {
    # V1-V5: 量价背离 (lookback, smooth)
    1: (10, 3), 2: (20, 5), 3: (40, 5), 4: (15, 3), 5: (30, 8),
    # V6-V10: 量能突破 (N, multiplier)
    6: (5, 1.5), 7: (10, 1.5), 8: (10, 2.0), 9: (20, 1.5), 10: (20, 2.0),
    # V11-V15: VWAP偏离 (period, threshold)
    11: (20, 2.0), 12: (40, 2.0), 13: (60, 2.0), 14: (20, 1.5), 15: (40, 2.5),
    # V16-V18: OBV交叉 MA周期
    16: 10, 17: 20, 18: 40,
    # V19-V20: OBV背离 lookback
    19: 20, 20: 40,
    # V21-V25: 量比ROC (base, roc_period, threshold)
    21: (10, 5, 0.8), 22: (20, 5, 0.8), 23: (10, 10, 1.0), 24: (20, 10, 1.2), 25: (30, 5, 1.0),
    # V26-V30: MFI极值 (period, overbought, oversold)
    26: (14, 70, 30), 27: (14, 65, 35), 28: (10, 70, 30), 29: (10, 65, 35), 30: (20, 60, 40),
}


def _generate_v_factor_code(factor_info: Dict, signal_dict: str) -> str:
    """
    为V类量价因子生成VnPy策略中的信号计算代码

    V类因子来自layer3_v_calculator.py，共30个，分6组:
      V1-V5:   量价背离 (价格新高/低但量递减)
      V6-V10:  量能突破 (成交量突破均量N倍)
      V11-V15: VWAP偏离 (价格偏离VWAP的z-score)
      V16-V18: OBV交叉 (OBV上/下穿MA)
      V19-V20: OBV背离 (OBV-价格背离)
      V21-V25: 量比ROC (量比变化率方向)
      V26-V30: MFI极值 (MFI超买超卖)

    参数:
        factor_info: 因子信息字典 {'name', 'base_name', 'period', ...}
        signal_dict: 信号存储字典名称

    返回:
        str: Python代码字符串
    """
    name = factor_info['name']
    base = factor_info['base_name']
    code = ''

    # 提取V因子编号: "V1_vol_price_div" → 1
    v_num_str = base[1:].split('_')[0]
    if not v_num_str.isdigit():
        code += f"        # {name}: V类因子编号解析失败，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"
        return code

    v_num = int(v_num_str)

    if v_num < 1 or v_num > 30:
        code += f"        # {name}: V类因子编号 {v_num} 超出范围(1-30)，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"
        return code

    # ------------------------------------------------------------------
    # V1-V5: 量价背离
    # 价格创lookback新高但成交量递减(最近smooth根 < 之前smooth根*0.85) → -1
    # 价格创lookback新低但成交量递减 → +1
    # ------------------------------------------------------------------
    if 1 <= v_num <= 5:
        lookback, smooth = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num}量价背离 (lookback={lookback}, smooth={smooth})\n"
        code += f"        _lb = {lookback}\n"
        code += f"        _sm = {smooth}\n"
        code += f"        if len(close) >= _lb + _sm:\n"
        code += f"            _price_max = np.max(close[-_lb:])\n"
        code += f"            _price_min = np.min(close[-_lb:])\n"
        code += f"            _is_new_high = close[-1] >= _price_max\n"
        code += f"            _is_new_low = close[-1] <= _price_min\n"
        code += f"            _vol_recent = np.sum(volume[-_sm:])\n"
        code += f"            _vol_prev = np.sum(volume[-2*_sm:-_sm])\n"
        code += f"            _vol_declining = _vol_recent < _vol_prev * 0.85\n"
        code += f"            if _is_new_high and _vol_declining:\n"
        code += f"                {signal_dict}['{name}'] = -1  # 看跌背离\n"
        code += f"            elif _is_new_low and _vol_declining:\n"
        code += f"                {signal_dict}['{name}'] = 1   # 看涨背离\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V6-V10: 量能突破
    # volume > SMA(volume, N) * mult 且价格上涨 → +1
    # volume > SMA(volume, N) * mult 且价格下跌 → -1
    # ------------------------------------------------------------------
    elif 6 <= v_num <= 10:
        n_period, mult = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num}量能突破 (N={n_period}, mult={mult})\n"
        code += f"        _vol_ma = talib.SMA(volume, timeperiod={n_period})\n"
        code += f"        if not np.isnan(_vol_ma[-1]) and _vol_ma[-1] > 0:\n"
        code += f"            _vol_break = volume[-1] > _vol_ma[-1] * {mult}\n"
        code += f"            _price_chg = close[-1] - close[-2]\n"
        code += f"            if _vol_break and _price_chg > 0:\n"
        code += f"                {signal_dict}['{name}'] = 1   # 放量上攻\n"
        code += f"            elif _vol_break and _price_chg < 0:\n"
        code += f"                {signal_dict}['{name}'] = -1  # 放量下杀\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V11-V15: VWAP偏离 (rolling VWAP版本, 2026-02-26修复)
    # 权威定义(layer3_v_calculator.py):
    #   vwap[i] = sum(close[i-p+1:i+1]*vol[i-p+1:i+1]) / sum(vol[i-p+1:i+1])
    #   deviation[i] = close[i] - vwap[i]  (每bar有独立rolling VWAP)
    #   dev_std = rolling_std(deviation, period)
    #   z = deviation[-1] / dev_std[-1]
    # 旧bug: 单一标量VWAP→deviation全部对同一VWAP→std偏大→信号丢失
    # 修复: 循环计算period个独立rolling VWAP, 需要2*period-1根bar
    # ------------------------------------------------------------------
    elif 11 <= v_num <= 15:
        period, threshold = V_PARAMS[v_num]
        need_bars = 2 * period - 1
        code += f"        # {name}: V{v_num} VWAP偏离-rolling (period={period}, threshold={threshold})\n"
        code += f"        if len(close) >= {need_bars}:\n"
        code += f"            # 计算{period}个独立的rolling VWAP值\n"
        code += f"            _vwap_arr = np.empty({period})\n"
        code += f"            _c = close[-{need_bars}:]\n"
        code += f"            _v = volume[-{need_bars}:]\n"
        code += f"            for _k in range({period}):\n"
        code += f"                _seg_c = _c[_k:_k+{period}]\n"
        code += f"                _seg_v = _v[_k:_k+{period}]\n"
        code += f"                _sum_v = np.sum(_seg_v)\n"
        code += f"                if _sum_v > 0:\n"
        code += f"                    _vwap_arr[_k] = np.sum(_seg_c * _seg_v) / _sum_v\n"
        code += f"                else:\n"
        code += f"                    _vwap_arr[_k] = _seg_c[-1]\n"
        code += f"            # deviation: 每个位置的close对应自己的rolling VWAP\n"
        code += f"            _close_tail = close[-{period}:]\n"
        code += f"            _dev_arr = _close_tail - _vwap_arr\n"
        code += f"            _dev_std = np.std(_dev_arr)\n"
        code += f"            if _dev_std > 1e-10:\n"
        code += f"                _z = _dev_arr[-1] / _dev_std\n"
        code += f"                if _z > {threshold}:\n"
        code += f"                    {signal_dict}['{name}'] = -1  # 均值回归看跌\n"
        code += f"                elif _z < -{threshold}:\n"
        code += f"                    {signal_dict}['{name}'] = 1   # 均值回归看涨\n"
        code += f"                else:\n"
        code += f"                    {signal_dict}['{name}'] = 0\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V16-V18: OBV交叉
    # OBV上穿SMA(OBV, period) → +1
    # OBV下穿SMA(OBV, period) → -1
    # ------------------------------------------------------------------
    elif 16 <= v_num <= 18:
        ma_period = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num} OBV交叉 (MA周期={ma_period})\n"
        code += f"        _obv = talib.OBV(close, volume)\n"
        code += f"        _obv_ma = talib.SMA(_obv, timeperiod={ma_period})\n"
        code += f"        if len(_obv) >= 2 and not np.isnan(_obv_ma[-1]) and not np.isnan(_obv_ma[-2]):\n"
        code += f"            if _obv[-1] > _obv_ma[-1] and _obv[-2] <= _obv_ma[-2]:\n"
        code += f"                {signal_dict}['{name}'] = 1   # OBV上穿MA\n"
        code += f"            elif _obv[-1] < _obv_ma[-1] and _obv[-2] >= _obv_ma[-2]:\n"
        code += f"                {signal_dict}['{name}'] = -1  # OBV下穿MA\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V19-V20: OBV背离
    # 价格接近新高(>=max*0.998)但OBV远低于新高(<max*0.90) → -1 看跌
    # 价格接近新低(<=min*1.002)但OBV远高于新低(>min*1.10) → +1 看涨
    # ------------------------------------------------------------------
    elif 19 <= v_num <= 20:
        lookback = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num} OBV背离 (lookback={lookback})\n"
        code += f"        _obv = talib.OBV(close, volume)\n"
        code += f"        if len(close) >= {lookback}:\n"
        code += f"            _p_max = np.max(close[-{lookback}:])\n"
        code += f"            _p_min = np.min(close[-{lookback}:])\n"
        code += f"            _o_max = np.max(_obv[-{lookback}:])\n"
        code += f"            _o_min = np.min(_obv[-{lookback}:])\n"
        code += f"            _near_high = close[-1] >= _p_max * 0.998\n"
        code += f"            _obv_not_high = _obv[-1] < _o_max * 0.90\n"
        code += f"            _near_low = close[-1] <= _p_min * 1.002\n"
        code += f"            _obv_not_low = _obv[-1] > _o_min * 1.10\n"
        code += f"            if _near_high and _obv_not_high:\n"
        code += f"                {signal_dict}['{name}'] = -1  # OBV-价格看跌背离\n"
        code += f"            elif _near_low and _obv_not_low:\n"
        code += f"                {signal_dict}['{name}'] = 1   # OBV-价格看涨背离\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V21-V25: 量比变化率
    # vol_ratio = volume / SMA(volume, base)
    # roc = (vol_ratio_now - vol_ratio_prev) / vol_ratio_prev
    # roc > threshold → +1 (资金加速流入)
    # roc < -threshold → -1 (资金加速流出)
    # ------------------------------------------------------------------
    elif 21 <= v_num <= 25:
        base_p, roc_p, thresh = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num}量比ROC (base={base_p}, roc={roc_p}, thresh={thresh})\n"
        code += f"        _vol_ma = talib.SMA(volume, timeperiod={base_p})\n"
        code += f"        if len(volume) >= {base_p} + {roc_p} and not np.isnan(_vol_ma[-1]) and not np.isnan(_vol_ma[-1-{roc_p}]):\n"
        code += f"            if _vol_ma[-1] > 0 and _vol_ma[-1-{roc_p}] > 0:\n"
        code += f"                _vr_now = volume[-1] / _vol_ma[-1]\n"
        code += f"                _vr_prev = volume[-1-{roc_p}] / _vol_ma[-1-{roc_p}]\n"
        code += f"                if _vr_prev > 0:\n"
        code += f"                    _roc = (_vr_now - _vr_prev) / _vr_prev\n"
        code += f"                    if _roc > {thresh}:\n"
        code += f"                        {signal_dict}['{name}'] = 1   # 量比加速上升\n"
        code += f"                    elif _roc < -{thresh}:\n"
        code += f"                        {signal_dict}['{name}'] = -1  # 量比加速下降\n"
        code += f"                    else:\n"
        code += f"                        {signal_dict}['{name}'] = 0\n"
        code += f"                else:\n"
        code += f"                    {signal_dict}['{name}'] = 0\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ------------------------------------------------------------------
    # V26-V30: MFI极值反转
    # MFI > overbought → -1 (超买看跌)
    # MFI < oversold → +1 (超卖看涨)
    # ------------------------------------------------------------------
    elif 26 <= v_num <= 30:
        period, ob, os_val = V_PARAMS[v_num]
        code += f"        # {name}: V{v_num} MFI极值 (period={period}, ob={ob}, os={os_val})\n"
        code += f"        _mfi = talib.MFI(high, low, close, volume, timeperiod={period})\n"
        code += f"        if not np.isnan(_mfi[-1]):\n"
        code += f"            if _mfi[-1] > {ob}:\n"
        code += f"                {signal_dict}['{name}'] = -1  # MFI超买\n"
        code += f"            elif _mfi[-1] < {os_val}:\n"
        code += f"                {signal_dict}['{name}'] = 1   # MFI超卖\n"
        code += f"            else:\n"
        code += f"                {signal_dict}['{name}'] = 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    else:
        code += f"        # {name}: V{v_num}未知编号，默认为0\n"
        code += f"        {signal_dict}['{name}'] = 0\n\n"

    return code


def _generate_factor_signal_code(factor_info: Dict, signal_dict: str) -> str:
    """
    为单个因子生成信号计算代码

    参数:
        factor_info: 因子信息字典
        signal_dict: 信号存储字典名称

    返回:
        str: Python代码字符串
    """
    name = factor_info['name']
    base = factor_info['base_name']

    code = ''

    # P0因子使用专用处理器（正确公式，避免落入通用指标处理器）
    if base.startswith('P0_'):
        return _generate_p0_factor_code(factor_info, signal_dict)

    # MTF多周期共振因子使用专用处理器（需要三个AM数据）
    if base.startswith('MTF'):
        return _generate_mtf_factor_code(factor_info, signal_dict)

    # V类量价因子使用专用处理器（来自layer3_v_calculator.py）
    if base.startswith('V') and len(base) > 1 and base[1:].split('_')[0].isdigit():
        return _generate_v_factor_code(factor_info, signal_dict)

    # 根据因子类型生成不同的计算逻辑
    # 注意: aroon/macd等特定指标的cross优先于通用golden/death cross
    # 通用金叉/死叉（仅限EMA类，不含aroon/macd等前缀）
    if ('golden_cross' in base or 'ema_golden' in base) and not any(x in base for x in ['aroon', 'macd', 'cci', 'dma', 'dkx']):
        code += f"        # {name}: EMA金叉信号\n"
        code += f"        _ema5 = talib.EMA(close, timeperiod=5)\n"
        code += f"        _ema20 = talib.EMA(close, timeperiod=20)\n"
        code += f"        if len(_ema5) >= 2 and not np.isnan(_ema20[-1]):\n"
        code += f"            _golden = _ema5[-1] > _ema20[-1] and _ema5[-2] <= _ema20[-2]\n"
        code += f"            {signal_dict}['{name}'] = 1 if _golden else 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    elif ('death_cross' in base or 'ema_death' in base) and not any(x in base for x in ['aroon', 'macd', 'cci', 'dma', 'dkx']):
        code += f"        # {name}: EMA死叉信号\n"
        code += f"        _ema5 = talib.EMA(close, timeperiod=5)\n"
        code += f"        _ema20 = talib.EMA(close, timeperiod=20)\n"
        code += f"        if len(_ema5) >= 2 and not np.isnan(_ema20[-1]):\n"
        code += f"            _death = _ema5[-1] < _ema20[-1] and _ema5[-2] >= _ema20[-2]\n"
        code += f"            {signal_dict}['{name}'] = -1 if _death else 0\n"
        code += f"        else:\n"
        code += f"            {signal_dict}['{name}'] = 0\n\n"

    # RSI类因子
    elif 'rsi' in base:
        period = _extract_period_param(base, 'rsi', 14)
        if 'overbought' in base:
            code += f"        # {name}: RSI超买\n"
            code += f"        rsi_val = talib.RSI(close, timeperiod={period})\n"
            code += f"        {signal_dict}['{name}'] = -1 if rsi_val[-1] > 70 else (1 if rsi_val[-1] < 30 else 0)\n\n"
        elif 'oversold' in base:
            code += f"        # {name}: RSI超卖\n"
            code += f"        rsi_val = talib.RSI(close, timeperiod={period})\n"
            code += f"        {signal_dict}['{name}'] = 1 if rsi_val[-1] < 30 else (-1 if rsi_val[-1] > 70 else 0)\n\n"
        else:
            code += f"        # {name}: RSI\n"
            code += f"        rsi_val = talib.RSI(close, timeperiod={period})\n"
            code += f"        {signal_dict}['{name}'] = 1 if rsi_val[-1] < 30 else (-1 if rsi_val[-1] > 70 else 0)\n\n"

    # MACD类因子
    elif 'macd' in base:
        code += f"        # {name}: MACD\n"
        code += f"        macd, signal, hist = talib.MACD(close)\n"
        code += f"        {signal_dict}['{name}'] = 1 if hist[-1] > 0 else (-1 if hist[-1] < 0 else 0)\n\n"

    # SAR类因子
    elif 'sar' in base:
        if 'bullish' in base or 'golden' in base:
            code += f"        # {name}: SAR多头\n"
            code += f"        sar = talib.SAR(high, low)\n"
            code += f"        {signal_dict}['{name}'] = 1 if close[-1] > sar[-1] else -1\n\n"
        else:
            code += f"        # {name}: SAR\n"
            code += f"        sar = talib.SAR(high, low)\n"
            code += f"        {signal_dict}['{name}'] = 1 if close[-1] > sar[-1] else -1\n\n"

    # CCI快速下穿事件 (Layer3组合: CCI<-300 且 近6bar穿越-100)
    elif 'cci_rapid_cross_down' in base:
        code += f"        # {name}: CCI快速下穿事件 (CCI<-300 且 近6bar穿越-100)\n"
        code += f"        cci_val = talib.CCI(high, low, close, timeperiod=14)\n"
        code += f"        _cur_cci = cci_val[-1] if not np.isnan(cci_val[-1]) else 0.0\n"
        code += f"        _cci_extreme_low = (_cur_cci < -300)\n"
        code += f"        _cross_neg100 = False\n"
        code += f"        for _ci in range(min(6, len(cci_val)-1)):\n"
        code += f"            _prev = cci_val[-2-_ci] if not np.isnan(cci_val[-2-_ci]) else 0.0\n"
        code += f"            _curr = cci_val[-1-_ci] if not np.isnan(cci_val[-1-_ci]) else 0.0\n"
        code += f"            if _prev >= -100 and _curr < -100:\n"
        code += f"                _cross_neg100 = True\n"
        code += f"                break\n"
        code += f"        {signal_dict}['{name}'] = 1 if (_cci_extreme_low and _cross_neg100) else 0\n\n"

    # CCI快速上穿事件 (Layer3组合: CCI>300 且 近6bar穿越100)
    elif 'cci_rapid_cross_up' in base:
        code += f"        # {name}: CCI快速上穿事件 (CCI>300 且 近6bar穿越100)\n"
        code += f"        cci_val = talib.CCI(high, low, close, timeperiod=14)\n"
        code += f"        _cur_cci = cci_val[-1] if not np.isnan(cci_val[-1]) else 0.0\n"
        code += f"        _cci_extreme_high = (_cur_cci > 300)\n"
        code += f"        _cross_100 = False\n"
        code += f"        for _ci in range(min(6, len(cci_val)-1)):\n"
        code += f"            _prev = cci_val[-2-_ci] if not np.isnan(cci_val[-2-_ci]) else 0.0\n"
        code += f"            _curr = cci_val[-1-_ci] if not np.isnan(cci_val[-1-_ci]) else 0.0\n"
        code += f"            if _prev <= 100 and _curr > 100:\n"
        code += f"                _cross_100 = True\n"
        code += f"                break\n"
        code += f"        {signal_dict}['{name}'] = 1 if (_cci_extreme_high and _cross_100) else 0\n\n"

    # CCI高位因子 (cci_high_level阈值±300，独立处理，不在此次修复范围)
    elif 'cci_high_level' in base:
        period = _extract_period_param(base, 'cci', 14)
        code += f"        # {name}: CCI极端水平 (阈值±300)\n"
        code += f"        cci_val = talib.CCI(high, low, close, timeperiod={period})\n"
        code += f"        {signal_dict}['{name}'] = 1 if cci_val[-1] > 300 else (-1 if cci_val[-1] < -300 else 0)\n\n"

    # CCI类因子 (Layer1: cci_14/cci_20/cci_28/cci_50, 默认信号规则: >0→+1, <0→-1)
    elif 'cci' in base:
        period = _extract_period_param(base, 'cci', 14)
        code += f"        # {name}: CCI (默认信号规则: >0→+1, <0→-1)\n"
        code += f"        cci_val = talib.CCI(high, low, close, timeperiod={period})\n"
        code += f"        {signal_dict}['{name}'] = 1 if cci_val[-1] > 0 else (-1 if cci_val[-1] < 0 else 0)\n\n"

    # KDJ类因子
    elif 'kdj' in base or 'stoch' in base:
        code += f"        # {name}: KDJ/Stochastic\n"
        code += f"        k, d = talib.STOCH(high, low, close)\n"
        code += f"        {signal_dict}['{name}'] = 1 if k[-1] < 20 else (-1 if k[-1] > 80 else 0)\n\n"

    # DMA类因子
    elif 'dma' in base:
        if 'bullish' in base:
            code += f"        # {name}: DMA多头\n"
            code += f"        ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        dma = ma10 - ma50\n"
            code += f"        madma = talib.SMA(dma, timeperiod=10)\n"
            code += f"        {signal_dict}['{name}'] = 1 if dma[-1] > madma[-1] else -1\n\n"
        else:
            code += f"        # {name}: DMA\n"
            code += f"        ma10 = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma50 = talib.SMA(close, timeperiod=50)\n"
            code += f"        {signal_dict}['{name}'] = 1 if ma10[-1] > ma50[-1] else -1\n\n"

    # DKX类因子
    elif 'dkx' in base:
        if 'bullish' in base or 'cross' in base:
            code += f"        # {name}: DKX多头/金叉\n"
            code += f"        ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        dkx = (2 * close + high + low) / 4.0\n"
            code += f"        dkx_ma = talib.SMA(dkx, timeperiod=10)\n"
            code += f"        {signal_dict}['{name}'] = 1 if dkx[-1] > dkx_ma[-1] else 0\n\n"
        else:
            code += f"        # {name}: DKX\n"
            code += f"        dkx = (2 * close + high + low) / 4.0\n"
            code += f"        dkx_ma = talib.SMA(dkx, timeperiod=10)\n"
            code += f"        {signal_dict}['{name}'] = 1 if dkx[-1] > dkx_ma[-1] else -1\n\n"

    # WILLR类因子
    elif 'willr' in base:
        period = _extract_period_param(base, 'willr', 14)
        code += f"        # {name}: Williams %R\n"
        code += f"        willr = talib.WILLR(high, low, close, timeperiod={period})\n"
        code += f"        {signal_dict}['{name}'] = 1 if willr[-1] < -80 else (-1 if willr[-1] > -20 else 0)\n\n"

    # Bollinger Bands类因子
    elif 'bband' in base:
        code += f"        # {name}: Bollinger Bands\n"
        code += f"        upper, middle, lower = talib.BBANDS(close, timeperiod=20)\n"
        code += f"        {signal_dict}['{name}'] = 1 if close[-1] < lower[-1] else (-1 if close[-1] > upper[-1] else 0)\n\n"

    # OBV类因子
    elif 'obv' in base:
        code += f"        # {name}: OBV\n"
        code += f"        obv = talib.OBV(close, volume)\n"
        code += f"        obv_ma = talib.SMA(obv, timeperiod=20)\n"
        code += f"        {signal_dict}['{name}'] = 1 if obv[-1] > obv_ma[-1] else -1\n\n"

    # AROON类因子
    elif 'aroon' in base:
        period = _extract_period_param(base, 'aroon', 25)
        if 'death_cross' in base:
            # aroon_death_cross: Aroon死叉 → 做空信号
            # fitness.py: 'death' in name → -(value==1), 即死叉时-1
            code += f"        # {name}: Aroon死叉 (AroonUp下穿AroonDown → 做空)\n"
            code += f"        aroon_down, aroon_up = talib.AROON(high, low, timeperiod={period})\n"
            code += f"        if len(aroon_up) >= 2 and not np.isnan(aroon_up[-1]):\n"
            code += f"            _death = aroon_up[-1] < aroon_down[-1] and aroon_up[-2] >= aroon_down[-2]\n"
            code += f"            {signal_dict}['{name}'] = -1 if _death else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 'golden_cross' in base:
            code += f"        # {name}: Aroon金叉 (AroonUp上穿AroonDown → 做多)\n"
            code += f"        aroon_down, aroon_up = talib.AROON(high, low, timeperiod={period})\n"
            code += f"        if len(aroon_up) >= 2 and not np.isnan(aroon_up[-1]):\n"
            code += f"            _golden = aroon_up[-1] > aroon_down[-1] and aroon_up[-2] <= aroon_down[-2]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _golden else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            code += f"        # {name}: Aroon Oscillator\n"
            code += f"        aroon_down, aroon_up = talib.AROON(high, low, timeperiod={period})\n"
            code += f"        aroon_osc = aroon_up[-1] - aroon_down[-1]\n"
            code += f"        {signal_dict}['{name}'] = 1 if aroon_osc > 50 else (-1 if aroon_osc < -50 else 0)\n\n"

    # ADOSC类因子
    elif 'adosc' in base:
        code += f"        # {name}: AD Oscillator\n"
        code += f"        adosc = talib.ADOSC(high, low, close, volume, fastperiod=3, slowperiod=10)\n"
        code += f"        {signal_dict}['{name}'] = 1 if adosc[-1] > 0 else (-1 if adosc[-1] < 0 else 0)\n\n"

    # EMA类因子
    elif 'ema' in base:
        if 'cross' in base or 'golden' in base:
            code += f"        # {name}: EMA交叉\n"
            code += f"        ema5 = talib.EMA(close, timeperiod=5)\n"
            code += f"        ema10 = talib.EMA(close, timeperiod=10)\n"
            code += f"        {signal_dict}['{name}'] = 1 if ema5[-1] > ema10[-1] else -1\n\n"
        else:
            code += f"        # {name}: EMA\n"
            code += f"        ema_fast = talib.EMA(close, timeperiod=5)\n"
            code += f"        ema_slow = talib.EMA(close, timeperiod=20)\n"
            code += f"        {signal_dict}['{name}'] = 1 if ema_fast[-1] > ema_slow[-1] else -1\n\n"

    # DI类因子
    elif 'plus_di' in base or 'minus_di' in base:
        period = _extract_period_param(base, 'di', 14)
        code += f"        # {name}: Directional Indicator\n"
        code += f"        plus_di = talib.PLUS_DI(high, low, close, timeperiod={period})\n"
        code += f"        minus_di = talib.MINUS_DI(high, low, close, timeperiod={period})\n"
        code += f"        {signal_dict}['{name}'] = 1 if plus_di[-1] > minus_di[-1] else -1\n\n"

    # K类市场状态因子（来自indicators_numba_extended.py的compute_k_class_factors）
    # 注意: K类因子不是KDJ/STOCH指标！是趋势/震荡/突破状态特征
    # K1-K10: 趋势状态, K11-K20: 震荡/盘整, K21-K30: 突破/反转
    elif base.startswith('k') and base[1:].isdigit():
        k_num = int(base[1:])

        if k_num == 1:
            # K1: 价格偏离度趋势强度 = |close - MA20| / close
            # >0.05→1.0(强趋势), >0.02→0.5(弱趋势), else→0 (恒正)
            code += f"        # {name}: K1价格偏离度趋势强度（不是ADX/STOCH K！）\n"
            code += f"        _ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        if not np.isnan(_ma20[-1]) and close[-1] > 0:\n"
            code += f"            _dev = abs(close[-1] - _ma20[-1]) / close[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1.0 if _dev > 0.05 else (0.5 if _dev > 0.02 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 2:
            # K2: 趋势方向 = MA20 > MA60 → +1, MA20 < MA60 → -1
            code += f"        # {name}: K2趋势方向（不是STOCH K！）\n"
            code += f"        _ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        _ma60 = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(_ma60[-1]):\n"
            code += f"            {signal_dict}['{name}'] = 1 if _ma20[-1] > _ma60[-1] else (-1 if _ma20[-1] < _ma60[-1] else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 3:
            # K3: 趋势稳定性 = |SMA(above_ma20, 20) - 0.5| * 2 (恒正)
            code += f"        # {name}: K3趋势稳定性（恒正）\n"
            code += f"        _ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        if not np.isnan(_ma20[-1]):\n"
            code += f"            _above = sum(1 for _i in range(-20, 0) if close[_i] > _ma20[_i])\n"
            code += f"            {signal_dict}['{name}'] = abs(_above / 20.0 - 0.5) * 2.0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 4:
            # K4: 趋势一致性 = bull_align - bear_align (多级别均线排列)
            code += f"        # {name}: K4趋势一致性（均线排列，不是STOCH K！）\n"
            code += f"        ma5 = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma10_k = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma20_k = talib.SMA(close, timeperiod=20)\n"
            code += f"        ma60_k = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_k[-1]):\n"
            code += f"            bull = float(ma5[-1]>ma10_k[-1] and ma10_k[-1]>ma20_k[-1] and ma20_k[-1]>ma60_k[-1])\n"
            code += f"            bear = float(ma5[-1]<ma10_k[-1] and ma10_k[-1]<ma20_k[-1] and ma20_k[-1]<ma60_k[-1])\n"
            code += f"            {signal_dict}['{name}'] = bull - bear\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 5:
            # K5: 线性回归斜率 / close
            code += f"        # {name}: K5线性回归斜率（不是STOCH K！）\n"
            code += f"        _slope = talib.LINEARREG_SLOPE(close, timeperiod=20)\n"
            code += f"        if not np.isnan(_slope[-1]) and close[-1] > 0:\n"
            code += f"            _val = _slope[-1] / close[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 6:
            # K6: R²趋势质量 (用CORREL²近似, 恒正)
            code += f"        # {name}: K6 R²趋势质量（恒正）\n"
            code += f"        _idx = np.arange(len(close), dtype=np.float64)\n"
            code += f"        _corr = talib.CORREL(close, _idx, timeperiod=20)\n"
            code += f"        if not np.isnan(_corr[-1]):\n"
            code += f"            {signal_dict}['{name}'] = _corr[-1] ** 2\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 7:
            # K7: 50bar价格通道位置 = (close - min50) / (max50 - min50) (恒正)
            code += f"        # {name}: K7价格通道位置（不是STOCH K！）\n"
            code += f"        if len(close) >= 50:\n"
            code += f"            _h50 = np.max(high[-50:])\n"
            code += f"            _l50 = np.min(low[-50:])\n"
            code += f"            _rng = _h50 - _l50\n"
            code += f"            {signal_dict}['{name}'] = (close[-1] - _l50) / _rng if _rng > 0 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 8:
            # K8: Aroon-like震荡器 = (bars_since_high - bars_since_low) / 20
            code += f"        # {name}: K8 Aroon-like震荡器（不是STOCH K！）\n"
            code += f"        if len(close) >= 20:\n"
            code += f"            _bsh = 19 - int(np.argmax(high[-20:]))\n"
            code += f"            _bsl = 19 - int(np.argmin(low[-20:]))\n"
            code += f"            _val = (_bsh - _bsl) / 20.0\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 9:
            # K9: 方向运动指数 = (+DM_sum - -DM_sum) / (+DM_sum + -DM_sum)
            code += f"        # {name}: K9方向运动指数（不是STOCH K！）\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _pdm_s, _mdm_s = 0.0, 0.0\n"
            code += f"            for _i in range(1, 21):\n"
            code += f"                _up = high[-21+_i] - high[-21+_i-1]\n"
            code += f"                _dn = low[-21+_i-1] - low[-21+_i]\n"
            code += f"                if _up > _dn and _up > 0: _pdm_s += _up\n"
            code += f"                if _dn > _up and _dn > 0: _mdm_s += _dn\n"
            code += f"            _total = _pdm_s + _mdm_s\n"
            code += f"            _val = (_pdm_s - _mdm_s) / _total if _total > 0 else 0\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 10:
            # K10: 均线收敛速率 = (MA5-MA20)[i] - (MA5-MA20)[i-5]
            code += f"        # {name}: K10均线收敛速率（不是STOCH K！）\n"
            code += f"        _ma5 = talib.SMA(close, timeperiod=5)\n"
            code += f"        _ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        if not np.isnan(_ma20[-1]) and not np.isnan(_ma20[-6]):\n"
            code += f"            _val = (_ma5[-1] - _ma20[-1]) - (_ma5[-6] - _ma20[-6])\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        # === K11-K20: 震荡/盘整状态特征 ===
        elif k_num == 11:
            # K11: 震荡程度 = mean(|returns|) × 20 (恒正)
            code += f"        # {name}: K11震荡程度（恒正）\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _rets = np.diff(close[-21:]) / (close[-21:-1] + 1e-8)\n"
            code += f"            {signal_dict}['{name}'] = float(np.mean(np.abs(_rets)) * 20)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 12:
            # K12: Parkinson波动率 (恒正)
            code += f"        # {name}: K12 Parkinson波动率（恒正）\n"
            code += f"        if len(close) >= 20:\n"
            code += f"            _hl = np.log(high[-20:] / (low[-20:] + 1e-8))\n"
            code += f"            {signal_dict}['{name}'] = float(np.sqrt(np.mean(_hl**2) / (4*np.log(2))))\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 13:
            # K13: Garman-Klass波动率 (恒正)
            code += f"        # {name}: K13 Garman-Klass波动率（恒正）\n"
            code += f"        if len(close) >= 20:\n"
            code += f"            _hl2 = 0.5 * np.log(high[-20:] / (low[-20:] + 1e-8))**2\n"
            code += f"            _co2 = (2*np.log(2)-1) * np.log(close[-20:] / (open[-20:] + 1e-8))**2\n"
            code += f"            _gk = np.mean(_hl2 - _co2)\n"
            code += f"            {signal_dict}['{name}'] = float(np.sqrt(max(_gk, 0)))\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 14:
            # K14: 标准化ATR = ATR14 / close (恒正)
            code += f"        # {name}: K14标准化ATR（恒正）\n"
            code += f"        _atr = talib.ATR(high, low, close, timeperiod=14)\n"
            code += f"        if not np.isnan(_atr[-1]) and close[-1] > 0:\n"
            code += f"            {signal_dict}['{name}'] = _atr[-1] / close[-1]\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 15:
            # K15: 波动率加速比 = ATR5 / ATR20 (恒正)
            code += f"        # {name}: K15波动率加速比（恒正）\n"
            code += f"        _atr5 = talib.ATR(high, low, close, timeperiod=5)\n"
            code += f"        _atr20 = talib.ATR(high, low, close, timeperiod=20)\n"
            code += f"        if not np.isnan(_atr5[-1]) and not np.isnan(_atr20[-1]) and _atr20[-1] > 0:\n"
            code += f"            {signal_dict}['{name}'] = _atr5[-1] / _atr20[-1]\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 16:
            # K16: 收盘价收益率波动率 (恒正)
            code += f"        # {name}: K16收益率波动率（恒正）\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _rets = np.diff(close[-21:]) / (close[-21:-1] + 1e-8)\n"
            code += f"            {signal_dict}['{name}'] = float(np.std(_rets))\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 17:
            # K17: 布林带宽度 = (upper - lower) / middle (恒正)
            code += f"        # {name}: K17布林带宽度（恒正）\n"
            code += f"        _ub, _mb, _lb = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)\n"
            code += f"        if not np.isnan(_mb[-1]) and _mb[-1] > 0:\n"
            code += f"            {signal_dict}['{name}'] = (_ub[-1] - _lb[-1]) / _mb[-1]\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 18:
            # K18: 布林带%B = (close - lower) / (upper - lower)
            code += f"        # {name}: K18布林带%%B\n"
            code += f"        _ub, _mb, _lb = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)\n"
            code += f"        if not np.isnan(_ub[-1]):\n"
            code += f"            _bw = _ub[-1] - _lb[-1]\n"
            code += f"            {signal_dict}['{name}'] = (close[-1] - _lb[-1]) / _bw if _bw > 0 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 19:
            # K19: 波幅百分位 = count(range < cur_range, 50bars) / 50 (恒正)
            code += f"        # {name}: K19波幅百分位（恒正）\n"
            code += f"        if len(close) >= 50:\n"
            code += f"            _br = high[-50:] - low[-50:]\n"
            code += f"            {signal_dict}['{name}'] = float(np.sum(_br[:-1] < _br[-1])) / 49.0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 20:
            # K20: Chaikin波动率 = EMA(H-L, 10)的10bar变化率
            code += f"        # {name}: K20 Chaikin波动率\n"
            code += f"        _hl = high - low\n"
            code += f"        _ema_hl = talib.EMA(_hl.astype(np.float64), timeperiod=10)\n"
            code += f"        if not np.isnan(_ema_hl[-1]) and not np.isnan(_ema_hl[-11]) and _ema_hl[-11] > 0:\n"
            code += f"            _val = (_ema_hl[-1] - _ema_hl[-11]) / _ema_hl[-11]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        # === K21-K30: 突破/反转状态特征 ===
        elif k_num == 21:
            # K21: 突破确认 = close > prev 20bar high → 1 (恒正)
            code += f"        # {name}: K21突破确认（恒正）\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            {signal_dict}['{name}'] = 1.0 if close[-1] > np.max(high[-21:-1]) else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 22:
            # K22: 离20bar高点距离 = (close - max20) / max20 (通常≤0)
            code += f"        # {name}: K22离高点距离\n"
            code += f"        if len(close) >= 20:\n"
            code += f"            _h20 = np.max(high[-20:])\n"
            code += f"            {signal_dict}['{name}'] = (close[-1] - _h20) / _h20 if _h20 > 0 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 23:
            # K23: 离20bar低点距离 = (close - min20) / min20 (通常≥0)
            code += f"        # {name}: K23离低点距离\n"
            code += f"        if len(close) >= 20:\n"
            code += f"            _l20 = np.min(low[-20:])\n"
            code += f"            {signal_dict}['{name}'] = (close[-1] - _l20) / _l20 if _l20 > 0 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 24:
            # K24: 突破强度（带方向）= up_break - down_break
            code += f"        # {name}: K24突破强度\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _ph = np.max(high[-21:-1])\n"
            code += f"            _pl = np.min(low[-21:-1])\n"
            code += f"            _up = max(0, close[-1]/_ph - 1) if _ph > 0 else 0\n"
            code += f"            _dn = max(0, 1 - close[-1]/_pl) if _pl > 0 else 0\n"
            code += f"            _val = _up - _dn\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 25:
            # K25: 创新高频率 = count(HH in 10bars) / 10 (恒正)
            code += f"        # {name}: K25创新高频率（恒正）\n"
            code += f"        if len(close) >= 11:\n"
            code += f"            _hh = sum(1 for _i in range(-10, 0) if high[_i] > high[_i-1])\n"
            code += f"            {signal_dict}['{name}'] = _hh / 10.0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 26:
            # K26: 抬底频率 = count(HL in 10bars) / 10 (恒正)
            code += f"        # {name}: K26抬底频率（恒正）\n"
            code += f"        if len(close) >= 11:\n"
            code += f"            _hl = sum(1 for _i in range(-10, 0) if low[_i] > low[_i-1])\n"
            code += f"            {signal_dict}['{name}'] = _hl / 10.0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 27:
            # K27: Pivot相对位置 = (close - pivot) / (R1 - S1)
            code += f"        # {name}: K27 Pivot相对位置\n"
            code += f"        _pivot = (high[-1] + low[-1] + close[-1]) / 3.0\n"
            code += f"        _r1 = 2 * _pivot - low[-1]\n"
            code += f"        _s1 = 2 * _pivot - high[-1]\n"
            code += f"        _denom = _r1 - _s1\n"
            code += f"        if _denom > 0:\n"
            code += f"            _val = (close[-1] - _pivot) / _denom\n"
            code += f"            {signal_dict}['{name}'] = 1 if _val > 0 else (-1 if _val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 28:
            # K28: 内包线检测 = high<prev_high AND low>prev_low → 1 (恒正)
            code += f"        # {name}: K28内包线检测（恒正）\n"
            code += f"        if len(close) >= 2:\n"
            code += f"            {signal_dict}['{name}'] = 1.0 if (high[-1] < high[-2] and low[-1] > low[-2]) else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 29:
            # K29: NR4窄幅检测 = 当前range < 前4根range最小值 → 1 (恒正)
            code += f"        # {name}: K29 NR4窄幅检测（恒正）\n"
            code += f"        if len(close) >= 5:\n"
            code += f"            _cr = high[-1] - low[-1]\n"
            code += f"            _min_r = min(high[_i]-low[_i] for _i in range(-5, -1))\n"
            code += f"            {signal_dict}['{name}'] = 1.0 if _cr < _min_r else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif k_num == 30:
            # K30: 量价突破确认 = breakout × (volume / vol_ma20) (恒正)
            code += f"        # {name}: K30量价突破确认（恒正）\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _breakout = 1.0 if close[-1] > np.max(high[-21:-1]) else 0.0\n"
            code += f"            _vol_ma = np.mean(volume[-20:])\n"
            code += f"            {signal_dict}['{name}'] = _breakout * (volume[-1] / _vol_ma) if _vol_ma > 0 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        else:
            # K31+: 未知K因子，使用趋势方向近似
            code += f"        # {name}: K{k_num}（未知K因子，趋势方向近似）\n"
            code += f"        _ma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        _ma60 = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(_ma60[-1]):\n"
            code += f"            {signal_dict}['{name}'] = 1 if _ma20[-1] > _ma60[-1] else (-1 if _ma20[-1] < _ma60[-1] else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ========================================================================
    # L类K线形态因子（81个 = 61个CDL + 20个自定义）
    # 来源: layer3_l_calculator.py
    # ========================================================================
    elif base.startswith('L_'):
        # --- 61个TA-Lib CDL标准形态：查表生成 ---
        if base in CDL_LOOKUP:
            _l_cdl_func = CDL_LOOKUP[base]
            code += f"        # {name}: TA-Lib {_l_cdl_func} K线形态\n"
            code += f"        _l_val = talib.{_l_cdl_func}(open, high, low, close)[-1] / 100.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # --- 20个自定义期货市场形态：逐个实现 ---

        # L1: 长上影线 (upper_shadow > 2 * body)
        elif base == 'L_long_upper_shadow':
            code += f"        # {name}: L1长上影线\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_upper = high[-1] - max(close[-1], open[-1])\n"
            code += f"        _l_val = 1.0 if _l_upper > 2 * _l_body else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L2: 长下影线 (lower_shadow > 2 * body)
        elif base == 'L_long_lower_shadow':
            code += f"        # {name}: L2长下影线\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_lower = min(close[-1], open[-1]) - low[-1]\n"
            code += f"        _l_val = 1.0 if _l_lower > 2 * _l_body else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L3: 十字星 (body / total_range < 0.05)
        elif base == 'L_cross_star':
            code += f"        # {name}: L3十字星\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_range = high[-1] - low[-1]\n"
            code += f"        _l_val = 1.0 if (_l_range > 0 and _l_body / (_l_range + 1e-8) < 0.05) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L4: 光头光脚阳线
        elif base == 'L_bald_bullish_candle':
            code += f"        # {name}: L4光头光脚阳线\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_upper = high[-1] - max(close[-1], open[-1])\n"
            code += f"        _l_lower = min(close[-1], open[-1]) - low[-1]\n"
            code += f"        _l_val = 1.0 if (close[-1] > open[-1] and _l_upper < 0.2 * _l_body and _l_lower < 0.2 * _l_body) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L5: 光头光脚阴线
        elif base == 'L_bald_bearish_candle':
            code += f"        # {name}: L5光头光脚阴线\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_upper = high[-1] - max(close[-1], open[-1])\n"
            code += f"        _l_lower = min(close[-1], open[-1]) - low[-1]\n"
            code += f"        _l_val = 1.0 if (close[-1] < open[-1] and _l_upper < 0.2 * _l_body and _l_lower < 0.2 * _l_body) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L6: 跳空高开 ((open[-1] - close[-2]) / close[-2] > 0.01)
        elif base == 'L_gap_up':
            code += f"        # {name}: L6跳空高开\n"
            code += f"        if len(close) >= 2 and close[-2] > 0:\n"
            code += f"            _l_val = 1.0 if (open[-1] - close[-2]) / (close[-2] + 1e-8) > 0.01 else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L7: 跳空低开 ((open[-1] - close[-2]) / close[-2] < -0.01)
        elif base == 'L_gap_down':
            code += f"        # {name}: L7跳空低开\n"
            code += f"        if len(close) >= 2 and close[-2] > 0:\n"
            code += f"            _l_val = 1.0 if (open[-1] - close[-2]) / (close[-2] + 1e-8) < -0.01 else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L8: 岛型反转 (前一根跳空高开 + 当前跳空低开)
        elif base == 'L_island_reversal':
            code += f"        # {name}: L8岛型反转\n"
            code += f"        if len(close) >= 3 and close[-3] > 0 and close[-2] > 0:\n"
            code += f"            _l_gap_up_prev = (open[-2] - close[-3]) / (close[-3] + 1e-8) > 0.01\n"
            code += f"            _l_gap_down_cur = (open[-1] - close[-2]) / (close[-2] + 1e-8) < -0.01\n"
            code += f"            _l_val = 1.0 if (_l_gap_up_prev and _l_gap_down_cur) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L9: 连续涨停板(3根) — 最近3根涨幅>4%
        elif base == 'L_consecutive_limit_up':
            code += f"        # {name}: L9连续涨停板(3根)\n"
            code += f"        if len(close) >= 3 and len(open) >= 3:\n"
            code += f"            _l_lu1 = (close[-1] - open[-1]) / (open[-1] + 1e-8) > 0.04\n"
            code += f"            _l_lu2 = (close[-2] - open[-2]) / (open[-2] + 1e-8) > 0.04\n"
            code += f"            _l_lu3 = (close[-3] - open[-3]) / (open[-3] + 1e-8) > 0.04\n"
            code += f"            _l_cnt = int(_l_lu1) + int(_l_lu2) + int(_l_lu3)\n"
            code += f"            _l_val = _l_cnt / 3.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L10: 连续跌停板(3根) — 最近3根跌幅>4%
        elif base == 'L_consecutive_limit_down':
            code += f"        # {name}: L10连续跌停板(3根)\n"
            code += f"        if len(close) >= 3 and len(open) >= 3:\n"
            code += f"            _l_ld1 = (close[-1] - open[-1]) / (open[-1] + 1e-8) < -0.04\n"
            code += f"            _l_ld2 = (close[-2] - open[-2]) / (open[-2] + 1e-8) < -0.04\n"
            code += f"            _l_ld3 = (close[-3] - open[-3]) / (open[-3] + 1e-8) < -0.04\n"
            code += f"            _l_cnt = int(_l_ld1) + int(_l_ld2) + int(_l_ld3)\n"
            code += f"            _l_val = _l_cnt / 3.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L11: 缩量十字星 (十字星 AND volume < SMA(volume,20))
        elif base == 'L_shrink_cross_star':
            code += f"        # {name}: L11缩量十字星\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_range = high[-1] - low[-1]\n"
            code += f"        _l_is_cross = (_l_range > 0 and _l_body / (_l_range + 1e-8) < 0.05)\n"
            code += f"        _l_vol_ma = talib.SMA(volume, timeperiod=20)\n"
            code += f"        _l_vol_shrink = (not np.isnan(_l_vol_ma[-1])) and (volume[-1] < _l_vol_ma[-1])\n"
            code += f"        _l_val = 1.0 if (_l_is_cross and _l_vol_shrink) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L12: 放量长阳 (光头光脚阳线 AND volume > 2*SMA(volume,20))
        elif base == 'L_surge_bullish':
            code += f"        # {name}: L12放量长阳\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_upper = high[-1] - max(close[-1], open[-1])\n"
            code += f"        _l_lower = min(close[-1], open[-1]) - low[-1]\n"
            code += f"        _l_is_bald_bull = (close[-1] > open[-1] and _l_upper < 0.2 * _l_body and _l_lower < 0.2 * _l_body)\n"
            code += f"        _l_vol_ma = talib.SMA(volume, timeperiod=20)\n"
            code += f"        _l_vol_surge = (not np.isnan(_l_vol_ma[-1])) and (volume[-1] > _l_vol_ma[-1] * 2)\n"
            code += f"        _l_val = 1.0 if (_l_is_bald_bull and _l_vol_surge) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L13: 放量长阴 (光头光脚阴线 AND volume > 2*SMA(volume,20))
        elif base == 'L_surge_bearish':
            code += f"        # {name}: L13放量长阴\n"
            code += f"        _l_body = abs(close[-1] - open[-1])\n"
            code += f"        _l_upper = high[-1] - max(close[-1], open[-1])\n"
            code += f"        _l_lower = min(close[-1], open[-1]) - low[-1]\n"
            code += f"        _l_is_bald_bear = (close[-1] < open[-1] and _l_upper < 0.2 * _l_body and _l_lower < 0.2 * _l_body)\n"
            code += f"        _l_vol_ma = talib.SMA(volume, timeperiod=20)\n"
            code += f"        _l_vol_surge = (not np.isnan(_l_vol_ma[-1])) and (volume[-1] > _l_vol_ma[-1] * 2)\n"
            code += f"        _l_val = 1.0 if (_l_is_bald_bear and _l_vol_surge) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L14: 看涨吞没(自定义版)
        elif base == 'L_bullish_engulfing':
            code += f"        # {name}: L14看涨吞没(自定义)\n"
            code += f"        if len(close) >= 2:\n"
            code += f"            _l_val = 1.0 if (close[-1] > open[-1] and open[-1] < close[-2] and close[-1] > open[-2]) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L15: 看跌吞没(自定义版)
        elif base == 'L_bearish_engulfing':
            code += f"        # {name}: L15看跌吞没(自定义)\n"
            code += f"        if len(close) >= 2:\n"
            code += f"            _l_val = 1.0 if (close[-1] < open[-1] and open[-1] > close[-2] and close[-1] < open[-2]) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L16: 黄昏之星(自定义版) — 3根bar模式
        elif base == 'L_evening_star_custom':
            code += f"        # {name}: L16黄昏之星(自定义)\n"
            code += f"        if len(close) >= 3:\n"
            code += f"            _l_bar1_bull = close[-3] > open[-3]\n"
            code += f"            _l_bar2_small = abs(close[-2] - open[-2]) < 0.2 * (high[-2] - low[-2] + 1e-8)\n"
            code += f"            _l_bar3_bear = close[-1] < open[-1] and close[-1] < open[-3]\n"
            code += f"            _l_val = 1.0 if (_l_bar1_bull and _l_bar2_small and _l_bar3_bear) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L17: 晨星(自定义版) — 3根bar模式
        elif base == 'L_morning_star_custom':
            code += f"        # {name}: L17晨星(自定义)\n"
            code += f"        if len(close) >= 3:\n"
            code += f"            _l_bar1_bear = close[-3] < open[-3]\n"
            code += f"            _l_bar2_small = abs(close[-2] - open[-2]) < 0.2 * (high[-2] - low[-2] + 1e-8)\n"
            code += f"            _l_bar3_bull = close[-1] > open[-1] and close[-1] > open[-3]\n"
            code += f"            _l_val = 1.0 if (_l_bar1_bear and _l_bar2_small and _l_bar3_bull) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L18: 三只乌鸦(自定义版) — 3根阴线且close递降
        elif base == 'L_three_crows_custom':
            code += f"        # {name}: L18三只乌鸦(自定义)\n"
            code += f"        if len(close) >= 3:\n"
            code += f"            _l_c1 = close[-1] < open[-1]\n"
            code += f"            _l_c2 = close[-2] < open[-2]\n"
            code += f"            _l_c3 = close[-3] < open[-3]\n"
            code += f"            _l_desc = close[-1] < close[-2] and close[-2] < close[-3]\n"
            code += f"            _l_val = 1.0 if (_l_c1 and _l_c2 and _l_c3 and _l_desc) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L19: 红三兵(自定义版) — 3根阳线且close递增
        elif base == 'L_three_soldiers_custom':
            code += f"        # {name}: L19红三兵(自定义)\n"
            code += f"        if len(close) >= 3:\n"
            code += f"            _l_s1 = close[-1] > open[-1]\n"
            code += f"            _l_s2 = close[-2] > open[-2]\n"
            code += f"            _l_s3 = close[-3] > open[-3]\n"
            code += f"            _l_asc = close[-1] > close[-2] and close[-2] > close[-3]\n"
            code += f"            _l_val = 1.0 if (_l_s1 and _l_s2 and _l_s3 and _l_asc) else 0.0\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L20: 双顶/双底距离
        elif base == 'L_double_pattern_dist':
            code += f"        # {name}: L20双顶/双底距离\n"
            code += f"        _l_recent_high = talib.MAX(high, timeperiod=20)\n"
            code += f"        _l_recent_low = talib.MIN(low, timeperiod=20)\n"
            code += f"        if len(high) > 10 and not np.isnan(_l_recent_high[-11]):\n"
            code += f"            _l_top_dist = abs(high[-1] - _l_recent_high[-11]) / (high[-1] + 1e-8)\n"
            code += f"            _l_bot_dist = abs(low[-1] - _l_recent_low[-11]) / (low[-1] + 1e-8)\n"
            code += f"            _l_val = min(_l_top_dist, _l_bot_dist)\n"
            code += f"        else:\n"
            code += f"            _l_val = 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if _l_val > 0 else (-1 if _l_val < 0 else 0)\n\n"

        # L类未知因子 — 回退到默认
        else:
            code += f"        # {name}: L类未知因子（默认规则）\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # 信号组合类因子
    elif 'long_signal_combo' in base:
        code += f"        # {name}: 做多信号组合\n"
        code += f"        {signal_dict}['{name}'] = 1 if close[-1] > close[-2] else 0\n\n"

    elif 'short_signal_combo' in base:
        code += f"        # {name}: 做空信号组合\n"
        code += f"        {signal_dict}['{name}'] = -1 if close[-1] < close[-2] else 0\n\n"

    # J类因子（来自indicators_numba_extended.py的compute_j_class_factors）
    # 注意: J类因子不是KDJ的J值！是多均线/动量/微观结构/高阶统计特征
    elif base.startswith('j') and base[1:].isdigit():
        j_num = int(base[1:])
        if j_num in [1, 4]:
            # J1/J4: (MA5 - MA20) / close
            code += f"        # {name}: j{j_num} MA5/MA20距离（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        val = (ma5_j[-1] - ma20_j[-1]) / close[-1] if close[-1] > 0 else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n\n"
        elif j_num == 2:
            # J2: (MA10 - MA60) / close
            code += f"        # {name}: j2 MA10/MA60距离（不是KDJ的J值！）\n"
            code += f"        ma10_j = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        val = (ma10_j[-1] - ma60_j[-1]) / close[-1] if close[-1] > 0 else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n\n"
        elif j_num == 3:
            # J3: (MA20 - MA120) / close
            code += f"        # {name}: j3 MA20/MA120距离（不是KDJ的J值！）\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        ma120_j = talib.SMA(close, timeperiod=120)\n"
            code += f"        val = (ma20_j[-1] - ma120_j[-1]) / close[-1] if close[-1] > 0 else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n\n"
        elif j_num == 5:
            # J5: 均线多头排列强度 (MA5>MA10>MA20>MA60时 MA5/MA60-1)
            code += f"        # {name}: j5 均线多头排列强度（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma10_j = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_j[-1]) and ma60_j[-1] > 0:\n"
            code += f"            if ma5_j[-1] > ma10_j[-1] > ma20_j[-1] > ma60_j[-1]:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 6:
            # J6: 均线空头排列强度
            code += f"        # {name}: j6 均线空头排列强度（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma10_j = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_j[-1]) and ma5_j[-1] > 0:\n"
            code += f"            if ma5_j[-1] < ma10_j[-1] < ma20_j[-1] < ma60_j[-1]:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 7:
            # J7: (close - MA60) / MA60 价格偏离度
            code += f"        # {name}: j7 价格与MA60偏离度（不是KDJ的J值！）\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_j[-1]) and ma60_j[-1] > 0:\n"
            code += f"            val = (close[-1] - ma60_j[-1]) / ma60_j[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 8:
            # J8: 均线粘合程度 (std(MAs) / MA60)
            code += f"        # {name}: j8 均线粘合程度（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma10_j = talib.SMA(close, timeperiod=10)\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_j[-1]) and ma60_j[-1] > 0:\n"
            code += f"            ma_arr = np.array([ma5_j[-1], ma10_j[-1], ma20_j[-1], ma60_j[-1]])\n"
            code += f"            adhesion = np.std(ma_arr) / ma60_j[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if adhesion < 0.005 else 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num in [9, 10]:
            # J9: 快慢均线斜率差; J10: VWAP偏离
            code += f"        # {name}: j{j_num} 均线衍生特征（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma60_j = talib.SMA(close, timeperiod=60)\n"
            code += f"        if not np.isnan(ma60_j[-1]):\n"
            code += f"            val = ma5_j[-1] - ma60_j[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 11:
            # J11: 短期动量与均线趋势一致性
            code += f"        # {name}: j11 动量-趋势一致性（不是KDJ的J值！）\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        if not np.isnan(ma20_j[-1]) and len(close) >= 6 and close[-6] > 0:\n"
            code += f"            above_ma = close[-1] > ma20_j[-1]\n"
            code += f"            mom_pos = (close[-1] - close[-6]) > 0\n"
            code += f"            if above_ma and mom_pos:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif not above_ma and not mom_pos:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 12 <= j_num <= 20:
            # J12-J20: 动量线性变换 = mom_5 * (j-10) * 0.1
            coeff = round((j_num - 11) * 0.1, 1)
            code += f"        # {name}: j{j_num} 动量缩放×{coeff}（不是KDJ的J值！）\n"
            code += f"        if len(close) >= 6 and close[-6] > 0:\n"
            code += f"            mom_5 = (close[-1] - close[-6]) / close[-6]\n"
            code += f"            val = {coeff} * mom_5\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 21 <= j_num <= 30:
            # J21-J30: 市场微观结构特征
            code += f"        # {name}: j{j_num} 微观结构特征（不是KDJ的J值！）\n"
            if j_num == 23:
                # J23: 收盘价位置 (close - open) / (high - low)
                code += f"        total_range = high[-1] - low[-1]\n"
                code += f"        if total_range > 0:\n"
                code += f"            val = (close[-1] - open[-1]) / total_range\n"
                code += f"            {signal_dict}['{name}'] = 1 if val > 0.3 else (-1 if val < -0.3 else 0)\n"
                code += f"        else:\n"
                code += f"            {signal_dict}['{name}'] = 0\n\n"
            elif j_num == 25:
                # J25: 价格跳空
                code += f"        if len(close) >= 2 and close[-2] > 0:\n"
                code += f"            gap = (open[-1] - close[-2]) / close[-2]\n"
                code += f"            {signal_dict}['{name}'] = 1 if gap > 0.001 else (-1 if gap < -0.001 else 0)\n"
                code += f"        else:\n"
                code += f"            {signal_dict}['{name}'] = 0\n\n"
            elif j_num == 26:
                # J26: 连续上涨累积强度(consecutive_gain, 遇跌归零)
                # 权威定义: if return>0 then gain+=return else gain=0, 恒>=0
                # 信号: >0→+1, =0→0 (永远不产生-1)
                code += f"        _consec_gain = 0.0\n"
                code += f"        for _i in range(len(close)-1, 0, -1):\n"
                code += f"            if close[_i-1] > 0:\n"
                code += f"                _ret = (close[_i] - close[_i-1]) / close[_i-1]\n"
                code += f"                if _ret > 0:\n"
                code += f"                    _consec_gain += _ret\n"
                code += f"                else:\n"
                code += f"                    break\n"
                code += f"            else:\n"
                code += f"                break\n"
                code += f"        {signal_dict}['{name}'] = 1 if _consec_gain > 0 else 0\n\n"
            else:
                # 其他微观结构: 用动量近似
                code += f"        if len(close) >= 6 and close[-6] > 0:\n"
                code += f"            mom = (close[-1] - close[-6]) / close[-6]\n"
                code += f"            {signal_dict}['{name}'] = 1 if mom > 0 else (-1 if mom < 0 else 0)\n"
                code += f"        else:\n"
                code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif 31 <= j_num <= 35:
            # J31-J35: 滚动偏度 = SMA(returns^3, window)
            windows = {31: 10, 32: 20, 33: 30, 34: 50, 35: 100}
            window = windows.get(j_num, 30)
            code += f"        # {name}: j{j_num} 滚动偏度(窗口{window})（不是KDJ的J值！）\n"
            code += f"        returns_j = np.zeros(len(close))\n"
            code += f"        returns_j[1:] = np.where(close[:-1] > 0, (close[1:] - close[:-1]) / close[:-1], 0.0)\n"
            code += f"        returns_cubed = returns_j ** 3\n"
            code += f"        skew_sma = talib.SMA(returns_cubed, timeperiod={window})\n"
            code += f"        skew_val = skew_sma[-1] if not np.isnan(skew_sma[-1]) else 0.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if skew_val > 0 else (-1 if skew_val < 0 else 0)\n\n"
        elif 36 <= j_num <= 40:
            # J36-J40: 滚动峰度 = SMA(returns^4, window) - 3.0
            windows = {36: 10, 37: 20, 38: 30, 39: 50, 40: 100}
            window = windows.get(j_num, 30)
            code += f"        # {name}: j{j_num} 滚动峰度(窗口{window})（不是KDJ的J值！）\n"
            code += f"        returns_j = np.zeros(len(close))\n"
            code += f"        returns_j[1:] = np.where(close[:-1] > 0, (close[1:] - close[:-1]) / close[:-1], 0.0)\n"
            code += f"        returns_quad = returns_j ** 4\n"
            code += f"        kurt_sma = talib.SMA(returns_quad, timeperiod={window})\n"
            code += f"        kurt_val = kurt_sma[-1] - 3.0 if not np.isnan(kurt_sma[-1]) else -3.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if kurt_val > 0 else (-1 if kurt_val < 0 else 0)\n\n"
        elif j_num == 41:
            # J41: 短期趋势 vs 长期趋势
            code += f"        # {name}: j41 短期vs长期趋势差（不是KDJ的J值！）\n"
            code += f"        if len(close) >= 61 and close[-1] > 0:\n"
            code += f"            short_t = (close[-1] - close[-11]) / (10 * close[-1])\n"
            code += f"            long_t = (close[-1] - close[-61]) / (60 * close[-1])\n"
            code += f"            val = short_t - long_t\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 42:
            # J42: 短期波动 / 长期波动
            code += f"        # {name}: j42 短期/长期波动比（不是KDJ的J值！）\n"
            code += f"        returns_j = np.zeros(len(close))\n"
            code += f"        returns_j[1:] = np.where(close[:-1] > 0, (close[1:] - close[:-1]) / close[:-1], 0.0)\n"
            code += f"        abs_ret = np.abs(returns_j)\n"
            code += f"        short_vol = talib.SMA(abs_ret, timeperiod=10)\n"
            code += f"        long_vol = talib.SMA(abs_ret, timeperiod=60)\n"
            code += f"        if not np.isnan(long_vol[-1]) and long_vol[-1] > 1e-8:\n"
            code += f"            ratio = short_vol[-1] / long_vol[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if ratio > 1.2 else (-1 if ratio < 0.8 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 43:
            # J43: Kaufman效率比率 = abs(close-close[-20]) / sum(abs(Δclose))
            code += f"        # {name}: j43 Kaufman效率比率\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            net_change = abs(close[-1] - close[-21])\n"
            code += f"            sum_change = np.sum(np.abs(np.diff(close[-21:])))\n"
            code += f"            val = net_change / sum_change if sum_change > 0 else 0.0\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0.5 else (-1 if val < 0.2 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 44:
            # J44: Z-Score = (close - SMA20) / rolling_std_20
            code += f"        # {name}: j44 Z-Score 均值回归速度\n"
            code += f"        _sma20 = talib.SMA(close, timeperiod=20)\n"
            code += f"        _std20 = talib.STDDEV(close, timeperiod=20)\n"
            code += f"        if not np.isnan(_sma20[-1]) and _std20[-1] > 0:\n"
            code += f"            val = (close[-1] - _sma20[-1]) / _std20[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 45:
            # J45: 趋势一致性 = count(return>0 in 20bars) / 20 - 0.5
            code += f"        # {name}: j45 趋势一致性 (20bar上涨占比-0.5)\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _ups = np.sum(np.diff(close[-21:]) > 0)\n"
            code += f"            val = _ups / 20.0 - 0.5\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 46:
            # J46: 最大连涨长度（归一化 /10）
            code += f"        # {name}: j46 连涨长度/10\n"
            code += f"        _consec = 0\n"
            code += f"        for _ci in range(len(close)-1, 0, -1):\n"
            code += f"            if close[_ci] > close[_ci-1]:\n"
            code += f"                _consec += 1\n"
            code += f"            else:\n"
            code += f"                break\n"
            code += f"        val = _consec / 10.0\n"
            code += f"        {signal_dict}['{name}'] = 1 if val > 0 else 0\n\n"
        elif j_num == 47:
            # J47: 20bar高点回撤 = (close - max_20) / max_20
            code += f"        # {name}: j47 20bar高点回撤\n"
            code += f"        if len(high) >= 20:\n"
            code += f"            max_20 = np.max(high[-20:])\n"
            code += f"            val = (close[-1] - max_20) / max_20 if max_20 > 0 else 0.0\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 48:
            # J48: 20bar低点反弹 = (close - min_20) / min_20
            code += f"        # {name}: j48 20bar低点反弹\n"
            code += f"        if len(low) >= 20:\n"
            code += f"            min_20 = np.min(low[-20:])\n"
            code += f"            val = (close[-1] - min_20) / min_20 if min_20 > 0 else 0.0\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 49:
            # J49: 成交量趋势 = SMA(vol,5) / SMA(vol,20)
            code += f"        # {name}: j49 成交量趋势\n"
            code += f"        vol_5 = talib.SMA(volume, timeperiod=5)\n"
            code += f"        vol_20 = talib.SMA(volume, timeperiod=20)\n"
            code += f"        if not np.isnan(vol_20[-1]) and vol_20[-1] > 0:\n"
            code += f"            val = vol_5[-1] / vol_20[-1]\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        elif j_num == 50:
            # J50: 相对波幅 = current_range / SMA(range,20)
            code += f"        # {name}: j50 相对波幅\n"
            code += f"        _ranges = high - low\n"
            code += f"        avg_range = talib.SMA(_ranges, timeperiod=20)\n"
            code += f"        if not np.isnan(avg_range[-1]) and avg_range[-1] > 0:\n"
            code += f"            val = _ranges[-1] / avg_range[-1] - 1.0\n"
            code += f"            {signal_dict}['{name}'] = 1 if val > 0 else (-1 if val < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # 未覆盖的J类因子
            code += f"        # {name}: j{j_num} 组合因子（不是KDJ的J值！）\n"
            code += f"        ma5_j = talib.SMA(close, timeperiod=5)\n"
            code += f"        ma20_j = talib.SMA(close, timeperiod=20)\n"
            code += f"        if not np.isnan(ma20_j[-1]):\n"
            code += f"            {signal_dict}['{name}'] = 1 if ma5_j[-1] > ma20_j[-1] else -1\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

    # ========================================================================
    # S类盘面状态因子（4个: squeeze_state, rapid_reversal, semivariance_ratio, candle_reversal_score）
    # 来源: layer3_state_calculator.py
    # ========================================================================
    elif base.startswith('S_'):
        if base == 'S_squeeze_state':
            # S1: TTM Squeeze状态因子
            # BB完全在KC内部 → 挤压(+1), 否则 → 非挤压(-1)
            # BB: SMA(close,20) ± 2.0 * std(close,20)
            # KC: EMA(close,20) ± 1.5 * ATR_SMA(20)
            code += f"        # {name}: S1 TTM Squeeze状态 (BB vs KC)\n"
            code += f"        _s_upper, _s_middle, _s_lower = talib.BBANDS(close, timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0)\n"
            code += f"        _s_ema20 = talib.EMA(close, timeperiod=20)\n"
            code += f"        _s_tr = talib.TRANGE(high, low, close)\n"
            code += f"        _s_atr_sma = talib.SMA(_s_tr, timeperiod=20)\n"
            code += f"        if not np.isnan(_s_upper[-1]) and not np.isnan(_s_atr_sma[-1]):\n"
            code += f"            _s_kc_upper = _s_ema20[-1] + 1.5 * _s_atr_sma[-1]\n"
            code += f"            _s_kc_lower = _s_ema20[-1] - 1.5 * _s_atr_sma[-1]\n"
            code += f"            if _s_lower[-1] > _s_kc_lower and _s_upper[-1] < _s_kc_upper:\n"
            code += f"                {signal_dict}['{name}'] = 1   # 挤压状态\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = -1  # 非挤压\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif base == 'S_rapid_reversal':
            # S2: 急速反转检测 (ATR归一化ROC反转)
            # 前周期急跌+当前反弹 → +1, 前周期急涨+当前回落 → -1
            code += f"        # {name}: S2急速反转检测 (ATR归一化ROC)\n"
            code += f"        _s_tr2 = talib.TRANGE(high, low, close)\n"
            code += f"        _s_atr14 = talib.SMA(_s_tr2, timeperiod=14)\n"
            code += f"        if len(close) >= 5 and not np.isnan(_s_atr14[-1]) and not np.isnan(_s_atr14[-2]):\n"
            code += f"            if _s_atr14[-1] > 1e-10 and _s_atr14[-2] > 1e-10:\n"
            code += f"                _s_roc_curr = (close[-1] - close[-4]) / _s_atr14[-1]\n"
            code += f"                _s_roc_prev = (close[-2] - close[-5]) / _s_atr14[-2]\n"
            code += f"                if _s_roc_prev < -2.0 and _s_roc_curr > 0:\n"
            code += f"                    {signal_dict}['{name}'] = 1   # 看涨反转\n"
            code += f"                elif _s_roc_prev > 2.0 and _s_roc_curr < 0:\n"
            code += f"                    {signal_dict}['{name}'] = -1  # 看跌反转\n"
            code += f"                else:\n"
            code += f"                    {signal_dict}['{name}'] = 0\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif base == 'S_semivariance_ratio':
            # S3: 半方差比率 (上行/下行波动不对称)
            # (up_var - down_var) / (up_var + down_var), >0做多, <0做空
            code += f"        # {name}: S3半方差比率 (上行/下行波动不对称)\n"
            code += f"        if len(close) >= 21:\n"
            code += f"            _s_rets = np.diff(close[-21:]) / (close[-21:-1] + 1e-8)\n"
            code += f"            _s_up = _s_rets[_s_rets > 0]\n"
            code += f"            _s_dn = _s_rets[_s_rets < 0]\n"
            code += f"            _s_up_var = float(np.sum(_s_up**2)) / 20.0 if len(_s_up) > 0 else 0.0\n"
            code += f"            _s_dn_var = float(np.sum(_s_dn**2)) / 20.0 if len(_s_dn) > 0 else 0.0\n"
            code += f"            _s_total = _s_up_var + _s_dn_var\n"
            code += f"            if _s_total > 1e-20:\n"
            code += f"                _s_ratio = (_s_up_var - _s_dn_var) / _s_total\n"
            code += f"                {signal_dict}['{name}'] = 1 if _s_ratio > 0 else (-1 if _s_ratio < 0 else 0)\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        elif base == 'S_candle_reversal_score':
            # S5: K线反转综合评分 (形态+RSI极值)
            # 锤子线+RSI<30 → +1, 射击之星+RSI>70 → -1
            code += f"        # {name}: S5 K线反转综合评分 (形态+RSI极值)\n"
            code += f"        _s_rsi = talib.RSI(close, timeperiod=14)\n"
            code += f"        if not np.isnan(_s_rsi[-1]) and len(close) >= 2:\n"
            code += f"            _s_body = abs(close[-1] - open[-1])\n"
            code += f"            _s_upper_sh = high[-1] - max(close[-1], open[-1])\n"
            code += f"            _s_lower_sh = min(close[-1], open[-1]) - low[-1]\n"
            code += f"            _s_body_safe = max(_s_body, 1e-10)\n"
            code += f"            _s_prev_bull = close[-2] > open[-2]\n"
            code += f"            _s_curr_bull = close[-1] > open[-1]\n"
            code += f"            _s_hammer = _s_lower_sh > 2.0 * _s_body_safe and _s_upper_sh < _s_body_safe and _s_rsi[-1] < 30\n"
            code += f"            _s_bull_eng = (not _s_prev_bull and _s_curr_bull and close[-1] > open[-2] and open[-1] < close[-2] and _s_rsi[-1] < 40)\n"
            code += f"            _s_shoot = _s_upper_sh > 2.0 * _s_body_safe and _s_lower_sh < _s_body_safe and _s_rsi[-1] > 70\n"
            code += f"            _s_bear_eng = (_s_prev_bull and not _s_curr_bull and close[-1] < open[-2] and open[-1] > close[-2] and _s_rsi[-1] > 60)\n"
            code += f"            if _s_hammer or _s_bull_eng:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            elif _s_shoot or _s_bear_eng:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"

        else:
            # 未知S类因子
            code += f"        # {name}: 未知S类因子，默认为0\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # OI持仓量因子 (OI1-OI15: oi_roc/oi_price_res/oi_extreme)
    elif base.startswith('oi') or base.startswith('OI'):
        # OI极值反转因子组 (OI11-OI15)
        if 'oi_extreme' in base:
            # OI14参数: window=120, pctile_thresh=85, oi_lb=10
            code += f"        # {name}: OI极值反转 (百分位>85+OI回落+价跌→-1, <15+OI回升+价涨→+1)\n"
            code += f"        _oi_val = bar.open_interest if hasattr(bar, 'open_interest') else 0\n"
            code += f"        if not hasattr(self, '_oi_buffer'):\n"
            code += f"            from collections import deque\n"
            code += f"            self._oi_buffer = deque(maxlen=300)\n"
            code += f"        self._oi_buffer.append(_oi_val)\n"
            code += f"        _oi = np.array(self._oi_buffer)\n"
            code += f"        if len(_oi) >= 121 and _oi[-1] > 0 and _oi[-11] > 0 and close[-11] > 0:\n"
            code += f"            # 展期平滑: 日间OI变化>30%则用前7个均值替代\n"
            code += f"            _oi_smooth = _oi.copy().astype(float)\n"
            code += f"            for _oi_i in range(1, len(_oi_smooth)):\n"
            code += f"                if _oi_smooth[_oi_i-1] > 0:\n"
            code += f"                    _oi_chg = abs(_oi_smooth[_oi_i] - _oi_smooth[_oi_i-1]) / _oi_smooth[_oi_i-1]\n"
            code += f"                    if _oi_chg > 0.3:\n"
            code += f"                        _start = max(0, _oi_i-7)\n"
            code += f"                        _valid = [v for v in _oi_smooth[_start:_oi_i] if v > 0]\n"
            code += f"                        if _valid:\n"
            code += f"                            _oi_smooth[_oi_i] = np.mean(_valid)\n"
            code += f"            # 120bar百分位\n"
            code += f"            _window = _oi_smooth[-120:]\n"
            code += f"            _cur = _oi_smooth[-1]\n"
            code += f"            _pctile = np.sum(_window < _cur) / 120.0 * 100.0\n"
            code += f"            # OI方向和价格方向 (10bar回溯)\n"
            code += f"            _oi_dir = (_oi_smooth[-1] - _oi_smooth[-11]) / _oi_smooth[-11]\n"
            code += f"            _price_dir = (close[-1] - close[-11]) / close[-11]\n"
            code += f"            if _pctile > 85 and _oi_dir < 0 and _price_dir < 0:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            elif _pctile < 15 and _oi_dir > 0 and _price_dir > 0:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        # OI变化率因子组 (OI1-OI5)
        elif 'oi_roc' in base:
            code += f"        # {name}: OI变化率 (open_interest ROC)\n"
            code += f"        _oi_val = bar.open_interest if hasattr(bar, 'open_interest') else 0\n"
            code += f"        if not hasattr(self, '_oi_buffer'):\n"
            code += f"            from collections import deque\n"
            code += f"            self._oi_buffer = deque(maxlen=300)\n"
            code += f"        self._oi_buffer.append(_oi_val)\n"
            code += f"        _oi = np.array(self._oi_buffer)\n"
            code += f"        if len(_oi) >= 21 and _oi[-11] > 0:\n"
            code += f"            _oi_roc = (_oi[-1] - _oi[-11]) / _oi[-11]\n"
            code += f"            {signal_dict}['{name}'] = 1 if _oi_roc > 0 else (-1 if _oi_roc < 0 else 0)\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        # OI价格背离因子组 (OI6-OI10)
        elif 'oi_price_res' in base:
            code += f"        # {name}: OI价格背离 (价涨+OI跌→-1, 价跌+OI涨→+1)\n"
            code += f"        _oi_val = bar.open_interest if hasattr(bar, 'open_interest') else 0\n"
            code += f"        if not hasattr(self, '_oi_buffer'):\n"
            code += f"            from collections import deque\n"
            code += f"            self._oi_buffer = deque(maxlen=300)\n"
            code += f"        self._oi_buffer.append(_oi_val)\n"
            code += f"        _oi = np.array(self._oi_buffer)\n"
            code += f"        if len(_oi) >= 21 and _oi[-11] > 0 and close[-11] > 0:\n"
            code += f"            _oi_dir = (_oi[-1] - _oi[-11]) / _oi[-11]\n"
            code += f"            _price_dir = (close[-1] - close[-11]) / close[-11]\n"
            code += f"            if _price_dir > 0 and _oi_dir < 0:\n"
            code += f"                {signal_dict}['{name}'] = -1\n"
            code += f"            elif _price_dir < 0 and _oi_dir > 0:\n"
            code += f"                {signal_dict}['{name}'] = 1\n"
            code += f"            else:\n"
            code += f"                {signal_dict}['{name}'] = 0\n"
            code += f"        else:\n"
            code += f"            {signal_dict}['{name}'] = 0\n\n"
        else:
            # 未知OI子类型
            code += f"        # {name}: 未知OI因子，默认为0\n"
            code += f"        {signal_dict}['{name}'] = 0\n\n"

    # 默认处理
    else:
        code += f"        # {name}: 通用因子（默认规则）\n"
        code += f"        # 正值做多, 负值做空\n"
        code += f"        ma_fast = talib.SMA(close, timeperiod=5)\n"
        code += f"        ma_slow = talib.SMA(close, timeperiod=20)\n"
        code += f"        {signal_dict}['{name}'] = 1 if ma_fast[-1] > ma_slow[-1] else -1\n\n"

    return code


def _extract_period_param(base_name: str, indicator: str, default: int) -> int:
    """
    从因子名称中提取指标周期参数

    例如: 'rsi_14' → 14, 'cci_20' → 20

    参数:
        base_name: 基础因子名
        indicator: 指标名称
        default: 默认值

    返回:
        int: 周期参数
    """
    import re
    # 匹配数字
    numbers = re.findall(r'_(\d+)', base_name)
    if numbers:
        return int(numbers[0])
    return default


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='从GA结果自动生成VnPy策略')
    parser.add_argument(
        'ga_result',
        nargs='?',
        default='ga_result_validated_20260209.json',
        help='GA结果JSON文件路径'
    )
    parser.add_argument(
        '--factor-csv',
        default='factors_690_fixed_20260209.csv',
        help='因子CSV文件路径（用于获取因子名称）'
    )
    parser.add_argument(
        '-o', '--output',
        default='vnpy_strategy_ga_validated.py',
        help='输出策略文件路径'
    )
    parser.add_argument(
        '--symbol',
        default='FG888.CZCE',
        help='合约代码'
    )

    args = parser.parse_args()

    # 确定文件路径
    base_dir = os.path.dirname(os.path.abspath(__file__))
    ga_result_path = os.path.join(base_dir, args.ga_result)
    factor_csv_path = os.path.join(base_dir, args.factor_csv)
    output_path = os.path.join(base_dir, args.output)

    print("=" * 80)
    print("从GA结果自动生成VnPy策略")
    print("=" * 80)
    print(f"GA结果文件: {ga_result_path}")
    print(f"因子CSV文件: {factor_csv_path}")
    print(f"输出文件: {output_path}")
    print(f"合约代码: {args.symbol}")

    # 1. 加载GA结果
    if not os.path.exists(ga_result_path):
        print(f"错误: GA结果文件不存在: {ga_result_path}")
        sys.exit(1)

    ga_result = load_ga_result(ga_result_path)
    print(f"\nGA结果加载成功")

    # 支持嵌套和扁平两种GA结果格式
    if 'best_individual' in ga_result:
        best = ga_result['best_individual']
    else:
        best = ga_result
    print(f"  最优个体来自第 {ga_result.get('best_gen', '?')} 代")
    print(f"  训练收益: {best.get('train_return', 0):.2%}")
    print(f"  验证收益: {best.get('val_return', 0):.2%}")

    # 2. 加载因子名称
    if not os.path.exists(factor_csv_path):
        print(f"警告: 因子CSV文件不存在: {factor_csv_path}")
        print("将使用索引作为因子名称")
        n_factors = 651
        factor_names = [f'factor_{i}' for i in range(n_factors)]
    else:
        factor_names = load_factor_names(factor_csv_path)
        print(f"  因子名称加载成功: {len(factor_names)} 个因子")

    # 如果GA JSON中有factor_mapping，用它覆盖CSV的因子名(917列索引!=690列索引)
    fm = ga_result.get('factor_mapping', [])
    if fm:
        max_idx = max(item['index'] for item in fm)
        while len(factor_names) <= max_idx:
            factor_names.append(f'factor_{len(factor_names)}')
        for item in fm:
            factor_names[item['index']] = item['name']
        print(f"  factor_mapping覆盖: {[item['name'] for item in fm]}")


    # 3. 生成策略代码
    print(f"\n生成策略代码...")
    strategy_code = generate_strategy_code(ga_result, factor_names, args.symbol)

    # 4. 保存文件
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(strategy_code)

    print(f"\n策略文件生成成功: {output_path}")
    print(f"代码长度: {len(strategy_code)} 字符, {strategy_code.count(chr(10))} 行")

    # 5. 打印因子摘要
    all_indices = best.get('p0_factor_indices', []) + best.get('nonp0_factor_indices', [])
    classified = classify_factors_by_period(all_indices, factor_names)

    print(f"\n因子周期分布:")
    print(f"  1分钟: {len(classified['1m'])} 个")
    for f in classified['1m']:
        print(f"    - {f['name']}")
    print(f"  5分钟: {len(classified['5m'])} 个")
    for f in classified['5m']:
        print(f"    - {f['name']}")
    print(f"  15分钟: {len(classified['15m'])} 个")
    for f in classified['15m']:
        print(f"    - {f['name']}")
    if classified.get('mtf'):
        print(f"  MTF多周期共振: {len(classified['mtf'])} 个")
        for f in classified['mtf']:
            print(f"    - {f['name']}")

    print(f"\n{'='*80}")
    print("生成完成!")
    print(f"{'='*80}")
    print(f"下一步: 使用VnPy回测框架运行策略验证")
    print(f"  python run_vnpy_backtest_fg00.py --strategy vnpy_strategy_ga_validated.py")


if __name__ == '__main__':
    main()
