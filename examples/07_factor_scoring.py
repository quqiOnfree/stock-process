"""示例 07：六因子选股打分（纯 rank 驱动）。

运行: uv run python examples/07_factor_scoring.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd

from src.config import load_config
from src.db import StockDB
from src.factor import FactorCalculator


def _cjk_ljust(s: str, width: int) -> str:
    """CJK 感知的左对齐，中文字符计 2 列宽。"""
    display_len = sum(2 if ord(c) > 127 else 1 for c in str(s))
    pad = max(0, width - display_len)
    return str(s) + " " * pad


def main():
    config = load_config()
    db = StockDB(config.database)

    date = "2026-07-31"
    calc = FactorCalculator(
        db,
        date,
        adjustflag="backward",
        use_ic_ir=True,
        ic_ir_lookback=12,
        ic_ir_decay=0.82,
    )

    scores = calc.run()

    if scores.empty:
        print("无有效得分！")
        db.close()
        return

    df_show = scores.reset_index().copy()
    df_show["rank"] = df_show["rank"].astype(int)
    df_show.sort_values("rank", inplace=True)
    df_show.to_csv("logs/factor_scores.csv", index=False, float_format="%.3f", encoding="utf-8-sig")

    # ── Top 20 ──
    print(f"\n{'='*100}")
    print(f"  六因子综合排名 [{date}]  Top 20")
    print(f"{'='*100}")
    # 挑选展示列
    show_cols = ["rank", "code", "composite"]
    for f in ["value", "growth", "quality", "volatility", "momentum", "sentiment", "size"]:
        if f in df_show.columns:
            show_cols.append(f)
    show_cols.extend(["name", "industry"])
    print(df_show[show_cols].head(20).to_string(index=False, max_colwidth=20))

    # ── Top 1 子因子钻取 ──
    print(f"\n{'='*100}")
    print(f"  Top 1 子因子明细: {scores.index[0]} {scores.iloc[0].get('name','')}")
    print(f"{'='*100}")
    drill_cols = sorted([c for c in scores.columns if "_" in c])
    for col in drill_cols:
        val = scores.iloc[0][col]
        if isinstance(val, float) and val == val:  # not NaN
            print(f"    {_cjk_ljust(col, 35)} {val:.3f}")

    # ── 统计 ──
    print(f"\n{'='*60}")
    print(f"  因子分布 ({len(scores)} 只股票, 值域 [0, 1])")
    print(f"{'='*60}")
    factor_list = ["value", "growth", "quality", "volatility", "momentum", "sentiment", "size"]
    stats = []
    for f in factor_list:
        if f in scores.columns:
            s = scores[f]
            stats.append({
                "因子": f,
                "均值": f"{s.mean():.3f}",
                "P50": f"{s.median():.3f}",
                "P95": f"{s.quantile(0.95):.3f}",
                "P5": f"{s.quantile(0.05):.3f}",
            })
    print(pd.DataFrame(stats).to_string(index=False))

    db.close()


if __name__ == "__main__":
    main()
