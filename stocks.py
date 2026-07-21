"""
股票清单模块。

流水线只依赖 get_stocks() 的返回结果，你可以自由修改这个函数的实现：
  - 从 stock_industry 表动态获取全市场股票
  - 也可以加自定义筛选逻辑（比如只选某个行业）

接口约定：get_stocks() -> list[StockInfo]
"""
from dataclasses import dataclass

from loguru import logger


@dataclass
class StockInfo:
    code: str   # baostock 格式: "sh.600000" / "sz.000001"
    name: str   # 中文名称，用于日志显示


# def get_stocks() -> list[StockInfo]:
#     """从数据库 stock_industry 表获取全市场股票列表。"""
#     from src.config import load_config
#     from src.db import StockDB

#     config = load_config("config.yaml")
#     db = StockDB(config.database)
#     try:
#         with db._get_pool().connection() as conn:
#             with conn.cursor() as cur:
#                 cur.execute("SELECT code, name FROM stock_industry ORDER BY code")
#                 rows = cur.fetchall()
#         stocks = [StockInfo(code=row[0], name=row[1] or row[0]) for row in rows]
#         logger.info(f"从 stock_industry 获取 {len(stocks)} 只股票")
#         return stocks
#     finally:
#         db.close()

def get_stocks() -> list[StockInfo]:
    """从沪深300成分股获取全量股票"""
    import baostock as bs
    bs.login()
    rs = bs.query_hs300_stocks()
    stocks = []
    while (rs.error_code == "0") and rs.next():
        row = rs.get_row_data()
        stocks.append(StockInfo(code=row[1], name=row[2]))
    bs.logout()
    return stocks
