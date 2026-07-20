"""收益、净值、回撤计算 + 所有标量风险/绩效/估值/基本面指标。

分为两部分:
  Layer 1: add_returns / add_net_value / add_drawdown — 添加列
  Layer 2: calc_xxx — 从 DataFrame 计算标量指标
"""

import datetime as _dt

import numpy as np
import pandas as pd


# ================================================================
# Layer 1: 收益 / 净值 / 回撤（列计算）
# ================================================================

def add_returns(df: pd.DataFrame) -> pd.DataFrame:
    """添加收益率列。列名: daily_return（简单收益率）, log_return（对数收益率）。"""
    df = df.copy()
    if "close" not in df.columns:
        return df

    df["daily_return"] = df["close"].pct_change()
    df["log_return"] = np.log(df["close"] / df["close"].shift(1))
    return df


def add_net_value(
    df: pd.DataFrame,
    initial: float = 1.0,
) -> pd.DataFrame:
    """添加净值列。列名: net_value（从 initial 开始累计）。"""
    df = df.copy()
    if "daily_return" not in df.columns:
        df = add_returns(df)

    df["net_value"] = initial * (1.0 + df["daily_return"].fillna(0)).cumprod()
    return df


def add_drawdown(df: pd.DataFrame) -> pd.DataFrame:
    """添加回撤列。列名: drawdown（回撤比例）, dd_days（回撤持续天数）。"""
    df = df.copy()
    if "net_value" not in df.columns:
        df = add_net_value(df)

    nv: np.ndarray = df["net_value"].to_numpy(dtype=float)  # type: ignore[assignment]
    running_max = np.maximum.accumulate(nv)
    drawdown = (nv - running_max) / running_max

    df["drawdown"] = drawdown

    # 回撤持续天数: 自上次创新高以来的天数
    dd_days = np.zeros(len(df), dtype=int)
    days = 0
    for i in range(len(df)):
        if abs(drawdown[i]) < 1e-12:
            days = 0
        else:
            days += 1
        dd_days[i] = days
    df["dd_days"] = dd_days

    return df


# ================================================================
# Layer 2: 标量指标
# ================================================================

# ── 内部工具 ──

def _get_return_series(df: pd.DataFrame) -> pd.Series | None:
    """获取收益率序列。优先用 daily_return，其次用 pct_chg/100，再自己算。"""
    if "daily_return" in df.columns:
        return df["daily_return"]
    if "pct_chg" in df.columns:
        return df["pct_chg"] / 100.0
    if "close" in df.columns:
        return df["close"].pct_change()
    return None


# ── 风险指标 ──

def calc_volatility(df: pd.DataFrame, trading_days: int = 252) -> float:
    """年化波动率。"""
    returns = _get_return_series(df)
    if returns is None or len(returns.dropna()) < 2:
        return float("nan")
    return float(returns.std(ddof=1) * np.sqrt(trading_days))


def calc_downside_volatility(df: pd.DataFrame, trading_days: int = 252) -> float:
    """下行波动率（只计负收益）。"""
    returns = _get_return_series(df)
    if returns is None:
        return float("nan")
    neg = returns[returns < 0]
    if len(neg.dropna()) < 2:
        return float("nan")
    return float(neg.std(ddof=1) * np.sqrt(trading_days))


def calc_var(df: pd.DataFrame, confidence: float = 0.95) -> float:
    """历史 VaR（Value at Risk）。"""
    returns = _get_return_series(df)
    if returns is None or returns.dropna().empty:
        return float("nan")
    clean = returns.dropna()
    return float(-clean.quantile(1 - confidence))


def calc_max_drawdown(df: pd.DataFrame) -> dict:
    """最大回撤详情。返回 {max_dd, peak_date, trough_date, duration_days}。"""
    if "drawdown" not in df.columns:
        df = add_drawdown(df)
    if df.empty or df["drawdown"].isna().all():
        return {"max_dd": float("nan"), "peak_date": None,
                "trough_date": None, "duration_days": 0}

    idx = df["drawdown"].idxmin()
    max_dd: float = df.loc[idx, "drawdown"]  # type: ignore[assignment]

    if "net_value" in df.columns:
        nv_before = df.loc[:idx, "net_value"]
        if not nv_before.empty:
            peak_idx = nv_before.idxmax()
            peak_date = df.loc[peak_idx, "trade_date"] if "trade_date" in df.columns else None
            trough_date = df.loc[idx, "trade_date"] if "trade_date" in df.columns else None
        else:
            peak_date = None
            trough_date = None
    else:
        peak_date = None
        trough_date = None

    if "dd_days" in df.columns:
        duration_days = int(df.loc[idx, "dd_days"])  # type: ignore[arg-type]
    else:
        duration_days = 0

    return {
        "max_dd": max_dd,
        "peak_date": peak_date,
        "trough_date": trough_date,
        "duration_days": duration_days,
    }


# ── 绩效指标 ──

def calc_total_return(df: pd.DataFrame) -> float:
    """区间总收益率。"""
    if "net_value" not in df.columns:
        df = add_net_value(df)
    nv = df["net_value"].dropna()
    if len(nv) < 2:
        return float("nan")
    return float(nv.iloc[-1] / nv.iloc[0] - 1.0)


