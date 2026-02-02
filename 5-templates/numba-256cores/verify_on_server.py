"""
服务器端因子计算验证脚本

验证内容:
1. 从MySQL读取数据
2. 监控CPU资源消耗
3. 检查多线程启用情况
4. 计算495因子
5. 与VnPy结果对比验证

使用方法:
    python3 verify_on_server.py --symbol fg00 --start_date 2025-01-01 --end_date 2025-01-31
"""

import argparse
import sys
import time
import psutil
import threading
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
import pymysql
from typing import Dict, List

# 导入因子计算器
from factor_calculator import FactorCalculator


class CPUMonitor:
    """CPU监控器 - 实时监控CPU使用率"""

    def __init__(self, interval=1.0):
        self.interval = interval
        self.monitoring = False
        self.cpu_data = []
        self.thread = None

    def _monitor_loop(self):
        """监控循环"""
        while self.monitoring:
            cpu_percent = psutil.cpu_percent(interval=self.interval, percpu=True)
            timestamp = time.time()
            self.cpu_data.append({
                'timestamp': timestamp,
                'cpu_percent_avg': np.mean(cpu_percent),
                'cpu_percent_max': np.max(cpu_percent),
                'cpu_percent_min': np.min(cpu_percent),
                'cpu_count': len(cpu_percent),
                'cpu_cores_active': sum(1 for x in cpu_percent if x > 10)  # 活跃核心数（>10%）
            })
            time.sleep(self.interval)

    def start(self):
        """开始监控"""
        self.monitoring = True
        self.cpu_data = []
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        print("🔍 CPU监控已启动")

    def stop(self):
        """停止监控"""
        self.monitoring = False
        if self.thread:
            self.thread.join(timeout=5)
        print("✅ CPU监控已停止")

    def get_report(self) -> Dict:
        """生成监控报告"""
        if not self.cpu_data:
            return {}

        df = pd.DataFrame(self.cpu_data)

        return {
            'duration_seconds': df['timestamp'].iloc[-1] - df['timestamp'].iloc[0],
            'cpu_count': df['cpu_count'].iloc[0],
            'avg_utilization': df['cpu_percent_avg'].mean(),
            'max_utilization': df['cpu_percent_max'].max(),
            'min_utilization': df['cpu_percent_min'].min(),
            'avg_active_cores': df['cpu_cores_active'].mean(),
            'max_active_cores': df['cpu_cores_active'].max(),
            'samples': len(df)
        }


class MySQLDataLoader:
    """MySQL数据加载器"""

    def __init__(self, host='localhost', port=3306, user='root', password='', database='vnpy'):
        self.config = {
            'host': host,
            'port': port,
            'user': user,
            'password': password,
            'database': database
        }

    def load_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        从MySQL加载K线数据

        参数:
            symbol: 合约代码（如'fg00'）
            start_date: 开始日期 '2025-01-01'
            end_date: 结束日期 '2025-01-31'

        返回:
            包含OHLCV的DataFrame
        """
        print("\n" + "="*80)
        print(f"从MySQL加载数据: {symbol}")
        print("="*80)

        try:
            # 连接数据库
            conn = pymysql.connect(**self.config)
            print(f"✅ 数据库连接成功: {self.config['host']}:{self.config['port']}")

            # 查询SQL
            query = f"""
            SELECT
                datetime,
                open_price as open,
                high_price as high,
                low_price as low,
                close_price as close,
                volume
            FROM dbbardata
            WHERE symbol = '{symbol}'
              AND interval = '1m'
              AND datetime >= '{start_date}'
              AND datetime <= '{end_date}'
            ORDER BY datetime
            """

            # 执行查询
            df = pd.read_sql(query, conn)
            conn.close()

            print(f"✅ 数据加载完成")
            print(f"   时间范围: {df['datetime'].iloc[0]} 至 {df['datetime'].iloc[-1]}")
            print(f"   数据行数: {len(df):,}条")
            print(f"   列名: {list(df.columns)}")

            return df

        except Exception as e:
            print(f"❌ MySQL加载失败: {e}")
            raise


class VnPyValidator:
    """VnPy结果验证器"""

    def __init__(self):
        pass

    def calculate_vnpy_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        使用VnPy方法计算因子（模拟VnPy的计算逻辑）

        注：这里使用简化版本，实际应该使用真实的VnPy策略代码
        """
        print("\n" + "="*80)
        print("使用VnPy方法计算因子（验证基准）")
        print("="*80)

        # TODO: 集成真实的VnPy策略计算逻辑
        # 这里先返回空DataFrame作为占位
        print("⚠️ VnPy验证功能待实现（需要集成fg00_xgboost_verify_20260131.py）")

        return pd.DataFrame()

    def compare_results(self,
                       factors_vectorized: pd.DataFrame,
                       factors_vnpy: pd.DataFrame) -> Dict:
        """
        对比向量化因子和VnPy因子的结果

        返回:
            对比报告字典
        """
        if factors_vnpy.empty:
            return {
                'status': 'skipped',
                'message': 'VnPy验证未实现'
            }

        # TODO: 实现详细对比逻辑
        print("\n" + "="*80)
        print("对比向量化因子 vs VnPy因子")
        print("="*80)

        # 检查列名匹配
        common_cols = set(factors_vectorized.columns) & set(factors_vnpy.columns)
        print(f"共同列数: {len(common_cols)}")

        # 计算差异
        differences = {}
        for col in list(common_cols)[:10]:  # 检查前10列
            diff = (factors_vectorized[col] - factors_vnpy[col]).abs()
            differences[col] = {
                'mean_diff': diff.mean(),
                'max_diff': diff.max(),
                'correlation': factors_vectorized[col].corr(factors_vnpy[col])
            }

        return {
            'status': 'completed',
            'common_columns': len(common_cols),
            'differences': differences
        }


