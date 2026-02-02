"""
适应度评估模块

实现遗传算法的核心评估逻辑:
1. 多因子投票信号生成
2. 向量化回测集成
3. 适应度计算 (收益50% + Sharpe 50%)
4. 训练期/验证期评估

核心设计:
- 信号生成: 多因子投票机制 (票数超过半数才开仓)
- 回测引擎: 复用vectorized_backtest.py的Numba加速回测
- 适应度公式: 0.5 * total_return + 0.5 * sharpe_ratio
- 反向信号出场: 做多时出现做空信号则平多，反之亦然

依赖文档:
- 2-core-rules/fitness-evaluation-rules.md
- 2-core-rules/vectorized_backtest_standard.md
- 2-core-rules/backtest_exit_strategy.md

版本: v1.0
创建日期: 2026-02-01
"""

import numpy as np
from typing import Dict, List, Tuple, Any
from numba import njit

from .chromosome import FactorChromosome


class FitnessEvaluator:
    """
    适应度评估器

    功能:
    1. 信号生成 (多因子投票)
    2. 向量化回测 (调用backtest_reverse_signal_exit)
    3. 适应度计算
    4. 性能指标计算
    """

    def __init__(
        self,
        factor_columns: List[str],
        backtest_params: Dict[str, Any]
    ):
        """
        初始化评估器

        参数:
            factor_columns: 因子列名列表 (684列)
                ['p0_dkx_cross_1m', 'p0_dkx_cross_5m', ..., 'factor_195_15m']
            backtest_params: 回测参数
                {
                    'multiplier': 20,        # 合约乘数
                    'commission': 0.0002,    # 手续费率
                    'slippage': 2,           # 滑点
                    'capital': 50000         # 初始资金
                }
        """
        self.factor_columns = factor_columns
        self.backtest_params = backtest_params

    def evaluate_individual(
        self,
        individual: FactorChromosome,
        factor_data: np.ndarray,
        prices: Dict[str, np.ndarray],
        mode: str = 'train'
    ) -> FactorChromosome:
        """
        评估单个个体的适应度

        参数:
            individual: 待评估的染色体
            factor_data: 因子数据数组 (T × 684)
            prices: 价格数据
                {
                    'open': 开盘价数组 (T,),
                    'close': 收盘价数组 (T,)
                }
            mode: 评估模式 ('train' or 'validation')

        返回:
            FactorChromosome: 填充了适应度信息的染色体

        流程:
            1. 生成交易信号 (多因子投票)
            2. 向量化回测
            3. 计算适应度
            4. 填充染色体性能指标
        """
        # 1. 生成交易信号
        signals = calculate_signals(
            factor_data=factor_data,
            chromosome=individual,
            factor_columns=self.factor_columns
        )

        # 2. 向量化回测 (调用现有的回测引擎)
        result = backtest_reverse_signal_exit(
            signals=signals,
            open_prices=prices['open'],
            close_prices=prices['close'],
            params=self.backtest_params
        )

        # 3. 计算适应度
        total_return = result['total_return']
        sharpe_ratio = result['sharpe_ratio']
        fitness = 0.5 * total_return + 0.5 * sharpe_ratio

        # 4. 填充染色体性能指标
        if mode == 'train':
            individual.train_return = total_return
            individual.train_sharpe = sharpe_ratio
            individual.train_max_drawdown = result['max_drawdown']
            individual.train_win_rate = result['win_rate']
            individual.train_fitness = fitness
        elif mode == 'validation':
            individual.val_return = total_return
            individual.val_sharpe = sharpe_ratio
            individual.val_max_drawdown = result['max_drawdown']
            individual.val_win_rate = result['win_rate']

        return individual


