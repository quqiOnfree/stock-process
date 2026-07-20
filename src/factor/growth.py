"""成长因子 — 基于 baostock 提供的同比 (YoY) 增速。

financial_data 中已含 yoy_* 列，由 baostock 直接计算，无需历史回溯：
  yoy_ni       → 净利润同比增速
  yoy_equity   → 权益同比增速
  yoy_eps_basic → EPS 同比增速
  yoy_asset    → 总资产同比增速

当有足够历史财报时（≥ 8 季度），可选叠加多期增速均值，减少单期噪音。
"""

import pandas as pd
from loguru import logger


def calc_growth_factors(
    df_fin: pd.DataFrame,
    df_fin_hist: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """计算成长因子。

    Args:
        df_fin: 所有股票最新一期财报。需含 code 及 yoy_ni, yoy_equity,
                yoy_eps_basic, yoy_asset 列。
        df_fin_hist: 可选，历史财报用于多期平滑。

    Returns:
        DataFrame, index=code, columns=[np_growth, equity_growth,
                eps_growth, asset_growth]。
    """
    cols = ["np_growth", "equity_growth", "eps_growth", "asset_growth"]
    if df_fin.empty:
        return pd.DataFrame(columns=cols)

    df = df_fin.set_index("code").copy()
    factors = {}

    # YoY 增速映射: 列名 → 因子名
    yoy_map = {
        "yoy_ni": "np_growth",
        "yoy_equity": "equity_growth",
        "yoy_eps_basic": "eps_growth",
        "yoy_asset": "asset_growth",
    }

    for src_col, factor_name in yoy_map.items():
        if src_col in df.columns:
            raw = pd.to_numeric(df[src_col], errors="coerce")
            # 截断极端增速: [-5, 5] → ±500%，超出大概率数据错误或异常值
            factors[factor_name] = raw.clip(lower=-5.0, upper=5.0)

    # 可选：多期平滑，用历史财报的 yoy 均值降噪
    if df_fin_hist is not None and not df_fin_hist.empty:
        dfh = df_fin_hist.copy()
        for src_col, factor_name in yoy_map.items():
            if src_col not in dfh.columns or factor_name not in factors:
                continue
            # 每只股票取最近 8 季度的 yoy 均值
            grouped = dfh.groupby("code")[src_col].apply(
                lambda s: pd.to_numeric(s, errors="coerce").tail(8).mean()
            )
            # 对最新值和均值做加权：0.6×最新 + 0.4×历史均值
            for code in factors[factor_name].index:
                if code in grouped.index and not pd.isna(grouped[code]):
                    latest = factors[factor_name].loc[code]
                    if not pd.isna(latest):
                        factors[factor_name].loc[code] = (
                            0.6 * latest + 0.4 * grouped[code]
                        )

    result = pd.DataFrame(factors, index=df.index)
    # 子因子 → 百分位排名 [0,1]，自动消除量纲和异常值
    for col in result.columns:
        s = result[col].dropna()
        if len(s) < 5:
            continue
        result[col] = s.rank(pct=True)
    result = result.dropna(how="all")

    valid = (~result.isna()).sum()
    logger.debug(
        f"成长因子: {len(result)} 只股票, "
        f"净利增速有效={valid.get('np_growth',0)}, "
        f"权益增速有效={valid.get('equity_growth',0)}, "
        f"EPS 增速有效={valid.get('eps_growth',0)}, "
        f"资产增速有效={valid.get('asset_growth',0)}"
    )
    return result
