"""回测引擎 — 周度/月度调仓 + 日频净值追踪。

使用:
    db = StockDB(config.database)
    bt = Backtester(db, "2023-01-01", "2026-07-20", frequency="monthly")
    result = bt.run()
    print(result.metrics)

管线:
    schedule 生成 → 逐期: 因子计算 → 选股 → 持仓期日收益 → 换手率
    → 拼接净值曲线 → 计算绩效指标
"""

from dataclasses import dataclass
import traceback

import numpy as np
import pandas as pd
from loguru import logger

from src.db import StockDB
from src.factor import FactorCalculator


@dataclass
class BacktestResult:
    """回测结果。

    Attributes:
        equity_curve: 日频净值曲线，index=date, values=净值
        daily_returns: 日频组合收益率
        period_returns: 每期（调仓周期）的组合收益率，index=rebalance_date
        turnover: 每次调仓的换手率列表
        holdings_log: 每次调仓的持仓明细 [{date, holdings: {code: weight}}]
        metrics: 绩效指标 dict
        factor_weights_log: 每次调仓的因子权重 [{date, weights: {factor: weight}}]
    """
    equity_curve: pd.Series
    daily_returns: pd.Series
    period_returns: pd.Series
    turnover: list[float]
    holdings_log: list[dict]
    metrics: dict
    factor_weights_log: list[dict]


