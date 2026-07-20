"""StockAnalyzer — 单只股票一站式分析 + 跨股票对比。"""

from dataclasses import dataclass, field

import pandas as pd
from loguru import logger

from .indicators import (
    add_atr,
    add_bollinger,
    add_ema,
    add_kdj,
    add_ma,
    add_macd,
    add_obv,
    add_rsi,
    add_volume_ma,
    add_wr,
)
from .performance import (
    add_drawdown,
    add_net_value,
    add_returns,
    calc_annual_return,
    calc_calmar_ratio,
    calc_downside_volatility,
    calc_fundamental_summary,
    calc_max_drawdown,
    calc_profit_loss_ratio,
    calc_sharpe_ratio,
    calc_total_return,
    calc_valuation_summary,
    calc_var,
    calc_volatility,
    calc_win_rate,
)


# ================================================================
# AnalyzerResult
# ================================================================

@dataclass
class AnalyzerResult:
    """单只股票的完整分析结果。"""
    code: str
    name: str
    # 带所有计算列的日线（MA/EMA/RSI/MACD/... 都在上面）
    df_daily: pd.DataFrame = field(default_factory=pd.DataFrame)
    # 权益曲线
    total_return: float = float("nan")
    annual_return: float = float("nan")
    volatility: float = float("nan")
    downside_volatility: float = float("nan")
    sharpe: float = float("nan")
    calmar: float = float("nan")
    max_drawdown: dict = field(default_factory=dict)
    win_rate: float = float("nan")
    profit_loss_ratio: float = float("nan")
    var_95: float = float("nan")
    var_99: float = float("nan")
    # 估值 / 基本面
    valuation: dict = field(default_factory=dict)
    fundamental: dict | None = None


# ================================================================
# StockAnalyzer
# ================================================================

