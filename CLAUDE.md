# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python project for Chinese A-share stock data processing and quantitative multi-factor stock selection. Uses **baostock** as the data source with **PostgreSQL** (psycopg v3) as the database.

## Tooling

- **Language:** Python 3.11+
- **Package manager:** `uv` (sync `pyproject.toml`)
- **Stock data:** Baostock (`baostock` plugin/skill available)
- **Database:** PostgreSQL (psycopg v3 with psycopg_pool, `pg@aiguide` plugin available)

## Architecture

```
main.py          → 一键入口: uv run python main.py
config.yaml      → 集中配置（日期区间、数据库、日志）
stocks.py        → 股票清单（get_stocks() 返回 list[StockInfo]，自由替换实现）

src/
├── enums.py     → 枚举定义（AdjustFlag / TradeStatus / IsST / Frequency / DataType）
├── config.py    → YAML 配置加载 + 验证
├── fetcher.py   → baostock 封装（日线 3 种复权 + 6 类财报 API）
├── checker.py   → 数据质量检查（缺失/重复/停牌/异常价格）
├── cleaner.py   → 数据清洗（类型转换、枚举标签映射、去重、列名重命名）
├── db.py        → PostgreSQL 操作（PG ENUM 类型、自动建表、upsert）
├── pipeline.py  → 流水线编排（逐只股票: fetch → check → clean → store）
├── plotter.py   → 回测结果可视化（净值曲线 + 回撤 + 因子权重 + 绩效汇总）
├── backtest.py  → 多因子回测引擎（周/月调仓、风控、绩效计算）
└── factor/      → 七因子选股模块
    ├── __init__.py     → 统一导出
    ├── scorer.py       → FactorCalculator 主入口 + OLS 中性化 + IC_IR 融合
    ├── value.py        → 价值因子 (EP/BP/SP/CFP, -ln transform)
    ├── growth.py       → 成长因子 (4 项 YoY + 历史均值平滑)
    ├── quality.py      → 质量因子 (ROE/毛利率/净利率/现金流含量/周转率/杠杆)
    ├── volatility.py   → 低波因子 (日收益 std / 收益偏度 / 最大回撤, 全取反)
    ├── momentum.py     → 动量因子 (1M 反转 + 6M 动量)
    ├── sentiment.py    → 情绪因子 (换手异动/量异动/放量天数占比, ratio vs 1Y baseline)
    ├── size.py         → 小市值因子 (-ln(mkt_cap))
    ├── ic_ir.py        → IC_IR 动态权重（历史月度 IC → 衰减加权 IC/IR → 归一化权重）
    └── normalizer.py   → 标准化工具 (winsorize/MAD/z-score/percentile rank/industry neutralize)
```

### Dual Pipeline Architecture

**Pipeline 1 — Data ETL** (original)
```
stocks.py          config.yaml
    │                    │
    ▼                    ▼
main.py → StockPipeline.run()
              │
              ├── DB init (enum types + tables)
              │
              └── for each stock (BaoStockFetcher session):
                    ├── fetch daily K-line × 3 adjust types
                    │     → check → clean → upsert daily_kline
                    └── fetch financials × N quarters
                          → check → clean → upsert financial_data
```

**Pipeline 2 — Factor Scoring & Backtest** (quant)
```
FactorCalculator.run()
  ├── Load cross-section: daily snapshot + 252d history + financials + industry
  ├── Filter: PE>0 & PE<200, exclude ST/suspended, sync across all data sources
  ├── 7 factor modules calc raw sub-factors → per-factor:
  │     winsorize(1%,99%) → Z-score → mean → joint OLS(industry+mkt_cap) → MinMax → rank
  ├── IC_IR dynamic weights (optional): lookback 12M IC → decay-weighted IC_IR
  │     → 0.7×IC_IR + 0.3×fixed → cap [5%, 35%] → renormalize
  └── Weighted composite → rank

Backtester.run()
  ├── Generate rebalance schedule (weekly/monthly/bimonthly/quarterly)
  ├── Per period: FactorCalculator → top-N stock selection → daily return tracking
  ├── Risk controls: industry cap, vol target scaling, buffer zone (hold/sell thresholds)
  ├── Weight stabilization: EMA smoothing + hard cap on factor weight changes
  └── Metrics: annual return, Sharpe, max drawdown, Calmar, win rate, turnover
```

