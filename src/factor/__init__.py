"""因子选股模块 — 七因子体系。

七因子:
    value       — 价值 (EP/BP/SP/CFP)
    growth      — 成长 (3Y CAGR)
    quality     — 质量 (ROE/毛利率/现金流含量)
    volatility  — 低波 (波动率/最大回撤)
    momentum    — 动量/反转 (1M反转/6M动量)
    sentiment   — 情绪 (近1月放量 vs 全年基准)
    size        — 小市值 (-ln(mkt_cap))

核心入口:
    FactorCalculator(db, date).run() → DataFrame (综合得分 + 排名)

底层函数（可单独调用）:
    calc_value_factors(df_daily)
    calc_growth_factors(df_fin_hist)
    calc_quality_factors(df_fin)
    calc_volatility_factors(df_daily_hist)
    calc_momentum_factors(df_daily_hist)
    calc_sentiment_factors(df_daily_hist)
    calc_size_factors(mkt_cap)
"""

from .scorer import FactorCalculator
from .value import calc_value_factors
from .growth import calc_growth_factors
from .quality import calc_quality_factors
from .volatility import calc_volatility_factors
from .momentum import calc_momentum_factors
from .sentiment import calc_sentiment_factors
from .size import calc_size_factors
from .ic_ir import compute_ic_ir_weights
from .normalizer import normalize, industry_neutralize

__all__ = [
    "FactorCalculator",
    "calc_value_factors",
    "calc_growth_factors",
    "calc_quality_factors",
    "calc_volatility_factors",
    "calc_momentum_factors",
    "calc_sentiment_factors",
    "calc_size_factors",
    "compute_ic_ir_weights",
    "normalize",
    "industry_neutralize",
]
