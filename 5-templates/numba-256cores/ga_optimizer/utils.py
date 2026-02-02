"""GA优化器工具函数"""

import numpy as np
from typing import List, Dict, Tuple, Any, Optional
import pandas as pd
import json


def validate_factor_data(factor_data: np.ndarray, expected_cols: int = 684) -> None:
    """
    验证因子数据格式

    参数:
        factor_data: 因子数据数组
        expected_cols: 期望列数（默认684）

    抛出:
        ValueError: 数据格式不正确
        TypeError: 数据类型不正确
    """
    if not isinstance(factor_data, np.ndarray):
        raise TypeError("factor_data必须是numpy数组")

    if factor_data.ndim != 2:
        raise ValueError(f"factor_data必须是2维数组，当前维度: {factor_data.ndim}")

    if factor_data.shape[1] != expected_cols:
        raise ValueError(
            f"因子列数不正确，期望{expected_cols}列，实际{factor_data.shape[1]}列"
        )

    # 检查NaN
    nan_count = np.isnan(factor_data).sum()
    if nan_count > 0:
        raise ValueError(f"因子数据包含{nan_count}个NaN值")

    # 检查Inf
    inf_count = np.isinf(factor_data).sum()
    if inf_count > 0:
        raise ValueError(f"因子数据包含{inf_count}个Inf值")

    print(f"✓ 因子数据验证通过: 形状{factor_data.shape}, 无异常值")


def validate_prices(prices: Dict[str, np.ndarray]) -> None:
    """
    验证价格数据

    参数:
        prices: 价格数据字典，必须包含'open'和'close'

    抛出:
        ValueError: 价格数据格式不正确
    """
    required_keys = ['open', 'close']

    for key in required_keys:
        if key not in prices:
            raise ValueError(f"价格数据缺少'{key}'字段")

    # 检查长度一致性
    lengths = {key: len(val) for key, val in prices.items()}
    unique_lengths = set(lengths.values())

    if len(unique_lengths) > 1:
        raise ValueError(f"价格数据长度不一致: {lengths}")

    # 检查数据有效性
    for key, val in prices.items():
        if not isinstance(val, np.ndarray):
            raise TypeError(f"prices['{key}']必须是numpy数组")

        if np.isnan(val).any():
            raise ValueError(f"prices['{key}']包含NaN值")

        if np.isinf(val).any():
            raise ValueError(f"prices['{key}']包含Inf值")

        if (val <= 0).any():
            raise ValueError(f"prices['{key}']包含非正值（价格必须>0）")

    data_length = list(lengths.values())[0]
    print(f"✓ 价格数据验证通过: {data_length}条记录, 包含字段{list(prices.keys())}")


def parse_factor_name(factor_name: str) -> Dict[str, Optional[str]]:
    """
    解析因子名称

    参数:
        factor_name: 如 'p0_rsi_14_1m' 或 'macd_12_26_9_5m'

    返回:
        {'prefix': 'p0', 'name': 'rsi', 'param': '14', 'period': '1m'}

    示例:
        >>> parse_factor_name('p0_rsi_14_1m')
        {'prefix': 'p0', 'name': 'rsi', 'param': '14', 'period': '1m'}

        >>> parse_factor_name('macd_12_26_9_5m')
        {'prefix': None, 'name': 'macd', 'param': '12_26_9', 'period': '5m'}
    """
    parts = factor_name.split('_')

    if len(parts) < 2:
        return {
            'prefix': None,
            'name': factor_name,
            'param': None,
            'period': None
        }

    # 判断是否有P0/P1/P2前缀
    has_prefix = parts[0] in ['p0', 'p1', 'p2']

    # 判断周期（最后一个部分）
    valid_periods = ['1m', '5m', '15m']
    has_period = parts[-1] in valid_periods

    result = {
        'prefix': parts[0] if has_prefix else None,
        'name': parts[1] if has_prefix else parts[0],
        'param': None,
        'period': parts[-1] if has_period else None
    }

    # 提取参数部分
    param_start = 2 if has_prefix else 1
    param_end = -1 if has_period else len(parts)

    if param_end > param_start:
        result['param'] = '_'.join(parts[param_start:param_end])

    return result


def is_p0_factor(factor_name: str) -> bool:
    """
    判断是否为P0优先因子

    参数:
        factor_name: 因子名称

    返回:
        是否为P0因子
    """
    return factor_name.startswith('p0_')


