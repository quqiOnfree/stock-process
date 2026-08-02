"""情绪因子 — 捕获短期交易活跃度异常放大的股票。

基准窗口 252 天（12 个月）→ 观测窗口 21 天（1 个月）。
通过比值（近期 / 长期均值）消除不同股票换手率绝对值差异，
大盘股换手率 0.3%→0.6% 和小盘股 3%→6% 都是 2x 放量。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_sentiment_factors(df_daily_hist: pd.DataFrame) -> pd.DataFrame:
    """计算情绪因子。

    子因子:
        abn_turnover  = avg(turn[t-21:t-1]) / avg(turn[t-252:t-1])  换手率异动
        abn_volume    = avg(vol[t-21:t-1]) / avg(vol[t-252:t-1])    成交量异动
        vol_breakout  = count(vol > 2×year_median) / 21             异常放量天数占比

    Args:
        df_daily_hist: 所有股票的历史日线（近 252 天）。
                       需含 code, trade_date, turn, volume 列。

    Returns:
        DataFrame, index=code, columns=[abn_turnover, abn_volume, vol_breakout]。
    """
    if df_daily_hist.empty:
        return pd.DataFrame(columns=["abn_turnover", "abn_volume", "vol_breakout"])

    df = df_daily_hist.copy()
    if "trade_date" in df.columns:
        df["trade_date"] = pd.to_datetime(df["trade_date"])

    rows = []
    for code, group in df.groupby("code"):
        group = group.sort_values("trade_date")
        n = len(group)

        # 至少需要 63 天数据（3 个月，确保基准有足够样本）
        if n < 63:
            continue

        row = {"code": code}

        # 排除最近 1 日避免微结构噪音
        recent = group.iloc[n - 22:n - 1]   # 近 21 天（排除 t-1）
        base_1y = group.iloc[max(0, n - 252):n - 22]  # 近 231 天（排除最近 21 天观测窗 + t-1）

        # 换手率异动（比值 clip 防止低基线爆炸）
        if "turn" in group.columns:
            turn_recent = pd.to_numeric(recent["turn"], errors="coerce").mean()
            turn_base = pd.to_numeric(base_1y["turn"], errors="coerce").mean()
            if pd.notna(turn_recent) and pd.notna(turn_base) and turn_base > 1e-12:
                row["abn_turnover"] = float(np.clip(turn_recent / turn_base, 0.1, 10.0))
            else:
                row["abn_turnover"] = np.nan
        else:
            row["abn_turnover"] = np.nan

        # 成交量异动（同样 clip）
        if "volume" in group.columns:
            vol_recent = pd.to_numeric(recent["volume"], errors="coerce").mean()
            vol_base = pd.to_numeric(base_1y["volume"], errors="coerce").mean()
            if pd.notna(vol_recent) and pd.notna(vol_base) and vol_base > 1e-12:
                row["abn_volume"] = float(np.clip(vol_recent / vol_base, 0.1, 10.0))
            else:
                row["abn_volume"] = np.nan
        else:
            row["abn_volume"] = np.nan

        # 异常放量天数占比（成交量 > 2x 年度中位数）
        if "volume" in group.columns and len(base_1y) > 0:
            year_vol = pd.to_numeric(base_1y["volume"], errors="coerce")
            year_median = year_vol.median()
            recent_vol = pd.to_numeric(recent["volume"], errors="coerce")
            if pd.notna(year_median) and year_median > 1e-12 and len(recent_vol) > 0:
                breakout_days = (recent_vol > 2.0 * year_median).sum()
                row["vol_breakout"] = float(breakout_days / len(recent_vol))
            else:
                row["vol_breakout"] = np.nan
        else:
            row["vol_breakout"] = np.nan

        rows.append(row)

    result = pd.DataFrame(rows).set_index("code")

    valid = (~result.isna()).sum()
    logger.debug(
        f"情绪因子: {len(result)} 只股票, "
        f"换手异动有效={valid.get('abn_turnover', 0)}, "
        f"量异动有效={valid.get('abn_volume', 0)}, "
        f"放量占比有效={valid.get('vol_breakout', 0)}"
    )
    return result
