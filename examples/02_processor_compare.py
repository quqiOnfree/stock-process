"""示例 02：多股票对比 — compare_stocks / rank_stocks。

运行: uv run python examples/02_processor_compare.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd

from src.config import load_config
from src.db import StockDB
from src.enums import AdjustFlag
from src.processor import StockAnalyzer, compare_stocks, rank_stocks

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 180)
pd.set_option("display.float_format", "{:.4f}".format)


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
        df = db.query_daily(code, "2020-01-01", "2025-12-31",
                            adjustflag=AdjustFlag.FORWARD)
        df_fin = db.query_financials(code)
        analyzer = StockAnalyzer(code, name, df, df_fin)
        analyzer.compute_all()
        results.append(analyzer.result)

    # 按夏普排名
    print("\n========== 按夏普比率排名 ==========")
    ranked = rank_stocks(results, by="sharpe")
    print(ranked[["code", "name", "total_return", "annual_return",
                   "volatility", "sharpe", "calmar", "max_dd", "win_rate"]])

    # PE/PB 对比
    print("\n========== 估值对比 ==========")
    print(ranked[["code", "name", "pe_current", "pb_current"]])

    db.close()


if __name__ == "__main__":
    main()