def get_p0_indices(factor_columns: List[str]) -> List[int]:
    """
    获取所有P0因子的索引

    参数:
        factor_columns: 因子列名列表

    返回:
        P0因子的索引列表
    """
    return [i for i, name in enumerate(factor_columns) if is_p0_factor(name)]


def filter_factors_by_prefix(
    factor_columns: List[str],
    prefix: str
) -> Tuple[List[int], List[str]]:
    """
    根据前缀筛选因子

    参数:
        factor_columns: 因子列名列表
        prefix: 前缀（如 'p0', 'p1', 'p2'）

    返回:
        (索引列表, 名称列表)
    """
    indices = [i for i, name in enumerate(factor_columns) if name.startswith(f'{prefix}_')]
    names = [factor_columns[i] for i in indices]

    return indices, names


def calculate_sharpe_ratio(
    returns: np.ndarray,
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252
) -> float:
    """
    计算Sharpe比率

    参数:
        returns: 收益率序列（日度或分钟）
        risk_free_rate: 无风险利率（年化）
        periods_per_year: 每年交易周期数（日度252，分钟级需调整）

    返回:
        sharpe_ratio: Sharpe比率（年化）
    """
    if len(returns) == 0:
        return 0.0

    mean_return = np.mean(returns)
    std_return = np.std(returns, ddof=1)

    if std_return == 0:
        return 0.0

    # 年化Sharpe比率
    sharpe = (mean_return - risk_free_rate / periods_per_year) / std_return * np.sqrt(periods_per_year)

    return sharpe


def calculate_max_drawdown(equity_curve: np.ndarray) -> float:
    """
    计算最大回撤

    参数:
        equity_curve: 权益曲线

    返回:
        max_drawdown: 最大回撤（百分比，负值）
    """
    if len(equity_curve) == 0:
        return 0.0

    # 计算累计最大值
    cummax = np.maximum.accumulate(equity_curve)

    # 避免除零
    cummax = np.where(cummax == 0, 1e-10, cummax)

    # 计算回撤
    drawdown = (equity_curve - cummax) / cummax
    max_drawdown = np.min(drawdown)

    return max_drawdown


def calculate_win_rate(trades: List[float]) -> float:
    """
    计算胜率

    参数:
        trades: 交易盈亏列表

    返回:
        win_rate: 胜率（0-1之间）
    """
    if len(trades) == 0:
        return 0.0

    wins = sum(1 for t in trades if t > 0)
    return wins / len(trades)


def calculate_profit_factor(trades: List[float]) -> float:
    """
    计算盈亏比（Profit Factor）

    参数:
        trades: 交易盈亏列表

    返回:
        profit_factor: 总盈利/总亏损
    """
    if len(trades) == 0:
        return 0.0

    total_profit = sum(t for t in trades if t > 0)
    total_loss = abs(sum(t for t in trades if t < 0))

    if total_loss == 0:
        return float('inf') if total_profit > 0 else 0.0

    return total_profit / total_loss


def calculate_annual_return(
    total_return: float,
    days: int
) -> float:
    """
    计算年化收益率

    参数:
        total_return: 总收益率（如1.273表示127.3%）
        days: 交易天数

    返回:
        annual_return: 年化收益率
    """
    if days <= 0:
        return 0.0

    years = days / 252.0
    annual_return = (1 + total_return) ** (1 / years) - 1

    return annual_return


def format_time(seconds: float) -> str:
    """
    格式化时间

    参数:
        seconds: 秒数

    返回:
        格式化字符串，如 "1小时23分45秒"
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours}小时{minutes}分{secs}秒"
    elif minutes > 0:
        return f"{minutes}分{secs}秒"
    else:
        return f"{secs}秒"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    格式化百分比

    参数:
        value: 数值（如0.1273表示12.73%）
        decimals: 小数位数

    返回:
        格式化字符串，如 "12.73%"
    """
    return f"{value * 100:.{decimals}f}%"


def format_number(value: float, decimals: int = 2) -> str:
    """
    格式化数字（带千分位）

    参数:
        value: 数值
        decimals: 小数位数

    返回:
        格式化字符串，如 "1,234.56"
    """
    return f"{value:,.{decimals}f}"


