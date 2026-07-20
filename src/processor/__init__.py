"""数据处理与指标计算包。

指标分类:
  1. 趋势类: MA, EMA, BOLL（布林带）
  2. 动量/摆动类: RSI, MACD, KDJ, WR（威廉指标）
  3. 波动类: ATR（平均真实波幅）
  4. 量价类: OBV（能量潮）, 成交量均线
  5. 收益/净值/回撤
  6. 风险/绩效标量指标: 波动率, 夏普, 最大回撤, VaR ...
  7. 估值/基本面摘要

使用:
    from src.processor import StockAnalyzer, add_ma, add_macd
"""

# ── 技术指标 (indicators.py) ──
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

# ── 收益/净值/回撤 (performance.py) ──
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

# ── 分析器 (analyzer.py) ──
from .analyzer import (
    AnalyzerResult,
    StockAnalyzer,
    compare_stocks,
    rank_stocks,
)