def calc_annual_return(df: pd.DataFrame, trading_days: int = 252) -> float:
    """年化收益率。"""
    total_ret = calc_total_return(df)
    if pd.isna(total_ret):
        return float("nan")
    nv = df["net_value"].dropna() if "net_value" in df.columns else None
    if nv is None or len(nv) < 2:
        return float("nan")
    years = len(nv) / trading_days
    if years <= 0:
        return float("nan")
    return float((1 + total_ret) ** (1 / years) - 1)


def calc_sharpe_ratio(
    df: pd.DataFrame,
    risk_free: float = 0.03,
    trading_days: int = 252,
) -> float:
    """夏普比率 = (算术年化收益 - 无风险利率) / 年化波动率。

    标准公式使用日收益率的算术均值年化，而非 CAGR（几何）。
    """
    returns = _get_return_series(df)
    if returns is None:
        return float("nan")
    daily_mean = returns.mean()
    ann_ret = float(daily_mean * trading_days)
    vol = calc_volatility(df, trading_days)
    if pd.isna(ann_ret) or pd.isna(vol) or abs(vol) < 1e-12:
        return float("nan")
    return float((ann_ret - risk_free) / vol)


def calc_calmar_ratio(df: pd.DataFrame, risk_free: float = 0.03) -> float:
    """卡玛比率 = (年化收益 - 无风险利率) / |最大回撤|。"""
    ann_ret = calc_annual_return(df)
    dd_info = calc_max_drawdown(df)
    max_dd = dd_info.get("max_dd", float("nan"))
    if pd.isna(ann_ret) or pd.isna(max_dd) or abs(max_dd) < 1e-12:
        return float("nan")
    return float((ann_ret - risk_free) / abs(max_dd))


def calc_win_rate(df: pd.DataFrame) -> float:
    """胜率 = 正收益天数 / 总交易天数（排除零收益）。"""
    returns = _get_return_series(df)
    if returns is None:
        return float("nan")
    non_zero = returns[returns != 0].dropna()
    if len(non_zero) == 0:
        return float("nan")
    return float((non_zero > 0).sum() / len(non_zero))


def calc_profit_loss_ratio(df: pd.DataFrame) -> float:
    """盈亏比 = 平均正收益 / |平均负收益|。"""
    returns = _get_return_series(df)
    if returns is None:
        return float("nan")
    clean = returns.dropna()
    pos = clean[clean > 0]
    neg = clean[clean < 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    avg_loss = abs(neg.mean())
    if abs(avg_loss) < 1e-12:
        return float("nan")
    return float(pos.mean() / avg_loss)


# ── 估值摘要 ──

def calc_valuation_summary(df: pd.DataFrame) -> dict:
    """从日线提取估值分位点。

    需要列: pe_ttm, pb_mrq, ps_ttm, pcf_ncf_ttm
    返回: 每项的最新值、min、max、20/50/80 分位点。
    """
    fields = {
        "pe": "pe_ttm",
        "pb": "pb_mrq",
        "ps": "ps_ttm",
        "pcf": "pcf_ncf_ttm",
    }
    result: dict = {}
    for short, col in fields.items():
        series = df[col].dropna() if col in df.columns else pd.Series(dtype=float)
        if series.empty:
            for suffix in ("current", "min", "max", "pct20", "pct50", "pct80"):
                result[f"{short}_{suffix}"] = None
        else:
            result[f"{short}_current"] = float(series.iloc[-1])
            result[f"{short}_min"] = float(series.min())
            result[f"{short}_max"] = float(series.max())
            for pct in (20, 50, 80):
                result[f"{short}_pct{pct}"] = float(series.quantile(pct / 100))
    return result


# ── 基本面摘要 ──

def calc_fundamental_summary(df_financial: pd.DataFrame) -> dict:
    """从财报数据提取最新一期基本面指标。"""
    if df_financial is None or df_financial.empty:
        return {}

    if "stat_date" in df_financial.columns:
        latest = df_financial.sort_values("stat_date").iloc[-1]
    else:
        latest = df_financial.iloc[-1]

    fields = [
        "stat_date", "roe_avg", "np_margin", "gp_margin", "net_profit",
        "eps_ttm", "yoy_equity", "yoy_asset", "yoy_ni", "yoy_eps_basic",
        "yoy_pni", "current_ratio", "quick_ratio", "cash_ratio",
        "yoy_liability", "liability_to_asset", "asset_to_equity",
        "cfo_to_or", "cfo_to_np", "dupont_roe",
    ]
    result: dict = {}
    for f in fields:
        if f in latest.index:
            val = latest[f]
            if pd.isna(val):
                result[f] = None
            elif isinstance(val, (str, type(None), _dt.date, _dt.datetime,
                                   pd.Timestamp, np.datetime64)):
                result[f] = str(val)
            elif isinstance(val, (int, float, np.floating, np.integer)):
                result[f] = float(val) if not pd.isna(val) else None
            else:
                result[f] = str(val)
    return result
