"""配置加载模块。从 config.yaml 读取所有配置项。"""

from dataclasses import dataclass
from pathlib import Path

import yaml

from src.enums import AdjustFlag


@dataclass
class DBConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str


@dataclass
class DailyConfig:
    start_date: str
    end_date: str
    adjust_flags: list[AdjustFlag]


@dataclass
class FinancialConfig:
    start_year: int
    end_year: int
    quarters: list[int]


@dataclass
class DataConfig:
    daily: DailyConfig
    financial: FinancialConfig


@dataclass
class LoggingConfig:
    level: str


@dataclass
class Config:
    data: DataConfig
    database: DBConfig
    logging: LoggingConfig


def load_config(path: str = "config.yaml") -> Config:
    """从 YAML 文件加载并验证配置。"""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    # 解析数据配置
    daily_raw = raw["data"]["daily"]
    financial_raw = raw["data"]["financial"]

    # ── 复权类型: 字符串名 → AdjustFlag 枚举 ──
    adjust_flags = _parse_adjust_flags(daily_raw["adjust_flags"])

    daily = DailyConfig(
        start_date=daily_raw["start_date"],
        end_date=daily_raw["end_date"],
        adjust_flags=adjust_flags,
    )
    financial = FinancialConfig(
        start_year=financial_raw["start_year"],
        end_year=financial_raw["end_year"],
        quarters=financial_raw["quarters"],
    )
    data = DataConfig(daily=daily, financial=financial)

    # 解析数据库配置
    db_raw = raw["database"]
    database = DBConfig(
        host=db_raw["host"],
        port=db_raw["port"],
        dbname=db_raw["dbname"],
        user=db_raw["user"],
        password=db_raw["password"],
    )

    # 解析日志配置
    log_raw = raw["logging"]
    logging = LoggingConfig(level=log_raw.get("level", "INFO"))

    return Config(data=data, database=database, logging=logging)


def _parse_adjust_flags(raw_flags: list) -> list[AdjustFlag]:
    """将 YAML 中的字符串名列表转为 AdjustFlag 枚举列表。

    例如: ["backward", "forward", "unadjusted"] → [AdjustFlag.BACKWARD, ...]

    如果遇到非法值，抛出 ValueError 并列出所有合法选项。
    """
    valid = {flag.name.lower(): flag for flag in AdjustFlag}
    result = []
    for val in raw_flags:
        key = str(val).lower()
        if key not in valid:
            raise ValueError(
                f"无效的 adjust_flags 值: '{val}'。"
                f"可选值: {list(valid.keys())}"
            )
        result.append(valid[key])
    return result
