"""数据爬取模块。封装所有 baostock API 调用。

关键实现要点：
- contextlib.redirect_stdout 抑制 baostock 的 login/logout 打印
- 所有返回值是字符串，不在 fetcher 里做类型转换（留给 cleaner）
- 手动逐行收集 rs.next() + rs.get_row_data() 兼容 pandas 2.0+
- 内置重试逻辑：连接断开时自动 re-login 重试一次
- 支持 context manager: with BaoStockFetcher() as f:
"""

import contextlib
import os
import time
from typing import Optional

import baostock as bs
import pandas as pd
from loguru import logger

from src.enums import AdjustFlag, Frequency


def _suppress_stdout():
    """上下文管理器：抑制 stdout 输出（用于 baostock login/logout）。"""
    return open(os.devnull, "w")


class BaoStockFetcher:
    """baostock 数据获取封装，处理登录/登出/重试。"""

    def __init__(self):
        self._logged_in = False

    def login(self):
        """登录 baostock，抑制打印。"""
        with _suppress_stdout() as devnull:
            with contextlib.redirect_stdout(devnull):
                lg = bs.login()
        if lg.error_code != "0":
            raise ConnectionError(f"BaoStock 登录失败: {lg.error_msg}")
        self._logged_in = True
        logger.debug("BaoStock 登录成功")

    def logout(self):
        """登出 baostock，抑制打印。"""
        if self._logged_in:
            with _suppress_stdout() as devnull:
                with contextlib.redirect_stdout(devnull):
                    bs.logout()
            self._logged_in = False
            logger.debug("BaoStock 登出成功")

    def __enter__(self) -> "BaoStockFetcher":
        self.login()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logout()
        return False

    # ── 内部工具 ──────────────────────────────────────

    @staticmethod
    def _query_to_df(rs) -> pd.DataFrame:
        """将 baostock 查询结果转为 DataFrame（兼容 pandas 2.0+）。"""
        if rs.error_code != "0":
            logger.warning(f"查询错误: {rs.error_msg}")
            return pd.DataFrame()

        rows = []
        while (rs.error_code == "0") and rs.next():
            rows.append(rs.get_row_data())

        if not rows:
            return pd.DataFrame(columns=rs.fields) if rs.fields else pd.DataFrame()

        return pd.DataFrame(rows, columns=rs.fields)

    def _retry_query(self, query_fn, max_retries: int = 2):
        """带自动重连的查询重试逻辑。"""
        last_exc = None
        for attempt in range(max_retries + 1):
            try:
                return query_fn()
            except Exception as e:
                last_exc = e
                if attempt < max_retries:
                    logger.warning(f"查询失败 (第 {attempt + 1} 次)，尝试重连...: {e}")
                    try:
                        self.logout()
                    except Exception:
                        pass
                    time.sleep(2)
                    self.login()
                else:
                    raise last_exc

    # ── 日线 K 线 ─────────────────────────────────────

    DAILY_FIELDS = (
        "date,code,open,high,low,close,preclose,volume,amount,"
        "adjustflag,turn,tradestatus,pctChg,peTTM,pbMRQ,psTTM,pcfNcfTTM,isST"
    )

    def fetch_daily_kline(
        self,
        code: str,
        start_date: str,
        end_date: str,
        adjustflag: AdjustFlag,
        frequency: Frequency = Frequency.DAILY,
    ) -> pd.DataFrame:
        """拉取日线 K 线数据。返回 DataFrame，可能为空。"""

        def _do():
            rs = bs.query_history_k_data_plus(
                code=code,
                fields=self.DAILY_FIELDS,
                start_date=start_date,
                end_date=end_date,
                frequency=frequency.value,
                adjustflag=str(adjustflag.value),
            )
            return self._query_to_df(rs)

        df = self._retry_query(_do)
        if df.empty:
            logger.warning(f"{code} 无日线数据 (adjustflag={adjustflag.name})")
        else:
            logger.debug(f"{code} 日线数据: {len(df)} 行 (adjustflag={adjustflag.name})")
        return df

    # ── 财报数据 ──────────────────────────────────────

    def fetch_profit_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """盈利能力数据。"""
        def _do():
            rs = bs.query_profit_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_operation_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """营运能力数据。"""
        def _do():
            rs = bs.query_operation_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_growth_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """成长能力数据。"""
        def _do():
            rs = bs.query_growth_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_balance_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """偿债能力数据。"""
        def _do():
            rs = bs.query_balance_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_cash_flow_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """现金流量数据。"""
        def _do():
            rs = bs.query_cash_flow_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_dupont_data(self, code: str, year: int, quarter: int) -> pd.DataFrame:
        """杜邦分析数据。"""
        def _do():
            rs = bs.query_dupont_data(code=code, year=year, quarter=quarter)
            return self._query_to_df(rs)
        return self._retry_query(_do)

    def fetch_all_financials(
        self, code: str, year: int, quarter: int
    ) -> Optional[pd.DataFrame]:
        """拉取一个季度的全部财报数据，6 个 API 结果按 (code, pubDate, statDate) 合并。

        返回合并后的 DataFrame，如果所有 API 都返回空则返回 None。
        """
        fetch_fns = [
            ("profit", self.fetch_profit_data),
            ("operation", self.fetch_operation_data),
            ("growth", self.fetch_growth_data),
            ("balance", self.fetch_balance_data),
            ("cash_flow", self.fetch_cash_flow_data),
            ("dupont", self.fetch_dupont_data),
        ]

        dfs = []
        for name, fn in fetch_fns:
            try:
                df = fn(code, year, quarter)
                if not df.empty:
                    dfs.append(df)
            except Exception as e:
                logger.warning(f"{code} {year}Q{quarter} {name} 数据获取失败: {e}")

        if not dfs:
            return None

        # 合并：从第二个 DataFrame 开始，去掉与第一个重叠的非 key 列后 merge
        merged = dfs[0]
        key_cols = ["code", "pubDate", "statDate"]
        for df in dfs[1:]:
            overlap = [
                c for c in df.columns
                if c in merged.columns and c not in key_cols
            ]
            df_clean = df.drop(columns=overlap, errors="ignore") if overlap else df
            merged = merged.merge(df_clean, on=key_cols, how="outer")

        return merged

    def fetch_stock_industry(self) -> pd.DataFrame:
        """拉取全市场股票行业分类（申万标准）。

        不传 code 参数，一次性返回所有 A 股的行业分类。
        返回字段: updateDate, code, code_name, industry, industryClassification
        """
        def _do():
            rs = bs.query_stock_industry()
            return self._query_to_df(rs)
        return self._retry_query(_do)
