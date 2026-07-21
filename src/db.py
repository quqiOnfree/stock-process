"""PostgreSQL 数据库操作模块 (psycopg v3)。

- 自动创建枚举类型和表 (IF NOT EXISTS)
- Upsert 日线和财报数据 (ON CONFLICT ... DO UPDATE)
- 批量插入 (psycopg executemany)
- 连接池管理 (psycopg_pool)

psycopg v3 相比 psycopg2 的好处：
- 纯 Python 连接池，编码错误信息不会被 GBK 破坏
- executemany 原生支持高效批处理
"""

from psycopg_pool import ConnectionPool
import pandas as pd
from loguru import logger

from src.config import DBConfig
from src.enums import AdjustFlag


# ── PG 枚举类型创建（幂等，重复执行不报错） ─────────

CREATE_ENUM_TYPES = """
DO $$ BEGIN
    CREATE TYPE adjustflag_enum AS ENUM ('backward', 'forward', 'unadjusted');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tradestatus_enum AS ENUM ('suspended', 'normal');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE isst_enum AS ENUM ('no', 'yes');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
"""

CREATE_DAILY_KLINE = """
CREATE TABLE IF NOT EXISTS daily_kline (
    code            TEXT NOT NULL,
    trade_date      DATE NOT NULL,
    open            DOUBLE PRECISION,
    high            DOUBLE PRECISION,
    low             DOUBLE PRECISION,
    close           DOUBLE PRECISION,
    preclose        DOUBLE PRECISION,
    volume          DOUBLE PRECISION,
    amount          DOUBLE PRECISION,
    adjustflag      adjustflag_enum NOT NULL,
    turn            DOUBLE PRECISION,
    tradestatus     tradestatus_enum,
    pct_chg         DOUBLE PRECISION,
    pe_ttm          DOUBLE PRECISION,
    pb_mrq          DOUBLE PRECISION,
    ps_ttm          DOUBLE PRECISION,
    pcf_ncf_ttm     DOUBLE PRECISION,
    is_st           isst_enum,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_daily_kline PRIMARY KEY (code, trade_date, adjustflag)
);

CREATE INDEX IF NOT EXISTS idx_daily_code_date
    ON daily_kline (code, trade_date);
"""

CREATE_FINANCIAL_DATA = """
CREATE TABLE IF NOT EXISTS financial_data (
    code                        TEXT NOT NULL,
    pub_date                    DATE,
    stat_date                   DATE NOT NULL,
    -- 盈利能力
    roe_avg                     DOUBLE PRECISION,
    np_margin                   DOUBLE PRECISION,
    gp_margin                   DOUBLE PRECISION,
    net_profit                  DOUBLE PRECISION,
    eps_ttm                     DOUBLE PRECISION,
    mb_revenue                  DOUBLE PRECISION,
    total_share                 DOUBLE PRECISION,
    liqa_share                  DOUBLE PRECISION,
    -- 营运能力
    nr_turn_ratio               DOUBLE PRECISION,
    nr_turn_days                DOUBLE PRECISION,
    inv_turn_ratio              DOUBLE PRECISION,
    inv_turn_days               DOUBLE PRECISION,
    ca_turn_ratio               DOUBLE PRECISION,
    asset_turn_ratio            DOUBLE PRECISION,
    -- 成长能力
    yoy_equity                  DOUBLE PRECISION,
    yoy_asset                   DOUBLE PRECISION,
    yoy_ni                      DOUBLE PRECISION,
    yoy_eps_basic               DOUBLE PRECISION,
    yoy_pni                     DOUBLE PRECISION,
    -- 偿债能力
    current_ratio               DOUBLE PRECISION,
    quick_ratio                 DOUBLE PRECISION,
    cash_ratio                  DOUBLE PRECISION,
    yoy_liability               DOUBLE PRECISION,
    liability_to_asset          DOUBLE PRECISION,
    asset_to_equity             DOUBLE PRECISION,
    -- 现金流量
    ca_to_asset                 DOUBLE PRECISION,
    nca_to_asset                DOUBLE PRECISION,
    tangible_asset_to_asset     DOUBLE PRECISION,
    ebit_to_interest            DOUBLE PRECISION,
    cfo_to_or                   DOUBLE PRECISION,
    cfo_to_np                   DOUBLE PRECISION,
    cfo_to_gr                   DOUBLE PRECISION,
    -- 杜邦分析
    dupont_roe                  DOUBLE PRECISION,
    dupont_asset_sto_equity     DOUBLE PRECISION,
    dupont_asset_turn           DOUBLE PRECISION,
    dupont_pnitoni              DOUBLE PRECISION,
    dupont_nitogr               DOUBLE PRECISION,
    dupont_tax_burden           DOUBLE PRECISION,
    dupont_int_burden           DOUBLE PRECISION,
    dupont_ebittogr             DOUBLE PRECISION,
    --
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_financial_data PRIMARY KEY (code, stat_date)
);

CREATE INDEX IF NOT EXISTS idx_financial_code
    ON financial_data (code, stat_date);
"""

