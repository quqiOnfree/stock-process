"""技术指标计算 — 趋势、动量、波动、量价类。

每个 add_xxx 函数都是纯函数：输入包含原始列的 DataFrame，返回新增计算列的 DataFrame。
"""

import numpy as np
import pandas as pd
from loguru import logger


# ================================================================
# 趋势类
# ================================================================

def add_ma(
    df: pd.DataFrame,
    windows: tuple[int, ...] = (5, 10, 20, 60, 120, 250),
) -> pd.DataFrame:
    """添加简单移动均线。列名: ma_5, ma_10, ..."""
    df = df.copy()
    if "close" not in df.columns:
        logger.warning("缺少 close 列，跳过 MA 计算")
        return df
    for w in windows:
        df[f"ma_{w}"] = df["close"].rolling(window=w, min_periods=1).mean()
    return df


def add_ema(
    df: pd.DataFrame,
    spans: tuple[int, ...] = (12, 26),
) -> pd.DataFrame:
    """添加指数加权均线。列名: ema_12, ema_26。"""
    df = df.copy()
    if "close" not in df.columns:
        logger.warning("缺少 close 列，跳过 EMA 计算")
        return df
    for s in spans:
        df[f"ema_{s}"] = df["close"].ewm(span=s, adjust=False, min_periods=0).mean()
    return df


def add_bollinger(
    df: pd.DataFrame,
    window: int = 20,
    std: float = 2.0,
) -> pd.DataFrame:
    """添加布林带。列名: boll_mid, boll_upper, boll_lower。"""
    df = df.copy()
    if "close" not in df.columns:
        logger.warning("缺少 close 列，跳过 BOLL 计算")
        return df
    mid = df["close"].rolling(window=window, min_periods=1).mean()
    std_dev = df["close"].rolling(window=window, min_periods=1).std(ddof=1)
    df["boll_mid"] = mid
    df["boll_upper"] = mid + std * std_dev
    df["boll_lower"] = mid - std * std_dev
    return df


# ================================================================
# 动量/摆动类
# ================================================================

def add_rsi(
    df: pd.DataFrame,
    periods: tuple[int, ...] = (6, 12, 24),
) -> pd.DataFrame:
    """RSI 相对强弱指标（Wilder's smoothing）。列名: rsi_6, rsi_12, rsi_24。

    严格实现 Wilder 的原始算法:
      1. 初始值: SMA(gain, N) / SMA(loss, N)
      2. 后续:   avg[t] = (avg[t-1] * (N-1) + val[t]) / N
    """
    df = df.copy()
    if "close" not in df.columns:
        logger.warning("缺少 close 列，跳过 RSI 计算")
        return df

    close_arr = df["close"].values
    n = len(close_arr)

    for p in periods:
        if n < p + 1:
            df[f"rsi_{p}"] = np.nan
            continue

        avg_gain = np.full(n, np.nan)
        avg_loss = np.full(n, np.nan)

        # Step 1: 初始值用 SMA（Skip 第一个 NaN delta）
        gains = np.zeros(n)
        losses = np.zeros(n)
        for i in range(1, n):
            d = close_arr[i] - close_arr[i - 1]
            if d > 0:
                gains[i] = d
            else:
                losses[i] = -d

        # 第一个 avg_gain/avg_loss = 前 p 个有效 delta 的均值
        # 注意要跳过 i=0（delta 无意义），取 [1..p]
        first_g = gains[1:p + 1].sum() / p
        first_l = losses[1:p + 1].sum() / p
        avg_gain[p] = first_g
        avg_loss[p] = first_l

        # Step 2: Wilder's EMA
        for i in range(p + 1, n):
            avg_gain[i] = (avg_gain[i - 1] * (p - 1) + gains[i]) / p
            avg_loss[i] = (avg_loss[i - 1] * (p - 1) + losses[i]) / p

        # Step 3: RSI
        rsi_col = np.full(n, np.nan)
        for i in range(p, n):
            if avg_loss[i] < 1e-12:
                rsi_col[i] = 100.0  # 无下跌 → 超买
            elif avg_gain[i] < 1e-12:
                rsi_col[i] = 0.0    # 无上涨 → 超卖
            else:
                rs = avg_gain[i] / avg_loss[i]
                rsi_col[i] = 100.0 - (100.0 / (1.0 + rs))

        df[f"rsi_{p}"] = rsi_col
    return df


def add_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """MACD 异同移动平均线。列名: dif, dea, macd_bar。"""
    df = df.copy()
    if "close" not in df.columns:
        logger.warning("缺少 close 列，跳过 MACD 计算")
        return df

    ema_fast = df["close"].ewm(span=fast, adjust=False, min_periods=0).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False, min_periods=0).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False, min_periods=0).mean()
    df["dif"] = dif
    df["dea"] = dea
    df["macd_bar"] = 2.0 * (dif - dea)
    return df