### Factor Design Philosophy

1. **Sub-factors return raw values** — no internal ranking or normalization. All winsorize, Z-score, MinMax, and rank happen centrally in `scorer.py`.
2. **OLS neutralization on raw values** — joint regression against industry dummies + market cap decile dummies in one shot (not sequential), residuals capture factor exposure independent of industry/size effects.
3. **Size factor only gets industry neutralization** — it IS market cap, so market cap neutralization is skipped to avoid washing itself out.
4. **PE filter: `>0 AND <200`** — excludes loss-makers (distorted value signals) and micro-profit extreme PE stocks.

### IC_IR Dynamic Weighting

- Computes Spearman IC for each factor vs 28-day forward return at each historical month-end
- Applies exponential decay weighting (`decay_lambda`, default 0.82 → half-life ~3.5 months)
- Minimum samples: `len(month_ends) >= min(lookback_months, 12)`, per-factor `n >= max(6, len(month_ends)//3)`
- Returns `{}` on insufficient data → scorer falls back to fixed weights
- Final blend: `0.7 × IC_IR + 0.3 × fixed`, individual caps `[5%, 35%]`, renormalized to sum=1

### Cache System

FactorCalculator caches results as parquet files in `_cache/` directory (keyed by `date_adjustflag_useICIR_lookback_decay`). Delete `_cache/` after any scorer or factor module changes, otherwise stale results will be returned.

### PostgreSQL Tables

- `daily_kline`: PK = (code, trade_date, adjustflag), adjustflag/tradestatus/is_st as PG ENUM types
- `financial_data`: PK = (code, stat_date), 40+ financial metric columns

### Naming Convention

- Python code: `snake_case` for variables, `PascalCase` for classes
- baostock fields: `PascalCase` (pctChg, peTTM, ...)
- DB columns: `snake_case` via cleaner rename maps (`pctChg` → `pct_chg`)
- PG ENUM labels: lowercase (`'backward'`, `'suspended'`, `'normal'`)

## Common Commands

```bash
uv sync                                    # Install dependencies
uv run python main.py                      # Run the full data pipeline
uv run python examples/07_factor_scoring.py  # Single-date factor scoring
uv run python examples/08_backtest.py      # Full backtest (factor scoring + performance)
uv run python -c "..."                     # Quick test snippets
```

## Key Implementation Details

- **psycopg v3** (not v2): uses `psycopg_pool.ConnectionPool`, `executemany` for batch insert. No GBK encoding workaround needed (was a psycopg2 issue).
- **BaoStock login/logout**: suppressed via `contextlib.redirect_stdout`, wrapped in `BaoStockFetcher` context manager
- **pandas 2.0+ compatibility**: manual row collection (`rs.next()` + `rs.get_row_data()`), not `rs.get_data()`
- **Retry logic**: `_retry_query` auto-reconnects on failure (2 retries)
- **Upsert**: `ON CONFLICT ... DO UPDATE SET ... updated_at = now()` for idempotent re-runs
- **OLS neutralization**: `np.linalg.lstsq` (least squares), joint regression with industry + market cap dummies
- **Backtest vol target**: scales position by `min(1.0, target_vol / realized_vol)` using trailing 60-day window
- **Buffer zone**: buy threshold keeps top-ranked stocks; sell threshold protects existing holdings from being sold on minor rank drops

## Dependencies

```toml
baostock>=0.9.3         # Stock data API
pandas>=3.0.3           # Data manipulation
psycopg>=3.3.4          # PostgreSQL driver (v3)
psycopg-pool>=3.3.1     # Connection pooling
loguru>=0.7.3           # Logging
pyyaml>=6.0.3           # Config loading
scipy>=1.13.0           # Statistical functions
pyarrow>=25.0.0         # Parquet cache I/O
matplotlib>=3.11.0      # Backtest charting
```