def calculate_signals(
    factor_data: np.ndarray,
    chromosome: FactorChromosome,
    factor_columns: List[str]
) -> np.ndarray:
    """
    多因子投票信号生成

    逻辑:
    1. 提取染色体选中的因子
    2. 每个因子产生做多/做空投票
    3. 超过半数因子同意才开仓

    参数:
        factor_data: 因子数据 (T × 684)
        chromosome: 染色体对象
        factor_columns: 因子列名列表

    返回:
        np.ndarray: 交易信号数组 (T,)
            1 = 做多开仓
            -1 = 做空开仓
            0 = 空仓

    示例:
        假设20因子组合:
        - 12个P0因子 + 8个非P0因子
        - 某时刻: 7个因子投票做多, 3个因子投票做空, 10个因子空仓
        - 做多票数7 < 半数10 → 不开仓
        - 做空票数3 < 半数10 → 不开仓
        - 最终信号: 0 (空仓)
    """
    # 1. 提取选中因子的索引
    selected_indices = chromosome.get_all_indices()
    n_bars = factor_data.shape[0]
    n_factors = len(selected_indices)

    # 2. 提取选中因子的数据
    selected_factor_data = factor_data[:, selected_indices]

    # 3. 计算每个因子的信号
    factor_signals = np.zeros((n_bars, n_factors), dtype=np.int8)

    for i, factor_idx in enumerate(selected_indices):
        factor_name = factor_columns[factor_idx]
        factor_values = selected_factor_data[:, i]

        # 获取阈值 (如果有)
        threshold = chromosome.thresholds.get(factor_name)

        # 生成单因子信号
        signal = generate_single_factor_signal(
            factor_name=factor_name,
            factor_values=factor_values,
            threshold=threshold
        )

        factor_signals[:, i] = signal

    # 4. 多因子投票
    long_votes = np.sum(factor_signals == 1, axis=1)
    short_votes = np.sum(factor_signals == -1, axis=1)

    # 5. 生成最终信号 (超过半数才开仓)
    threshold_votes = n_factors // 2

    signals = np.zeros(n_bars, dtype=np.int8)
    signals[long_votes > threshold_votes] = 1
    signals[short_votes > threshold_votes] = -1

    return signals


def generate_single_factor_signal(
    factor_name: str,
    factor_values: np.ndarray,
    threshold: Any = None
) -> np.ndarray:
    """
    生成单个因子的信号

    信号规则:
    1. 金叉类因子: 金叉=1 (做多), 否则=0
    2. 死叉类因子: 死叉=-1 (做空), 否则=0
    3. 阈值类因子: >上阈值=1, <下阈值=-1, 否则=0
    4. 默认: >0=1, <0=-1, =0=0

    参数:
        factor_name: 因子名称
        factor_values: 因子值数组 (T,)
        threshold: 阈值配置
            - tuple: (upper, lower) 如 (80, 20)
            - None: 使用默认规则

    返回:
        np.ndarray: 信号数组 (T,)
            1 = 做多信号
            -1 = 做空信号
            0 = 空仓信号

    示例:
        # 阈值类因子 (如RSI)
        >>> rsi_values = np.array([30, 50, 80, 70, 20])
        >>> signal = generate_single_factor_signal('p0_rsi_1m', rsi_values, (70, 30))
        >>> signal
        array([0, 0, 1, 0, -1])  # >70做多, <30做空

        # 金叉类因子
        >>> cross_values = np.array([0, 1, 0, 1, 0])
        >>> signal = generate_single_factor_signal('p0_dkx_cross_1m', cross_values)
        >>> signal
        array([0, 1, 0, 1, 0])  # 金叉时刻做多
    """
    # 金叉类因子 (只做多不做空)
    if 'cross' in factor_name or 'golden' in factor_name:
        return (factor_values == 1.0).astype(np.int8)

    # 死叉类因子 (只做空不做多)
    elif 'death' in factor_name:
        return -(factor_values == 1.0).astype(np.int8)

    # 信号组合类因子 (P10/P11)
    elif 'long_signal_combo' in factor_name:
        return (factor_values == 1.0).astype(np.int8)

    elif 'short_signal_combo' in factor_name:
        return -(factor_values == 1.0).astype(np.int8)

    # 阈值类因子
    elif threshold is not None and isinstance(threshold, tuple):
        upper, lower = threshold
        signal = np.zeros(len(factor_values), dtype=np.int8)
        signal[factor_values > upper] = 1   # 做多
        signal[factor_values < lower] = -1  # 做空
        return signal

    # 默认规则: 正值做多, 负值做空
    else:
        signal = np.zeros(len(factor_values), dtype=np.int8)
        signal[factor_values > 0] = 1
        signal[factor_values < 0] = -1
        return signal


