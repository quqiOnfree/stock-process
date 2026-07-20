"""因子标准化 + 去极值 + 行业中性化。"""

import numpy as np
import pandas as pd
from loguru import logger


def winsorize(series: pd.Series, limits: tuple[float, float] = (0.01, 0.99)) -> pd.Series:
    """百分位去极值：超出上下限的值压缩到边界。

    Args:
        series: 因子值序列。
        limits: (下分位, 上分位)，默认 (1%, 99%)。

    Returns:
        去极值后的 Series。
    """
    lo = series.quantile(limits[0])
    hi = series.quantile(limits[1])
    return series.clip(lower=lo, upper=hi)


def mad_winsorize(series: pd.Series, n_mad: float = 5.0) -> pd.Series:
    """MAD 去极值：超过 n_mad 倍 MAD 的值压缩到边界。

    中位数绝对偏差 (MAD) 对异常值比标准差更鲁棒。

    Args:
        series: 因子值序列。
        n_mad: MAD 倍数，默认 5。

    Returns:
        去极值后的 Series。
    """
    median = series.median()
    mad = (series - median).abs().median()
    if mad < 1e-12:
        return series
    lo = median - n_mad * mad
    hi = median + n_mad * mad
    return series.clip(lower=lo, upper=hi)


def zscore(series: pd.Series) -> pd.Series:
    """截面 z-score 标准化: (x - mean) / std。"""
    std = series.std()
    if std < 1e-12:
        return pd.Series(0.0, index=series.index)
    return (series - series.mean()) / std


def percentile_rank(series: pd.Series) -> pd.Series:
    """排名分位: rank / N。结果在 (0, 1]，异常值不敏感。"""
    return series.rank(pct=True)


def normalize(
    df_factor: pd.DataFrame,
    method: str = "zscore",
    winsor: str | None = "percentile",
) -> pd.DataFrame:
    """因子标准化流水线: 去极值 → 标准化。

    Args:
        df_factor: index=code, columns=因子。允许含 NaN。
        method: 标准化方法，'zscore' 或 'percentile'。
        winsor: 去极值方法，'percentile' / 'mad' / None。

    Returns:
        标准化后的 DataFrame，同 shape。
    """
    df = df_factor.copy()

    for col in df.columns:
        series = df[col].dropna()
        if len(series) < 10:
            continue

        # 去极值
        if winsor == "percentile":
            series = winsorize(series)
        elif winsor == "mad":
            series = mad_winsorize(series)

        # 标准化
        if method == "zscore":
            normalized = zscore(series)
        elif method == "percentile":
            normalized = percentile_rank(series)
        else:
            normalized = series

        df.loc[normalized.index, col] = normalized.values

    return df


def industry_neutralize(df_factor: pd.DataFrame, df_industry: pd.DataFrame) -> pd.DataFrame:
    """行业中性化：因子值对行业哑变量做 OLS 回归，取残差。

    残差 = 因子值中与行业无关的部分，消除行业偏差。

    Args:
        df_factor: index=code, columns=因子值。
        df_industry: index=code, 含 'industry' 列。

    Returns:
        中性化后的因子 DataFrame，同 shape。
    """
    if df_industry is None or df_industry.empty:
        logger.warning("无行业数据，跳过中性化")
        return df_factor

    # 对齐 index
    common = df_factor.index.intersection(df_industry.index)
    if len(common) < 10:
        return df_factor

    df_factor = df_factor.loc[common]
    industries = df_industry.loc[common, "industry"].fillna("未知")

    # 行业哑变量（排除样本数 < 5 的行业避免过拟合）
    ind_counts = industries.value_counts()
    valid_inds = ind_counts[ind_counts >= 5].index
    mask = industries.isin(valid_inds)
    df_factor = df_factor.loc[mask]
    industries = industries.loc[mask]

    dummies = pd.get_dummies(industries, drop_first=True)
    dummies = dummies.astype(float)

    result = df_factor.copy()
    for col in df_factor.columns:
        y = df_factor[col].dropna()
        X = dummies.loc[y.index]
        if len(X.columns) == 0 or len(y) < len(X.columns) + 5:
            continue

        try:
            # OLS: β = (X'X)^-1 X'y
            X_arr = X.values
            y_arr = y.values
            beta = np.linalg.lstsq(X_arr, y_arr, rcond=None)[0]
            residuals = y_arr - X_arr @ beta
            result.loc[y.index, col] = residuals
        except Exception as e:
            logger.debug(f"行业中性化失败 ({col}): {e}")
            continue

    return result