class Backtester:
    """多因子回测引擎。

    Args:
        db: 数据库连接
        start_date: 回测起始日期
        end_date: 回测结束日期
        frequency: 调仓频率，"monthly" | "weekly"
        top_n: 每期持有的股票数量
        weighting: 权重方案，"equal" | "score"
        adjustflag: 复权类型
        use_ic_ir: 是否使用 IC_IR 动态权重
        ic_ir_lookback: IC_IR 回溯月数
        ic_ir_decay: IC_IR 衰减系数
        transaction_cost: 单边交易成本（默认 0.1%）
    """

    def __init__(
        self,
        db: StockDB,
        start_date: str,
        end_date: str,
        frequency: str = "monthly",
        top_n: int = 30,
        weighting: str = "equal",
        adjustflag: str = "backward",
        use_ic_ir: bool = True,
        ic_ir_lookback: int = 12,
        ic_ir_decay: float = 0.9,
        transaction_cost: float = 0.001,
    ):
        self.db = db
        self.start_date = start_date
        self.end_date = end_date
        self.frequency = frequency
        self.top_n = top_n
        self.weighting = weighting
        self.adjustflag = adjustflag
        self.use_ic_ir = use_ic_ir
        self.ic_ir_lookback = ic_ir_lookback
        self.ic_ir_decay = ic_ir_decay
        self.transaction_cost = transaction_cost

    # ── 主入口 ─────────────────────────────────────────

    def run(self) -> BacktestResult:
        """执行回测。"""
        logger.info("=" * 50)
        logger.info(f"回测启动: {self.start_date} → {self.end_date}")
        logger.info(f"调仓频率: {self.frequency}, 持仓数: {self.top_n}, "
                     f"权重: {self.weighting}, IC_IR: {self.use_ic_ir}")
        logger.info("=" * 50)

        # 1. 生成调仓日
        schedule = self._generate_schedule()
        if len(schedule) < 2:
            logger.error("调仓日不足（至少需要 2 个），无法回测")
            return BacktestResult(
                equity_curve=pd.Series(dtype=float),
                daily_returns=pd.Series(dtype=float),
                period_returns=pd.Series(dtype=float),
                turnover=[], holdings_log=[], metrics={}, factor_weights_log=[],
            )
        logger.info(f"调仓日: {schedule[0]} → {schedule[-1]} ({len(schedule)} 期)")

        # 2. 逐期计算
        all_daily_returns: list[pd.Series] = []
        period_returns: dict[str, float] = {}
        turnover_log: list[float] = []
        holdings_log: list[dict] = []
        factor_weights_log: list[dict] = []

        prev_holdings: dict[str, float] | None = None
        prev_date: str | None = None

        for i, rebal_date in enumerate(schedule):
            logger.info(f"[{i+1}/{len(schedule)}] 调仓日: {rebal_date}")

            try:
                portfolio, factor_w = self._compute_portfolio(rebal_date)
            except Exception:
                logger.error(f"  因子计算失败: {traceback.format_exc()}")
                # 沿用上一期持仓
                portfolio = prev_holdings or {}
                factor_w = factor_weights_log[-1]["weights"] if factor_weights_log else {}

            if not portfolio:
                logger.warning(f"  无有效持仓，跳过")
                prev_holdings = None
                prev_date = rebal_date
                continue

            holdings_log.append({"date": rebal_date, "holdings": dict(portfolio)})
            factor_weights_log.append({"date": rebal_date, "weights": dict(factor_w)})

            # 计算换手率
            if prev_holdings and prev_date:
                turnover = self._compute_turnover(prev_holdings, portfolio)
                turnover_log.append(turnover)

                # 计算持仓期日收益率
                daily_ret = self._compute_daily_returns(
                    prev_holdings, prev_date, rebal_date,
                )
                if daily_ret is not None and len(daily_ret) > 0:
                    all_daily_returns.append(daily_ret)
                    period_ret = (1 + daily_ret).prod() - 1
                    period_returns[rebal_date] = float(period_ret)

            prev_holdings = portfolio
            prev_date = rebal_date

        # 3. 拼接净值曲线
        if all_daily_returns:
            combined_ret = pd.concat(all_daily_returns)
            combined_ret = combined_ret[~combined_ret.index.duplicated(keep="first")]
            combined_ret = combined_ret.sort_index()
            # 扣除交易成本（只在调仓日发生时扣除）
            # 简化处理：从日收益中均匀扣除
            equity = (1 + combined_ret).cumprod()
        else:
            combined_ret = pd.Series(dtype=float)
            equity = pd.Series(dtype=float)

        period_ret_series = pd.Series(period_returns, name="period_return")
        period_ret_series.index.name = "rebalance_date"

        # 4. 计算绩效指标
        metrics = self._calc_metrics(equity, combined_ret)
        if turnover_log:
            metrics["avg_turnover"] = f"{np.mean(turnover_log):.1%}"
        else:
            metrics["avg_turnover"] = "N/A"

        logger.info("=" * 50)
        logger.info("回测完成")
        logger.info(f"  年化收益: {metrics.get('annual_return', 'N/A')}")
        logger.info(f"  夏普比率: {metrics.get('sharpe_ratio', 'N/A')}")
        logger.info(f"  最大回撤: {metrics.get('max_drawdown', 'N/A')}")
        logger.info(f"  平均换手: {metrics.get('avg_turnover', 'N/A')}")
        logger.info("=" * 50)

        return BacktestResult(
            equity_curve=equity,
            daily_returns=combined_ret,
            period_returns=period_ret_series,
            turnover=turnover_log,
            holdings_log=holdings_log,
            metrics=metrics,
            factor_weights_log=factor_weights_log,
        )

    # ── 调度 ───────────────────────────────────────────

    def _generate_schedule(self) -> list[str]:
        """生成调仓日期列表。

        Monthly: 每月最后一个交易日
        Weekly: 每周最后一个交易日
        """
        # 取回测区间内所有交易日
        all_dates = self._get_trading_days(self.start_date, self.end_date)
        if not all_dates:
            return []

        dates = pd.DatetimeIndex(sorted(all_dates))

        # 用 Series 做 groupby，避免 DatetimeIndex.groupby 的兼容问题
        s = pd.Series(dates, index=dates)
        if self.frequency == "weekly":
            gb = s.groupby(s.dt.strftime("%G-W%V"))
        else:  # monthly
            gb = s.groupby(s.dt.strftime("%Y-%m"))
        schedule = [g.iloc[-1] for _, g in gb]

        return sorted(set(d.strftime("%Y-%m-%d") for d in schedule))

    def _get_trading_days(self, start: str, end: str) -> list[pd.Timestamp]:
        """查询区间内所有交易日。"""
        with self.db._get_pool().connection() as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT DISTINCT trade_date FROM daily_kline
                    WHERE trade_date BETWEEN %(start)s AND %(end)s
                    ORDER BY trade_date
                """
                cur.execute(sql, {"start": start, "end": end})
                return [row[0] for row in cur.fetchall()]

    # ── 选股 ───────────────────────────────────────────

    def _compute_portfolio(self, date: str) -> tuple[dict[str, float], dict[str, float]]:
        """在给定日期运行因子计算，返回 (持仓权重, 因子权重)。

        Returns:
            ({code: weight}, {factor_name: weight})
        """
        calc = FactorCalculator(
            self.db, date,
            adjustflag=self.adjustflag,
            use_ic_ir=self.use_ic_ir,
            ic_ir_lookback=self.ic_ir_lookback,
            ic_ir_decay=self.ic_ir_decay,
        )
        scores = calc.run(financials_as_of=date)

        if scores.empty:
            return {}, {}

        # 按 composite 排序，取 Top N
        top = scores.nlargest(self.top_n, "composite")

        if self.weighting == "equal":
            weights = {code: 1.0 / len(top) for code in top.index}
        else:  # score-weighted (softmax)
            comp = top["composite"].clip(lower=0)
            total = comp.sum()
            if total > 1e-12:
                weights = {code: float(comp.loc[code] / total) for code in top.index}
            else:
                weights = {code: 1.0 / len(top) for code in top.index}

        return weights, dict(calc.weights)

    # ── 收益计算 ───────────────────────────────────────

    def _compute_daily_returns(
        self, holdings: dict[str, float], date_from: str, date_to: str,
    ) -> pd.Series | None:
        """计算持仓期内的日频组合收益率。

        组合日收益 = Σ(weight_i × stock_daily_return_i)

        Args:
            holdings: {code: weight}
            date_from: 持仓起始日（调仓日，以当日 close 买入）
            date_to: 持仓结束日（下次调仓日，以当日 close 卖出）

        Returns:
            Series index=trade_date, values=portfolio daily return.
            首个日期是 date_from 后第一个交易日。
        """
        codes = list(holdings.keys())
        if not codes:
            return None

        df = self.db.query_daily_prices(
            codes, date_from, date_to, self.adjustflag,
        )
        if df.empty:
            return None

        # 透视: rows=date, cols=code, values=close
        pivot = df.pivot_table(
            index="trade_date", columns="code", values="close", aggfunc="first",
        )
        pivot = pivot.sort_index()

        if len(pivot) < 2:
            return None

        # 日收益率
        daily_ret = pivot.pct_change().dropna(how="all")

        # 组合加权日收益
        weight_sum = 0.0
        portfolio_ret = pd.Series(0.0, index=daily_ret.index)
        for code, w in holdings.items():
            if code in daily_ret.columns:
                stock_ret = daily_ret[code].fillna(0.0)
                portfolio_ret = portfolio_ret.add(stock_ret * w, fill_value=0.0)
                weight_sum += w

        if weight_sum < 0.01:
            return None

        # 归一化：按实际参与股票的比例缩放
        portfolio_ret = portfolio_ret / weight_sum

        # 扣除交易成本（分摊到每天）
        if self.transaction_cost > 0 and len(portfolio_ret) > 0:
            daily_cost = self.transaction_cost / max(len(portfolio_ret), 1)
            portfolio_ret = portfolio_ret - daily_cost

        return portfolio_ret

    # ── 换手率 ─────────────────────────────────────────

    @staticmethod
    def _compute_turnover(
        old_holdings: dict[str, float], new_holdings: dict[str, float],
    ) -> float:
        """计算单边换手率 = Σ|new_w - old_w| / 2。

        值域 [0, 1]: 0 = 完全不变, 1 = 全部换仓。
        """
        all_codes = set(old_holdings.keys()) | set(new_holdings.keys())
        if not all_codes:
            return 0.0

        total_change = 0.0
        for code in all_codes:
            old_w = old_holdings.get(code, 0.0)
            new_w = new_holdings.get(code, 0.0)
            total_change += abs(new_w - old_w)

        return float(total_change / 2)

    # ── 绩效指标 ───────────────────────────────────────

    @staticmethod
    def _calc_metrics(
        equity: pd.Series, daily_returns: pd.Series,
    ) -> dict:
        """从净值曲线和日收益计算绩效指标。"""
        if equity.empty or len(equity) < 2:
            return {}

        nv = equity.dropna()
        ret = daily_returns.dropna()

        # 年化收益 (CAGR)
        trading_days = 252
        years = len(nv) / trading_days
        total_ret = float(nv.iloc[-1] / nv.iloc[0] - 1)
        annual_ret = float((1 + total_ret) ** (1 / years) - 1) if years > 0 else float("nan")

        # 年化波动率
        ann_vol = float(ret.std(ddof=1) * np.sqrt(trading_days)) if len(ret) >= 2 else float("nan")

        # 夏普比率 (假设无风险利率 3%)
        rf = 0.03
        daily_mean = ret.mean()
        ann_mean_ret = float(daily_mean * trading_days)
        sharpe = float((ann_mean_ret - rf) / ann_vol) if ann_vol and abs(ann_vol) > 1e-12 else float("nan")

        # 最大回撤
        running_max = nv.cummax()
        drawdown = (nv - running_max) / running_max
        max_dd = float(drawdown.min())
        max_dd_idx = drawdown.idxmin()
        max_dd_date = str(max_dd_idx) if pd.notna(max_dd_idx) else None

        # 卡玛比率
        calmar = float((annual_ret - rf) / abs(max_dd)) if abs(max_dd) > 1e-12 else float("nan")

        # 胜率
        pos_days = int((ret > 0).sum())
        neg_days = int((ret < 0).sum())
        win_rate = float(pos_days / (pos_days + neg_days)) if (pos_days + neg_days) > 0 else float("nan")

        # 盈亏比
        if pos_days > 0 and neg_days > 0:
            avg_win = float(ret[ret > 0].mean())
            avg_loss = float(abs(ret[ret < 0].mean()))
            profit_loss_ratio = float(avg_win / avg_loss) if abs(avg_loss) > 1e-12 else float("nan")
        else:
            profit_loss_ratio = float("nan")

        return {
            "total_return": f"{total_ret:.2%}",
            "annual_return": f"{annual_ret:.2%}",
            "annual_volatility": f"{ann_vol:.2%}",
            "sharpe_ratio": f"{sharpe:.2f}",
            "max_drawdown": f"{max_dd:.2%}",
            "max_dd_date": max_dd_date,
            "calmar_ratio": f"{calmar:.2f}",
            "win_rate": f"{win_rate:.2%}",
            "profit_loss_ratio": f"{profit_loss_ratio:.2f}" if not pd.isna(profit_loss_ratio) else "N/A",
            "years": round(years, 1),
            "total_days": len(nv),
        }
