"""价值因子 — ln(EP) / ln(BP) / ln(SP) / ln(CFP)。

取对数消除 1/x 的非对称性：PE 从 3→15 和从 15→100 的 ln(EP) 变化幅度对称，
不会因为极低 PE 导致 z-score 爆炸。

全部来自日线估值字段，无需财报。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_value_factors(df_daily: pd.DataFrame) -> pd.DataFrame:
    """计算价值因子。

    Args:
        df_daily: 截面日线快照，需含 code, pe_ttm, pb_mrq, ps_ttm, pcf_ncf_ttm 列。

    Returns:
        DataFrame, index=code, columns=[ep, bp, sp, cfp]。
        因子值 = ln(1/估值倍数) = -ln(估值倍数)，越高代表越便宜。
    """
    if df_daily.empty:
        return pd.DataFrame(columns=["ep", "bp", "sp", "cfp"])

    df = df_daily.set_index("code").copy()

    factors = {}

    # EP = ln(1/PE) = -ln(PE)，只取 PE > 0
    if "pe_ttm" in df.columns:
        pe = df["pe_ttm"].where(df["pe_ttm"] > 0, other=np.nan)
        factors["ep"] = np.log(1.0 / pe)

    # BP = ln(1/PB)
    if "pb_mrq" in df.columns:
        pb = df["pb_mrq"].where(df["pb_mrq"] > 0, other=np.nan)
        factors["bp"] = np.log(1.0 / pb)

    # SP = ln(1/PS)
    if "ps_ttm" in df.columns:
        ps = df["ps_ttm"].where(df["ps_ttm"] > 0, other=np.nan)
        factors["sp"] = np.log(1.0 / ps)

    # CFP = ln(1/PCF)
    if "pcf_ncf_ttm" in df.columns:
        pcf = df["pcf_ncf_ttm"].where(df["pcf_ncf_ttm"] > 0, other=np.nan)
        factors["cfp"] = np.log(1.0 / pcf)

    result = pd.DataFrame(factors, index=df.index)
    result = result.dropna(how="all")  # 删掉四个子因子全 NaN 的股票

    # 子因子 → 百分位排名 [0,1]，自动消除量纲和异常值
    for col in result.columns:
        s = result[col].dropna()
        if len(s) < 5:
            continue
        result[col] = s.rank(pct=True)

    missing = len(df) - len(result)
    if missing:
        logger.debug(f"价值因子: {missing} 只股票无有效估值数据，已排除")

    return result