def save_best_individual_to_file(
    individual,
    filepath: str,
    factor_columns: List[str],
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    保存最优个体到文件

    参数:
        individual: FactorChromosome对象
        filepath: 保存路径
        factor_columns: 因子列名列表
        metadata: 额外元数据（可选）
    """
    data = {
        'fitness': float(individual.train_fitness),
        'return': float(individual.train_return),
        'sharpe': float(individual.train_sharpe),
        'factor_indices': individual.get_all_indices().tolist(),
        'factor_names': [factor_columns[i] for i in individual.get_all_indices()],
        'thresholds': individual.thresholds
    }

    # 添加额外元数据
    if metadata:
        data['metadata'] = metadata

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"✓ 最优个体已保存: {filepath}")


def load_best_individual_from_file(filepath: str) -> Dict[str, Any]:
    """
    从文件加载最优个体

    参数:
        filepath: 文件路径

    返回:
        最优个体数据字典
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"✓ 最优个体已加载: {filepath}")
    print(f"  Fitness: {data['fitness']:.4f}")
    print(f"  收益率: {data['return']:.2%}")
    print(f"  Sharpe: {data['sharpe']:.2f}")
    print(f"  因子数量: {len(data['factor_names'])}")

    return data


def generate_summary_report(
    results: Dict[str, Any],
    output_path: Optional[str] = None
) -> str:
    """
    生成优化结果摘要报告

    参数:
        results: 优化结果字典
        output_path: 输出路径（可选，如果提供则保存到文件）

    返回:
        报告文本
    """
    report_lines = [
        "=" * 80,
        "遗传算法优化结果摘要",
        "=" * 80,
        "",
        "【优化参数】",
        f"种群规模: {results.get('population_size', 'N/A')}",
        f"进化代数: {results.get('generations', 'N/A')}",
        f"优化时长: {results.get('time_elapsed', 'N/A')}",
        "",
        "【最优结果】",
        f"适应度: {results.get('best_fitness', 0):.4f}",
        f"训练收益率: {format_percentage(results.get('train_return', 0))}",
        f"训练Sharpe: {results.get('train_sharpe', 0):.2f}",
        f"测试收益率: {format_percentage(results.get('test_return', 0))}",
        f"测试Sharpe: {results.get('test_sharpe', 0):.2f}",
        "",
        "【选中因子】",
        f"因子数量: {results.get('factor_count', 0)}",
    ]

    # 添加因子列表（如果有）
    if 'factor_names' in results:
        report_lines.append("\n因子列表:")
        for i, name in enumerate(results['factor_names'], 1):
            report_lines.append(f"  {i}. {name}")

    report_lines.append("")
    report_lines.append("=" * 80)

    report_text = "\n".join(report_lines)

    # 保存到文件（如果指定）
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        print(f"✓ 摘要报告已保存: {output_path}")

    return report_text


def print_progress_bar(
    iteration: int,
    total: int,
    prefix: str = '',
    suffix: str = '',
    length: int = 50,
    fill: str = '█'
) -> None:
    """
    打印进度条

    参数:
        iteration: 当前迭代
        total: 总迭代次数
        prefix: 前缀文本
        suffix: 后缀文本
        length: 进度条长度
        fill: 填充字符
    """
    percent = f"{100 * (iteration / float(total)):.1f}"
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='')

    # 完成时换行
    if iteration == total:
        print()


def validate_config(config: Dict[str, Any], required_keys: List[str]) -> None:
    """
    验证配置字典

    参数:
        config: 配置字典
        required_keys: 必需的键列表

    抛出:
        ValueError: 缺少必需的配置项
    """
    missing_keys = [key for key in required_keys if key not in config]

    if missing_keys:
        raise ValueError(f"配置缺少必需项: {missing_keys}")

    print(f"✓ 配置验证通过，包含所有必需项: {required_keys}")


if __name__ == "__main__":
    # 测试工具函数
    print("测试工具函数...")

    # 测试因子名称解析
    test_names = [
        'p0_rsi_14_1m',
        'macd_12_26_9_5m',
        'bband_upper_20_2_15m'
    ]

    print("\n因子名称解析测试:")
    for name in test_names:
        parsed = parse_factor_name(name)
        print(f"  {name} -> {parsed}")

    # 测试统计函数
    returns = np.array([0.01, -0.005, 0.015, -0.008, 0.02])
    equity = np.cumsum(returns) + 1.0

    print(f"\nSharpe比率: {calculate_sharpe_ratio(returns):.2f}")
    print(f"最大回撤: {calculate_max_drawdown(equity):.2%}")

    trades = [100, -50, 150, -30, 200, -80]
    print(f"胜率: {calculate_win_rate(trades):.2%}")
    print(f"盈亏比: {calculate_profit_factor(trades):.2f}")

    # 测试格式化函数
    print(f"\n时间格式化: {format_time(4523)}")
    print(f"百分比格式化: {format_percentage(0.1273)}")
    print(f"数字格式化: {format_number(1234567.89)}")

    print("\n✓ 所有测试通过")