CREATE_STOCK_INDUSTRY = """
CREATE TABLE IF NOT EXISTS stock_industry (
    code                    TEXT NOT NULL,
    name                    TEXT,
    industry                TEXT,
    industry_classification TEXT,
    update_date             DATE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_stock_industry PRIMARY KEY (code)
);
"""


# ── 列顺序（与 DDL 一致） ────────────────────────────

DAILY_KLINE_COLS = [
    "code", "trade_date", "open", "high", "low", "close", "preclose",
    "volume", "amount", "adjustflag", "turn", "tradestatus",
    "pct_chg", "pe_ttm", "pb_mrq", "ps_ttm", "pcf_ncf_ttm", "is_st",
]

FINANCIAL_DATA_COLS = [
    "code", "pub_date", "stat_date",
    "roe_avg", "np_margin", "gp_margin", "net_profit", "eps_ttm",
    "mb_revenue", "total_share", "liqa_share",
    "nr_turn_ratio", "nr_turn_days", "inv_turn_ratio", "inv_turn_days",
    "ca_turn_ratio", "asset_turn_ratio",
    "yoy_equity", "yoy_asset", "yoy_ni", "yoy_eps_basic", "yoy_pni",
    "current_ratio", "quick_ratio", "cash_ratio",
    "yoy_liability", "liability_to_asset", "asset_to_equity",
    "ca_to_asset", "nca_to_asset", "tangible_asset_to_asset",
    "ebit_to_interest", "cfo_to_or", "cfo_to_np", "cfo_to_gr",
    "dupont_roe", "dupont_asset_sto_equity", "dupont_asset_turn",
    "dupont_pnitoni", "dupont_nitogr", "dupont_tax_burden",
    "dupont_int_burden", "dupont_ebittogr",
]

STOCK_INDUSTRY_COLS = [
    "code", "name", "industry", "industry_classification", "update_date",
]


