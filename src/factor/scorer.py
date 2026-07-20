"""FactorCalculator — 五因子综合打分。

使用:
    db = StockDB(config.database)
    calc = FactorCalculator(db, '2025-12-31')
    scores = calc.run()
    print(scores.head(20))
"""

import numpy as np
import pandas as pd
from loguru import logger
from scipy.stats import rankdata, norm

from src.db import StockDB

from .value import calc_value_factors
from .growth import calc_growth_factors
from .quality import calc_quality_factors
from .volatility import calc_volatility_factors
from .momentum import calc_momentum_factors
from .normalizer import normalize, industry_neutralize


class FactorCalculator:
    """五因子综合打分系统。

    工作流: 加载截面数据 → 逐因子计算 → 标准化+中性化 → 等权合成 → 排名。
    """

    def __init__(
        self,
        db: StockDB,
        date: str,
        adjustflag: str = "forward",
        weights: dict | None = None,
    ):
        """初始化。

        Args:
            db: StockDB 实例。
            date: 截面日期，如 '2025-12-31'。
            adjustflag: 复权类型，默认前复权。
            weights: 五因子权重字典，默认等权。
                     例: {'value': 0.2, 'growth': 0.2, 'quality': 0.25,
                          'volatility': 0.15, 'momentum': 0.2}
        """
        self.db = db
        self.date = date
        self.adjustflag = adjustflag
        self.weights = weights or {
            "value": 0.25,
            "growth": 0.20,
            "quality": 0.25,
            "volatility": 0.15,
            "momentum": 0.15,
        }

    def run(
        self,
        neutralize: bool = True,
        industries: list[str] | None = None,
    ) -> pd.DataFrame:
        """执行五因子计算。

        Args:
            neutralize: 是否做行业中性化。默认 True。
            industries: 可选，限定行业列表（如 ['银行', '白酒']）。默认全市场。

        Returns:
            DataFrame, index=code, 含 name, industry, composite, rank,
            以及单因子得分和子因子值。
        """
        logger.info(f"=== 五因子计算 [{self.date}] ===")

        # ── 1. 加载数据 ──
        logger.info("加载截面数据...")
        df_daily = self.db.query_daily_snapshot(self.date, self.adjustflag)
        if df_daily.empty:
            logger.error(f"日期 {self.date} 无日线数据")
            return pd.DataFrame()

        # 历史日线（波动率 + 动量）
        df_daily_hist = self.db.query_daily_history(self.date, lookback_days=252,
                                                     adjustflag=self.adjustflag)

        # 最新财报（质量因子）
        df_fin = self.db.query_latest_financials()

        # 历史财报（成长因子 CAGR）
        all_codes = df_daily["code"].unique().tolist()
        df_fin_hist = self.db.query_financials_bulk(all_codes, quarters=12)

        # 行业分类（中性化）— 必须对齐 code index
        df_ind = self.db.query_all_industries()
        if df_ind is not None and not df_ind.empty:
            df_ind = df_ind.set_index("code")

        logger.info(
            f"数据加载完成: 日线快照={len(df_daily)} 条, "
            f"历史日线={len(df_daily_hist)} 条, "
            f"财报={len(df_fin)} 条, "
            f"历史财报={len(df_fin_hist)} 条, "
            f"行业={len(df_ind)} 条"
        )

        # ── 2. 过滤无效股票 ──
        df_daily = self._filter_universe(df_daily)

        # 行业筛选（同步过滤所有数据源，确保因子一致性）
        if industries and df_ind is not None and not df_ind.empty:
            valid_codes = set(df_ind[df_ind["industry"].isin(industries)]["code"])
            df_daily = df_daily[df_daily["code"].isin(valid_codes)]
            df_daily_hist = df_daily_hist[df_daily_hist["code"].isin(valid_codes)]
            df_fin = df_fin[df_fin["code"].isin(valid_codes)]
            df_fin_hist = df_fin_hist[df_fin_hist["code"].isin(valid_codes)]
            logger.info(f"行业筛选 [{', '.join(industries)}]: {len(df_daily)} 只")

        # ── 3. 逐因子计算 ──
        logger.info("计算因子值...")
        df_value = calc_value_factors(df_daily)
        df_growth = calc_growth_factors(df_fin, df_fin_hist)
        df_quality = calc_quality_factors(df_fin)
        df_vol = calc_volatility_factors(df_daily_hist)
        df_mom = calc_momentum_factors(df_daily_hist)

        # ── 4. 标准化 + 去极值 + 行业中性化 ──
        logger.info("标准化 + 中性化...")
        dfs = {
            "value": df_value,
            "growth": df_growth,
            "quality": df_quality,
            "volatility": df_vol,
            "momentum": df_mom,
        }

        dfs_norm = {}
        for name, df_factor in dfs.items():
            if df_factor.empty:
                logger.warning(f"  {name}: 无数据，跳过")
                continue
            # 子因子 → 等权合并为单列（至少 1 个有效子因子）
            valid_count = df_factor.notna().sum(axis=1)
            combined = df_factor.mean(axis=1, skipna=True)
            combined[valid_count < 1] = np.nan
            combined = combined.dropna()
            if len(combined) < 5:
                logger.warning(f"  {name}: 有效样本不足 ({len(combined)}), 跳过")
                continue
            # Rank Gaussian: 排名 → 正态映射，天生无长尾，极值无法碾压
            ranks = rankdata(combined.values, method='average') / (len(combined) + 1)
            s = pd.Series(norm.ppf(ranks), index=combined.index)
            df_result = s.to_frame(name)
            # 行业中性化（中性化后 std ≠ 1，需重新 z-score 保证名义权重=实际贡献）
            if neutralize and df_ind is not None and not df_ind.empty:
                df_result = industry_neutralize(df_result, df_ind)
                col = df_result.columns[0]
                s = df_result[col].dropna()
                if len(s) > 5 and s.std() > 1e-12:
                    df_result[col] = (s - s.mean()) / s.std()
            dfs_norm[name] = df_result
            logger.debug(f"  {name}: {len(df_result)} 只股票")

        if not dfs_norm:
            logger.error("无有效因子，终止")
            return pd.DataFrame()

        # ── 5. 等权合成 ──
        logger.info("合成综合得分...")
        # 对齐所有因子到共同的 code 列表
        scores = None
        for name, df_factor in dfs_norm.items():
            w = self.weights.get(name, 0.2)
            col = df_factor.columns[0]
            weighted = df_factor[col] * w
            if scores is None:
                scores = weighted.to_frame("composite")
            else:
                # 只合并两者共有的股票
                common = scores.index.intersection(weighted.index)
                scores.loc[common, "composite"] += weighted.loc[common]

        if scores is None or scores.empty:
            return pd.DataFrame()

        # 重命名 composite 列
        scores = scores.sort_values("composite", ascending=False)
        scores["rank"] = range(1, len(scores) + 1)

        # 附加各因子综合得分到结果
        for name, df_factor in dfs_norm.items():
            col = df_factor.columns[0]
            scores[name] = df_factor[col]

        # 附加名称 + 行业
        if df_ind is not None and not df_ind.empty:
            for col in ["name", "industry"]:
                if col in df_ind.columns:
                    scores[col] = df_ind[col].reindex(scores.index)

        # 附加子因子原始值（标准化后的），列名: {factor}_{sub}
        for name, df_factor in dfs.items():
            if df_factor.empty:
                continue
            df_sub = df_factor.copy()
            df_sub = df_sub.reindex(scores.index)
            df_sub = df_sub.rename(columns=lambda c: f"{name}_{c}")
            for col in df_sub.columns:
                scores[col] = df_sub[col]

        # 排序: 综合分降序
        scores = scores.sort_values("composite", ascending=False)
        scores["rank"] = range(1, len(scores) + 1)

        logger.info(f"综合得分完成: {len(scores)} 只股票")
        return scores

    def _filter_universe(self, df_daily: pd.DataFrame) -> pd.DataFrame:
        """过滤股票池：排除 ST、停牌。"""
        n_before = len(df_daily)

        # 排除 ST
        if "is_st" in df_daily.columns:
            df_daily = df_daily[df_daily["is_st"] != "yes"]

        # 排除停牌
        if "tradestatus" in df_daily.columns:
            df_daily = df_daily[df_daily["tradestatus"] != "suspended"]

        # 排除无 PE/PB 的（未上市或长期停牌恢复首日）
        if "pe_ttm" in df_daily.columns:
            df_daily = df_daily[df_daily["pe_ttm"].notna()]

        n_after = len(df_daily)
        logger.info(f"股票池过滤: {n_before} → {n_after} (排除 ST/停牌/无估值)")
        return df_daily
