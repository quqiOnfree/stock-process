"""数据质量检查模块。检查缺失值、重复、停牌断点、异常价格等。

检查不中断流水线——只记录 WARNING 日志，返回检查报告。
"""

from dataclasses import dataclass, field

import pandas as pd
from loguru import logger

from src.enums import TradeStatus, DataType


@dataclass
class QualityReport:
    """结构化质量检查结果。"""
    stock_code: str
    data_type: DataType
    total_rows: int
    missing: dict[str, int] = field(default_factory=dict)
    duplicate_rows: int = 0
    suspension_days: int = 0          # tradestatus == '0'
    negative_prices: int = 0          # OHLC 任意值为负
    extreme_pct_chg: int = 0          # |pctChg| > 11
    zero_volume_days: int = 0         # volume == 0
    warnings: list[str] = field(default_factory=list)


def check_daily_data(df: pd.DataFrame, stock_code: str) -> QualityReport:
    """检查日线数据质量。

    检查项:
    1. 关键列缺失值 (open/high/low/close/volume)
    2. 重复行 (date)
    3. 停牌天数 (tradestatus == '0')
    4. 异常价格 (负值)
    5. 极端涨跌幅 (|pctChg| > 11, A股 ±10% 涨跌停 + 容差)
    6. 零成交量日期
    """
    report = QualityReport(stock_code=stock_code, data_type=DataType.DAILY, total_rows=len(df))

    if df.empty:
        report.warnings.append("DataFrame 为空，跳过检查")
        return report

    # 1. 关键列缺失值
    key_cols = ["open", "high", "low", "close", "volume"]
    for col in key_cols:
        if col in df.columns:
            missing = df[col].isna().sum() + (df[col] == "").sum()
            if missing > 0:
                report.missing[col] = int(missing)
                report.warnings.append(f"列 {col} 缺失 {missing} 个值")

    # 2. 重复行
    if "date" in df.columns:
        dupes = df.duplicated(subset=["date"]).sum()
        report.duplicate_rows = int(dupes)
        if dupes > 0:
            report.warnings.append(f"重复日期: {dupes} 行")

    # 3-6 需要数值列，先做临时转换
    numeric_map = {
        "open": float, "high": float, "low": float, "close": float,
        "volume": float, "pctChg": float,
    }
    for col, dtype in numeric_map.items():
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 3. 停牌天数
    if "tradestatus" in df.columns:
        suspended = (df["tradestatus"] == str(TradeStatus.SUSPENDED.value)).sum()
        report.suspension_days = int(suspended)
        if suspended > 0:
            report.warnings.append(f"停牌天数: {suspended}")

    # 4. 负价格
    for col in ["open", "high", "low", "close"]:
        if col in df.columns:
            neg = (df[col] < 0).sum()
            report.negative_prices += int(neg)
            if neg > 0:
                report.warnings.append(f"列 {col} 有 {neg} 个负值")

    # 5. 极端涨跌幅
    if "pctChg" in df.columns:
        extreme = (df["pctChg"].abs() > 11).sum()
        report.extreme_pct_chg = int(extreme)
        if extreme > 0:
            report.warnings.append(f"涨跌幅超过 ±11%: {extreme} 次")

    # 6. 零成交量
    if "volume" in df.columns:
        zero_vol = (df["volume"] == 0).sum()
        report.zero_volume_days = int(zero_vol)
        if zero_vol > 0:
            report.warnings.append(f"零成交量日期: {zero_vol}")

    return report


def check_financial_data(df: pd.DataFrame, stock_code: str) -> QualityReport:
    """检查财报数据质量。

    检查项:
    1. 重复 (statDate)
    2. 关键字段缺失
    """
    report = QualityReport(stock_code=stock_code, data_type=DataType.FINANCIAL, total_rows=len(df))

    if df.empty:
        report.warnings.append("DataFrame 为空，跳过检查")
        return report

    # 重复 statDate
    if "statDate" in df.columns:
        dupes = df.duplicated(subset=["statDate"]).sum()
        report.duplicate_rows = int(dupes)
        if dupes > 0:
            report.warnings.append(f"重复 statDate: {dupes} 行")

    # 关键字段缺失
    key_cols = ["roeAvg", "netProfit", "MBRevenue", "epsTTM"]
    for col in key_cols:
        if col in df.columns:
            missing = df[col].isna().sum() + (df[col] == "").sum()
            if missing > 0:
                report.missing[col] = int(missing)

    return report


def print_quality_report(report: QualityReport) -> None:
    """美化打印质量报告。"""
    status = "⚠️  发现问题" if report.warnings else "✅ 通过"
    logger.info(
        f"[{report.stock_code}] {report.data_type.value} 质量检查: {status} "
        f"(共 {report.total_rows} 行)"
    )
    for w in report.warnings:
        logger.warning(f"  {w}")