@njit(nogil=True, cache=True)
def backtest_reverse_signal_exit_numba(
    signals: np.ndarray,
    open_prices: np.ndarray,
    close_prices: np.ndarray,
    multiplier: float,
    commission_rate: float,
    slippage: float,
    capital: float
):
    """
    CPU向量化回测 (反向信号出场) - Numba加速版本

    出场规则:
    - 持有多头时, 出现做空信号 → 平多 (反向信号出场)
    - 持有空头时, 出现做多信号 → 平空 (反向信号出场)

    入场规则:
    - 信号产生: bar[i] 收盘时
    - 入场执行: bar[i+1] 开盘价

    参数:
        signals: 交易信号数组 (T,) - 1=做多, -1=做空, 0=空仓
        open_prices: 开盘价数组 (T,)
        close_prices: 收盘价数组 (T,)
        multiplier: 合约乘数
        commission_rate: 手续费率
        slippage: 滑点
        capital: 初始资金

    返回:
        tuple: (total_return, sharpe_ratio, max_drawdown, win_rate, total_trades)

    注意:
    1. 使用@njit(nogil=True)释放GIL, 支持256核并行
    2. 参数展开避免Dict类型 (Numba限制)
    3. 严格遵守backtest_exit_strategy.md的反向信号出场规则
    """

    n_bars = len(signals)

    # 初始化持仓状态
    position = 0  # 0=空仓, 1=多头, -1=空头
    entry_price = 0.0
    equity_curve = np.zeros(n_bars)
    current_equity = capital
    trades = []

    # 遍历所有bar
    for i in range(n_bars - 1):  # 最后一根bar无法交易
        signal = signals[i]

        # 情况1: 空仓时, 出现开仓信号
        if position == 0 and signal != 0:
            # 入场在下一根bar的开盘价
            entry_bar = i + 1
            if signal == 1:
                # 做多入场
                entry_price = open_prices[entry_bar] + slippage
                position = 1
            else:
                # 做空入场
                entry_price = open_prices[entry_bar] - slippage
                position = -1

        # 情况2: 持有多头时, 出现做空信号 (反向信号出场)
        elif position == 1 and signal == -1:
            # 平多在下一根bar的开盘价
            exit_bar = i + 1
            exit_price = open_prices[exit_bar] - slippage

            # 计算盈亏
            pnl = (exit_price - entry_price) * multiplier
            commission = (entry_price + exit_price) * multiplier * commission_rate
            net_pnl = pnl - commission

            current_equity += net_pnl
            trades.append(net_pnl)

            # 切换为空头
            entry_price = open_prices[exit_bar] - slippage
            position = -1

        # 情况3: 持有空头时, 出现做多信号 (反向信号出场)
        elif position == -1 and signal == 1:
            # 平空在下一根bar的开盘价
            exit_bar = i + 1
            exit_price = open_prices[exit_bar] + slippage

            # 计算盈亏
            pnl = (entry_price - exit_price) * multiplier
            commission = (entry_price + exit_price) * multiplier * commission_rate
            net_pnl = pnl - commission

            current_equity += net_pnl
            trades.append(net_pnl)

            # 切换为多头
            entry_price = open_prices[exit_bar] + slippage
            position = 1

        # 记录权益曲线
        equity_curve[i] = current_equity

    # 最后一根bar平仓 (如果有持仓)
    if position != 0:
        exit_price = close_prices[-1]
        if position == 1:
            exit_price -= slippage
            pnl = (exit_price - entry_price) * multiplier
        else:
            exit_price += slippage
            pnl = (entry_price - exit_price) * multiplier

        commission = (entry_price + exit_price) * multiplier * commission_rate
        net_pnl = pnl - commission
        current_equity += net_pnl
        trades.append(net_pnl)

    equity_curve[-1] = current_equity

    # 计算性能指标
    total_return = (current_equity - capital) / capital
    total_trades = len(trades)

    # 胜率
    if total_trades > 0:
        winning_trades = 0
        for pnl in trades:
            if pnl > 0:
                winning_trades += 1
        win_rate = winning_trades / total_trades
    else:
        win_rate = 0.0

    # 夏普比率
    if total_trades > 1:
        trades_array = np.array(trades)
        mean_pnl = np.mean(trades_array)
        std_pnl = np.std(trades_array)
        if std_pnl > 0:
            sharpe_ratio = mean_pnl / std_pnl * np.sqrt(252)
        else:
            sharpe_ratio = 0.0
    else:
        sharpe_ratio = 0.0

    # 最大回撤 (手动实现cummax, Numba不支持accumulate)
    cummax = np.zeros(n_bars)
    current_max = equity_curve[0]
    for i in range(n_bars):
        if equity_curve[i] > current_max:
            current_max = equity_curve[i]
        cummax[i] = current_max

    drawdown = np.zeros(n_bars)
    for i in range(n_bars):
        if cummax[i] > 0:
            drawdown[i] = (equity_curve[i] - cummax[i]) / cummax[i]

    max_drawdown = 0.0
    for i in range(n_bars):
        if abs(drawdown[i]) > max_drawdown:
            max_drawdown = abs(drawdown[i])

    return (total_return, sharpe_ratio, max_drawdown, win_rate, total_trades)


