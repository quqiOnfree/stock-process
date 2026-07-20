"""示例 07：五因子选股打分。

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

    date = "2026-07-20"
    calc = FactorCalculator(
        db,
        date,
        adjustflag="backward",
        weights={
            "value": 0.20,
            "growth": 0.20,
            "quality": 0.25,
            "volatility": 0.15,
            "momentum": 0.20,
        },
    )

    scores = calc.run(neutralize=True)

    if scores.empty:
        print("无有效得分！")
        db.close()
        return

    # # ── 整理展示列 ──
    # show_cols = ["rank", "code", "name", "industry", "composite",
    #              "value", "growth", "quality", "volatility", "momentum"]
    # df_show = scores.reset_index()[show_cols].head(20).copy()
    # df_show["rank"] = df_show["rank"].astype(int)
    # for c in ["composite", "value", "growth", "quality", "volatility", "momentum"]:
    #     if c in df_show.columns:
    #         df_show[c] = df_show[c].map(lambda x: f"{x:.3f}" if pd.notna(x) else "  N/A")
    # # 重命名表头为中文
    # df_show.columns = ["排名", "代码", "名称", "行业", "综合", "价值", "成长", "质量", "低波", "动量"]

    df_show = scores.reset_index().copy()
    df_show["rank"] = df_show["rank"].astype(int)
    df_show.sort_values("rank", inplace=True)
    df_show.to_csv("logs/factor_scores.csv", index=False, float_format="%.3f", encoding="utf-8-sig")

    # ── Top 20 ──
    print(f"\n{'='*100}")
    print(f"  五因子综合排名 [{date}]  Top 20")
    print(f"{'='*100}")
    print(df_show.to_string(index=False, max_colwidth=16))

    # ── Top 1 子因子钻取 ──
    print(f"\n{'='*100}")
    print(f"  Top 1 子因子明细: {scores.index[0]} {scores.iloc[0].get('name','')}")
    print(f"{'='*100}")
    drill_cols = sorted([c for c in scores.columns if "_" in c])
    for col in drill_cols:
        val = scores.iloc[0][col]
        if not (isinstance(val, float) and val != val):  # not NaN
            print(f"    {_cjk_ljust(col, 35)} {val:>8.3f}")

    # ── 统计 ──
    print(f"\n{'='*50}")
    print(f"  因子分布 ({len(scores)} 只股票)")
    print(f"{'='*50}")
    stats = []
    for f in ["value", "growth", "quality", "volatility", "momentum"]:
        if f in scores.columns:
            s = scores[f]
            stats.append({
                "因子": f, "均值": f"{s.mean():.3f}", "标准差": f"{s.std():.3f}",
                "最大": f"{s.max():.3f}", "最小": f"{s.min():.3f}",
            })
    print(pd.DataFrame(stats).to_string(index=False))

    db.close()


if __name__ == "__main__":
    main()
