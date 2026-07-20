"""示例 03：技术分析图 — 预设模板 plot_technical()。

生成 K线 + 成交量 + MACD + RSI 四合一图。

运行: uv run python examples/03_plotter_technical.py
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
from src.plotter import plot_technical


def main():
    config = load_config()
    db = StockDB(config.database)

    # 用最近 3 年数据，图表不会太密
    df = db.query_daily("sh.600519", "2023-01-01", "2025-12-31",
                        adjustflag=AdjustFlag.FORWARD)
    analyzer = StockAnalyzer("sh.600519", "贵州茅台", df)
    analyzer.compute_all()

    # 一行出图
    plot_technical(
        analyzer.result.df_daily,
        title="贵州茅台 — 技术分析",
        ma_windows=(20, 60, 120),
        volume=True,
        macd=True,
        rsi=True,
        save="logs/example_03_technical.png",
    )

    print("Chart saved to logs/example_03_technical.png")
    db.close()


if __name__ == "__main__":
    main()
