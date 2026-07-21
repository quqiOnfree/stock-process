"""小市值因子 — A 股最稳定的风格溢价之一。

Size = -ln(mkt_cap)，市值越小 → 得分越高。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_size_factors(mkt_cap: pd.Series) -> pd.DataFrame:
    """计算小市值因子。

    Args:
        mkt_cap: Series, index=code, values=总市值（close × total_share）。

    Returns:
        DataFrame, index=code, columns=[size]。
        返回 raw 值，不 rank（在 scorer 中统一处理）。
    """
    if mkt_cap.empty:
        return pd.DataFrame(columns=["size"])

    raw = -np.log(mkt_cap.where(mkt_cap > 0, other=np.nan))
    result = raw.dropna().to_frame("size")

    logger.debug(f"小市值因子: {len(result)} 只股票")
    return result