def main():
    """主验证流程"""
    parser = argparse.ArgumentParser(description='服务器端因子计算验证')
    parser.add_argument('--symbol', type=str, default='fg00', help='合约代码')
    parser.add_argument('--start_date', type=str, required=True, help='开始日期 YYYY-MM-DD')
    parser.add_argument('--end_date', type=str, required=True, help='结束日期 YYYY-MM-DD')
    parser.add_argument('--n_jobs', type=int, default=256, help='CPU核心数')
    parser.add_argument('--mysql_host', type=str, default='localhost', help='MySQL主机')
    parser.add_argument('--mysql_port', type=int, default=3306, help='MySQL端口')
    parser.add_argument('--mysql_user', type=str, default='root', help='MySQL用户名')
    parser.add_argument('--mysql_password', type=str, default='', help='MySQL密码')
    parser.add_argument('--mysql_database', type=str, default='vnpy', help='MySQL数据库')

    args = parser.parse_args()

    print("\n" + "="*80)
    print("服务器端因子计算验证")
    print("="*80)
    print(f"合约: {args.symbol}")
    print(f"时间: {args.start_date} 至 {args.end_date}")
    print(f"CPU核心: {args.n_jobs}")
    print(f"MySQL: {args.mysql_host}:{args.mysql_port}/{args.mysql_database}")
    print("="*80)

    # ==================== 步骤1: 从MySQL加载数据 ====================
    mysql_loader = MySQLDataLoader(
        host=args.mysql_host,
        port=args.mysql_port,
        user=args.mysql_user,
        password=args.mysql_password,
        database=args.mysql_database
    )

    try:
        df = mysql_loader.load_data(args.symbol, args.start_date, args.end_date)
    except Exception as e:
        print(f"❌ 数据加载失败，退出验证: {e}")
        return 1

    # ==================== 步骤2: 启动CPU监控 ====================
    cpu_monitor = CPUMonitor(interval=1.0)
    cpu_monitor.start()

    # ==================== 步骤3: 计算向量化因子 ====================
    print("\n" + "="*80)
    print("开始计算495向量化因子")
    print("="*80)

    calculator = FactorCalculator(n_jobs=args.n_jobs, verbose=True)

    start_time = time.time()
    factors_vectorized = calculator.calculate(df)
    elapsed = time.time() - start_time

    # ==================== 步骤4: 停止CPU监控 ====================
    cpu_monitor.stop()
    cpu_report = cpu_monitor.get_report()

    # ==================== 步骤5: VnPy验证（可选） ====================
    validator = VnPyValidator()
    factors_vnpy = validator.calculate_vnpy_factors(df)
    comparison_report = validator.compare_results(factors_vectorized, factors_vnpy)

    # ==================== 步骤6: 生成验证报告 ====================
    print("\n" + "="*80)
    print("验证报告")
    print("="*80)

    print("\n【数据信息】")
    print(f"  合约: {args.symbol}")
    print(f"  时间范围: {args.start_date} 至 {args.end_date}")
    print(f"  数据行数: {len(df):,}条")

    print("\n【因子计算】")
    print(f"  因子数量: {factors_vectorized.shape[1]}个")
    print(f"  计算耗时: {elapsed:.1f}秒")
    print(f"  吞吐量: {len(df)/elapsed:.1f}条/秒")

    print("\n【CPU资源消耗】")
    if cpu_report:
        print(f"  CPU总核心数: {cpu_report['cpu_count']}")
        print(f"  平均利用率: {cpu_report['avg_utilization']:.1f}%")
        print(f"  最高利用率: {cpu_report['max_utilization']:.1f}%")
        print(f"  平均活跃核心: {cpu_report['avg_active_cores']:.0f}个")
        print(f"  最多活跃核心: {cpu_report['max_active_cores']}个")
        print(f"  监控时长: {cpu_report['duration_seconds']:.1f}秒")
        print(f"  监控采样: {cpu_report['samples']}次")

        # 判断多线程是否生效
        if cpu_report['avg_active_cores'] > 50:
            print(f"  ✅ 多线程已启用（{cpu_report['avg_active_cores']:.0f}核活跃）")
        else:
            print(f"  ⚠️ 多线程未充分启用（仅{cpu_report['avg_active_cores']:.0f}核活跃）")

    print("\n【VnPy一致性验证】")
    if comparison_report['status'] == 'skipped':
        print(f"  ⚠️ {comparison_report['message']}")
    else:
        print(f"  ✅ 验证完成")
        print(f"  共同列数: {comparison_report['common_columns']}")

    # 保存报告
    report_path = Path(f"verification_report_{args.symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("服务器端因子计算验证报告\n")
        f.write("="*80 + "\n\n")
        f.write(f"生成时间: {datetime.now()}\n\n")
        f.write(f"合约: {args.symbol}\n")
        f.write(f"数据行数: {len(df):,}\n")
        f.write(f"因子数量: {factors_vectorized.shape[1]}\n")
        f.write(f"计算耗时: {elapsed:.1f}秒\n\n")

        if cpu_report:
            f.write("CPU资源消耗:\n")
            f.write(f"  总核心数: {cpu_report['cpu_count']}\n")
            f.write(f"  平均利用率: {cpu_report['avg_utilization']:.1f}%\n")
            f.write(f"  最高利用率: {cpu_report['max_utilization']:.1f}%\n")
            f.write(f"  平均活跃核心: {cpu_report['avg_active_cores']:.0f}\n")

    print(f"\n✅ 验证报告已保存: {report_path}")
    print("="*80 + "\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
