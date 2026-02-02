"""
因子计算命令行工具 - 服务器端直接调用版本

功能：
1. 命令行接口，一键计算495个向量化因子
2. 支持CSV/Pickle输入输出
3. 自动处理多周期数据
4. 灵活配置CPU核心数

使用示例：
    # 基础用法
    python factor_calculator.py --input data.csv --output factors.csv

    # 完整配置
    python factor_calculator.py \
        --input /path/to/data.csv \
        --output /path/to/factors.csv \
        --n_jobs 256 \
        --format pickle

    # Python API
    from factor_calculator import FactorCalculator
    calc = FactorCalculator(n_jobs=256)
    factors = calc.calculate_from_file('data.csv')
"""

import argparse
import sys
import time
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Union, Optional

# 导入核心因子计算模块
from factors_numba_parallel import calculate_all_factors_256cores


class FactorCalculator:
    """
    因子计算器类 - 封装495因子向量化计算

    参数:
        n_jobs: CPU核心数，默认256（服务器）
        verbose: 是否显示详细日志
    """

    def __init__(self, n_jobs: int = 256, verbose: bool = True):
        self.n_jobs = n_jobs
        self.verbose = verbose

    def _log(self, message: str):
        """打印日志"""
        if self.verbose:
            print(message)

    def _validate_dataframe(self, df: pd.DataFrame) -> bool:
        """
        验证DataFrame是否包含必要列

        必需列: open, high, low, close, volume
        """
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing = [col for col in required_cols if col not in df.columns]

        if missing:
            raise ValueError(
                f"数据缺少必需列: {missing}\n"
                f"必需列: {required_cols}\n"
                f"实际列: {list(df.columns)}"
            )

        # 检查数据量
        if len(df) < 100:
            raise ValueError(
                f"数据量太少: {len(df)}条\n"
                f"建议至少100条数据以确保因子计算准确性"
            )

        self._log(f"✅ 数据验证通过: {len(df):,}条 × {len(df.columns)}列")
        return True

    def calculate(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算495个向量化因子

        参数:
            df: 输入数据，必须包含 open/high/low/close/volume

        返回:
            包含495个因子列的DataFrame
        """
        self._validate_dataframe(df)

        self._log("\n" + "="*80)
        self._log("开始计算495个向量化因子")
        self._log("="*80)

        start_time = time.time()

        # 调用核心计算函数
        factors_df = calculate_all_factors_256cores(
            df=df,
            suffix='',
            n_jobs=self.n_jobs
        )

        elapsed = time.time() - start_time

        self._log("\n" + "="*80)
        self._log(f"✅ 因子计算完成")
        self._log(f"   耗时: {elapsed:.1f}秒")
        self._log(f"   因子数量: {factors_df.shape[1]}个")
        self._log(f"   数据行数: {factors_df.shape[0]:,}条")
        self._log("="*80 + "\n")

        return factors_df

    def calculate_from_file(
        self,
        input_path: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
        output_format: str = 'csv'
    ) -> pd.DataFrame:
        """
        从文件读取数据，计算因子，保存结果

        参数:
            input_path: 输入文件路径（CSV或Pickle）
            output_path: 输出文件路径（可选）
            output_format: 输出格式 'csv' 或 'pickle'

        返回:
            因子DataFrame
        """
        input_path = Path(input_path)

        # 检查文件是否存在
        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")

        # 读取数据
        self._log(f"\n📂 读取数据: {input_path}")

        if input_path.suffix == '.csv':
            df = pd.read_csv(input_path)
        elif input_path.suffix in ['.pkl', '.pickle']:
            df = pd.read_pickle(input_path)
        else:
            raise ValueError(
                f"不支持的文件格式: {input_path.suffix}\n"
                f"支持格式: .csv, .pkl, .pickle"
            )

        self._log(f"   数据形状: {df.shape}")

        # 计算因子
        factors_df = self.calculate(df)

        # 保存结果
        if output_path:
            output_path = Path(output_path)

            self._log(f"\n💾 保存结果: {output_path}")

            # 确保输出目录存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if output_format == 'csv':
                factors_df.to_csv(output_path, index=False)
                self._log(f"   格式: CSV")
            elif output_format == 'pickle':
                factors_df.to_pickle(output_path)
                self._log(f"   格式: Pickle")
            else:
                raise ValueError(f"不支持的输出格式: {output_format}")

            # 显示文件大小
            file_size_mb = output_path.stat().st_size / (1024 * 1024)
            self._log(f"   文件大小: {file_size_mb:.1f} MB")

        return factors_df


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='495因子向量化计算工具 - 服务器端一键调用',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 基础用法（CSV输入输出）
  python factor_calculator.py --input data.csv --output factors.csv

  # 指定CPU核心数
  python factor_calculator.py --input data.csv --output factors.csv --n_jobs 256

  # 使用Pickle格式（更快）
  python factor_calculator.py --input data.pkl --output factors.pkl --format pickle

  # 仅计算不保存（用于测试）
  python factor_calculator.py --input data.csv --no-save

架构说明:
  三层因子计算架构（495个因子）
  - 第1层: 基础TA指标（85个/周期）
  - 第2层: J/K类复合因子（80个/周期）
  - 总计: 165个/周期 × 3周期 = 495个因子
        """
    )

    # 必需参数
    parser.add_argument(
        '--input', '-i',
        type=str,
        required=True,
        help='输入数据文件路径（CSV或Pickle格式）'
    )

    # 可选参数
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='输出文件路径（默认：输入文件名_factors.csv）'
    )

    parser.add_argument(
        '--n_jobs', '-n',
        type=int,
        default=256,
        help='CPU核心数（默认：256，适合服务器）'
    )

    parser.add_argument(
        '--format', '-f',
        type=str,
        choices=['csv', 'pickle'],
        default='csv',
        help='输出格式（默认：csv）'
    )

    parser.add_argument(
        '--no-save',
        action='store_true',
        help='仅计算不保存（用于测试）'
    )

    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='静默模式（不显示详细日志）'
    )

    args = parser.parse_args()

    # 处理输出路径
    if not args.no_save and args.output is None:
        input_path = Path(args.input)
        args.output = input_path.parent / f"{input_path.stem}_factors.csv"

    # 创建计算器
    calculator = FactorCalculator(
        n_jobs=args.n_jobs,
        verbose=not args.quiet
    )

    try:
        # 执行计算
        factors_df = calculator.calculate_from_file(
            input_path=args.input,
            output_path=args.output if not args.no_save else None,
            output_format=args.format
        )

        if not args.quiet:
            print("\n" + "="*80)
            print("✅ 全部完成！")
            print("="*80)
            print(f"\n因子形状: {factors_df.shape}")
            print(f"前5列: {list(factors_df.columns[:5])}")

            if not args.no_save:
                print(f"\n结果已保存: {args.output}")

        return 0

    except Exception as e:
        print(f"\n❌ 错误: {e}", file=sys.stderr)

        if not args.quiet:
            import traceback
            print("\n详细错误信息:", file=sys.stderr)
            traceback.print_exc()

        return 1


if __name__ == '__main__':
    sys.exit(main())
