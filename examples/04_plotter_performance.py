"""示例 04：绩效曲线图 — 预设模板 plot_performance()。

生成 净值曲线 + 回撤曲线 双轴图。

运行: uv run python examples/04_plotter_performance.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import matplotlib
matplotlib.use("Agg")

from src.config import load_config
from src.db import StockDB
from src.enums import AdjustFlag
from src.processor import StockAnalyzer
from src.plotter import plot_performance


def main():
    config = load_config()
    db = StockDB(config.database)

    df = db.query_daily("sh.600519", "2020-01-01", "2025-12-31",
                        adjustflag=AdjustFlag.FORWARD)
    analyzer = StockAnalyzer("sh.600519", "贵州茅台", df)
    analyzer.compute_all()

    plot_performance(
        analyzer.result.df_daily,
        title="贵州茅台 — 绩效分析 (2020-2025)",
        save="logs/example_04_performance.png",
    )

    print("Chart saved to logs/example_04_performance.png")
    db.close()


if __name__ == "__main__":
    main()
