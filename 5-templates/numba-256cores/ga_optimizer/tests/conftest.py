#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pytest配置文件和通用fixtures

提供测试所需的公共fixtures，包括配置对象、因子池等
"""

import pytest
import numpy as np
import sys
from pathlib import Path

# 添加父目录到路径，使得可以导入ga_optimizer模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import GAConfig
from chromosome import FactorChromosome


@pytest.fixture
def sample_config():
    """
    创建标准GA配置对象

    返回:
        GAConfig: 标准配置（10因子，P0占比60%）
    """
    return GAConfig(
        population_size=1000,
        n_generations=10,
        n_factors=10,
        cx_prob=0.7,
        mut_prob=0.2,
        elite_size=10,
        tournament_size=3,
        p0_ratio=0.6,
        thresholds={
            "entry_long": 0.6,
            "entry_short": -0.6,
            "exit_long": -0.3,
            "exit_short": 0.3
        }
    )


@pytest.fixture
def large_config():
    """
    创建大规模配置（用于性能测试）

    返回:
        GAConfig: 大规模配置（20因子，P0占比60%）
    """
    return GAConfig(
        population_size=100000,
        n_generations=100,
        n_factors=20,
        cx_prob=0.7,
        mut_prob=0.2,
        elite_size=100,
        tournament_size=3,
        p0_ratio=0.6
    )


@pytest.fixture
def sample_factor_pool():
    """
    创建标准因子池参数（684列因子）

    因子分布:
        - P0因子: 0-95 (96个，32因子×3周期)
        - 普通因子: 96-683 (588个，196因子×3周期)

    返回:
        dict: 因子池参数
    """
    return {
        'p0_factor_pool_size': 96,
        'nonp0_factor_pool_size': 588,
        'total_factor_count': 684
    }


@pytest.fixture
def small_factor_pool():
    """
    创建小型因子池参数（用于快速测试）

    因子分布:
        - P0因子: 0-29 (30个)
        - 普通因子: 30-99 (70个)

    返回:
        dict: 因子池参数
    """
    return {
        'p0_factor_pool_size': 30,
        'nonp0_factor_pool_size': 70,
        'total_factor_count': 100
    }


@pytest.fixture
def valid_chromosome(sample_config, sample_factor_pool, factor_names):
    """
    创建有效染色体（满足所有约束）

    返回:
        FactorChromosome: 有效染色体对象
    """
    from chromosome import init_chromosome
    return init_chromosome(
        p0_factor_pool_size=sample_factor_pool['p0_factor_pool_size'],
        nonp0_factor_pool_size=sample_factor_pool['nonp0_factor_pool_size'],
        combination_count=sample_config.n_factors,
        p0_count=int(np.ceil(sample_config.n_factors * sample_config.p0_ratio)),
        threshold_config={},
        factor_names=factor_names,
        seed=42
    )


@pytest.fixture
def factor_names():
    """
    生成标准因子名称列表（684个）

    命名规则:
        - P0因子: p0_{type}_{period} (如 p0_dkx_1m)
        - 普通因子: factor_{idx}_{period} (如 factor_0_1m)

    返回:
        List[str]: 因子名称列表
    """
    names = []

    # P0因子 (0-95): 32个基础因子 × 3周期
    p0_base_names = [
        'dkx_cross', 'dkx_death', 'skdj_k', 'skdj_d',
        'rsi_ob', 'rsi_os', 'macd_cross', 'macd_death'
    ] * 4  # 扩展到32个

    for period in ['1m', '5m', '15m']:
        for base_name in p0_base_names:
            names.append(f"p0_{base_name}_{period}")

    # 普通因子 (96-683): 196个基础因子 × 3周期
    for period in ['1m', '5m', '15m']:
        for i in range(196):
            names.append(f"factor_{i}_{period}")

    return names


@pytest.fixture
def threshold_config():
    """
    阈值配置字典（用于染色体初始化）

    返回:
        Dict: 阈值配置
    """
    return {
        "p0_dkx_cross_1m": {
            "options": [0.5, 0.6, 0.7]
        },
        "p0_rsi_ob_1m": {
            "options": [70, 75, 80]
        }
    }


@pytest.fixture(autouse=True)
def reset_random_seed():
    """
    每个测试前重置随机种子（确保可重复性）

    自动应用于所有测试
    """
    np.random.seed(42)
    import random
    random.seed(42)


# Pytest配置项
def pytest_configure(config):
    """Pytest全局配置"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )


# 测试报告钩子
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    生成测试报告钩子

    在测试失败时打印额外的调试信息
    """
    outcome = yield
    rep = outcome.get_result()

    # 只在测试失败时打印额外信息
    if rep.when == "call" and rep.failed:
        print(f"\n[DEBUG] 测试失败: {item.nodeid}")
        if hasattr(item, 'funcargs'):
            print(f"[DEBUG] Fixtures: {list(item.funcargs.keys())}")
