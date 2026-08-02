"""回测引擎 — 周度/月度调仓 + 日频净值追踪。

使用:
    db = StockDB(config.database)
    bt = Backtester(db, "2023-01-01", "2026-07-20", frequency="monthly")
    result = bt.run()
    print(result.metrics)

管线:
    schedule 生成 → 逐期: 因子计算 → 选股 → 持仓期日收益 → 换手率
    → 拼接净值曲线 → 计算绩效指标

风控 & 优化:
    1. 行业集中度上限: 单行业 ≤ industry_cap 只
    2. 波动率目标: 动态降仓至目标年化波动
    3. 持仓缓冲区: 只有排名大幅偏离才换仓
    4. 因子权重 EMA 平滑 + 硬上限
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
        top_n: 每期持有股票数 (default 10)
        frequency: 调仓频率 "monthly" | "bimonthly" | "quarterly" | "weekly"
        weighting: 权重方案 "equal" | "score"
        adjustflag: 复权类型
        use_ic_ir: 是否使用 IC_IR 动态权重
        ic_ir_lookback: IC_IR 回溯月数
        ic_ir_decay: IC_IR 衰减系数 (0.82=半衰期~3.5月)
        transaction_cost: 单边交易成本

        industry_cap: 单行业最大股票数 (0=关闭)
        vol_target: 目标年化波动率 (0=关闭)
        vol_lookback: 波动率估算回溯天数
        buffer_buy_rank: 持仓缓冲买入阈值 (≤此排名强制买入, 0=关闭)
        buffer_sell_rank: 持仓缓冲卖出阈值 (>此排名强制卖出, 0=关闭)
        ic_ir_smooth_alpha: 因子权重 EMA 平滑系数
        ic_ir_max_change: 因子权重单期最大变化 (绝对值)
    """

    def __init__(
        self,
        db: StockDB,
        start_date: str,
        end_date: str,
        top_n: int = 10,
        frequency: str = "monthly",
        weighting: str = "equal",
        adjustflag: str = "backward",
        use_ic_ir: bool = True,
        ic_ir_lookback: int = 12,
        ic_ir_decay: float = 0.82,
        transaction_cost: float = 0.001,
        # 风控
        industry_cap: int = 3,
        vol_target: float = 0.0,
        vol_lookback: int = 60,
        # 缓冲 zone
        buffer_buy_rank: int = 10,
        buffer_sell_rank: int = 20,
        # 权重稳定
        ic_ir_smooth_alpha: float = 0.3,
        ic_ir_max_change: float = 0.10,
    ):
        self.db = db
        self.start_date = start_date
        self.end_date = end_date
        self.top_n = top_n
        self.frequency = frequency
        valid_frequencies = {"monthly", "bimonthly", "quarterly", "weekly"}
        if self.frequency not in valid_frequencies:
            raise ValueError(
                f"不支持的调仓频率: '{self.frequency}'，可选: {sorted(valid_frequencies)}"
            )
        self.weighting = weighting
        self.adjustflag = adjustflag
        self.use_ic_ir = use_ic_ir
        self.ic_ir_lookback = ic_ir_lookback
        self.ic_ir_decay = ic_ir_decay
        self.transaction_cost = transaction_cost
        self.industry_cap = industry_cap
        self.vol_target = vol_target
        self.vol_lookback = vol_lookback
        self.buffer_buy_rank = buffer_buy_rank
        self.buffer_sell_rank = buffer_sell_rank
        self.ic_ir_smooth_alpha = ic_ir_smooth_alpha
        self.ic_ir_max_change = ic_ir_max_change

        # 跨期状态
        self._ema_weights: dict[str, float] | None = None
        self._prev_raw_weights: dict[str, float] | None = None

    # ── 主入口 ─────────────────────────────────────────

    def run(self) -> BacktestResult:
        """执行回测。"""
        # 重置跨期状态，防止重复调用时状态泄漏
        self._ema_weights = None
        self._prev_raw_weights = None

        logger.info("=" * 50)
        logger.info(f"回测启动: {self.start_date} → {self.end_date}")
        logger.info(f"调仓频率: {self.frequency}, 持仓数: {self.top_n}, "
                     f"权重: {self.weighting}, IC_IR: {self.use_ic_ir}")
        logger.info(f"风控: 行业上限={self.industry_cap}, 波动目标={self.vol_target}, "
                     f"缓冲=({self.buffer_buy_rank},{self.buffer_sell_rank})")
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
        all_portfolio_rets: list[pd.Series] = []  # 累积所有日收益用于波动率估计

        for i, rebal_date in enumerate(schedule):
            logger.info(f"[{i+1}/{len(schedule)}] 调仓日: {rebal_date}")

            try:
                portfolio, factor_w = self._compute_portfolio(rebal_date, prev_holdings)
            except Exception:
                logger.error(f"  因子计算失败: {traceback.format_exc()}")
                portfolio = prev_holdings or {}
                factor_w = factor_weights_log[-1]["weights"] if factor_weights_log else {}

            if not portfolio:
                logger.warning(f"  无有效持仓，跳过")
                prev_holdings = None
                prev_date = rebal_date
                continue

            # ── 因子权重稳定化 ──
            factor_w = self._stabilize_weights(factor_w)

            holdings_log.append({"date": rebal_date, "holdings": dict(portfolio)})
            factor_weights_log.append({"date": rebal_date, "weights": dict(factor_w)})

            # 计算换手率
            if prev_holdings and prev_date:
                turnover = self._compute_turnover(prev_holdings, portfolio)
                turnover_log.append(turnover)

                # 计算持仓期日收益率
                daily_ret = self._compute_daily_returns(
                    prev_holdings, prev_date, rebal_date, turnover,
                )
                if daily_ret is not None and len(daily_ret) > 0:
                    # 波动率目标缩放
                    daily_ret = self._apply_vol_target(daily_ret, all_portfolio_rets)
                    all_daily_returns.append(daily_ret)
                    all_portfolio_rets.append(daily_ret)
                    period_ret = (1 + daily_ret).prod() - 1
                    period_returns[rebal_date] = float(period_ret)

            prev_holdings = portfolio
            prev_date = rebal_date

        # 3. 拼接净值曲线
        if all_daily_returns:
            combined_ret = pd.concat(all_daily_returns)
            combined_ret = combined_ret[~combined_ret.index.duplicated(keep="first")]
            combined_ret = combined_ret.sort_index()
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
        """生成调仓日期列表。"""
        all_dates = self._get_trading_days(self.start_date, self.end_date)
        if not all_dates:
            return []

        dates = pd.DatetimeIndex(sorted(all_dates))
        s = pd.Series(dates, index=dates)

        # 先按月度分组取月末
        gb = s.groupby(s.dt.strftime("%Y-%m"))
        monthly = [g.iloc[-1] for _, g in gb]

        # stride 控制调仓间隔
        stride_map = {"monthly": 1, "bimonthly": 2, "quarterly": 3, "weekly": 0}
        stride = stride_map[self.frequency]

        if stride == 0:  # weekly: 按 ISO 周
            gb = s.groupby(s.dt.strftime("%G-W%V"))
            schedule = [g.iloc[-1] for _, g in gb]
        else:
            schedule = monthly[::stride]
            # 对齐到标准日历年月
            if self.frequency == "quarterly":
                schedule = [d for d in schedule if d.month in (3, 6, 9, 12)]
            elif self.frequency == "bimonthly":
                schedule = [d for d in schedule if d.month % 2 == 0]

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

    def _compute_portfolio(
        self, date: str, prev_holdings: dict[str, float] | None = None,
    ) -> tuple[dict[str, float], dict[str, float]]:
        """在给定日期运行因子计算，返回 (持仓权重, 因子权重)。

        选股管线: 行业上限 + 缓冲 zone 合并处理。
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

        ranked = scores.sort_values("composite", ascending=False)
        has_ind = "industry" in scores.columns
        use_buffer = (
            prev_holdings is not None
            and self.buffer_buy_rank > 0
            and self.buffer_sell_rank > 0
        )

        # ── 确定保留的旧持仓（缓冲 zone 保护，不受行业上限限制）──
        keep: dict[str, float] = {}
        if use_buffer:
            for c, w in prev_holdings.items():
                if c not in ranked.index:
                    continue  # 退市/停牌，清掉
                pos = ranked.index.get_loc(c)
                if pos < self.buffer_sell_rank:
                    keep[c] = w  # 排名在卖出阈值内，保留

        # ── 行业上限计数（keep 先占坑）──
        ind_count: dict[str, int] = {}
        for c in keep:
            if has_ind and self.industry_cap > 0:
                ind = scores.loc[c, "industry"]
                if isinstance(ind, float) and pd.isna(ind):
                    ind = "__unknown__"
                ind_count[ind] = ind_count.get(ind, 0) + 1

        # ── 买入缓冲：Top-N 强制选中（无视行业上限）──
        if use_buffer and self.buffer_buy_rank > 0:
            for code in ranked.index:
                if len(keep) >= self.top_n:
                    break
                pos = ranked.index.get_loc(code)
                if pos < self.buffer_buy_rank and code not in keep:
                    keep[code] = 0.0
                    # 同步更新行业计数
                    if has_ind and self.industry_cap > 0:
                        ind = scores.loc[code, "industry"]
                        if isinstance(ind, float) and pd.isna(ind):
                            ind = "__unknown__"
                        ind_count[ind] = ind_count.get(ind, 0) + 1

        # ── 逐行选股，行业上限生效 ──
        selected: dict[str, float] = dict(keep)
        for code in ranked.index:
            if len(selected) >= self.top_n:
                break
            if code in selected:
                continue

            # 行业上限检查
            if has_ind and self.industry_cap > 0:
                ind = scores.loc[code, "industry"]
                if isinstance(ind, float) and pd.isna(ind):
                    ind = "__unknown__"
                if ind_count.get(ind, 0) >= self.industry_cap:
                    continue
                ind_count[ind] = ind_count.get(ind, 0) + 1

            selected[code] = 0.0

        # ── 强制补足（行业上限放松）──
        if len(selected) < self.top_n:
            for code in ranked.index:
                if len(selected) >= self.top_n:
                    break
                if code not in selected:
                    selected[code] = 0.0

        # ── 赋权 ──
        weights = self._assign_weights(scores, selected)

        return weights, dict(calc.weights)

    def _assign_weights(
        self, scores: pd.DataFrame, selected: dict[str, float],
    ) -> dict[str, float]:
        """给选中的股票赋权。"""
        if not selected:
            return {}

        if self.weighting == "equal":
            n = len(selected)
            return {c: 1.0 / n for c in selected}

        # score-weighted
        comp = scores["composite"].reindex(list(selected.keys())).clip(lower=0)
        total = comp.sum()
        if total > 1e-12:
            return {c: float(comp.loc[c] / total) for c in selected}
        n = len(selected)
        return {c: 1.0 / n for c in selected}

    # ── 因子权重稳定化 ─────────────────────────────────

    def _stabilize_weights(self, raw_weights: dict[str, float]) -> dict[str, float]:
        """EMA 平滑 + 硬上限，稳定因子权重变化。"""
        if not raw_weights:
            return raw_weights

        w = dict(raw_weights)

        # 保存上一期原始权重用于硬上限比较，同时记录当前原始权重供下一期使用
        prev_raw = self._prev_raw_weights
        self._prev_raw_weights = dict(raw_weights)

        # ── EMA 平滑 ──
        if self.ic_ir_smooth_alpha > 0:
            if self._ema_weights is None:
                self._ema_weights = dict(w)
            else:
                alpha = self.ic_ir_smooth_alpha
                for f in w:
                    old = self._ema_weights.get(f, w[f])
                    w[f] = alpha * w[f] + (1 - alpha) * old
                self._ema_weights = dict(w)

        # ── 硬上限 ──
        if prev_raw is not None and self.ic_ir_max_change > 0:
            capped: dict[str, float] = {}
            overflow = 0.0
            for f in w:
                prev_value = prev_raw.get(f, w[f])
                delta = w[f] - prev_value
                max_d = self.ic_ir_max_change
                capped[f] = prev_value + max(-max_d, min(max_d, delta))
                overflow += w[f] - capped[f]

            # overflow 按 |weight| 比例重新分配
            if abs(overflow) > 1e-12:
                total_abs = sum(abs(capped.get(f, 0.0)) for f in capped)
                if total_abs > 1e-12:
                    for f in capped:
                        capped[f] += overflow * abs(capped[f]) / total_abs

            w = capped

        return w

    # ── 收益计算 ───────────────────────────────────────

    def _compute_daily_returns(
        self, holdings: dict[str, float], date_from: str, date_to: str,
        turnover: float = 0.0,
    ) -> pd.Series | None:
        """计算持仓期内的日频组合收益率。"""
        codes = list(holdings.keys())
        if not codes:
            return None

        df = self.db.query_daily_prices(
            codes, date_from, date_to, self.adjustflag,
        )
        if df.empty:
            return None

        pivot = df.pivot_table(
            index="trade_date", columns="code", values="close", aggfunc="first",
        )
        pivot = pivot.sort_index()

        if len(pivot) < 2:
            return None

        daily_ret = pivot.pct_change().dropna(how="all")

        weight_sum = 0.0
        portfolio_ret = pd.Series(0.0, index=daily_ret.index)
        for code, w in holdings.items():
            if code in daily_ret.columns:
                stock_ret = daily_ret[code].fillna(0.0)
                portfolio_ret = portfolio_ret.add(stock_ret * w, fill_value=0.0)
                weight_sum += w

        if weight_sum < 0.01:
            return None

        portfolio_ret = portfolio_ret / weight_sum

        if self.transaction_cost > 0 and len(portfolio_ret) > 0:
            cost = self.transaction_cost * turnover
            daily_cost = cost / max(len(portfolio_ret), 1)
            portfolio_ret = portfolio_ret - daily_cost

        return portfolio_ret

    def _apply_vol_target(
        self,
        period_ret: pd.Series,
        all_rets: list[pd.Series],
    ) -> pd.Series:
        """波动率目标缩放。"""
        if self.vol_target <= 0:
            return period_ret

        # 比较总交易日数，而非调仓期数
        total_days = sum(len(s) for s in all_rets)
        if total_days < self.vol_lookback:
            return period_ret

        # 拼接全部历史收益（非仅最近 3 期）
        hist = pd.concat(all_rets)
        if len(hist) < self.vol_lookback:
            return period_ret

        recent_vol = hist.tail(self.vol_lookback).std(ddof=1) * np.sqrt(252)
        if recent_vol < 1e-6:
            return period_ret

        scale = min(1.0, self.vol_target / recent_vol)
        return period_ret * scale

    # ── 换手率 ─────────────────────────────────────────

    @staticmethod
    def _compute_turnover(
        old_holdings: dict[str, float], new_holdings: dict[str, float],
    ) -> float:
        """计算单边换手率 = Σ|new_w - old_w| / 2。"""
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

        trading_days = 252
        years = len(nv) / trading_days
        total_ret = float(nv.iloc[-1] / nv.iloc[0] - 1)
        annual_ret = float((1 + total_ret) ** (1 / years) - 1) if years > 0 else float("nan")

        ann_vol = float(ret.std(ddof=1) * np.sqrt(trading_days)) if len(ret) >= 2 else float("nan")

        rf = 0.03
        daily_mean = ret.mean()
        ann_mean_ret = float(daily_mean * trading_days)
        sharpe = float((ann_mean_ret - rf) / ann_vol) if ann_vol and abs(ann_vol) > 1e-12 else float("nan")

        running_max = nv.cummax()
        drawdown = (nv - running_max) / running_max
        max_dd = float(drawdown.min())
        max_dd_idx = drawdown.idxmin()
        max_dd_date = str(max_dd_idx) if pd.notna(max_dd_idx) else None

        calmar = float((annual_ret - rf) / abs(max_dd)) if abs(max_dd) > 1e-12 else float("nan")

        pos_days = int((ret > 0).sum())
        neg_days = int((ret < 0).sum())
        win_rate = float(pos_days / (pos_days + neg_days)) if (pos_days + neg_days) > 0 else float("nan")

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