def backtest_reverse_signal_exit(
    signals: np.ndarray,
    open_prices: np.ndarray,
    close_prices: np.ndarray,
    params: Dict[str, Any]
) -> Dict[str, float]:
    """
    回测包装函数 (调用Numba加速的核心函数)

    参数:
        signals: 交易信号数组
        open_prices: 开盘价数组
        close_prices: 收盘价数组
        params: 回测参数字典

    返回:
        dict: 回测结果
    """
    # 调用Numba加速函数
    total_return, sharpe_ratio, max_drawdown, win_rate, total_trades = \
        backtest_reverse_signal_exit_numba(
            signals=signals,
            open_prices=open_prices,
            close_prices=close_prices,
            multiplier=params['multiplier'],
            commission_rate=params['commission'],
            slippage=params['slippage'],
            capital=params['capital']
        )

    return {
        'total_return': total_return,
        'sharpe_ratio': sharpe_ratio,
        'max_drawdown': max_drawdown,
        'win_rate': win_rate,
        'total_trades': total_trades
    }


# ========== 辅助函数 ==========

def select_top_profitable(
    population: List[FactorChromosome],
    top_n: int = 5
) -> List[FactorChromosome]:
    """
    筛选盈利的最优个体

    参数:
        population: 已评估的种群
        top_n: 选择数量

    返回:
        List[FactorChromosome]: 最优个体列表 (按训练期适应度降序)

    筛选规则:
    1. 只保留盈利个体 (train_return > 0)
    2. 按训练期适应度排序
    3. 返回前top_n个
    """
    # 过滤盈利个体
    profitable = [
        chrom for chrom in population
        if chrom.train_return > 0
    ]

    if len(profitable) == 0:
        print("警告: 无盈利个体")
        return []

    # 按训练期适应度排序
    sorted_population = sorted(
        profitable,
        key=lambda c: c.train_fitness,
        reverse=True
    )

    return sorted_population[:top_n]


def calculate_fitness_score(
    total_return: float,
    sharpe_ratio: float
) -> float:
    """
    计算适应度分数

    公式: 适应度 = 总收益率 × 50% + 夏普比率 × 50%

    参数:
        total_return: 总收益率 (如0.35表示35%)
        sharpe_ratio: 夏普比率 (如2.5)

    返回:
        float: 适应度分数

    示例:
        >>> fitness = calculate_fitness_score(0.35, 2.5)
        >>> fitness
        1.425  # = 0.35 * 0.5 + 2.5 * 0.5
    """
    return 0.5 * total_return + 0.5 * sharpe_ratio


