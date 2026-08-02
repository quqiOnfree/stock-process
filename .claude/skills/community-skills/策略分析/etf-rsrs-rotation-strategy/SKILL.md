---
name: etf-rsrs-rotation-strategy
description: ETF RSRS择时+动量轮动策略回测与实盘分析。基于RSRS修正标准分择时信号与log回归动量打分，在候选ETF池中进行每日调仓轮动。支持自定义ETF池、参数调优、历史回测、绩效评估、策略对比。当用户提到：ETF轮动、RSRS、动量轮动、核心资产轮动、ETF择时、轮动回测、轮动策略、ETF策略回测、每日调仓时触发。
license: Apache-2.0
---

# ETF RSRS 择时+动量轮动策略

## 策略核心逻辑

**选股模块**：对候选ETF池中每只ETF，取最近 `momentum_day` 天的复权净值，做 log(price) 对时间序号的线性回归，打分 = 年化收益率 × R²，持有得分最高的 `stock_num` 只。

**择时模块**：以沪深300指数为参考，计算 RSRS 修正标准分 = zscore(slope) × r²，结合 MA 信号（近期均值 vs 偏移窗口均值）综合判断 BUY/SELL/KEEP。

**交易规则**：
- 每日调仓：SELL信号清仓，BUY/KEEP信号按动量排名持有最优ETF
- 手续费万三双边，最低5元
- -20%止损（可选）

## 默认参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| stock_pool | 518880/513100/159915/510180 | 黄金/纳指/创业板/上证180 |
| stock_num | 1 | 每次持有最优的N只 |
| momentum_day | 29 | 动量回归参考天数 |
| N | 18 | RSRS斜率拟合天数 |
| M | 600 | RSRS标准分参考天数 |
| score_threshold | 0.7 | RSRS阈值(绝对值) |
| mean_day | 20 | MA结束窗口 |
| mean_diff_day | 3 | MA偏移窗口 |
| commission_rate | 0.0003 | 交易佣金 |
| stoploss | -0.20 | 止损线 |

## 执行 SOP


1. **数据获取**：通过 `a_stock_fund` 获取候选ETF的复权净值(adj_nav)，通过 `a_stock_index` 获取沪深300日K线（需OHLC）
2. **执行回测**：
3. **绩效分析**：计算总收益/年化/夏普/最大回撤/胜率/超额Alpha，与沪深300基准对比
4. **输出报告**：分析+可视化

## ETF 轮动策略核心逻辑（选股 + 择时）

