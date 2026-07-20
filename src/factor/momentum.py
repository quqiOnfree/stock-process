"""动量/反转因子 — 纯累计收益率。

A 股特征: 短期（1月）反转效应强 + 中期（6月）动量弱。
只保留两个子因子：
  st_reversal  = -return[-21:-1]    短期反转
  mt_momentum  =  return[-126:-21]  中期动量

长期反转与价值因子逻辑重叠（超跌=低估值），已移除。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_momentum_factors(df_daily_hist: pd.DataFrame) -> pd.DataFrame:
    """计算动量/反转因子（纯累计收益）。

    子因子:
        st_reversal  = -return[-21:-1]    短期反转
        mt_momentum  =  return[-126:-21]  中期动量

    均排除最近 1 个交易日以避免微结构噪音。

    Args:
        df_daily_hist: 所有股票的历史日线（近 252 天）。

    Returns:
        DataFrame, index=code, columns=[st_reversal, mt_momentum]。
    """
    if df_daily_hist.empty:
        return pd.DataFrame(columns=["st_reversal", "mt_momentum"])

    df = df_daily_hist.copy()
    if "trade_date" in df.columns:
        df["trade_date"] = pd.to_datetime(df["trade_date"])

    rows = []
    for code, group in df.groupby("code"):
        group = group.sort_values("trade_date")
        close = pd.to_numeric(group["close"], errors="coerce")
        n = len(close)

        if n < 21:
            continue

        row = {"code": code}

        # 短期反转：近 1 月（排除最近 1 天），约 21 个交易日
        if n >= 22:
            st_ret = float(close.iloc[n - 2] / close.iloc[n - 22] - 1.0)
            row["st_reversal"] = -st_ret  # 涨多 → 得分低
        else:
            row["st_reversal"] = np.nan

        # 中期动量：近 6 月（排除最近 1 月），约 105 个交易日
        if n >= 127:
            mt_ret = float(close.iloc[n - 22] / close.iloc[n - 127] - 1.0)
            row["mt_momentum"] = mt_ret
        else:
            row["mt_momentum"] = np.nan

        rows.append(row)

    result = pd.DataFrame(rows).set_index("code")

    # 子因子 → 百分位排名 [0,1]，自动消除量纲和异常值
    for col in result.columns:
        s = result[col].dropna()
        if len(s) < 5:
            continue
        result[col] = s.rank(pct=True)

    logger.debug(f"动量/反转因子: {len(result)} 只股票")
    return result