class StockDB:
    """PostgreSQL 数据库管理 (psycopg v3)。"""

    def __init__(self, config: DBConfig):
        self.config = config
        self._pool: ConnectionPool | None = None

    def _get_pool(self) -> ConnectionPool:
        if self._pool is None:
            conninfo = (
                f"host={self.config.host} port={self.config.port} "
                f"dbname={self.config.dbname} "
                f"user={self.config.user} password={self.config.password} "
                f"connect_timeout=10"
            )
            self._pool = ConnectionPool(conninfo, min_size=1, max_size=5)
        return self._pool

    def init_tables(self):
        """自动创建枚举类型和表（IF NOT EXISTS，幂等安全）。"""
        with self._get_pool().connection() as conn:
            conn.execute(CREATE_ENUM_TYPES)
            conn.execute(CREATE_DAILY_KLINE)
            conn.execute(CREATE_FINANCIAL_DATA)
            conn.execute(CREATE_STOCK_INDUSTRY)
            conn.commit()
        logger.info("数据库初始化完成（枚举类型 + 表）")

    def upsert_daily_kline(self, df: pd.DataFrame) -> int:
        """Upsert 日线 K 线数据。ON CONFLICT ... DO UPDATE。"""
        if df.empty:
            return 0

        available = [c for c in DAILY_KLINE_COLS if c in df.columns]
        df_sub = df[available].copy()

        if "trade_date" in df_sub.columns:
            df_sub["trade_date"] = pd.to_datetime(df_sub["trade_date"]).dt.date

        rows = _df_to_tuples(df_sub, available)
        cols_str = ", ".join(available)

        update_cols = [c for c in available if c not in ("code", "trade_date", "adjustflag")]
        set_clause = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_cols])
        set_clause += ", updated_at = now()"

        # Build placeholders for all columns
        placeholders = ", ".join([f"%({c})s" for c in available])

        sql = f"""
            INSERT INTO daily_kline ({cols_str})
            VALUES ({placeholders})
            ON CONFLICT (code, trade_date, adjustflag) DO UPDATE SET
                {set_clause}
        """

        records = [{c: val for c, val in zip(available, row)} for row in rows]

        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(sql, records)
            conn.commit()
        logger.debug(f"日线 upsert: {len(rows)} 行")
        return len(rows)

    def upsert_financial_data(self, df: pd.DataFrame) -> int:
        """Upsert 财报数据。ON CONFLICT (code, stat_date) DO UPDATE。"""
        if df.empty:
            return 0

        available = [c for c in FINANCIAL_DATA_COLS if c in df.columns]
        df_sub = df[available].copy()

        for col in ["pub_date", "stat_date"]:
            if col in df_sub.columns:
                df_sub[col] = pd.to_datetime(df_sub[col]).dt.date

        rows = _df_to_tuples(df_sub, available)

        update_cols = [c for c in available if c not in ("code", "stat_date")]
        set_clause = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_cols])
        set_clause += ", updated_at = now()"

        placeholders = ", ".join([f"%({c})s" for c in available])

        sql = f"""
            INSERT INTO financial_data ({', '.join(available)})
            VALUES ({placeholders})
            ON CONFLICT (code, stat_date) DO UPDATE SET
                {set_clause}
        """

        records = [{c: val for c, val in zip(available, row)} for row in rows]

        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(sql, records)
            conn.commit()
        logger.debug(f"财报 upsert: {len(rows)} 行")
        return len(rows)

    def upsert_stock_industry(self, df: pd.DataFrame) -> int:
        """Upsert 行业分类数据。ON CONFLICT (code) DO UPDATE。"""
        if df.empty:
            return 0

        available = [c for c in STOCK_INDUSTRY_COLS if c in df.columns]
        df_sub = df[available].copy()

        if "update_date" in df_sub.columns:
            df_sub["update_date"] = pd.to_datetime(df_sub["update_date"]).dt.date

        rows = _df_to_tuples(df_sub, available)

        update_cols = [c for c in available if c != "code"]
        set_clause = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_cols])
        set_clause += ", updated_at = now()"

        placeholders = ", ".join([f"%({c})s" for c in available])

        sql = f"""
            INSERT INTO stock_industry ({', '.join(available)})
            VALUES ({placeholders})
            ON CONFLICT (code) DO UPDATE SET
                {set_clause}
        """

        records = [{c: val for c, val in zip(available, row)} for row in rows]

        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(sql, records)
            conn.commit()
        logger.debug(f"行业分类 upsert: {len(rows)} 行")
        return len(rows)

    def query_daily(
        self,
        code: str,
        start: str,
        end: str,
        adjustflag: AdjustFlag | None = None,
    ) -> pd.DataFrame:
        """从库读取日线数据。可指定复权类型筛选。"""
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                if adjustflag is not None:
                    sql = """
                        SELECT * FROM daily_kline
                        WHERE code = %(code)s
                          AND trade_date BETWEEN %(start)s AND %(end)s
                          AND adjustflag = %(adj)s
                        ORDER BY trade_date
                    """
                    params = {"code": code, "start": start, "end": end,
                              "adj": adjustflag.name.lower()}
                else:
                    sql = """
                        SELECT * FROM daily_kline
                        WHERE code = %(code)s
                          AND trade_date BETWEEN %(start)s AND %(end)s
                        ORDER BY trade_date
                    """
                    params = {"code": code, "start": start, "end": end}
                cur.execute(sql, params)
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_financials(self, code: str) -> pd.DataFrame:
        """从库读取财报数据。"""
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT * FROM financial_data
                    WHERE code = %(code)s
                    ORDER BY stat_date DESC
                """
                cur.execute(sql, {"code": code})
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_daily_snapshot(
        self, date: str, adjustflag: str = "forward"
    ) -> pd.DataFrame:
        """取某一日所有股票的日线快照。返回 DataFrame，含 code 列。"""
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT * FROM daily_kline
                    WHERE trade_date = %(date)s
                      AND adjustflag = %(adj)s
                    ORDER BY code
                """
                cur.execute(sql, {"date": date, "adj": adjustflag})
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_latest_financials(self) -> pd.DataFrame:
        """取所有股票的最新一期财报。每只股票取 stat_date 最大的那条。"""
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT DISTINCT ON (code) *
                    FROM financial_data
                    ORDER BY code, stat_date DESC
                """
                cur.execute(sql)
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_financials_bulk(
        self, codes: list[str], quarters: int = 12
    ) -> pd.DataFrame:
        """批量取多只股票的近 N 期财报（按 stat_date 降序，每只股票取最近 N 条）。"""
        if not codes:
            return pd.DataFrame()
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT * FROM (
                        SELECT *,
                               ROW_NUMBER() OVER (
                                   PARTITION BY code ORDER BY stat_date DESC
                               ) AS rn
                        FROM financial_data
                        WHERE code = ANY(%(codes)s)
                    ) sub
                    WHERE rn <= %(quarters)s
                    ORDER BY code, stat_date DESC
                """
                cur.execute(sql, {"codes": codes, "quarters": quarters})
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)
        if "rn" in df.columns:
            df = df.drop(columns=["rn"])
        return df

    def query_all_industries(self) -> pd.DataFrame:
        """取全量行业分类。返回 DataFrame，含 code, industry 列。"""
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT code, name, industry FROM stock_industry")
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_daily_history(
        self, end_date: str, lookback_days: int = 252,
        adjustflag: str = "forward",
    ) -> pd.DataFrame:
        """取所有股票在 end_date 往前 lookback_days 天内的日线数据。

        用于波动率、动量因子等需要历史序列的计算。
        """
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT d.* FROM daily_kline d
                    JOIN (
                        SELECT code, MAX(trade_date) AS latest
                        FROM daily_kline
                        WHERE trade_date <= %(end_date)s
                          AND adjustflag = %(adj)s
                        GROUP BY code
                    ) sub ON d.code = sub.code
                    WHERE d.trade_date >= sub.latest - make_interval(days => %(lookback)s)
                      AND d.trade_date <= sub.latest
                      AND d.adjustflag = %(adj)s
                    ORDER BY d.code, d.trade_date
                """
                cur.execute(sql, {
                    "end_date": end_date,
                    "adj": adjustflag,
                    "lookback": lookback_days,
                })
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_financials_as_of(
        self, date: str, codes: list[str],
    ) -> pd.DataFrame:
        """取所有股票在指定日期之前的最新一期财报（无未来信息）。

        Args:
            date: 截面日期，如 "2025-06-30"
            codes: 股票代码列表

        Returns:
            DataFrame, 每只股票一条记录，stat_date <= date 的最新一期。
        """
        if not codes:
            return pd.DataFrame()
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT DISTINCT ON (code) *
                    FROM financial_data
                    WHERE code = ANY(%(codes)s)
                      AND stat_date <= %(date)s
                    ORDER BY code, stat_date DESC
                """
                cur.execute(sql, {"codes": codes, "date": date})
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def query_month_ends(
        self, end_date: str, lookback_months: int = 12,
    ) -> list[str]:
        """取 end_date 往前 lookback_months 个月，每月的最后一个交易日。

        Args:
            end_date: 目标日期
            lookback_months: 往前回溯月数

        Returns:
            list of date strings，按时间升序排列。
        """
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT DISTINCT trade_date
                    FROM daily_kline
                    WHERE trade_date <= %(end)s
                    ORDER BY trade_date
                """
                cur.execute(sql, {"end": end_date})
                dates = [row[0] for row in cur.fetchall()]

        if not dates:
            return []

        # 按月份分组，取每月最后一个交易日
        result = []
        seen_months = set()
        for d in sorted(dates, reverse=True):
            month_key = (d.year, d.month)
            if month_key not in seen_months:
                result.append(d.isoformat())
                seen_months.add(month_key)

        result.sort()
        return result[-lookback_months:] if len(result) > lookback_months else result

    def query_forward_close(
        self, base_date: str, forward_days: int = 21,
        adjustflag: str = "backward",
    ) -> pd.Series:
        """取所有股票在 base_date 之后 forward_days 个自然日的收盘价。

        用于计算前向收益 fwd_return = close_fwd / close_base - 1。

        Args:
            base_date: 基准日期
            forward_days: 前向自然天数（非交易日）
            adjustflag: 复权类型

        Returns:
            Series, index=code, values=close at forward date。
            已退市或无数据的股票不会出现在 index 中。
        """
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT code, close
                    FROM daily_kline
                    WHERE trade_date = (
                        SELECT MIN(trade_date)
                        FROM daily_kline d2
                        WHERE d2.code = daily_kline.code
                          AND d2.trade_date > %(base)s
                          AND d2.trade_date <= %(base)s::date + %(fwd)s
                          AND d2.adjustflag = %(adj)s
                    )
                    AND adjustflag = %(adj)s
                """
                cur.execute(sql, {
                    "base": base_date,
                    "fwd": forward_days,
                    "adj": adjustflag,
                })
                rows = cur.fetchall()
        if not rows:
            return pd.Series(dtype=float)
        codes = [r[0] for r in rows]
        closes = [float(r[1]) for r in rows]
        return pd.Series(closes, index=codes, name="close_fwd")

    def query_daily_prices(
        self, codes: list[str], start: str, end: str, adjustflag: str = "backward",
    ) -> pd.DataFrame:
        """批量取多只股票在区间内的日线 close + trade_date。

        用于回测中日度净值追踪。

        Args:
            codes: 股票代码列表
            start: 开始日期
            end: 结束日期
            adjustflag: 复权类型

        Returns:
            DataFrame, columns=[code, trade_date, close]
        """
        if not codes:
            return pd.DataFrame(columns=["code", "trade_date", "close"])
        with self._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT code, trade_date, close
                    FROM daily_kline
                    WHERE code = ANY(%(codes)s)
                      AND trade_date BETWEEN %(start)s AND %(end)s
                      AND adjustflag = %(adj)s
                    ORDER BY code, trade_date
                """
                cur.execute(sql, {
                    "codes": codes,
                    "start": start,
                    "end": end,
                    "adj": adjustflag,
                })
                rows = cur.fetchall()
                cols = [d.name for d in cur.description]
        return pd.DataFrame(rows, columns=cols)

    def close(self):
        """关闭连接池。"""
        if self._pool is not None:
            self._pool.close()
            self._pool = None
            logger.debug("数据库连接池已关闭")


# ── 内部工具函数 ──────────────────────────────────────


def _df_to_tuples(df: pd.DataFrame, cols: list[str]) -> list[tuple]:
    """将 DataFrame 转为 list of tuples，NaN → None。"""
    rows = []
    for _, row in df.iterrows():
        vals = []
        for col in cols:
            val = row[col]
            vals.append(None if pd.isna(val) else val)
        rows.append(tuple(vals))
    return rows
