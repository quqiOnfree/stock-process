"""数据清洗模块。类型转换、日期排序、去重、NaN 处理。

所有 baostock 返回值都是字符串，此模块负责:
- str → float / int 类型转换
- 日期列转 datetime
- 排序、去重
- 列名 PascalCase → snake_case 映射
"""

import pandas as pd
from loguru import logger

from src.enums import AdjustFlag, TradeStatus, IsST

# ── 日线数据 ──────────────────────────────────────────

# baostock 字段 → 数据库列名
KLINE_RENAME_MAP = {
    "date": "trade_date",
    "code": "code",
    "open": "open",
    "high": "high",
    "low": "low",
    "close": "close",
    "preclose": "preclose",
    "volume": "volume",
    "amount": "amount",
    "adjustflag": "adjustflag",
    "turn": "turn",
    "tradestatus": "tradestatus",
    "pctChg": "pct_chg",
    "peTTM": "pe_ttm",
    "pbMRQ": "pb_mrq",
    "psTTM": "ps_ttm",
    "pcfNcfTTM": "pcf_ncf_ttm",
    "isST": "is_st",
}

KLINE_FLOAT_COLS = [
    "open", "high", "low", "close", "preclose",
    "volume", "amount", "turn", "pctChg",
    "peTTM", "pbMRQ", "psTTM", "pcfNcfTTM",
]
KLINE_INT_COLS = []  # tradestatus/isST/adjustflag 已转为 PG ENUM 字符串标签

# ── 财报数据 ──────────────────────────────────────────

# baostock 字段 → 数据库列名
FINANCIAL_RENAME_MAP = {
    # 公共
    "code": "code",
    "pubDate": "pub_date",
    "statDate": "stat_date",
    # Profitability
    "roeAvg": "roe_avg",
    "npMargin": "np_margin",
    "gpMargin": "gp_margin",
    "netProfit": "net_profit",
    "epsTTM": "eps_ttm",
    "MBRevenue": "mb_revenue",
    "totalShare": "total_share",
    "liqaShare": "liqa_share",
    # Operation
    "NRTurnRatio": "nr_turn_ratio",
    "NRTurnDays": "nr_turn_days",
    "INVTurnRatio": "inv_turn_ratio",
    "INVTurnDays": "inv_turn_days",
    "CATurnRatio": "ca_turn_ratio",
    "AssetTurnRatio": "asset_turn_ratio",
    # Growth
    "YOYEquity": "yoy_equity",
    "YOYAsset": "yoy_asset",
    "YOYNI": "yoy_ni",
    "YOYEPSBasic": "yoy_eps_basic",
    "YOYPNI": "yoy_pni",
    # Balance
    "currentRatio": "current_ratio",
    "quickRatio": "quick_ratio",
    "cashRatio": "cash_ratio",
    "YOYLiability": "yoy_liability",
    "liabilityToAsset": "liability_to_asset",
    "assetToEquity": "asset_to_equity",
    # Cash flow
    "CAToAsset": "ca_to_asset",
    "NCAToAsset": "nca_to_asset",
    "tangibleAssetToAsset": "tangible_asset_to_asset",
    "ebitToInterest": "ebit_to_interest",
    "CFOToOR": "cfo_to_or",
    "CFOToNP": "cfo_to_np",
    "CFOToGr": "cfo_to_gr",
    # DuPont
    "dupontROE": "dupont_roe",
    "dupontAssetStoEquity": "dupont_asset_sto_equity",
    "dupontAssetTurn": "dupont_asset_turn",
    "dupontPnitoni": "dupont_pnitoni",
    "dupontNitogr": "dupont_nitogr",
    "dupontTaxBurden": "dupont_tax_burden",
    "dupontIntburden": "dupont_int_burden",
    "dupontEbittogr": "dupont_ebittogr",
}

FINANCIAL_FLOAT_COLS = [
    # Profitability
    "roeAvg", "npMargin", "gpMargin", "netProfit", "epsTTM",
    "MBRevenue", "totalShare", "liqaShare",
    # Operation
    "NRTurnRatio", "NRTurnDays", "INVTurnRatio", "INVTurnDays",
    "CATurnRatio", "AssetTurnRatio",
    # Growth
    "YOYEquity", "YOYAsset", "YOYNI", "YOYEPSBasic", "YOYPNI",
    # Balance
    "currentRatio", "quickRatio", "cashRatio", "YOYLiability",
    "liabilityToAsset", "assetToEquity",
    # Cash flow
    "CAToAsset", "NCAToAsset", "tangibleAssetToAsset",
    "ebitToInterest", "CFOToOR", "CFOToNP", "CFOToGr",
    # DuPont
    "dupontROE", "dupontAssetStoEquity", "dupontAssetTurn",
    "dupontPnitoni", "dupontNitogr", "dupontTaxBurden",
    "dupontIntburden", "dupontEbittogr",
]


def clean_daily_data(df: pd.DataFrame) -> pd.DataFrame:
    """清洗日线 K 线数据。

    1. 类型转换: str → float/int
    2. date → datetime
    3. 按 date 排序
    4. 去重 (基于 date)
    5. 列名重命名: PascalCase → snake_case
    """
    if df.empty:
        return df

    df = df.copy()

    # 1. 数值列转换
    for col in KLINE_FLOAT_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in KLINE_INT_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            # 转为可为空的整数
            df[col] = df[col].astype("Int64")

    # 2. 枚举列: 数字 → PG ENUM 标签
    # 注意: baostock 可能返回空字符串（如停牌时），需同时检查 NaN 和空字符串
    if "adjustflag" in df.columns:
        df["adjustflag"] = df["adjustflag"].apply(
            lambda v: AdjustFlag(int(v)).name.lower() if pd.notna(v) and str(v).strip() != "" else None
        )
    if "tradestatus" in df.columns:
        df["tradestatus"] = df["tradestatus"].apply(
            lambda v: TradeStatus(int(v)).name.lower() if pd.notna(v) and str(v).strip() != "" else None
        )
    if "isST" in df.columns:
        df["isST"] = df["isST"].apply(
            lambda v: IsST(int(v)).name.lower() if pd.notna(v) and str(v).strip() != "" else None
        )

    # 3. date → datetime
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # 4. 排序
    if "date" in df.columns:
        df = df.sort_values("date").reset_index(drop=True)

    # 5. 去重
    before = len(df)
    if "date" in df.columns:
        df = df.drop_duplicates(subset=["date"], keep="first")
    after = len(df)
    if before != after:
        logger.debug(f"日线去重: {before} → {after} 行")

    # 6. 列名重命名
    df = df.rename(columns=KLINE_RENAME_MAP)

    return df


def clean_financial_data(df: pd.DataFrame) -> pd.DataFrame:
    """清洗财报数据。

    1. 数值列 str → float
    2. pubDate/statDate → datetime
    3. 去重
    4. 列名重命名
    """
    if df.empty:
        return df

    df = df.copy()

    # 1. 数值列转换
    for col in FINANCIAL_FLOAT_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 2. 日期列
    for col in ["pubDate", "statDate"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # 3. 去重
    before = len(df)
    if "statDate" in df.columns:
        df = df.drop_duplicates(subset=["statDate"], keep="first")
    after = len(df)
    if before != after:
        logger.debug(f"财报去重: {before} → {after} 行")

    # 4. 列名重命名
    df = df.rename(columns=FINANCIAL_RENAME_MAP)

    return df