class StockAnalyzer:
    """单只股票分析器。封装从日线+财报数据到全部指标的一站式计算。

    用法:
        analyzer = StockAnalyzer("sh.600000", "浦发银行", df_daily, df_fin)
        analyzer.compute_all()
        print(analyzer.summary_text())
        result_dict = analyzer.summary_dict()
    """

    def __init__(
        self,
        code: str,
        name: str,
        df_daily: pd.DataFrame,
        df_financial: pd.DataFrame | None = None,
    ):
        self.code = code
        self.name = name
        self.df_daily = df_daily.copy() if not df_daily.empty else df_daily
        self.df_financial = df_financial
        self.result: AnalyzerResult | None = None

    def compute_all(self) -> "StockAnalyzer":
        """执行全部计算。链式调用所有 add_xxx 和 calc_xxx。返回 self。"""
        if self.df_daily.empty:
            logger.warning(f"{self.code} 日线数据为空，跳过分析")
            self.result = AnalyzerResult(code=self.code, name=self.name)
            return self

        logger.debug(f"{self.code} 开始计算指标...")

        # Layer 1: 逐层添加计算列
        df = self.df_daily
        df = add_returns(df)
        df = add_net_value(df)
        df = add_ma(df)
        df = add_ema(df)
        df = add_bollinger(df)
        df = add_rsi(df)
        df = add_macd(df)
        df = add_kdj(df)
        df = add_wr(df)
        df = add_atr(df)
        df = add_obv(df)
        df = add_volume_ma(df)
        df = add_drawdown(df)

        # Layer 2: 标量指标
        vol = calc_volatility(df)
        ds_vol = calc_downside_volatility(df)
        var95 = calc_var(df, 0.95)
        var99 = calc_var(df, 0.99)
        dd_info = calc_max_drawdown(df)
        total_ret = calc_total_return(df)
        ann_ret = calc_annual_return(df)
        sharpe = calc_sharpe_ratio(df)
        calmar = calc_calmar_ratio(df)
        win_rate = calc_win_rate(df)
        pl_ratio = calc_profit_loss_ratio(df)
        valuation = calc_valuation_summary(df)

        # 基本面
        fundamental = None
        if self.df_financial is not None and not self.df_financial.empty:
            fundamental = calc_fundamental_summary(self.df_financial)

        self.result = AnalyzerResult(
            code=self.code,
            name=self.name,
            df_daily=df,
            total_return=total_ret,
            annual_return=ann_ret,
            volatility=vol,
            downside_volatility=ds_vol,
            sharpe=sharpe,
            calmar=calmar,
            max_drawdown=dd_info,
            win_rate=win_rate,
            profit_loss_ratio=pl_ratio,
            var_95=var95,
            var_99=var99,
            valuation=valuation,
            fundamental=fundamental,
        )

        logger.debug(f"{self.code} 指标计算完成")
        return self

    def summary_dict(self) -> dict:
        """将所有标量指标汇成一个扁平字典。"""
        if self.result is None:
            return {"code": self.code, "name": self.name, "status": "not_computed"}

        r = self.result
        dd = r.max_drawdown or {}
        val = r.valuation or {}
        fin = r.fundamental or {}

        return {
            "code": r.code,
            "name": r.name,
            "total_return": r.total_return,
            "annual_return": r.annual_return,
            "volatility": r.volatility,
            "downside_volatility": r.downside_volatility,
            "sharpe": r.sharpe,
            "calmar": r.calmar,
            "max_dd": dd.get("max_dd"),
            "max_dd_duration": dd.get("duration_days"),
            "win_rate": r.win_rate,
            "profit_loss_ratio": r.profit_loss_ratio,
            "var_95": r.var_95,
            "var_99": r.var_99,
            "pe_current": val.get("pe_current"),
            "pe_pct50": val.get("pe_pct50"),
            "pb_current": val.get("pb_current"),
            "pb_pct50": val.get("pb_pct50"),
            "ps_current": val.get("ps_current"),
            "roe": fin.get("roe_avg"),
            "net_profit_margin": fin.get("np_margin"),
            "yoy_ni": fin.get("yoy_ni"),
            "liability_to_asset": fin.get("liability_to_asset"),
            "current_ratio": fin.get("current_ratio"),
        }

    def summary_text(self) -> str:
        """生成人类可读的摘要。"""
        if self.result is None:
            return f"{self.code} ({self.name}): 未计算"

        r = self.result
        dd = r.max_drawdown or {}
        lines = [
            "=" * 55,
            f"  {r.code} {r.name}",
            "=" * 55,
            "  【收益】",
            f"    总收益:       {r.total_return:>+.2%}" if not pd.isna(r.total_return) else "    总收益:       N/A",
            f"    年化收益:     {r.annual_return:>+.2%}" if not pd.isna(r.annual_return) else "    年化收益:     N/A",
            "  【风险】",
            f"    年化波动率:   {r.volatility:.2%}" if not pd.isna(r.volatility) else "    年化波动率:   N/A",
            f"    下行波动率:   {r.downside_volatility:.2%}" if not pd.isna(r.downside_volatility) else "    下行波动率:   N/A",
            f"    最大回撤:     {dd.get('max_dd', float('nan')):.2%}" if not pd.isna(dd.get('max_dd', float('nan'))) else "    最大回撤:     N/A",
            f"    回撤持续:     {dd.get('duration_days', 0)} 天",
            f"    VaR(95%):     {r.var_95:.4f}" if not pd.isna(r.var_95) else "    VaR(95%):     N/A",
            f"    VaR(99%):     {r.var_99:.4f}" if not pd.isna(r.var_99) else "    VaR(99%):     N/A",
            "  【绩效】",
            f"    夏普比率:     {r.sharpe:.2f}" if not pd.isna(r.sharpe) else "    夏普比率:     N/A",
            f"    卡玛比率:     {r.calmar:.2f}" if not pd.isna(r.calmar) else "    卡玛比率:     N/A",
            f"    胜率:         {r.win_rate:.2%}" if not pd.isna(r.win_rate) else "    胜率:         N/A",
            f"    盈亏比:       {r.profit_loss_ratio:.2f}" if not pd.isna(r.profit_loss_ratio) else "    盈亏比:       N/A",
            "  【估值】",
            _fmt_val("PE", r.valuation.get("pe_current")),
            _fmt_val("PB", r.valuation.get("pb_current")),
            _fmt_val("PS", r.valuation.get("ps_current")),
        ]

        fin = r.fundamental
        if fin:
            lines += [
                "  【基本面(最新)】",
                f"    财报截止:     {fin.get('stat_date', 'N/A')}",
                f"    ROE:          {fin.get('roe_avg', 'N/A')}",
                f"    净利率:       {fin.get('np_margin', 'N/A')}",
                f"    毛利率:       {fin.get('gp_margin', 'N/A')}",
                f"    YoY 净利增长: {fin.get('yoy_ni', 'N/A')}",
                f"    资产负债率:   {fin.get('liability_to_asset', 'N/A')}",
            ]

        lines.append("=" * 55)
        return "\n".join(str(l) for l in lines)


def _fmt_val(label: str, val) -> str:
    """格式化估值字段：None 显示 N/A，其他显示原值。"""
    if val is None:
        return f"    {label}(最新):    N/A"
    return f"    {label}(最新):    {val}"


# ================================================================
# 跨股票汇总
# ================================================================

def compare_stocks(results: list[AnalyzerResult]) -> pd.DataFrame:
    """多只股票横向对比，返回 DataFrame。"""
    if not results:
        return pd.DataFrame()
    rows = []
    for r in results:
        if r is None:
            continue
        dd = r.max_drawdown or {}
        val = r.valuation or {}
        rows.append({
            "code": r.code,
            "name": r.name,
            "total_return": r.total_return,
            "annual_return": r.annual_return,
            "volatility": r.volatility,
            "sharpe": r.sharpe,
            "calmar": r.calmar,
            "max_dd": dd.get("max_dd"),
            "max_dd_days": dd.get("duration_days"),
            "win_rate": r.win_rate,
            "profit_loss_ratio": r.profit_loss_ratio,
            "pe_current": val.get("pe_current"),
            "pb_current": val.get("pb_current"),
            "ps_current": val.get("ps_current"),
        })
    return pd.DataFrame(rows)


def rank_stocks(
    results: list[AnalyzerResult],
    by: str = "sharpe",
    ascending: bool = False,
) -> pd.DataFrame:
    """按指定指标排名。默认夏普比率降序（越高越好）。"""
    df = compare_stocks(results)
    if df.empty or by not in df.columns:
        logger.warning(f"无法按 '{by}' 排名：列不存在或无数据")
        return df
    return df.sort_values(by, ascending=ascending).reset_index(drop=True)
