"""示例 06：多股票净值对比图。

运行: uv run python examples/06_plotter_compare.py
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
from src.plotter import plot_compare_netvalue


def main():
    config = load_config()
    db = StockDB(config.database)

    stocks = [
        ("sh.600000", "浦发银行"),
        ("sh.600519", "贵州茅台"),
        ("sz.000001", "平安银行"),
        ("sz.000858", "五  粮  液"),
    ]

    results = []
    for code, name in stocks:
        print(f"Computing {name}...")
        df = db.query_daily(code, "2020-01-01", "2025-12-31",
                            adjustflag=AdjustFlag.FORWARD)
        analyzer = StockAnalyzer(code, name, df)
        analyzer.compute_all()
        results.append(analyzer.result)

    # 画对比图
    plot_compare_netvalue(
        results,
        title="多股票净值对比 (2020-2025, 前复权)",
        save="logs/example_06_compare.png",
    )

    print("Chart saved to logs/example_06_compare.png")
    db.close()


if __name__ == "__main__":
    main()
