"""示例 10：数据定时更新 — 增量拉取最新行情和财报。

用法:
    uv run python examples/10_data_updater.py              # 实际更新
    uv run python examples/10_data_updater.py --dry-run    # 只打印，不执行

流程:
    1. 查询 DB 最新数据日期
    2. 只拉取空缺的交易日和财报季度（后复权历史数据不变）
    3. 清理因子缓存
"""

import shutil
import sys
from datetime import date as date_type
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from loguru import logger

from src.config import load_config
from src.db import StockDB
from src.pipeline import StockPipeline
from stocks import get_stocks


def get_latest_trade_date(db: StockDB, adjustflag: str = "backward") -> str | None:
    """查询 DB 中最新交易日。"""
    with db._get_pool().connection() as conn:
        # psycopg3 的 ENUM 参数通过 SQL 字符串直传绕过类型推导
        row = conn.execute(
            f"SELECT MAX(trade_date) FROM daily_kline WHERE adjustflag = '{adjustflag}'"
        ).fetchone()
        return str(row[0]) if row and row[0] else None


def get_latest_fin_stat_date(db: StockDB) -> str | None:
    """查询 DB 中最新财报 stat_date。"""
    with db._get_pool().connection() as conn:
        row = conn.execute(
            "SELECT MAX(stat_date) FROM financial_data"
        ).fetchone()
        return str(row[0]) if row and row[0] else None


def next_quarter_start(stat_date_str: str) -> tuple[int, int]:
    """给定 stat_date，返回下一个季度的 (year, quarter)。"""
    d = pd.Timestamp(stat_date_str)
    q = (d.month - 1) // 3 + 1  # 1,2,3 → 1; 4,5,6 → 2; etc.
    q += 1
    y = d.year
    if q > 4:
        q = 1
        y += 1
    return y, q


def main():
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    today = date_type.today()
    today_str = today.strftime("%Y-%m-%d")

    config = load_config()
    db = StockDB(config.database)

    adjustflag = (
        config.data.daily.adjust_flags[0].name.lower()
        if config.data.daily.adjust_flags else "backward"
    )

    print("=" * 60)
    print("  数据增量更新")
    if dry_run:
        print("  [DRY-RUN] 仅预览，不实际执行")
    print("=" * 60)

    # ── 1. 行情增量 ──
    last_trade = get_latest_trade_date(db, adjustflag)
    if last_trade is None:
        print(f"\n  DB 无行情数据，将从头拉取（{config.data.daily.start_date} → {today_str}）")
        daily_start = config.data.daily.start_date
    elif last_trade >= today_str:
        print(f"\n  行情已是最新 (DB: {last_trade}, 今天: {today_str})")
        daily_start = None
    else:
        start = pd.Timestamp(last_trade) + pd.Timedelta(days=1)
        daily_start = start.strftime("%Y-%m-%d")
        print(f"\n  行情空缺: {daily_start} → {today_str} (DB 最后: {last_trade})")

    # ── 2. 财报增量 ──
    last_fin = get_latest_fin_stat_date(db)
    fin_start_year = config.data.financial.start_year
    fin_start_quarter = 1
    if last_fin is not None:
        fy, fq = next_quarter_start(last_fin)
        if fy > today.year or (fy == today.year and fq > (today.month - 1) // 3 + 1):
            print(f"  财报已是最新 (DB: {last_fin})")
            fin_start_year = None
        else:
            fin_start_year = fy
            fin_start_quarter = fq
            print(f"  财报空缺: {fy}Q{fq} → {today.year}Q{(today.month - 1) // 3 + 1} (DB 最后: {last_fin})")

    if daily_start is None and fin_start_year is None:
        print("\n  数据已是最新，无需更新！")
        db.close()
        return

    if dry_run:
        print("\n  [DRY-RUN] 以上即为将要更新的范围。去掉 --dry-run 执行实际更新。")
        db.close()
        return

    # ── 3. 执行更新 ──
    print("\n开始更新...")

    # 准备股票清单（全市场）
    stocks = get_stocks()
    print(f"  沪深 300 股票: {len(stocks)} 只")

    # 修改 config 的日期范围
    if daily_start is not None:
        config.data.daily.start_date = daily_start
    config.data.daily.end_date = today_str

    if fin_start_year is not None:
        config.data.financial.start_year = fin_start_year
        config.data.financial.start_quarter = fin_start_quarter
    config.data.financial.end_year = today.year

    # 跑 pipeline
    pipeline = StockPipeline(config, stocks)
    pipeline.run()

    # ── 4. 清理因子缓存 ──
    cache_dir = Path("_cache")
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
        print(f"\n  因子缓存已清理 ({cache_dir})")

    db.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
