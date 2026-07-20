# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python project for stock data processing and analysis. Uses **baostock** (a Chinese stock market data library) as the data source, with **PostgreSQL** as the database.

## Tooling

- **Language:** Python 3.11+
- **Package manager:** `uv` (sync `pyproject.toml`)
- **Stock data:** Baostock (`baostock` plugin/skill available)
- **Database:** PostgreSQL (psycopg2, `pg@aiguide` plugin available)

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
└── pipeline.py  → 流水线编排（逐只股票: fetch → check → clean → store）
```

### Data Flow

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
                    └── fetch financials × 24 quarters (2020-2025)
                          → check → clean → upsert financial_data
```

### Enum Design (three-layer consistency)

```
config.yaml          Python IntEnum         PostgreSQL ENUM
───────────          ─────────────          ───────────────
"backward"       →   AdjustFlag.BACKWARD →  'backward'
"forward"        →   AdjustFlag.FORWARD  →  'forward'
"unadjusted"     →   AdjustFlag.UNADJUSTED→ 'unadjusted'
```

- `src/enums.py`: `IntEnum` for adjust types / `StrEnum` for frequency & data types
- `config.yaml`: human-readable string names (`"backward"` not `1`)
- `cleaner.py`: maps baostock ints → PG ENUM labels (`1` → `'backward'`)
- `db.py`: `CREATE TYPE ... AS ENUM` in PostgreSQL (self-documenting at DB level)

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
uv sync                          # Install dependencies
uv run python main.py            # Run the full pipeline
uv run python -c "..."           # Quick test snippets
```

## Key Implementation Details

- **BaoStock login/logout**: suppressed via `contextlib.redirect_stdout`, wrapped in `BaoStockFetcher` context manager
- **pandas 2.0+ compatibility**: manual row collection (`rs.next()` + `rs.get_row_data()`), not `rs.get_data()`
- **Retry logic**: `_retry_query` auto-reconnects on failure (2 retries)
- **Upsert**: `ON CONFLICT ... DO UPDATE SET ... updated_at = now()` for idempotent re-runs
- **Batch insert**: `psycopg2.extras.execute_values` for performance
- **Encoding workaround**: `_SafePool` handles psycopg2 GBK encoding errors on Chinese Windows

## Dependencies

```toml
baostock>=0.9.3         # Stock data API
pandas>=3.0.3           # Data manipulation
psycopg2-binary>=2.9    # PostgreSQL driver
loguru>=0.7.3           # Logging
pyyaml>=6.0.3           # Config loading
```
