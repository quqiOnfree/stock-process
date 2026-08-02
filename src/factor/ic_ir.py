"""IC_IR 动态权重 — 让历史数据决定每个因子该占多少权重。

IC = SpearmanRankCorr(factor_score[t], forward_return[t→t+1M])
IC_IR = mean(IC) / std(IC)
权重 = IC_IR / sum(abs(IC_IR))   # 正=做多，负=做空
"""

import traceback

import numpy as np
import pandas as pd
from loguru import logger

from src.db import StockDB

FACTOR_NAMES = ["value", "growth", "quality", "volatility", "momentum", "sentiment", "size"]


def compute_ic_ir_weights(
    db: StockDB,
    target_date: str,
    adjustflag: str = "backward",
    lookback_months: int = 12,
    min_stocks: int = 20,
    decay_lambda: float = 0.9,
) -> dict[str, float]:
    """计算 IC_IR 动态因子权重（半衰期衰减加权）。

    Args:
        db: 数据库连接
        target_date: 目标日期，如 "2026-07-20"
        adjustflag: 复权类型
        lookback_months: 回溯月数
        min_stocks: 每月最少有效股票数
        decay_lambda: 衰减系数，0=等权，0.9=半衰期~6.5月，1.0=只看最近

    Returns:
        dict like {"value": 0.18, "growth": 0.22, ...}
    """
    logger.info(f"计算 IC_IR 权重 [{target_date}], 回溯 {lookback_months} 个月...")

    # 1. 获取历史月末日期
    month_ends = db.query_month_ends(target_date, lookback_months)
    min_samples = max(6, len(month_ends) // 3)
    if len(month_ends) < min_samples:
        logger.warning(f"月末日期不足 ({len(month_ends)} < {min_samples} 至少需要), IC_IR 回退到固定权重")
        return {}
    logger.info(f"历史月末: {month_ends[0]} → {month_ends[-1]} ({len(month_ends)} 期)")

    # 2. 逐月计算因子得分 + 前向收益
    from .scorer import FactorCalculator

    ic_matrix: dict[str, list[float]] = {f: [] for f in FACTOR_NAMES}

    for i, me_date in enumerate(month_ends):
        try:
            # 计算该月末的因子得分（禁用 IC_IR 避免递归）
            calc = FactorCalculator(db, me_date, adjustflag=adjustflag, use_ic_ir=False)
            scores = calc.run(financials_as_of=me_date)
            if scores.empty:
                logger.debug(f"  [{me_date}] 无有效得分，跳过")
                continue

            # 获取前向收益：close[t+N] / close[t] - 1
            close_fwd = db.query_forward_close(me_date, forward_days=28, adjustflag=adjustflag)
            if close_fwd.empty:
                logger.debug(f"  [{me_date}] 无前向收益数据，跳过")
                continue

            base_snapshot = db.query_daily_snapshot(me_date, adjustflag)
            if base_snapshot.empty:
                continue
            base_close = base_snapshot.set_index("code")["close"]

            # 只取同时在两个 Series 中的股票
            common_codes = base_close.index.intersection(close_fwd.index)
            if len(common_codes) < min_stocks:
                logger.debug(f"  [{me_date}] 前向收益匹配不足 ({len(common_codes)}), 跳过")
                continue
            fwd_return = close_fwd.loc[common_codes] / base_close.loc[common_codes] - 1.0

            # 对每个因子计算 Spearman IC
            for factor_name in FACTOR_NAMES:
                if factor_name not in scores.columns:
                    continue
                factor_scores = scores[factor_name].reindex(common_codes).dropna()
                returns_aligned = fwd_return.reindex(factor_scores.index).dropna()
                common = factor_scores.index.intersection(returns_aligned.index)
                if len(common) < min_stocks:
                    continue
                ic = factor_scores.loc[common].corr(
                    returns_aligned.loc[common], method="spearman",
                )
                if not np.isnan(ic):
                    ic_matrix[factor_name].append(float(ic))

            logger.debug(
                f"  [{me_date}] {len(common_codes)} 只股票, "
                f"{len([v for v in ic_matrix.values() if v])} 个因子有效"
            )

        except Exception:
            logger.warning(f"  [{me_date}] 计算失败")
            logger.debug(traceback.format_exc())
            continue

    # 3. 计算 IC_IR（半衰期衰减加权）
    ic_ir = {}
    for name, ics in ic_matrix.items():
        n = len(ics)
        if n < max(6, len(month_ends) // 3):
            logger.debug(f"  {name}: IC 样本不足 ({n}), IC_IR=0")
            ic_ir[name] = 0.0
            continue
        # 指数衰减权重：最近一期权重最大，越远越小
        decay_weights = np.array([decay_lambda ** (n - 1 - i) for i in range(n)])
        w_sum = decay_weights.sum()
        arr = np.array(ics)
        weighted_mean = np.sum(decay_weights * arr) / w_sum
        weighted_var = np.sum(decay_weights * (arr - weighted_mean) ** 2) / w_sum
        weighted_std = np.sqrt(weighted_var)
        ic_ir[name] = weighted_mean / weighted_std if weighted_std > 1e-12 else 0.0
        logger.debug(
            f"  {name}: IC_IR={ic_ir[name]:.3f}  "
            f"(w_mean={weighted_mean:.4f}, w_std={weighted_std:.4f}, n={n})"
        )

    # 4. 归一化为权重（保留正负号，反向因子得负权重）
    total_abs = sum(abs(v) for v in ic_ir.values())
    if total_abs < 1e-12:
        logger.warning("所有因子 IC_IR ≈ 0，回退到等权")
        return {}

    weights = {k: v / total_abs for k, v in ic_ir.items() if abs(v) > 1e-12}
    logger.info(f"IC_IR 权重: {weights}")
    return weights
