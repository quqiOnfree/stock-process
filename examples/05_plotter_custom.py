"""示例 05：自定义构图 — Chart + Panel 声明式 API。

自由组合子图和指标：K线 + 均线 + 布林带 + 成交量 + MACD + RSI + KDJ。

运行: uv run python examples/05_plotter_custom.py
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
from src.plotter import Chart, Panel


def main():
    config = load_config()
    db = StockDB(config.database)

    df = db.query_daily("sh.600519", "2024-01-01", "2025-12-31",
                        adjustflag=AdjustFlag.FORWARD)
    analyzer = StockAnalyzer("sh.600519", "贵州茅台", df)
    analyzer.compute_all()

    # ── 自定义构图 ──
    chart = Chart(analyzer.result.df_daily,
                  title="贵州茅台 — 自定义技术分析", figsize=(16, 10))

    # Panel 1: K线 + MA20/60 + 布林带 (高度=3)
    chart.add_panel(Panel.candlestick(ma=[20, 60], boll=True), height=3)

    # Panel 2: 成交量 + VMA5 (高度=1)
    chart.add_panel(Panel.volume(ma=[5]), height=1)

    # Panel 3: MACD — DIF/DEA线 + MACD柱 (高度=1)
    chart.add_panel(Panel.macd(), height=1)

    # Panel 4: RSI(6/24) + 30/70 超买超卖线 (高度=1)
    chart.add_panel(
        Panel.lines(["rsi_6", "rsi_24"], hlines=[30, 70],
                    colors=["#E74C3C", "#3498DB"]),
        height=1,
    )

    # Panel 5: KDJ (高度=1)
    chart.add_panel(
        Panel.lines(["k", "d", "j"], colors=["#F39C12", "#2ECC71", "#9B59B6"]),
        height=1,
    )

    # Panel 6: OBV (高度=1)
    chart.add_panel(Panel.lines(["obv"], colors=["#34495E"]), height=1)

    chart.save("logs/example_05_custom.png")
    print("Chart saved to logs/example_05_custom.png")
    db.close()


if __name__ == "__main__":
    main()
