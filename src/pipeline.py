"""流水线编排模块。协调 fetch → check → clean → store 全流程。"""

import sys
from loguru import logger

from src.config import Config
from src.fetcher import BaoStockFetcher
from src.checker import check_daily_data, check_financial_data, print_quality_report
from src.cleaner import clean_daily_data, clean_financial_data
from src.db import StockDB
from stocks import StockInfo


class StockPipeline:
    """股票数据处理流水线。"""

    def __init__(self, config: Config, stocks: list[StockInfo]):
        self.config = config
        self.stocks = stocks
        self.db = StockDB(config.database)
        self.results: list[dict] = []

    def run(self):
        """主流程入口。"""
        logger.info("=" * 50)
        logger.info("股票数据处理流水线 启动")
        logger.info(f"待处理股票: {len(self.stocks)} 只")
        logger.info(f"日线区间: {self.config.data.daily.start_date} ~ {self.config.data.daily.end_date}")
        logger.info(f"财报年份: {self.config.data.financial.start_year} ~ {self.config.data.financial.end_year}")
        logger.info("=" * 50)

        # 1. 初始化数据库表
        try:
            self.db.init_tables()
        except Exception as e:
            logger.error(f"数据库初始化失败，流水线终止: {e}")
            sys.exit(1)

        # 2. 拉取行业分类（全市场一次，在股票循环之前）
        with BaoStockFetcher() as fetcher:
            try:
                logger.info("拉取行业分类数据...")
                df_industry = fetcher.fetch_stock_industry()
                if not df_industry.empty:
                    # baostock 字段名 → DB 列名
                    df_industry = df_industry.rename(columns={
                        "code_name": "name",
                        "industryClassification": "industry_classification",
                        "updateDate": "update_date",
                    })
                    self.db.upsert_stock_industry(df_industry)
                    logger.info(f"行业分类入库: {len(df_industry)} 只股票")
                else:
                    logger.warning("行业分类数据为空，跳过")
            except Exception as e:
                logger.error(f"行业分类拉取失败: {e}")

            for i, stock in enumerate(self.stocks, 1):
                # 间歇 0.3s 防 baostock 限流
                if i > 1:
                    import time
                    time.sleep(0.3)
                logger.info(f"[{i}/{len(self.stocks)}] 开始处理: {stock.code} ({stock.name})")
                try:
                    result = self._process_single_stock(fetcher, stock)
                    self.results.append(result)
                except Exception as e:
                    logger.error(f"{stock.code} 处理失败: {e}")
                    self.results.append({
                        "code": stock.code,
                        "name": stock.name,
                        "status": "error",
                        "error": str(e),
                    })

        # 3. 输出汇总
        self._print_summary()

    def _process_single_stock(self, fetcher: BaoStockFetcher, stock: StockInfo) -> dict:
        """处理单只股票：日线 + 财报。"""
        result = {
            "code": stock.code,
            "name": stock.name,
            "daily_rows": 0,
            "financial_rows": 0,
            "status": "ok",
        }

        # ── 日线数据 ──
        for adj in self.config.data.daily.adjust_flags:
            try:
                df_raw = fetcher.fetch_daily_kline(
                    code=stock.code,
                    start_date=self.config.data.daily.start_date,
                    end_date=self.config.data.daily.end_date,
                    adjustflag=adj,  # AdjustFlag 枚举
                )
                if df_raw.empty:
                    logger.warning(f"  {stock.code} {adj.name} 无数据，跳过")
                    continue

                # 检查
                report = check_daily_data(df_raw, stock.code)
                print_quality_report(report)

                # 清洗
                df_clean = clean_daily_data(df_raw)

                # 入库
                rows = self.db.upsert_daily_kline(df_clean)
                result["daily_rows"] += rows
                logger.info(f"  {stock.code} {adj.name}: {rows} 行写入")
            except Exception as e:
                logger.error(f"  {stock.code} {adj.name} 日线处理失败: {e}")
                # 继续处理其他复权模式

        # ── 财报数据 ──
        for year in range(
            self.config.data.financial.start_year,
            self.config.data.financial.end_year + 1,
        ):
            for quarter in self.config.data.financial.quarters:
                try:
                    df_fin = fetcher.fetch_all_financials(
                        code=stock.code, year=year, quarter=quarter
                    )
                    if df_fin is None or df_fin.empty:
                        logger.debug(f"  {stock.code} {year}Q{quarter} 财报无数据")
                        continue

                    # 检查
                    report = check_financial_data(df_fin, stock.code)
                    if report.warnings:
                        print_quality_report(report)

                    # 清洗
                    df_clean = clean_financial_data(df_fin)

                    # 入库
                    rows = self.db.upsert_financial_data(df_clean)
                    result["financial_rows"] += rows
                    logger.debug(f"  {stock.code} {year}Q{quarter}: {rows} 行写入")
                except Exception as e:
                    logger.warning(f"  {stock.code} {year}Q{quarter} 财报处理失败: {e}")
                    # 继续处理其他季度

        logger.info(f"  {stock.code} ({stock.name}) 完成: 日线 {result['daily_rows']} 行, 财报 {result['financial_rows']} 行")
        return result

    def _print_summary(self):
        """输出汇总报告。"""
        logger.info("=" * 50)
        logger.info("流水线执行完毕 — 汇总")
        ok = [r for r in self.results if r["status"] == "ok"]
        err = [r for r in self.results if r["status"] == "error"]
        total_daily = sum(r.get("daily_rows", 0) for r in self.results)
        total_fin = sum(r.get("financial_rows", 0) for r in self.results)

        logger.info(f"成功: {len(ok)} 只, 失败: {len(err)} 只")
        logger.info(f"日线总行数: {total_daily}")
        logger.info(f"财报总行数: {total_fin}")

        if err:
            logger.warning("失败列表:")
            for r in err:
                logger.warning(f"  {r['code']} ({r['name']}): {r.get('error', 'unknown')}")

        logger.info("=" * 50)

        # 关闭数据库
        self.db.close()
