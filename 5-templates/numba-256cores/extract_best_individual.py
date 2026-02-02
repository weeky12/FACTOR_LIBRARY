"""
提取最优个体信息
从checkpoint中提取最优因子组合和参数
"""

import pickle
import numpy as np
from pathlib import Path
from ga_optimizer import GAOptimizer


def extract_best_individual(checkpoint_file: str):
    """
    提取最优个体

    参数:
        checkpoint_file: checkpoint文件路径
    """
    print(f"正在加载checkpoint: {checkpoint_file}")

    with open(checkpoint_file, 'rb') as f:
        checkpoint = pickle.load(f)

    # checkpoint可能是dict或对象，统一处理
    if isinstance(checkpoint, dict):
        generation = checkpoint['generation']
        population = checkpoint['population']
        timestamp = checkpoint['timestamp']
        elapsed_time = checkpoint['elapsed_time']
        best_individual = checkpoint['best_individual']
        best_fitness = checkpoint['best_fitness']
    else:
        generation = checkpoint.generation
        population = checkpoint.population
        timestamp = checkpoint.timestamp
        elapsed_time = checkpoint.elapsed_time
        best_individual = checkpoint.best_individual
        best_fitness = checkpoint.best_fitness

    print(f"\nCheckpoint信息:")
    print(f"  代数: {generation}")
    print(f"  种群大小: {len(population)}")
    print(f"  时间戳: {timestamp}")
    print(f"  运行时间: {elapsed_time:.2f}秒")

    print(f"\n最优个体信息:")
    print(f"  适应度: {best_fitness:.6f}")
    print(f"  训练收益率: {best_individual.train_return:.4f} ({best_individual.train_return*100:.2f}%)")
    print(f"  训练夏普比率: {best_individual.train_sharpe:.4f}")
    print(f"  训练最大回撤: {best_individual.train_max_drawdown:.4f} ({best_individual.train_max_drawdown*100:.2f}%)")
    print(f"  训练胜率: {best_individual.train_win_rate:.4f} ({best_individual.train_win_rate*100:.2f}%)")

    # 提取因子信息
    all_indices = best_individual.get_all_indices()
    p0_indices = best_individual.p0_factor_indices
    nonp0_indices = best_individual.nonp0_factor_indices

    print(f"\n因子组合:")
    print(f"  总因子数: {len(all_indices)}")
    print(f"  P0因子数: {len(p0_indices)}")
    print(f"  非P0因子数: {len(nonp0_indices)}")

    # 提取阈值（直接访问thresholds字典）
    thresholds = best_individual.thresholds

    print(f"\n阈值参数:")
    print(f"  原始thresholds: {thresholds}")

    # 根据实际键名访问
    if 'long_threshold' in thresholds:
        print(f"  多头阈值: {thresholds['long_threshold']:.4f}")
        print(f"  空头阈值: {thresholds['short_threshold']:.4f}")
        print(f"  平多阈值: {thresholds['exit_long_threshold']:.4f}")
        print(f"  平空阈值: {thresholds['exit_short_threshold']:.4f}")
    elif 'long' in thresholds:
        print(f"  多头阈值: {thresholds['long']:.4f}")
        print(f"  空头阈值: {thresholds['short']:.4f}")
        print(f"  平多阈值: {thresholds['exit_long']:.4f}")
        print(f"  平空阈值: {thresholds['exit_short']:.4f}")
    else:
        print(f"  阈值数据: {list(thresholds.items())}")

    # 保存因子索引到文件
    output_dir = Path(__file__).parent / "best_factors"
    output_dir.mkdir(exist_ok=True)

    # 保存所有因子索引
    np.save(output_dir / "all_factor_indices.npy", all_indices)
    np.save(output_dir / "p0_factor_indices.npy", p0_indices)
    np.save(output_dir / "nonp0_factor_indices.npy", nonp0_indices)

    # 保存阈值（如果有）
    if thresholds:
        threshold_values = [
            thresholds.get('long_threshold', thresholds.get('long', 0.5)),
            thresholds.get('short_threshold', thresholds.get('short', -0.5)),
            thresholds.get('exit_long_threshold', thresholds.get('exit_long', 0.3)),
            thresholds.get('exit_short_threshold', thresholds.get('exit_short', -0.3))
        ]
        np.save(output_dir / "thresholds.npy", np.array(threshold_values))
    else:
        print("  WARNING: 阈值为空，使用默认值")
        # 使用默认阈值
        default_thresholds = {
            'long_threshold': 0.5,
            'short_threshold': -0.5,
            'exit_long_threshold': 0.3,
            'exit_short_threshold': -0.3
        }
        np.save(output_dir / "thresholds.npy", np.array([0.5, -0.5, 0.3, -0.3]))
        thresholds = default_thresholds

    # 保存完整个体对象
    with open(output_dir / "best_individual.pkl", 'wb') as f:
        pickle.dump(best_individual, f)

    print(f"\n[OK] 因子信息已保存到: {output_dir}")
    print(f"  - all_factor_indices.npy: 所有因子索引")
    print(f"  - p0_factor_indices.npy: P0因子索引")
    print(f"  - nonp0_factor_indices.npy: 非P0因子索引")
    print(f"  - thresholds.npy: 阈值参数")
    print(f"  - best_individual.pkl: 完整个体对象")

    # 返回因子索引列表（用于后续VnPy策略生成）
    return {
        'all_indices': all_indices.tolist(),
        'p0_indices': p0_indices.tolist(),
        'nonp0_indices': nonp0_indices.tolist(),
        'thresholds': thresholds,
        'performance': {
            'fitness': best_fitness,
            'return': best_individual.train_return,
            'sharpe': best_individual.train_sharpe,
            'max_drawdown': best_individual.train_max_drawdown,
            'win_rate': best_individual.train_win_rate
        }
    }


if __name__ == "__main__":
    checkpoint_file = "checkpoints/gen_0009.pkl"

    print("=" * 80)
    print("提取最优因子组合")
    print("=" * 80)

    best_info = extract_best_individual(checkpoint_file)

    print("\n" + "=" * 80)
    print("提取完成！")
    print("=" * 80)