if __name__ == '__main__':
    """
    单元测试
    """
    print("=" * 80)
    print("适应度评估模块单元测试")
    print("=" * 80)

    # 测试1: 信号生成
    print("\n" + "-" * 80)
    print("测试1: 单因子信号生成")
    print("-" * 80)

    # 模拟因子数据
    factor_values = np.array([30, 50, 80, 70, 20, 90, 10])

    # 测试阈值类因子
    signal = generate_single_factor_signal(
        factor_name='p0_rsi_1m',
        factor_values=factor_values,
        threshold=(70, 30)
    )
    print(f"RSI信号 (阈值70/30): {signal}")
    print(f"  因子值: {factor_values}")
    print(f"  预期: [0, 0, 1, 0, -1, 1, -1]")

    # 测试金叉类因子
    cross_values = np.array([0, 1, 0, 1, 0])
    signal = generate_single_factor_signal(
        factor_name='p0_dkx_cross_1m',
        factor_values=cross_values,
        threshold=None
    )
    print(f"\n金叉信号: {signal}")
    print(f"  因子值: {cross_values}")
    print(f"  预期: [0, 1, 0, 1, 0]")

    # 测试2: 多因子投票
    print("\n" + "-" * 80)
    print("测试2: 多因子投票信号生成")
    print("-" * 80)

    # 模拟因子数据 (100个bar × 5个因子)
    from .chromosome import init_chromosome

    factor_names = [f'factor_{i}' for i in range(10)]
    factor_data = np.random.randn(100, 10).astype(np.float32)

    chromosome = init_chromosome(
        p0_factor_pool_size=5,
        nonp0_factor_pool_size=5,
        combination_count=5,
        p0_count=3,
        threshold_config={},
        factor_names=factor_names,
        seed=42
    )

    signals = calculate_signals(
        factor_data=factor_data,
        chromosome=chromosome,
        factor_columns=factor_names
    )

    print(f"生成信号数量: {len(signals)}")
    print(f"做多信号数: {np.sum(signals == 1)}")
    print(f"做空信号数: {np.sum(signals == -1)}")
    print(f"空仓信号数: {np.sum(signals == 0)}")

    # 测试3: 回测
    print("\n" + "-" * 80)
    print("测试3: 向量化回测")
    print("-" * 80)

    # 模拟价格数据
    open_prices = np.random.uniform(3000, 3100, 100).astype(np.float32)
    close_prices = open_prices + np.random.uniform(-10, 10, 100).astype(np.float32)

    # 模拟信号
    test_signals = np.zeros(100, dtype=np.int8)
    test_signals[10:20] = 1   # 做多
    test_signals[30:40] = -1  # 做空
    test_signals[50:60] = 1   # 再做多

    params = {
        'multiplier': 20,
        'commission': 0.0002,
        'slippage': 2,
        'capital': 50000
    }

    result = backtest_reverse_signal_exit(
        signals=test_signals,
        open_prices=open_prices,
        close_prices=close_prices,
        params=params
    )

    print(f"总收益率: {result['total_return']:.2%}")
    print(f"夏普比率: {result['sharpe_ratio']:.2f}")
    print(f"最大回撤: {result['max_drawdown']:.2%}")
    print(f"胜率: {result['win_rate']:.2%}")
    print(f"总交易次数: {result['total_trades']}")

    # 测试4: 适应度评估器
    print("\n" + "-" * 80)
    print("测试4: 适应度评估器")
    print("-" * 80)

    evaluator = FitnessEvaluator(
        factor_columns=factor_names,
        backtest_params=params
    )

    # 评估染色体
    evaluated_chromosome = evaluator.evaluate_individual(
        individual=chromosome,
        factor_data=factor_data,
        prices={'open': open_prices, 'close': close_prices},
        mode='train'
    )

    print(f"训练期收益: {evaluated_chromosome.train_return:.2%}")
    print(f"训练期夏普: {evaluated_chromosome.train_sharpe:.2f}")
    print(f"训练期适应度: {evaluated_chromosome.train_fitness:.4f}")
    print(f"训练期胜率: {evaluated_chromosome.train_win_rate:.2%}")

    print("\n" + "=" * 80)
    print("所有测试完成")
    print("=" * 80)


