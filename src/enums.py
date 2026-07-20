"""枚举集中定义。所有特定取值范围的字段统一在此定义。

Python 层: IntEnum / StrEnum — 类型安全 + IDE 自动补全
PostgreSQL 层: CREATE TYPE ... AS ENUM — 存储自解释的标签

映射关系:
    config.yaml          Python enum              PostgreSQL ENUM
    ───────────          ───────────              ───────────────
    "backward"       →   AdjustFlag.BACKWARD   →  'backward'
    "forward"        →   AdjustFlag.FORWARD    →  'forward'
    "unadjusted"     →   AdjustFlag.UNADJUSTED →  'unadjusted'
"""

from enum import IntEnum, StrEnum


class AdjustFlag(IntEnum):
    """复权类型。入库时用 .name.lower() 映射到 PG ENUM。"""
    BACKWARD = 1     # 后复权（向后调整）
    FORWARD = 2      # 前复权（向前调整）
    UNADJUSTED = 3   # 不复权


class TradeStatus(IntEnum):
    """交易状态。"""
    SUSPENDED = 0    # 停牌
    NORMAL = 1       # 正常交易


class IsST(IntEnum):
    """ST 标记。"""
    NO = 0           # 非 ST
    YES = 1          # ST


class Frequency(StrEnum):
    """K线周期。"""
    DAILY = "d"      # 日线
    WEEKLY = "w"     # 周线
    MONTHLY = "m"    # 月线
    MIN5 = "5"       # 5 分钟
    MIN15 = "15"     # 15 分钟
    MIN30 = "30"     # 30 分钟
    MIN60 = "60"     # 60 分钟


class DataType(StrEnum):
    """数据类型（质量检查报告用）。"""
    DAILY = "daily"
    FINANCIAL = "financial"