def add_kdj(
    df: pd.DataFrame,
    n: int = 9,
    k_period: int = 3,
    d_period: int = 3,
) -> pd.DataFrame:
    """KDJ 随机指标。列名: k, d, j。

    标准公式:
      RSV = (C - L_n) / (H_n - L_n) * 100
      K[t] = (K[t-1] * (kp-1) + RSV[t]) / kp,   K[0] = RSV[0]
      D[t] = (D[t-1] * (dp-1) + K[t]) / dp,     D[0] = K[0]
      J = 3K - 2D
    """
    df = df.copy()
    for col in ["close", "high", "low"]:
        if col not in df.columns:
            logger.warning(f"缺少 {col} 列，跳过 KDJ 计算")
            return df

    low_n = df["low"].rolling(window=n, min_periods=n).min()
    high_n = df["high"].rolling(window=n, min_periods=n).max()
    rsv_arr = ((df["close"] - low_n) / (high_n - low_n).replace(0, np.nan) * 100.0).values
    m = len(rsv_arr)

    k_arr = np.full(m, np.nan)
    d_arr = np.full(m, np.nan)

    # 找第一个有效 RSV 作为初始值
    first = 0
    for i in range(m):
        if not np.isnan(rsv_arr[i]):
            first = i
            break

    k_arr[first] = rsv_arr[first]
    d_arr[first] = k_arr[first]

    # Wilder's smoothing — NaN RSV 时继承前一日值，防止 NaN 永久传播
    for i in range(first + 1, m):
        if np.isnan(rsv_arr[i]):
            k_arr[i] = k_arr[i - 1]
        else:
            k_arr[i] = (k_arr[i - 1] * (k_period - 1) + rsv_arr[i]) / k_period
        d_arr[i] = (d_arr[i - 1] * (d_period - 1) + k_arr[i]) / d_period

    df["k"] = k_arr
    df["d"] = d_arr
    df["j"] = 3.0 * k_arr - 2.0 * d_arr
    return df


def add_wr(
    df: pd.DataFrame,
    period: int = 10,
) -> pd.DataFrame:
    """WR 威廉指标。列名: wr_{period}。"""
    df = df.copy()
    for col in ["close", "high", "low"]:
        if col not in df.columns:
            logger.warning(f"缺少 {col} 列，跳过 WR 计算")
            return df

    high_n = df["high"].rolling(window=period, min_periods=period).max()
    low_n = df["low"].rolling(window=period, min_periods=period).min()
    h_l = (high_n - low_n).replace(0, np.nan)
    df[f"wr_{period}"] = (high_n - df["close"]) / h_l * 100.0
    return df


# ================================================================
# 波动类
# ================================================================

def add_atr(
    df: pd.DataFrame,
    period: int = 14,
) -> pd.DataFrame:
    """ATR 平均真实波幅（Wilder's smoothing）。列名: atr_{period}。

    TR = max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)
    ATR[0] = SMA(TR, period),  ATR[t] = (ATR[t-1]*(period-1) + TR[t]) / period
    """
    df = df.copy()
    for col in ["high", "low", "close"]:
        if col not in df.columns:
            logger.warning(f"缺少 {col} 列，跳过 ATR 计算")
            return df

    prev_close = df["close"].shift(1)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - prev_close).abs()
    tr3 = (df["low"] - prev_close).abs()
    tr_arr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1).values
    n = len(tr_arr)

    atr_arr = np.full(n, np.nan)
    # 第一个 ATR = SMA(TR[1:period+1])，跳过 i=0（TR 基于 prev_close，首日无意义）
    atr_arr[period] = tr_arr[1:period + 1].mean()
    # Wilder's EMA
    for i in range(period + 1, n):
        atr_arr[i] = (atr_arr[i - 1] * (period - 1) + tr_arr[i]) / period

    df[f"atr_{period}"] = atr_arr
    return df


# ================================================================
# 量价类
# ================================================================

def add_obv(df: pd.DataFrame) -> pd.DataFrame:
    """OBV 能量潮。列名: obv。"""
    df = df.copy()
    if "close" not in df.columns or "volume" not in df.columns:
        logger.warning("缺少 close/volume 列，跳过 OBV 计算")
        return df

    direction = np.sign(df["close"].diff().fillna(0))
    df["obv"] = (direction * df["volume"]).cumsum()
    return df


def add_volume_ma(
    df: pd.DataFrame,
    windows: tuple[int, ...] = (5, 20),
) -> pd.DataFrame:
    """添加成交量均线。列名: vol_ma_5, vol_ma_20。"""
    df = df.copy()
    if "volume" not in df.columns:
        logger.warning("缺少 volume 列，跳过成交量均线计算")
        return df
    for w in windows:
        df[f"vol_ma_{w}"] = df["volume"].rolling(window=w, min_periods=1).mean()
    return df