"""


import math
import numpy as np
import pandas as pd
from typing import List, Tuple


# ==================== 选股模块：动量因子轮动 ====================

def calc_momentum_score(close_series: pd.Series) -> float:
    """
    计算单只 ETF 的动量得分
    
    原理: 对 log(收盘价) 做线性回归，取斜率和 R² 的乘积
    score = annualized_returns * r_squared
    
    Args:
        close_series: 最近 N 天的收盘价序列
    
    Returns:
        float: 动量得分，越高表示趋势越强且越稳定
    """
    y = np.log(close_series.values)
    x = np.arange(len(y))
    
    # 线性回归: log(close) = slope * t + intercept
    slope, intercept = np.polyfit(x, y, 1)
    
    # 年化收益率: (e^slope)^250 - 1
    annualized_returns = math.pow(math.exp(slope), 250) - 1
    
    # R²: 决定系数，衡量拟合优度
    y_pred = slope * x + intercept
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = (len(y) - 1) * np.var(y, ddof=1)
    r_squared = 1 - ss_res / ss_tot if ss_tot != 0 else 0
    
    return annualized_returns * r_squared


def select_top_etf(etf_close_dict: dict, momentum_day: int = 29) -> str:
    """
    从 ETF 池中选出动量得分最高的一只
    
    Args:
        etf_close_dict: {code: close_series}
        momentum_day: 动量计算窗口
    
    Returns:
        str: 得分最高的 ETF 代码
    """
    scores = {}
    for code, series in etf_close_dict.items():
        if len(series) >= momentum_day:
            scores[code] = calc_momentum_score(series.iloc[-momentum_day:])
    
    if not scores:
        return None
    
    return max(scores.items(), key=lambda x: x[1])[0]


# ==================== 择时模块：RSRS + MA ====================

def get_ols(x: np.ndarray, y: np.ndarray) -> Tuple[float, float, float]:
    """
    OLS 线性回归: y = slope * x + intercept
    
    Returns:
        (intercept, slope, r2)
    """
    slope, intercept = np.polyfit(x, y, 1)
    y_pred = slope * x + intercept
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = (len(y) - 1) * np.var(y, ddof=1)
    r2 = 1 - ss_res / ss_tot if ss_tot != 0 else 0
    return intercept, slope, r2


def get_rsrs_score(
    high: pd.Series, 
    low: pd.Series, 
    slope_history: List[float], 
    m: int = 600
) -> Tuple[float, float]:
    """
    计算 RSRS 修正标准分
    
    算法步骤:
        1. high ~ low 做 OLS 回归，得到 slope 和 r²
        2. 将 slope 加入历史序列
        3. 取最近 M 个 slope 计算 zscore = (slope - mean) / std
        4. rsrs_score = zscore * r²
    
    Args:
        high: 最近 N 天的最高价序列
        low: 最近 N 天的最低价序列
        slope_history: 累计 slope 序列（会被修改，追加最新 slope）
        m: 计算标准分参考的历史天数
    
    Returns:
        (rsrs_score, slope)
    """
    intercept, slope, r2 = get_ols(low.values, high.values)
    slope_history.append(slope)
    
    # 用最近 M 个 slope 计算标准分
    recent_slopes = slope_history[-m:]
    mean = np.mean(recent_slopes)
    std = np.std(recent_slopes)
    zscore = (slope - mean) / std if std != 0 else 0
    
    rsrs_score = zscore * r2
    return rsrs_score, slope


def get_ma_signal(close_series: pd.Series, mean_day: int = 20, mean_diff_day: int = 3) -> Tuple[float, float]:
    """
    MA 均线交叉信号
    
    比较两个错位窗口的均值:
        today_MA  = close[mean_diff_day : mean_diff_day + mean_day]
        before_MA = close[0 : mean_day]
    
    Returns:
        (today_MA, before_MA)
    """
    today_ma = close_series.iloc[mean_diff_day:].mean()
    before_ma = close_series.iloc[:-mean_diff_day].mean()
    return today_ma, before_ma


def get_timing_signal(
    idx_high: pd.Series,
    idx_low: pd.Series,
    idx_close: pd.Series,
    slope_history: List[float],
    score_threshold: float = 0.7,
    n: int = 18,
    m: int = 600,
    mean_day: int = 20,
    mean_diff_day: int = 3,
) -> str:
    """
    综合择时信号: RSRS + MA 双确认
    
    Returns:
        "BUY"  : RSRS > threshold 且 MA 向上
        "SELL" : RSRS < -threshold 且 MA 向下
        "KEEP" : 其他情况，持仓不变
    """
    # MA 信号
    today_ma, before_ma = get_ma_signal(idx_close, mean_day, mean_diff_day)
    
    # RSRS 信号
    rsrs_score, _ = get_rsrs_score(idx_high, idx_low, slope_history, m)
    
    # 综合判断
    if rsrs_score > score_threshold and today_ma > before_ma:
        return "BUY"
    elif rsrs_score < -score_threshold and today_ma < before_ma:
        return "SELL"
    else:
        return "KEEP"


# ==================== 完整决策流程示例 ====================

def strategy_decision_example():
    """
    演示完整的每日决策流程
    """
    # 假设数据（实际使用时从数据源获取）
    etf_pool = {
        "518880.SH": pd.Series([3.5, 3.6, 3.55, 3.7, 3.8]),
        "513100.SH": pd.Series([4.0, 4.1, 4.2, 4.15, 4.3]),
        "159915.SZ": pd.Series([2.0, 1.9, 1.85, 1.8, 1.75]),
    }
    
    # 1. 选股: 选动量最高的一只
    top_code = select_top_etf(etf_pool, momentum_day=5)
    print(f"最优 ETF: {top_code}")
    
    # 2. 择时: 判断市场环境
    idx_high = pd.Series([3700, 3720, 3680, 3750, 3800])
    idx_low = pd.Series([3600, 3620, 3580, 3650, 3700])
    idx_close = pd.Series([3650, 3670, 3630, 3700, 3750, 3720, 3680, 3760, 3820, 3780])
    slope_history = [0.8] * 600  # 假设已积累 600 天历史
    
    signal = get_timing_signal(
        idx_high.iloc[-18:],
        idx_low.iloc[-18:],
        idx_close.iloc[-23:],  # mean_day + mean_diff_day = 23
        slope_history,
        score_threshold=0.7,
        n=18,
        m=600,
        mean_day=20,
        mean_diff_day=3,
    )
    print(f"择时信号: {signal}")
    
    # 3. 交易决策
    if signal == "SELL":
        print("-> 清仓")
    elif signal in ("BUY", "KEEP"):
        print(f"-> 调仓至 {top_code}")
    else:
        print("-> 持仓不变")

"""