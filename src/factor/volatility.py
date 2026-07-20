"""低波因子 — 波动率 / 下行波动率 / 最大回撤。

值越小代表越稳定 → 得分越高。最终因子值取负号（低波 = 高得分）。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_volatility_factors(df_daily_hist: pd.DataFrame) -> pd.DataFrame:
    """计算低波因子。

    Args:
        df_daily_hist: 所有股票的历史日线（近 252 天）。
                       需含 code, trade_date, close, pct_chg 列。

    Returns:
        DataFrame, index=code, columns=[neg_vol, neg_downside_vol, neg_max_dd]。
        值越高代表波动越低（越好）。
    """
    if df_daily_hist.empty:
        return pd.DataFrame(columns=["neg_vol", "neg_downside_vol", "neg_max_dd"])

    df = df_daily_hist.copy()
    if "trade_date" in df.columns:
        df["trade_date"] = pd.to_datetime(df["trade_date"])

    rows = []
    for code, group in df.groupby("code"):
        group = group.sort_values("trade_date")
        if len(group) < 20:  # 至少需要 20 个交易日
            continue

        # 日收益率
        returns = _get_returns(group)

        row = {"code": code}

        # 年化波动率 → 取负（低波=高分）
        daily_std = returns.std()
        row["neg_vol"] = float(-daily_std * np.sqrt(252)) if daily_std > 0 else 0.0

        # 下行波动率 → 取负
        downside = returns[returns < 0]
        if len(downside) > 1:
            ds = float(downside.std() * np.sqrt(252))
        else:
            ds = 0.0
        row["neg_downside_vol"] = float(-ds)

        # 最大回撤 → 取负（回撤越小=得分越高）
        if "close" in group.columns:
            nv = (1 + returns).cumprod()
            running_max = nv.cummax()
            drawdown = (nv - running_max) / running_max
            max_dd = float(drawdown.min())  # 负值，如 -0.3
            row["neg_max_dd"] = float(max_dd)  # 负值，越小(越深)=越差
        else:
            row["neg_max_dd"] = np.nan

        rows.append(row)

    result = pd.DataFrame(rows).set_index("code")

    # 子因子 → 百分位排名 [0,1]，自动消除量纲和异常值
    for col in result.columns:
        s = result[col].dropna()
        if len(s) < 5:
            continue
        result[col] = s.rank(pct=True)

    logger.debug(f"低波因子: {len(result)} 只股票")
    return result


def _get_returns(group: pd.DataFrame) -> pd.Series:
    """从分组数据获取收益率序列。"""
    if "pct_chg" in group.columns:
        returns = pd.to_numeric(group["pct_chg"], errors="coerce") / 100.0
        return returns.dropna()
    if "close" in group.columns:
        close = pd.to_numeric(group["close"], errors="coerce")
        return close.pct_change().dropna()
    return pd.Series(dtype=float)