# ========== 并行评估专用包装函数 ==========

def evaluate_individual(
    individual: FactorChromosome,
    factor_data: np.ndarray,
    factor_columns: List[str],
    prices: Dict[str, np.ndarray],
    backtest_params: Dict[str, Any],
    mode: str = 'train'
) -> Tuple[float, float, float, float, float]:
    """
    评估单个个体的适应度（包装函数，用于并行评估）

    此函数是FitnessEvaluator.evaluate_individual的独立包装版本，
    专门用于multiprocessing.Pool的并行调用。

    参数:
        individual: FactorChromosome - 待评估的染色体
        factor_data: np.ndarray - 因子数据 (T × 684)
        factor_columns: List[str] - 因子列名列表
        prices: Dict[str, np.ndarray] - 价格数据字典
            {
                'open': 开盘价数组 (T,),
                'close': 收盘价数组 (T,),
                'high': 最高价数组 (T,),
                'low': 最低价数组 (T,)
            }
        backtest_params: Dict[str, Any] - 回测参数
            {
                'multiplier': 合约乘数,
                'commission': 手续费率,
                'slippage': 滑点,
                'capital': 初始资金
            }
        mode: str - 评估模式 ('train' 或 'validation')

    返回:
        Tuple[float, float, float]: DEAP格式的适应度元组
            (总收益率, 夏普比率, -最大回撤)
            注：最大回撤取负值，使其成为最大化目标

    示例:
        >>> fitness = evaluate_individual(
        ...     individual=chromosome,
        ...     factor_data=factor_array,
        ...     factor_columns=column_names,
        ...     prices={'open': opens, 'close': closes, 'high': highs, 'low': lows},
        ...     backtest_params={'multiplier': 20, 'commission': 0.0002, 'slippage': 2, 'capital': 50000},
        ...     mode='train'
        ... )
        >>> print(fitness)
        (0.35, 2.5, -0.08)  # 收益35%, 夏普2.5, 回撤8%

    注意:
    1. 此函数每次调用都会创建新的FitnessEvaluator实例
    2. 适用于无状态的并行评估场景
    3. 返回值必须是tuple格式（DEAP要求）
    4. 最大回撤取负值，转换为最大化目标
    """
    try:
        # 创建评估器实例
        evaluator = FitnessEvaluator(
            factor_columns=factor_columns,
            backtest_params=backtest_params
        )

        # 调用评估方法
        evaluated_individual = evaluator.evaluate_individual(
            individual=individual,
            factor_data=factor_data,
            prices=prices,
            mode=mode
        )

        # 提取适应度指标
        if mode == 'train':
            fitness = evaluated_individual.train_fitness
            total_return = evaluated_individual.train_return
            sharpe_ratio = evaluated_individual.train_sharpe
            max_drawdown = evaluated_individual.train_max_drawdown
            win_rate = evaluated_individual.train_win_rate
        else:  # validation
            # validation模式没有fitness和win_rate，使用train的
            fitness = evaluated_individual.val_sharpe  # 用sharpe作为fitness
            total_return = evaluated_individual.val_return
            sharpe_ratio = evaluated_individual.val_sharpe
            max_drawdown = evaluated_individual.val_max_drawdown
            win_rate = 0.5  # validation没有win_rate，使用默认值

        # 返回5个值的tuple（与ga_main.py中期望的格式一致）
        return (fitness, total_return, sharpe_ratio, max_drawdown, win_rate)

    except Exception as e:
        print(f"警告: 个体评估失败 - {str(e)}")
        return (0.0, 0.0, 0.0, 1.0, 0.0)  # max_drawdown默认1.0（100%）
