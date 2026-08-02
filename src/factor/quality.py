"""质量因子 — 盈利质量 + 现金流防伪。

ROE / 毛利率 / 净利率 / 现金流含量 / 资产周转率 / 杠杆。
核心差异点: cfo_to_np（经营现金流/净利润）—— 剔除纸面利润。
"""

import numpy as np
import pandas as pd
from loguru import logger


def calc_quality_factors(df_fin: pd.DataFrame) -> pd.DataFrame:
    """计算质量因子。

    Args:
        df_fin: 所有股票最新一期财报。需含 code 及质量相关列。

    Returns:
        DataFrame, index=code, columns=[roe, gp_margin, np_margin,
                cfo_quality, asset_turnover, financial_stability]。
        除杠杆外，所有因子值越高代表质量越好。
    """
    if df_fin.empty:
        return pd.DataFrame(columns=[
            "roe", "gp_margin", "np_margin",
            "cfo_quality", "asset_turnover", "financial_stability",
        ])

    df = df_fin.set_index("code").copy()
    factors = {}

    # ROE — 盈利能力
    if "roe_avg" in df.columns:
        factors["roe"] = df["roe_avg"].astype(float)

    # 毛利率 — 护城河宽度
    if "gp_margin" in df.columns:
        factors["gp_margin"] = df["gp_margin"].astype(float)

    # 净利率 — 盈利质量
    if "np_margin" in df.columns:
        factors["np_margin"] = df["np_margin"].astype(float)

    # 现金流含量 = CFO / 净利润  —— 核心防伪指标
    # > 1.0: 利润含金量高 | 0.5-1.0: 正常 | < 0.5: 警惕应收账款虚增 | < 0: 烧钱
    if "cfo_to_np" in df.columns:
        raw = df["cfo_to_np"].astype(float)
        # ROE 极低（<1%）时 cfo_to_np 无意义（分母 NP 太小）
        if "roe_avg" in df.columns:
            raw = raw.where(df["roe_avg"].abs() > 0.01, other=np.nan)
        else:
            logger.warning(
                "cfo_to_np 存在但 roe_avg 列缺失——ROE 守卫跳过，"
                "分母（净利润）极小值的 cfo_to_np 可能被错误保留"
            )
        factors["cfo_quality"] = raw.clip(lower=-5.0, upper=5.0)

    # 资产周转率 — 运营效率
    if "asset_turn_ratio" in df.columns:
        factors["asset_turnover"] = df["asset_turn_ratio"].astype(float)

    # 财务稳定性 = 1 / 权益乘数（资产/权益）
    # 权益乘数越低（杠杆越低）→ 稳定性越高
    if "asset_to_equity" in df.columns:
        ae = df["asset_to_equity"].astype(float)
        ae = ae.where(ae > 0, other=np.nan)  # 排除负值（资不抵债）
        factors["financial_stability"] = 1.0 / ae

    result = pd.DataFrame(factors, index=df.index)
    result = result.dropna(how="all")

    valid = (~result.isna()).sum()
    logger.debug(
        f"质量因子: {len(result)} 只股票, "
        f"ROE有效={valid.get('roe',0)}, "
        f"现金流含量有效={valid.get('cfo_quality',0)}, "
        f"毛利率有效={valid.get('gp_margin',0)}"
    )
    return result
