"""示例 01：单股票分析 — StockAnalyzer 使用。

运行: uv run python examples/01_processor_single.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config
from src.db import StockDB
from src.enums import AdjustFlag
from src.processor import StockAnalyzer


def main():
    config = load_config()
    db = StockDB(config.database)

    # 读取茅台前复权日线 + 财报
    df = db.query_daily("sh.600519", "2020-01-01", "2025-12-31",
                        adjustflag=AdjustFlag.FORWARD)
    df_fin = db.query_financials("sh.600519")

    # 一站式分析
    analyzer = StockAnalyzer("sh.600519", "贵州茅台", df, df_fin)
    analyzer.compute_all()

    # 打印摘要
    print(analyzer.summary_text())

    # 查看新增的计算列名
    new_cols = [c for c in analyzer.result.df_daily.columns
                if c.startswith(("ma_", "rsi_", "macd_", "dif", "dea", "k", "d", "j",
                                 "wr_", "atr_", "obv", "vol_ma", "boll_", "net_value",
                                 "drawdown", "dd_days", "daily_return", "log_return", "ema_"))]
    print(f"\n新增计算列 ({len(new_cols)}):")
    for col in new_cols[:15]:
        print(f"  {col}")
    if len(new_cols) > 15:
        print(f"  ... 还有 {len(new_cols) - 15} 列")

    db.close()


if __name__ == "__main__":
    main()
