"""
股票清单模块。

流水线只依赖 get_stocks() 的返回结果，你可以自由修改这个函数的实现：
  - 先写死几只股票快速跑通
  - 后面改成从 baostock API 动态获取沪深300成分股
  - 也可以加自定义筛选逻辑（比如只选某个行业）

接口约定：get_stocks() -> list[StockInfo]
"""
from dataclasses import dataclass


@dataclass
class StockInfo:
    code: str   # baostock 格式: "sh.600000" / "sz.000001"
    name: str   # 中文名称，用于日志显示


def get_stocks() -> list[StockInfo]:
    """返回要处理的股票列表。直接修改这个函数即可换股票。"""
    return [
        StockInfo("sh.600000", "浦发银行"),
        StockInfo("sh.600519", "贵州茅台"),
        StockInfo("sz.000001", "平安银行"),
        StockInfo("sz.000858", "五粮液"),
    ]


# ===== 后续扩展示例（需要时取消注释） =====

# def get_stocks() -> list[StockInfo]:
#     """从沪深300成分股获取全量股票"""
#     import baostock as bs
#     bs.login()
#     rs = bs.query_hs300_stocks()
#     stocks = []
#     while (rs.error_code == "0") and rs.next():
#         row = rs.get_row_data()
#         stocks.append(StockInfo(code=row[1], name=row[2]))
#     bs.logout()
#     return stocks
