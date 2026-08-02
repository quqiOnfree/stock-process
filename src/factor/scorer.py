"""FactorCalculator — 七因子综合打分。

使用:
    db = StockDB(config.database)
    calc = FactorCalculator(db, '2025-12-31')
    scores = calc.run()
    print(scores.head(20))

管线: 加载截面数据 → 逐因子计算(raw) → 等权合并 → 联合OLS中性化 → MinMax [0,1] → rank → 加权合成。
因子值域 [0, 1]，composite 值域 [0, 1]。
"""

import numpy as np
import pandas as pd
from loguru import logger

from src.db import StockDB

from .value import calc_value_factors
from .growth import calc_growth_factors
from .quality import calc_quality_factors
from .volatility import calc_volatility_factors
from .momentum import calc_momentum_factors
from .sentiment import calc_sentiment_factors
from .size import calc_size_factors


class FactorCalculator:
    """七因子综合打分系统（raw → OLS 中性化 → rank）。"""

    def __init__(
        self,
        db: StockDB,
        date: str,
        adjustflag: str = "backward",
        weights: dict | None = None,
        use_ic_ir: bool = True,
        ic_ir_lookback: int = 12,
        ic_ir_decay: float = 0.82,
        cache_dir: str | None = "_cache",
    ):
        self.db = db
        self.date = date
        self.adjustflag = adjustflag
        self.use_ic_ir = use_ic_ir
        self.ic_ir_lookback = ic_ir_lookback
        self.ic_ir_decay = ic_ir_decay
        self.cache_dir = cache_dir
        self.weights = weights or {
            "value": 0.20,
            "growth": 0.20,
            "quality": 0.20,
            "volatility": 0.10,
            "momentum": 0.10,
            "sentiment": 0.10,
            "size": 0.10,
        }

    def run(
        self,
        industries: list[str] | None = None,
        financials_as_of: str | None = None,
    ) -> pd.DataFrame:
        """执行七因子计算。

        Args:
            industries: 可选，限定行业列表。默认全市场。
            financials_as_of: 可选，财报截止日期（如 "2025-06-30"）。
                             用于历史回测，确保无未来信息。

        Returns:
            DataFrame, index=code, 含 name, industry, composite, rank,
            以及单因子得分和子因子 rank 值。
        """
        logger.info(f"=== 七因子计算 [{self.date}] ===")

        # ── 0. 缓存检查 ──
        if self.cache_dir:
            cached = self._load_cache(financials_as_of)
            if cached is not None:
                logger.info(f"从缓存加载 [{self.date}]")
                return cached

        # ── 1. 加载数据 ──
        logger.info("加载截面数据...")
        df_daily = self.db.query_daily_snapshot(self.date, self.adjustflag)
        if df_daily.empty:
            logger.error(f"日期 {self.date} 无日线数据")
            return pd.DataFrame()

        df_daily_hist = self.db.query_daily_history(
            self.date, lookback_days=252, adjustflag=self.adjustflag,
        )
        all_codes = df_daily["code"].unique().tolist()
        if financials_as_of:
            df_fin = self.db.query_financials_as_of(financials_as_of, all_codes)
        else:
            df_fin = self.db.query_latest_financials()
        df_fin_hist = self.db.query_financials_bulk(all_codes, quarters=12)

        # 行业分类（展示用 + 行业筛选用）
        df_ind = self.db.query_all_industries()
        if df_ind is not None and not df_ind.empty:
            df_ind = df_ind.set_index("code")

        logger.info(
            f"数据加载完成: 日线快照={len(df_daily)} 条, "
            f"历史日线={len(df_daily_hist)} 条, "
            f"财报={len(df_fin)} 条, "
            f"历史财报={len(df_fin_hist)} 条, "
            f"行业={len(df_ind) if df_ind is not None else 0} 条"
        )

        # ── 2. 过滤无效股票 ──
        # 排除亏损股和微利股（PE<=0 或 PE>200），估值信号失真
        if "pe_ttm" in df_daily.columns:
            df_daily = df_daily[(df_daily["pe_ttm"] > 0) & (df_daily["pe_ttm"] < 200)]
        df_daily = self._filter_universe(df_daily)
        # 同步过滤历史数据和财报
        valid_codes = set(df_daily["code"].unique())
        df_daily_hist = df_daily_hist[df_daily_hist["code"].isin(valid_codes)]
        df_fin = df_fin[df_fin["code"].isin(valid_codes)]
        df_fin_hist = df_fin_hist[df_fin_hist["code"].isin(valid_codes)]

        # 行业筛选
        if industries and df_ind is not None and not df_ind.empty:
            valid_codes = set(df_ind[df_ind["industry"].isin(industries)]["code"])
            df_daily = df_daily[df_daily["code"].isin(valid_codes)]
            df_daily_hist = df_daily_hist[df_daily_hist["code"].isin(valid_codes)]
            df_fin = df_fin[df_fin["code"].isin(valid_codes)]
            df_fin_hist = df_fin_hist[df_fin_hist["code"].isin(valid_codes)]
            logger.info(f"行业筛选 [{', '.join(industries)}]: {len(df_daily)} 只")

        # 市值计算（中性化用）— 仅需日线和财报，无需行业数据
        mkt_cap_series = None
        mkt_cap_decile = None
        if not df_daily.empty and not df_fin.empty:
            df_fin_idx = df_fin.set_index("code")
            daily_cap = df_daily.set_index("code")["close"]
            if "total_share" in df_fin_idx.columns:
                fin_share = df_fin_idx["total_share"]
                common_cap = daily_cap.index.intersection(fin_share.index)
                if len(common_cap) > 0:
                    mkt_cap_series = daily_cap.loc[common_cap] * fin_share.loc[common_cap]
                    if len(mkt_cap_series) >= 10:
                        mkt_cap_decile = pd.qcut(
                            mkt_cap_series.rank(method="first"), 10, labels=False,
                        )

        # ── 3. 逐因子计算 ──
        logger.info("计算因子值...")
        df_value = calc_value_factors(df_daily)
        df_growth = calc_growth_factors(df_fin, df_fin_hist)
        df_quality = calc_quality_factors(df_fin)
        df_vol = calc_volatility_factors(df_daily_hist)
        df_mom = calc_momentum_factors(df_daily_hist)
        df_sent = calc_sentiment_factors(df_daily_hist)
        df_size = calc_size_factors(mkt_cap_series) if mkt_cap_series is not None else pd.DataFrame(columns=["size"])

        dfs = {
            "value": df_value,
            "growth": df_growth,
            "quality": df_quality,
            "volatility": df_vol,
            "momentum": df_mom,
            "sentiment": df_sent,
            "size": df_size,
        }

        # ── 4. 子因子 raw → mean → 联合 OLS 中性化 → MinMax → rank → factor [0,1] ──
        logger.info("合并子因子 + 中性化...")
        factors = {}
        for name, df_factor in dfs.items():
            if df_factor.empty:
                logger.warning(f"  {name}: 无数据，跳过")
                continue
            # 子因子 winsorize(1%, 99%) → Z-score → mean
            df_factor = df_factor.copy()
            for col in df_factor.columns:
                s = df_factor[col].dropna()
                if len(s) < 20:
                    continue
                lo, hi = s.quantile(0.01), s.quantile(0.99)
                s_clipped = s.clip(lower=lo, upper=hi)
                s_std = s_clipped.std(ddof=1)
                if abs(s_std) < 1e-10:
                    continue
                df_factor.loc[s_clipped.index, col] = (
                    (s_clipped - s_clipped.mean()) / s_std
                )
            valid_count = df_factor.notna().sum(axis=1)
            combined = df_factor.mean(axis=1, skipna=True)
            combined[valid_count < 1] = np.nan
            combined = combined.dropna()
            if len(combined) < 5:
                logger.warning(f"  {name}: 有效样本不足 ({len(combined)}), 跳过")
                continue
            # 联合 OLS: 行业 + 市值一次性回归取残差
            # size 因子只做行业中性化（因子本身就是市值，不能再做市值中性化）
            ind_series = None
            if df_ind is not None and not df_ind.empty:
                ind_series = df_ind["industry"].reindex(combined.index)
            mkt_series = None
            if name != "size" and mkt_cap_decile is not None and len(mkt_cap_decile) >= 10:
                mkt_series = mkt_cap_decile.reindex(combined.index)
            combined = self._ols_joint_neutralize(combined, ind_series, mkt_series)
            # MinMax 归一化 [0,1]
            combined = combined.dropna()
            if len(combined) < 5:
                logger.warning(f"  {name}: 中性化后有效样本不足 ({len(combined)}), 跳过")
                continue
            combined = self._minmax_normalize(combined)
            # 最终 rank
            factors[name] = combined.rank(pct=True)
            logger.debug(f"  {name}: {len(combined)} 只股票")

        if not factors:
            logger.error("无有效因子，终止")
            return pd.DataFrame()

        # ── 5. 加权合成 ──
        default_weights = dict(self.weights)
        if self.use_ic_ir:
            from .ic_ir import compute_ic_ir_weights
            ic_weights = compute_ic_ir_weights(
                self.db, self.date, self.adjustflag,
                self.ic_ir_lookback, decay_lambda=self.ic_ir_decay,
            )
            if ic_weights:
                # 0.7×IC_IR + 0.3×固定权重（Bayesian prior）→ 单因子 5%-35% 截断
                for f in default_weights:
                    ic_w = ic_weights.get(f, 0.0)
                    fixed_w = default_weights[f]
                    blended = 0.7 * ic_w + 0.3 * fixed_w
                    self.weights[f] = max(0.05, min(0.35, blended))
                # 重新归一化
                total = sum(self.weights.values())
                if total > 1e-12:
                    self.weights = {k: v / total for k, v in self.weights.items()}

        logger.info(f"合成综合得分... 权重={self.weights}")
        scores = None
        for name, series in factors.items():
            w = self.weights.get(name, 0.1)
            weighted = series * w
            if scores is None:
                scores = weighted.to_frame("composite")
            else:
                common = scores.index.intersection(weighted.index)
                scores.loc[common, "composite"] += weighted.loc[common]

        if scores is None or scores.empty:
            return pd.DataFrame()

        scores = scores.sort_values("composite", ascending=False)
        scores["rank"] = range(1, len(scores) + 1)

        # 附加各因子得分到结果
        for name, series in factors.items():
            scores[name] = series

        # 附加名称 + 行业
        if df_ind is not None and not df_ind.empty:
            for col in ["name", "industry"]:
                if col in df_ind.columns:
                    scores[col] = df_ind[col].reindex(scores.index)

        # 附加子因子 rank 值，列名: {factor}_{sub}
        for name, df_factor in dfs.items():
            if df_factor.empty:
                continue
            df_sub = df_factor.copy()
            df_sub = df_sub.reindex(scores.index)
            df_sub = df_sub.rename(columns=lambda c: f"{name}_{c}")
            for col in df_sub.columns:
                scores[col] = df_sub[col]

        scores = scores.sort_values("composite", ascending=False)
        scores["rank"] = range(1, len(scores) + 1)

        # ── 保存缓存 ──
        if self.cache_dir:
            self._save_cache(scores, financials_as_of)

        logger.info(f"综合得分完成: {len(scores)} 只股票")
        return scores

    @staticmethod
    def _ols_joint_neutralize(
        series: pd.Series,
        industry_series: pd.Series | None = None,
        mkt_cap_decile_series: pd.Series | None = None,
    ) -> pd.Series:
        """联合 OLS：对行业哑变量 + 市值分位哑变量同时回归，取残差。

        单次回归避免顺序回归的方差叠加缩减问题。
        残差 = 因子值中与行业和市值无关的部分。
        """
        has_ind = industry_series is not None and not industry_series.dropna().empty
        has_mkt = (
            mkt_cap_decile_series is not None
            and not mkt_cap_decile_series.dropna().empty
        )

        if not has_ind and not has_mkt:
            return series

        # 先统一计算 common_idx（所有过滤条件取交集），再建哑变量
        common_idx = series.dropna().index
        if has_ind:
            common_idx = common_idx.intersection(industry_series.dropna().index)
        if has_mkt:
            common_idx = common_idx.intersection(mkt_cap_decile_series.dropna().index)

        if len(common_idx) < 10:
            return series

        dummy_parts = []
        if has_ind:
            ind_dummies = pd.get_dummies(
                industry_series.loc[common_idx], drop_first=True,
            )
            dummy_parts.append(ind_dummies)
        if has_mkt:
            mkt_dummies = pd.get_dummies(
                mkt_cap_decile_series.loc[common_idx], drop_first=True, prefix="mkt",
            )
            dummy_parts.append(mkt_dummies)

        if not dummy_parts:
            return series

        X = pd.concat(dummy_parts, axis=1).astype(float)
        y = series.loc[common_idx].values.astype(float)

        if X.shape[1] == 0 or len(y) < X.shape[1] + 5:
            return series

        beta = np.linalg.lstsq(X.values, y, rcond=None)[0]
        residuals = y - X.values @ beta

        result = series.copy()
        result.loc[common_idx] = residuals
        return result

    @staticmethod
    def _minmax_normalize(series: pd.Series) -> pd.Series:
        """MinMax 归一化到 [0, 1]."""
        s = series.dropna()
        if len(s) < 2:
            # 保留 NaN，只给有效值填 0.5
            result = pd.Series(np.nan, index=series.index, dtype=float)
            result.loc[s.index] = 0.5
            return result
        min_val, max_val = s.min(), s.max()
        if max_val - min_val < 1e-12:
            result = pd.Series(np.nan, index=series.index, dtype=float)
            result.loc[s.index] = 0.5
            return result
        result = series.copy()
        result.loc[s.index] = (s - min_val) / (max_val - min_val)
        return result

    def _filter_universe(self, df_daily: pd.DataFrame) -> pd.DataFrame:
        """过滤股票池：排除 ST、停牌、无估值。"""
        n_before = len(df_daily)

        if "is_st" in df_daily.columns:
            df_daily = df_daily[df_daily["is_st"] != "yes"]

        if "tradestatus" in df_daily.columns:
            df_daily = df_daily[df_daily["tradestatus"] != "suspended"]

        if "pe_ttm" in df_daily.columns:
            df_daily = df_daily[df_daily["pe_ttm"] > 0]  # 排除亏损股

        n_after = len(df_daily)
        logger.info(f"股票池过滤: {n_before} → {n_after} (排除 ST/停牌/亏损)")
        return df_daily

    # ── 缓存 ────────────────────────────────────────────

    def _cache_key(self, financials_as_of: str | None = None) -> str:
        """缓存文件键：包含所有影响结果的关键参数"""
        parts = [
            self.date,
            self.adjustflag,
            str(int(self.use_ic_ir)),
            str(self.ic_ir_lookback),
            f"{self.ic_ir_decay:.3f}",
        ]
        if financials_as_of:
            parts.append(financials_as_of)
        return "_".join(parts)

    def _cache_path(self, financials_as_of: str | None = None) -> str:
        """缓存文件路径。"""
        from pathlib import Path
        d = Path(self.cache_dir)
        d.mkdir(exist_ok=True)
        return str(d / f"factors_{self._cache_key(financials_as_of)}.parquet")

    def _load_cache(self, financials_as_of: str | None = None) -> pd.DataFrame | None:
        """尝试从缓存加载因子得分。"""
        import os
        path = self._cache_path(financials_as_of)
        if os.path.exists(path):
            try:
                return pd.read_parquet(path)
            except Exception:
                return None
        return None

    def _save_cache(self, df: pd.DataFrame, financials_as_of: str | None = None) -> None:
        """保存因子得分到缓存。"""
        try:
            df.to_parquet(self._cache_path(financials_as_of), index=True)
        except Exception as e:
            logger.debug(f"缓存写入失败: {e}")
