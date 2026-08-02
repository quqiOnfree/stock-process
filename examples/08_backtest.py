"""示例 08：多因子回测 — 月度调仓 + 风控 + 绩效图表。

运行: uv run python examples/08_backtest.py

输出:
    logs/backtest_equity.csv       — 日频净值曲线
    logs/backtest_holdings.csv     — 每期持仓明细
    logs/backtest_dashboard.png    — 净值+回撤+因子权重仪表盘
    logs/backtest_summary.png      — 年度收益+绩效指标一览
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import matplotlib
matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.config import load_config
from src.db import StockDB
from src.backtest import Backtester
from src.plotter import plot_backtest_equity, plot_backtest_summary


def main():
    config = load_config()
    db = StockDB(config.database)

    # ── 回测 ──
    bt = Backtester(
        db,
        start_date="2022-01-01",
        end_date="2026-07-24",
        top_n=20,
        frequency="weekly",
        weighting="equal",
        adjustflag="backward",
        use_ic_ir=True,
        # 风控
        industry_cap=5,
        vol_target=0.0,        # 关闭，纯多头天然不利
        vol_lookback=60,
        # 缓冲 zone
        buffer_buy_rank=20,
        buffer_sell_rank=30,   # top_n=20 时 rank>30 才卖
        # 权重稳定
        ic_ir_lookback=12,
        ic_ir_decay=0.82,
        ic_ir_smooth_alpha=0.3,
        ic_ir_max_change=0.10,
        transaction_cost=0.001,
    )

    result = bt.run()

    if result.equity_curve.empty:
        print("回测无有效数据！")
        db.close()
        return

    # ── 打印绩效指标 ──
    print(f"\n{'='*60}")
    print("  回测绩效指标")
    print(f"{'='*60}")
    for k, v in result.metrics.items():
        print(f"  {k:<20s}: {v}")

    if result.turnover:
        print(f"\n  换手率: 均值 {np.mean(result.turnover):.1%}, "
              f"最大 {np.max(result.turnover):.1%}, "
              f"最小 {np.min(result.turnover):.1%}")

    # ── 保存数据 ──
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    # 净值曲线
    result.equity_curve.to_csv(
        logs_dir / "backtest_equity.csv",
        float_format="%.6f", encoding="utf-8-sig",
    )
    print(f"\n净值曲线已保存: logs/backtest_equity.csv ({len(result.equity_curve)} 天)")

    # 持仓明细
    holdings_rows = []
    for h in result.holdings_log:
        for code, w in h["holdings"].items():
            holdings_rows.append({"rebalance_date": h["date"], "code": code, "weight": w})
    if holdings_rows:
        pd.DataFrame(holdings_rows).to_csv(
            logs_dir / "backtest_holdings.csv",
            index=False, float_format="%.4f", encoding="utf-8-sig",
        )
        print(f"持仓明细已保存: logs/backtest_holdings.csv ({len(holdings_rows)} 条)")

    # ── 生成图表 ──
    print("\n生成图表...")

    plot_backtest_equity(
        result,
        title=f"多因子回测 ({bt.frequency} 调仓, Top {bt.top_n})",
        save=str(logs_dir / "backtest_dashboard.png"),
    )
    print("  → logs/backtest_dashboard.png")

    plot_backtest_summary(
        result,
        title=f"绩效汇总 ({bt.start_date} → {bt.end_date})",
        save=str(logs_dir / "backtest_summary.png"),
    )
    print("  → logs/backtest_summary.png")

    # ── 最近一期 Top 10 ──
    if result.holdings_log:
        last = result.holdings_log[-1]
        print(f"\n{'='*60}")
        print(f"  最新一期持仓 [{last['date']}]")
        print(f"{'='*60}")
        sorted_holdings = sorted(last["holdings"].items(), key=lambda x: -x[1])
        for code, w in sorted_holdings:
            print(f"    {code}: {w:.2%}")

    db.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
